from django.db import transaction
from django.utils import timezone

from .models import Room, RoomStateLog


class RoomTransitionError(Exception):
    """Raised when a requested room-state transition violates a business rule."""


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
