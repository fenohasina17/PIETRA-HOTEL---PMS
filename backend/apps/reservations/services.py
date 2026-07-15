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


def _room_est_disponible(
    room, date_arrivee, date_depart, *, exclude_reservation_id=None, exclude_sejour_id=None,
):
    """Vérifie qu'aucune Reservation en attente/confirmée ni aucun Sejour en cours ne
    chevauche l'intervalle semi-ouvert [date_arrivee, date_depart) pour cette chambre.

    Inégalités strictes (pas __lte/__gte comme pour Saison) : un séjour est un intervalle
    semi-ouvert où un turnover le même jour (départ le matin, arrivée l'après-midi) est normal
    et ne doit pas être signalé comme un conflit.

    Les réservations au statut ARRIVEE sont exclues du scan : une fois le client arrivé, c'est
    le Sejour qui fait foi sur l'occupation, pas la Reservation d'origine qui pointe sur la
    même chambre/dates — sans cette exclusion, replanifier le Sejour d'une réservation la
    ferait entrer en conflit avec elle-même.
    """
    conflits_reservations = Reservation.objects.filter(
        room=room,
        statut__in=(Reservation.Statut.EN_ATTENTE, Reservation.Statut.CONFIRMEE),
        date_arrivee__lt=date_depart,
        date_depart__gt=date_arrivee,
    )
    if exclude_reservation_id is not None:
        conflits_reservations = conflits_reservations.exclude(pk=exclude_reservation_id)
    if conflits_reservations.exists():
        return False

    conflits_sejours = Sejour.objects.filter(
        room=room,
        statut=Sejour.Statut.EN_COURS,
        date_arrivee_reelle__date__lt=date_depart,
        date_depart_prevue__gt=date_arrivee,
    )
    if exclude_sejour_id is not None:
        conflits_sejours = conflits_sejours.exclude(pk=exclude_sejour_id)
    return not conflits_sejours.exists()


def _check_client_hotel(client, hotel_id, *, context):
    if client is not None and client.hotel_id != hotel_id:
        raise ReservationError(f"Ce profil client n'appartient pas à l'hôtel {context}.")


def create_reservation(
    *, hotel, room_type, date_arrivee, date_depart, client_nom, nb_adultes=1, nb_enfants=0,
    room=None, client_telephone='', client_email='', source=Reservation.Source.DIRECT, notes='',
    client=None,
):
    if date_depart <= date_arrivee:
        raise ReservationError('La date de départ doit être postérieure à la date d\'arrivée.')
    _check_client_hotel(client, hotel.id, context='de la réservation')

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
        client=client,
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
    reservation=None, prix_nuit_applique=None, client=None,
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
        client=client,
    )
    folio = Folio.objects.create(sejour=sejour, hotel=hotel, client=client)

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
        client=reservation.client,
    )
    reservation.statut = Reservation.Statut.ARRIVEE
    reservation.room = room
    reservation.save(update_fields=['statut', 'room'])
    return sejour


@transaction.atomic
def check_in_walkin(
    *, hotel, room, client_nom, date_depart_prevue, user, nb_adultes=1, nb_enfants=0, client=None,
):
    _check_client_hotel(client, hotel.id, context='du séjour')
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
        client=client,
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


def reschedule_reservation(reservation, *, date_arrivee, date_depart, room=None):
    """Replanifie une réservation pas encore arrivée (chambre et/ou dates).

    room=None signifie explicitement "pas de chambre attribuée" (le calendrier envoie toujours
    l'état complet de la barre à chaque dépôt, jamais une correction partielle).
    """
    if reservation.statut not in (Reservation.Statut.EN_ATTENTE, Reservation.Statut.CONFIRMEE):
        raise ReservationError(
            f'Cette réservation est au statut {reservation.get_statut_display()}, '
            'impossible de la replanifier.'
        )
    if date_depart <= date_arrivee:
        raise ReservationError('La date de départ doit être postérieure à la date d\'arrivée.')

    if room is not None:
        if room.hotel_id != reservation.hotel_id:
            raise ReservationError("La chambre choisie n'appartient pas à l'hôtel de la réservation.")
        if room.room_type_id != reservation.room_type_id:
            raise ReservationError(
                f"Cette chambre n'est pas du type réservé ({reservation.room_type.nom})."
            )
        if not room.est_vendable:
            raise ReservationError(f'La chambre {room.numero} est hors service.')
        if not _room_est_disponible(
            room, date_arrivee, date_depart, exclude_reservation_id=reservation.id,
        ):
            raise ReservationError(f'La chambre {room.numero} est déjà occupée ou réservée sur cette période.')

    reservation.room = room
    reservation.date_arrivee = date_arrivee
    reservation.date_depart = date_depart
    reservation.save(update_fields=['room', 'date_arrivee', 'date_depart'])
    return reservation


def reschedule_sejour_dates(sejour, *, date_depart_prevue):
    """Change uniquement la date de départ prévue d'un séjour en cours (pas la chambre)."""
    if sejour.statut != Sejour.Statut.EN_COURS:
        raise ReservationError('Ce séjour est déjà terminé, impossible de modifier ses dates.')
    if date_depart_prevue <= sejour.date_arrivee_reelle.date():
        raise ReservationError('La date de départ prévue doit être postérieure à la date d\'arrivée.')
    if date_depart_prevue < timezone.localdate():
        raise ReservationError('La date de départ prévue ne peut pas être dans le passé.')
    if not _room_est_disponible(
        sejour.room, sejour.date_arrivee_reelle.date(), date_depart_prevue,
        exclude_sejour_id=sejour.id,
    ):
        raise ReservationError(f'La chambre {sejour.room.numero} est déjà occupée sur cette période.')

    sejour.date_depart_prevue = date_depart_prevue
    sejour.save(update_fields=['date_depart_prevue'])
    return sejour


@transaction.atomic
def reassign_sejour_room(sejour, new_room, user):
    """Déplace un client déjà installé vers une autre chambre.

    Réutilise le check-in/check-out existant (pas de contournement de la propreté requise) :
    check_in sur la nouvelle chambre d'abord (échoue proprement si sale/hors service, rien
    n'est encore modifié), puis check_out sur l'ancienne (passe en sale, crée une tâche de
    ménage — comportement identique à un vrai départ).
    """
    if sejour.statut != Sejour.Statut.EN_COURS:
        raise ReservationError('Ce séjour est déjà terminé.')
    if new_room.hotel_id != sejour.hotel_id:
        raise ReservationError("La chambre choisie n'appartient pas à l'hôtel du séjour.")
    if new_room.id == sejour.room_id:
        raise ReservationError('Le séjour est déjà dans cette chambre.')
    if not _room_est_disponible(
        new_room, sejour.date_arrivee_reelle.date(), sejour.date_depart_prevue,
        exclude_sejour_id=sejour.id,
    ):
        raise ReservationError(f'La chambre {new_room.numero} est déjà occupée ou réservée sur cette période.')

    room_services.check_in(new_room, user)
    old_room = sejour.room
    room_services.check_out(old_room, user)

    sejour.room = new_room
    sejour.save(update_fields=['room'])
    return sejour


def update_reservation_notes(reservation, *, notes):
    reservation.notes = notes
    reservation.save(update_fields=['notes'])
    return reservation


def update_sejour_notes(sejour, *, notes):
    sejour.notes = notes
    sejour.save(update_fields=['notes'])
    return sejour


def update_reservation_client(reservation, *, client):
    _check_client_hotel(client, reservation.hotel_id, context='de la réservation')
    reservation.client = client
    reservation.save(update_fields=['client'])
    return reservation


def update_sejour_client(sejour, *, client):
    _check_client_hotel(client, sejour.hotel_id, context='du séjour')
    sejour.client = client
    sejour.save(update_fields=['client'])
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


def open_folio_comptant(*, hotel, client_nom, user=None, client=None):
    _check_client_hotel(client, hotel.id, context='de ce folio')
    return Folio.objects.create(hotel=hotel, sejour=None, client_nom=client_nom, client=client)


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
