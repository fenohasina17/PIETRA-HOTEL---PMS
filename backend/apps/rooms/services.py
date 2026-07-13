from django.db import transaction
from django.utils import timezone

from apps.core.utils import to_decimal

from .models import Room, RoomStateLog, Saison, TarifSaisonnier


class RoomTransitionError(Exception):
    """Raised when a requested room-state transition violates a business rule."""


class TarificationError(Exception):
    """Raised when a requested seasonal-pricing change violates a business rule."""


def _log(room, axe, ancienne_valeur, nouvelle_valeur, user, source):
    RoomStateLog.objects.create(
        room=room,
        axe=axe,
        ancienne_valeur=ancienne_valeur,
        nouvelle_valeur=nouvelle_valeur,
        auteur=user,
        source=source,
    )


def set_occupation(room, value, user, source=RoomStateLog.Source.MANUEL):
    ancienne_valeur = room.occupation
    if ancienne_valeur == value:
        return room
    room.occupation = value
    room.save(update_fields=['occupation'])
    _log(room, RoomStateLog.Axe.OCCUPATION, ancienne_valeur, value, user, source)
    return room


def set_proprete(room, value, user, source=RoomStateLog.Source.MANUEL):
    ancienne_valeur = room.proprete
    if ancienne_valeur == value:
        return room
    room.proprete = value
    room.save(update_fields=['proprete'])
    _log(room, RoomStateLog.Axe.PROPRETE, ancienne_valeur, value, user, source)
    return room


def set_disponibilite(room, value, user, source=RoomStateLog.Source.MANUEL):
    ancienne_valeur = room.disponibilite
    if ancienne_valeur == value:
        return room
    room.disponibilite = value
    room.save(update_fields=['disponibilite'])
    _log(room, RoomStateLog.Axe.DISPONIBILITE, ancienne_valeur, value, user, source)
    return room


@transaction.atomic
def check_in(room, user):
    if not room.est_attribuable or room.occupation not in (
        Room.Occupation.VACANT,
        Room.Occupation.ARRIVEE_PREVUE,
    ):
        raise RoomTransitionError(
            f"La chambre {room.numero} n'est pas attribuable "
            f"(disponibilité={room.disponibilite}, propreté={room.proprete}, "
            f"occupation={room.occupation})."
        )
    set_occupation(room, Room.Occupation.OCCUPE, user, source=RoomStateLog.Source.CHECKIN)
    return room


@transaction.atomic
def check_out(room, user):
    if room.occupation not in (Room.Occupation.OCCUPE, Room.Occupation.DEPART_PREVU):
        raise RoomTransitionError(
            f"La chambre {room.numero} n'est pas occupée, impossible de faire le check-out."
        )
    set_occupation(room, Room.Occupation.VACANT, user, source=RoomStateLog.Source.CHECKOUT)
    set_proprete(room, Room.Proprete.SALE, user, source=RoomStateLog.Source.CHECKOUT)

    from apps.housekeeping.models import HousekeepingTask
    from apps.housekeeping.services import create_task

    create_task(room, HousekeepingTask.Type.BLANC)
    return room


@transaction.atomic
def inspect(room, user, approved=True):
    room.derniere_inspection_at = timezone.now()
    room.save(update_fields=['derniere_inspection_at'])
    nouvelle_valeur = Room.Proprete.INSPECTEE if approved else Room.Proprete.SALE
    set_proprete(room, nouvelle_valeur, user, source=RoomStateLog.Source.CONTROLE)
    return room


def create_saison(*, hotel, nom, date_debut, date_fin):
    if date_fin < date_debut:
        raise TarificationError('La date de fin doit être postérieure ou égale à la date de début.')
    chevauche = Saison.objects.filter(
        hotel=hotel, date_debut__lte=date_fin, date_fin__gte=date_debut,
    ).exists()
    if chevauche:
        raise TarificationError('Cette saison chevauche une saison déjà définie pour cet hôtel.')
    return Saison.objects.create(hotel=hotel, nom=nom, date_debut=date_debut, date_fin=date_fin)


def set_tarif_saisonnier(saison, room_type, prix_nuit):
    if room_type.hotel_id != saison.hotel_id:
        raise TarificationError("Ce type de chambre n'appartient pas à l'hôtel de cette saison.")
    try:
        prix_nuit = to_decimal(prix_nuit)
    except ValueError as exc:
        raise TarificationError(str(exc))
    tarif, _ = TarifSaisonnier.objects.update_or_create(
        saison=saison, room_type=room_type, defaults={'prix_nuit': prix_nuit},
    )
    return tarif


def supprimer_tarif_saisonnier(tarif):
    tarif.delete()


def get_prix_nuit(room_type, date):
    """Résout le tarif de la nuitée pour ce type de chambre à cette date.

    Retombe sur RoomType.prix_nuit si aucune saison ne couvre cette date pour ce type de
    chambre — la tarification saisonnière est une surcouche optionnelle, pas un remplacement.
    """
    tarif = (
        TarifSaisonnier.objects.filter(
            room_type=room_type, saison__date_debut__lte=date, saison__date_fin__gte=date,
        )
        .first()
    )
    return tarif.prix_nuit if tarif else room_type.prix_nuit
