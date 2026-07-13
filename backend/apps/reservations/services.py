from django.db import transaction
from django.utils import timezone

from apps.core.utils import to_decimal
from apps.rooms import services as room_services

from .models import Folio, LigneFolio, Paiement, Reservation, Sejour, SessionCaisse


class ReservationError(Exception):
    """Raised when a requested reservation/séjour/folio transition violates a business rule."""


def _to_decimal(value, field_name):
    try:
        return to_decimal(value)
    except ValueError:
        raise ReservationError(f'Montant invalide pour {field_name} : {value!r}.')


def create_reservation(
    *, hotel, room_type, date_arrivee, date_depart, client_nom, nb_adultes=1, nb_enfants=0,
    room=None, client_telephone='', client_email='', source=Reservation.Source.DIRECT, notes='',
):
    if date_depart <= date_arrivee:
        raise ReservationError('La date de départ doit être postérieure à la date d\'arrivée.')

    return Reservation.objects.create(
        hotel=hotel,
        room_type=room_type,
        room=room,
        date_arrivee=date_arrivee,
        date_depart=date_depart,
        nb_adultes=nb_adultes,
        nb_enfants=nb_enfants,
        client_nom=client_nom,
        client_telephone=client_telephone,
        client_email=client_email,
        source=source,
        prix_nuit_applique=room_services.get_prix_nuit(room_type, date_arrivee),
        notes=notes,
    )


@transaction.atomic
def cancel_reservation(reservation, user):
    if reservation.statut in (Reservation.Statut.ARRIVEE, Reservation.Statut.ANNULEE):
        raise ReservationError(
            f'Impossible d\'annuler une réservation au statut {reservation.get_statut_display()}.'
        )
    reservation.statut = Reservation.Statut.ANNULEE
    reservation.save(update_fields=['statut'])
    return reservation


def _start_stay(
    *, hotel, room, user, client_nom, nb_adultes, nb_enfants, date_depart_prevue,
    reservation=None, prix_nuit_applique=None,
):
    room_services.check_in(room, user)

    sejour = Sejour.objects.create(
        hotel=hotel,
        reservation=reservation,
        room=room,
        date_depart_prevue=date_depart_prevue,
        nb_adultes=nb_adultes,
        nb_enfants=nb_enfants,
        client_nom=client_nom,
    )
    folio = Folio.objects.create(sejour=sejour, hotel=hotel)

    nb_nuits = max((date_depart_prevue - timezone.localdate()).days, 1)
    if prix_nuit_applique:
        add_folio_line(
            folio,
            type=LigneFolio.Type.HEBERGEMENT,
            libelle=f'Hébergement ({nb_nuits} nuit(s))',
            montant_unitaire=prix_nuit_applique,
            quantite=nb_nuits,
            user=user,
        )
    return sejour


@transaction.atomic
def check_in_reservation(reservation, room, user):
    if reservation.statut not in (Reservation.Statut.CONFIRMEE, Reservation.Statut.EN_ATTENTE):
        raise ReservationError(
            f'Cette réservation est au statut {reservation.get_statut_display()}, check-in impossible.'
        )
    if room.hotel_id != reservation.hotel_id:
        raise ReservationError("La chambre choisie n'appartient pas à l'hôtel de la réservation.")

    sejour = _start_stay(
        hotel=reservation.hotel,
        room=room,
        user=user,
        client_nom=reservation.client_nom,
        nb_adultes=reservation.nb_adultes,
        nb_enfants=reservation.nb_enfants,
        date_depart_prevue=reservation.date_depart,
        reservation=reservation,
        prix_nuit_applique=reservation.prix_nuit_applique,
    )
    reservation.statut = Reservation.Statut.ARRIVEE
    reservation.room = room
    reservation.save(update_fields=['statut', 'room'])
    return sejour


@transaction.atomic
def check_in_walkin(
    *, hotel, room, client_nom, date_depart_prevue, user, nb_adultes=1, nb_enfants=0,
):
    return _start_stay(
        hotel=hotel,
        room=room,
        user=user,
        client_nom=client_nom,
        nb_adultes=nb_adultes,
        nb_enfants=nb_enfants,
        date_depart_prevue=date_depart_prevue,
        reservation=None,
        prix_nuit_applique=room_services.get_prix_nuit(room.room_type, timezone.localdate()),
    )


@transaction.atomic
def check_out_sejour(sejour, user):
    if sejour.statut != Sejour.Statut.EN_COURS:
        raise ReservationError('Ce séjour est déjà terminé.')

    room_services.check_out(sejour.room, user)

    sejour.statut = Sejour.Statut.TERMINE
    sejour.date_depart_reelle = timezone.now()
    sejour.save(update_fields=['statut', 'date_depart_reelle'])

    folio = sejour.folio
    folio.statut = Folio.Statut.CLOTURE
    folio.cloture_at = timezone.now()
    folio.save(update_fields=['statut', 'cloture_at'])
    return sejour


def add_folio_line(folio, *, type, libelle, montant_unitaire, quantite=1, user=None):
    if folio.statut != Folio.Statut.OUVERT:
        raise ReservationError('Ce folio est clôturé, impossible d\'ajouter une ligne.')
    return LigneFolio.objects.create(
        folio=folio,
        type=type,
        libelle=libelle,
        montant_unitaire=_to_decimal(montant_unitaire, 'montant_unitaire'),
        quantite=quantite,
        cree_par=user,
    )


def add_payment(folio, *, montant, mode_paiement, user=None, notes=''):
    if folio.statut != Folio.Statut.OUVERT:
        raise ReservationError('Ce folio est clôturé, impossible d\'ajouter un paiement.')

    session = SessionCaisse.objects.filter(caissier=user, statut=SessionCaisse.Statut.OUVERTE).first()
    if session is None:
        raise ReservationError(
            "Vous devez ouvrir une session de caisse avant d'encaisser un paiement."
        )

    return Paiement.objects.create(
        folio=folio, montant=_to_decimal(montant, 'montant'), mode_paiement=mode_paiement,
        session_caisse=session, cree_par=user, notes=notes,
    )


def open_session(*, hotel, caissier, fond_ouverture=0):
    if SessionCaisse.objects.filter(caissier=caissier, statut=SessionCaisse.Statut.OUVERTE).exists():
        raise ReservationError('Ce caissier a déjà une session de caisse ouverte.')
    return SessionCaisse.objects.create(
        hotel=hotel, caissier=caissier, fond_ouverture=_to_decimal(fond_ouverture, 'fond_ouverture'),
    )


def close_session(session, *, fond_cloture_declare):
    if session.statut != SessionCaisse.Statut.OUVERTE:
        raise ReservationError('Cette session de caisse est déjà clôturée.')
    session.statut = SessionCaisse.Statut.CLOTUREE
    session.fond_cloture_declare = _to_decimal(fond_cloture_declare, 'fond_cloture_declare')
    session.cloturee_at = timezone.now()
    session.save(update_fields=['statut', 'fond_cloture_declare', 'cloturee_at'])
    return session


def open_folio_comptant(*, hotel, client_nom, user=None):
    return Folio.objects.create(hotel=hotel, sejour=None, client_nom=client_nom)


def cloturer_folio_comptant(folio, user=None):
    if folio.sejour_id is not None:
        raise ReservationError(
            "Ce folio est rattaché à un séjour, il se clôture via le check-out (check_out_sejour)."
        )
    if folio.statut != Folio.Statut.OUVERT:
        raise ReservationError('Ce folio est déjà clôturé.')
    if folio.solde > 0:
        raise ReservationError(
            f"Solde non réglé ({folio.solde}) : encaissez le paiement avant de clôturer."
        )
    folio.statut = Folio.Statut.CLOTURE
    folio.cloture_at = timezone.now()
    folio.save(update_fields=['statut', 'cloture_at'])
    return folio
