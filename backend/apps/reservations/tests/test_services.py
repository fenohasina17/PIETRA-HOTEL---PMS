from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.core.models import Hotel
from apps.reservations.models import Folio, LigneFolio, Reservation, Sejour
from apps.reservations.services import (
    ReservationError,
    add_folio_line,
    add_payment,
    cancel_reservation,
    check_in_reservation,
    check_in_walkin,
    check_out_sejour,
    create_reservation,
    open_session,
)
from apps.rooms.models import Room, RoomType
from apps.rooms.services import RoomTransitionError, create_saison, set_tarif_saisonnier

pytestmark = pytest.mark.django_db

TODAY = timezone.localdate()


def test_create_reservation_snapshots_price(hotel, room_type):
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=2),
        client_nom='Rakoto',
    )
    assert reservation.prix_nuit_applique == room_type.prix_nuit
    assert reservation.statut == Reservation.Statut.CONFIRMEE
    assert reservation.nb_nuits == 2


def test_create_reservation_uses_seasonal_price_for_arrival_date(hotel, room_type):
    saison = create_saison(
        hotel=hotel, nom='Haute saison', date_debut=TODAY, date_fin=TODAY + timedelta(days=10),
    )
    set_tarif_saisonnier(saison, room_type, Decimal('200000'))

    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=2),
        client_nom='Rakoto',
    )
    assert reservation.prix_nuit_applique == Decimal('200000')


def test_check_in_walkin_uses_seasonal_price_for_today(room, reception_user, room_type):
    saison = create_saison(hotel=room.hotel, nom='Haute saison', date_debut=TODAY, date_fin=TODAY)
    set_tarif_saisonnier(saison, room_type, Decimal('180000'))

    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    assert sejour.folio.lignes.get().montant_unitaire == Decimal('180000')


def test_create_reservation_rejects_invalid_dates(hotel, room_type):
    with pytest.raises(ReservationError):
        create_reservation(
            hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY,
            client_nom='Rakoto',
        )


def test_check_in_reservation_creates_sejour_folio_and_line(hotel, room_type, room, reception_user):
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=2),
        client_nom='Rakoto',
    )
    sejour = check_in_reservation(reservation, room, reception_user)

    room.refresh_from_db()
    reservation.refresh_from_db()
    assert room.occupation == Room.Occupation.OCCUPE
    assert reservation.statut == Reservation.Statut.ARRIVEE
    assert sejour.statut == Sejour.Statut.EN_COURS
    assert sejour.reservation_id == reservation.id

    folio = sejour.folio
    assert folio.statut == Folio.Statut.OUVERT
    ligne = folio.lignes.get()
    assert ligne.type == LigneFolio.Type.HEBERGEMENT
    assert ligne.quantite == 2
    assert ligne.montant_unitaire == room_type.prix_nuit
    assert ligne.montant_total == room_type.prix_nuit * 2
    assert folio.solde == room_type.prix_nuit * 2


def test_check_in_reservation_refuses_room_from_other_hotel(hotel, room_type, reception_user):
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=1),
        client_nom='Rakoto',
    )
    other_hotel = Hotel.objects.create(code=Hotel.Code.MAJUNGA, nom='Majunga', ville='Majunga')
    other_room_type = RoomType.objects.create(hotel=other_hotel, code='STD', nom='Standard')
    other_room = Room.objects.create(hotel=other_hotel, room_type=other_room_type, numero='201')

    with pytest.raises(ReservationError):
        check_in_reservation(reservation, other_room, reception_user)


def test_check_in_reservation_refuses_dirty_room(hotel, room_type, room, reception_user):
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=1),
        client_nom='Rakoto',
    )
    room.proprete = Room.Proprete.SALE
    room.save()

    with pytest.raises(RoomTransitionError):
        check_in_reservation(reservation, room, reception_user)


def test_check_in_walkin_creates_sejour_without_reservation(room, reception_user, room_type):
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client sans réservation',
        date_depart_prevue=TODAY + timedelta(days=1), user=reception_user,
    )
    assert sejour.reservation is None
    assert sejour.folio.lignes.get().montant_unitaire == room_type.prix_nuit


def test_check_out_sejour_closes_folio_and_room(room, reception_user):
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    check_out_sejour(sejour, reception_user)

    sejour.refresh_from_db()
    room.refresh_from_db()
    assert sejour.statut == Sejour.Statut.TERMINE
    assert sejour.date_depart_reelle is not None
    assert sejour.folio.statut == Folio.Statut.CLOTURE
    assert room.occupation == Room.Occupation.VACANT
    assert room.proprete == Room.Proprete.SALE


def test_check_out_sejour_twice_raises(room, reception_user):
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    check_out_sejour(sejour, reception_user)
    with pytest.raises(ReservationError):
        check_out_sejour(sejour, reception_user)


def test_add_line_and_payment_update_solde(room, reception_user):
    open_session(hotel=room.hotel, caissier=reception_user)
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    folio = sejour.folio
    initial_solde = folio.solde

    add_folio_line(
        folio, type=LigneFolio.Type.DIVERS, libelle='Minibar', montant_unitaire=Decimal('15000'),
        quantite=1, user=reception_user,
    )
    add_payment(folio, montant=Decimal('50000'), mode_paiement='ESPECES', user=reception_user)

    assert folio.solde == initial_solde + Decimal('15000') - Decimal('50000')


def test_add_folio_line_accepts_raw_string_amount(room, reception_user):
    # Reproduit ce que la vue reçoit via request.data.get('montant_unitaire') (pas de coercion
    # DRF) : sans conversion en Decimal, quantite (int) * montant_unitaire (str) fait de la
    # répétition de chaîne au lieu d'un calcul — bug silencieux, pas un crash.
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    ligne = add_folio_line(
        sejour.folio, type=LigneFolio.Type.DIVERS, libelle='Massage', montant_unitaire='25000',
        quantite=2, user=reception_user,
    )
    assert ligne.montant_total == Decimal('50000')


def test_add_payment_refused_without_open_session(room, reception_user):
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    with pytest.raises(ReservationError):
        add_payment(sejour.folio, montant=Decimal('1000'), mode_paiement='ESPECES', user=reception_user)


def test_cannot_add_line_or_payment_to_closed_folio(room, reception_user):
    open_session(hotel=room.hotel, caissier=reception_user)
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    folio = sejour.folio
    check_out_sejour(sejour, reception_user)

    with pytest.raises(ReservationError):
        add_folio_line(
            folio, type=LigneFolio.Type.DIVERS, libelle='Trop tard', montant_unitaire=Decimal('1000'),
            user=reception_user,
        )
    with pytest.raises(ReservationError):
        add_payment(folio, montant=Decimal('1000'), mode_paiement='ESPECES', user=reception_user)


def test_cancel_reservation(hotel, room_type):
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=1),
        client_nom='Rakoto',
    )
    cancel_reservation(reservation, None)
    reservation.refresh_from_db()
    assert reservation.statut == Reservation.Statut.ANNULEE

    with pytest.raises(ReservationError):
        cancel_reservation(reservation, None)


def test_cancel_reservation_after_check_in_raises(hotel, room_type, room, reception_user):
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=1),
        client_nom='Rakoto',
    )
    check_in_reservation(reservation, room, reception_user)
    with pytest.raises(ReservationError):
        cancel_reservation(reservation, reception_user)
