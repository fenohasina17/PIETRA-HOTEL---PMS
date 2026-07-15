from datetime import datetime, timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.clients.models import Client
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
    open_folio_comptant,
    open_session,
    reassign_sejour_room,
    reschedule_reservation,
    reschedule_sejour_dates,
    update_reservation_client,
    update_reservation_notes,
    update_sejour_client,
    update_sejour_notes,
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


@pytest.fixture
def autre_room(hotel, room_type):
    return Room.objects.create(hotel=hotel, room_type=room_type, numero='102', etage='1')


def test_reschedule_reservation_updates_room_and_dates(hotel, room_type, room, autre_room):
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=2),
        client_nom='Rakoto', room=room,
    )
    reschedule_reservation(
        reservation, date_arrivee=TODAY + timedelta(days=3), date_depart=TODAY + timedelta(days=5),
        room=autre_room,
    )
    reservation.refresh_from_db()
    assert reservation.room_id == autre_room.id
    assert reservation.date_arrivee == TODAY + timedelta(days=3)
    assert reservation.date_depart == TODAY + timedelta(days=5)


def test_reschedule_reservation_to_unassigned_room_clears_room(hotel, room_type, room):
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=2),
        client_nom='Rakoto', room=room,
    )
    reschedule_reservation(
        reservation, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=2), room=None,
    )
    reservation.refresh_from_db()
    assert reservation.room_id is None


def test_reschedule_reservation_rejects_after_check_in(hotel, room_type, room, reception_user):
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=1),
        client_nom='Rakoto',
    )
    check_in_reservation(reservation, room, reception_user)
    with pytest.raises(ReservationError):
        reschedule_reservation(
            reservation, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=2), room=room,
        )


def test_reschedule_reservation_rejects_invalid_dates(hotel, room_type):
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=2),
        client_nom='Rakoto',
    )
    with pytest.raises(ReservationError):
        reschedule_reservation(reservation, date_arrivee=TODAY, date_depart=TODAY)


def test_reschedule_reservation_rejects_room_from_other_hotel(hotel, room_type):
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=1),
        client_nom='Rakoto',
    )
    autre_hotel = Hotel.objects.create(code=Hotel.Code.MAJUNGA, nom='Majunga', ville='Majunga')
    autre_room_type = RoomType.objects.create(hotel=autre_hotel, code='STD', nom='Standard')
    autre_room = Room.objects.create(hotel=autre_hotel, room_type=autre_room_type, numero='201')
    with pytest.raises(ReservationError):
        reschedule_reservation(
            reservation, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=1), room=autre_room,
        )


def test_reschedule_reservation_rejects_mismatched_room_type(hotel, room_type):
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=1),
        client_nom='Rakoto',
    )
    autre_type = RoomType.objects.create(hotel=hotel, code='SUP', nom='Supérieure')
    autre_room = Room.objects.create(hotel=hotel, room_type=autre_type, numero='301')
    with pytest.raises(ReservationError):
        reschedule_reservation(
            reservation, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=1), room=autre_room,
        )


def test_reschedule_reservation_rejects_room_out_of_service(hotel, room_type, room):
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=1),
        client_nom='Rakoto',
    )
    room.disponibilite = Room.Disponibilite.OOS
    room.save()
    with pytest.raises(ReservationError):
        reschedule_reservation(
            reservation, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=1), room=room,
        )


def test_reschedule_reservation_rejects_overlapping_room(hotel, room_type, room):
    create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=3),
        client_nom='Occupant', room=room,
    )
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY + timedelta(days=10),
        date_depart=TODAY + timedelta(days=12), client_nom='Rakoto',
    )
    with pytest.raises(ReservationError):
        reschedule_reservation(
            reservation, date_arrivee=TODAY + timedelta(days=1), date_depart=TODAY + timedelta(days=2),
            room=room,
        )


def test_reschedule_reservation_allows_back_to_back_same_day_turnover(hotel, room_type, room):
    create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=2),
        client_nom='Occupant', room=room,
    )
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY + timedelta(days=10),
        date_depart=TODAY + timedelta(days=12), client_nom='Rakoto',
    )
    # Le nouvel arrivant prend la chambre le jour même du départ de l'occupant : pas un conflit.
    reschedule_reservation(
        reservation, date_arrivee=TODAY + timedelta(days=2), date_depart=TODAY + timedelta(days=4),
        room=room,
    )
    reservation.refresh_from_db()
    assert reservation.room_id == room.id


def test_reschedule_sejour_dates_extends_departure(room, reception_user):
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    reschedule_sejour_dates(sejour, date_depart_prevue=TODAY + timedelta(days=3))
    sejour.refresh_from_db()
    assert sejour.date_depart_prevue == TODAY + timedelta(days=3)


def test_reschedule_sejour_dates_rejects_when_terminated(room, reception_user):
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    check_out_sejour(sejour, reception_user)
    with pytest.raises(ReservationError):
        reschedule_sejour_dates(sejour, date_depart_prevue=TODAY + timedelta(days=3))


def test_reschedule_sejour_dates_rejects_past_date(room, reception_user):
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    with pytest.raises(ReservationError):
        reschedule_sejour_dates(sejour, date_depart_prevue=TODAY - timedelta(days=1))


def test_reschedule_sejour_dates_rejects_conflicting_room(hotel, room_type, room, reception_user):
    sejour = check_in_walkin(
        hotel=hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY + timedelta(days=2),
        date_depart=TODAY + timedelta(days=4), client_nom='Autre', room=room,
    )
    with pytest.raises(ReservationError):
        reschedule_sejour_dates(sejour, date_depart_prevue=TODAY + timedelta(days=3))


def test_reassign_sejour_room_moves_guest_and_checks_out_old_room(room, autre_room, reception_user):
    from apps.housekeeping.models import HousekeepingTask

    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    reassign_sejour_room(sejour, autre_room, reception_user)

    sejour.refresh_from_db()
    room.refresh_from_db()
    autre_room.refresh_from_db()
    assert sejour.room_id == autre_room.id
    assert room.occupation == Room.Occupation.VACANT
    assert room.proprete == Room.Proprete.SALE
    assert autre_room.occupation == Room.Occupation.OCCUPE
    assert HousekeepingTask.objects.filter(room=room, type=HousekeepingTask.Type.BLANC).exists()


def test_reassign_sejour_room_rejects_dirty_target_room(room, autre_room, reception_user):
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    autre_room.proprete = Room.Proprete.SALE
    autre_room.save()

    with pytest.raises(RoomTransitionError):
        reassign_sejour_room(sejour, autre_room, reception_user)

    room.refresh_from_db()
    assert room.occupation == Room.Occupation.OCCUPE  # ancienne chambre non touchée


def test_reassign_sejour_room_rejects_same_room_noop(room, reception_user):
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    with pytest.raises(ReservationError):
        reassign_sejour_room(sejour, room, reception_user)


def test_reassign_sejour_room_rejects_room_from_other_hotel(room, reception_user):
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    autre_hotel = Hotel.objects.create(code=Hotel.Code.MAJUNGA, nom='Majunga', ville='Majunga')
    autre_room_type = RoomType.objects.create(hotel=autre_hotel, code='STD', nom='Standard')
    autre_room = Room.objects.create(hotel=autre_hotel, room_type=autre_room_type, numero='201')
    with pytest.raises(ReservationError):
        reassign_sejour_room(sejour, autre_room, reception_user)


def test_reassign_sejour_room_rejects_overlapping_target(hotel, room_type, room, autre_room, reception_user):
    sejour = check_in_walkin(
        hotel=hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=2),
        user=reception_user,
    )
    create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=1),
        client_nom='Autre', room=autre_room,
    )
    with pytest.raises(ReservationError):
        reassign_sejour_room(sejour, autre_room, reception_user)


def test_reservation_reschedule_action_via_api(hotel, room_type, room, autre_room, reception_user):
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=2),
        client_nom='Rakoto', room=room,
    )
    client = APIClient()
    client.force_authenticate(user=reception_user)

    response = client.post(
        f'/api/reservations/reservations/{reservation.id}/reschedule/',
        {
            'room': autre_room.id, 'date_arrivee': str(TODAY + timedelta(days=1)),
            'date_depart': str(TODAY + timedelta(days=3)),
        },
        format='json',
    )

    assert response.status_code == 200
    assert response.data['room'] == autre_room.id
    assert response.data['date_arrivee'] == str(TODAY + timedelta(days=1))


def test_reservation_reschedule_action_via_api_returns_400_on_conflict(
    hotel, room_type, room, reception_user,
):
    create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=3),
        client_nom='Occupant', room=room,
    )
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY + timedelta(days=10),
        date_depart=TODAY + timedelta(days=12), client_nom='Rakoto',
    )
    client = APIClient()
    client.force_authenticate(user=reception_user)

    response = client.post(
        f'/api/reservations/reservations/{reservation.id}/reschedule/',
        {'room': room.id, 'date_arrivee': str(TODAY + timedelta(days=1)), 'date_depart': str(TODAY + timedelta(days=2))},
        format='json',
    )

    assert response.status_code == 400


def test_sejour_reschedule_action_via_api(room, reception_user):
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    client = APIClient()
    client.force_authenticate(user=reception_user)

    response = client.post(
        f'/api/reservations/sejours/{sejour.id}/reschedule/',
        {'date_depart_prevue': str(TODAY + timedelta(days=4))},
        format='json',
    )

    assert response.status_code == 200
    assert response.data['date_depart_prevue'] == str(TODAY + timedelta(days=4))


def test_sejour_reassign_room_action_via_api(room, autre_room, reception_user):
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    client = APIClient()
    client.force_authenticate(user=reception_user)

    response = client.post(
        f'/api/reservations/sejours/{sejour.id}/reassign-room/', {'room': autre_room.id}, format='json',
    )

    assert response.status_code == 200
    assert response.data['room'] == autre_room.id


def test_sejour_reassign_room_action_via_api_returns_400_when_target_dirty(
    room, autre_room, reception_user,
):
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    autre_room.proprete = Room.Proprete.SALE
    autre_room.save()
    client = APIClient()
    client.force_authenticate(user=reception_user)

    response = client.post(
        f'/api/reservations/sejours/{sejour.id}/reassign-room/', {'room': autre_room.id}, format='json',
    )

    assert response.status_code == 400


def test_reservation_list_filters_by_date_window(hotel, room_type, reception_user):
    create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=1),
        client_nom='Dans la fenêtre',
    )
    create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY + timedelta(days=30),
        date_depart=TODAY + timedelta(days=31), client_nom='Hors fenêtre',
    )
    client = APIClient()
    client.force_authenticate(user=reception_user)

    response = client.get(
        f'/api/reservations/reservations/?hotel={hotel.id}'
        f'&date_debut={TODAY}&date_fin={TODAY + timedelta(days=2)}'
    )

    assert response.status_code == 200
    noms = {r['client_nom'] for r in response.data['results']}
    assert noms == {'Dans la fenêtre'}


def test_sejour_list_filters_by_date_window(hotel, room, autre_room, reception_user):
    check_in_walkin(
        hotel=hotel, room=room, client_nom='Dans la fenêtre',
        date_depart_prevue=TODAY + timedelta(days=1), user=reception_user,
    )
    autre_sejour = check_in_walkin(
        hotel=hotel, room=autre_room, client_nom='Hors fenêtre',
        date_depart_prevue=TODAY + timedelta(days=1), user=reception_user,
    )
    # Recule artificiellement le séjour "hors fenêtre" pour qu'il ne chevauche pas la requête.
    autre_sejour.date_depart_prevue = TODAY + timedelta(days=40)
    autre_sejour.save()
    Sejour.objects.filter(pk=autre_sejour.pk).update(
        date_arrivee_reelle=timezone.make_aware(
            datetime.combine(TODAY + timedelta(days=35), datetime.min.time())
        )
    )

    client = APIClient()
    client.force_authenticate(user=reception_user)

    response = client.get(
        f'/api/reservations/sejours/?hotel={hotel.id}'
        f'&date_debut={TODAY}&date_fin={TODAY + timedelta(days=2)}'
    )

    assert response.status_code == 200
    noms = {s['client_nom'] for s in response.data['results']}
    assert noms == {'Dans la fenêtre'}


def test_reservation_direct_patch_is_not_allowed(hotel, room_type, reception_user):
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=1),
        client_nom='Rakoto',
    )
    client = APIClient()
    client.force_authenticate(user=reception_user)

    response = client.patch(
        f'/api/reservations/reservations/{reservation.id}/', {'client_nom': 'Modifié'}, format='json',
    )

    assert response.status_code == 405


def test_reservation_create_refused_for_gouvernante(hotel, room_type, gouvernante_user):
    client = APIClient()
    client.force_authenticate(user=gouvernante_user)
    response = client.post(
        '/api/reservations/reservations/',
        {
            'hotel': hotel.id, 'room_type': room_type.id, 'date_arrivee': str(TODAY),
            'date_depart': str(TODAY + timedelta(days=1)), 'client_nom': 'Rakoto',
        },
        format='json',
    )
    assert response.status_code == 403


def test_folio_list_refused_for_gouvernante_even_for_read(hotel, gouvernante_user):
    client = APIClient()
    client.force_authenticate(user=gouvernante_user)
    response = client.get(f'/api/reservations/folios/?hotel={hotel.id}')
    assert response.status_code == 403


def test_folio_list_allowed_for_reception(hotel, reception_user):
    client = APIClient()
    client.force_authenticate(user=reception_user)
    response = client.get(f'/api/reservations/folios/?hotel={hotel.id}')
    assert response.status_code == 200


def test_session_caisse_list_refused_for_technicien(hotel, technicien_user):
    client = APIClient()
    client.force_authenticate(user=technicien_user)
    response = client.get(f'/api/reservations/sessions-caisse/?hotel={hotel.id}')
    assert response.status_code == 403


def test_session_caisse_list_allowed_for_admin(hotel, admin_user):
    client = APIClient()
    client.force_authenticate(user=admin_user)
    response = client.get(f'/api/reservations/sessions-caisse/?hotel={hotel.id}')
    assert response.status_code == 200


def test_update_reservation_notes(hotel, room_type):
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=1),
        client_nom='Rakoto',
    )
    update_reservation_notes(reservation, notes='Lit bébé demandé')
    reservation.refresh_from_db()
    assert reservation.notes == 'Lit bébé demandé'


def test_update_sejour_notes(room, reception_user):
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    update_sejour_notes(sejour, notes='Allergique aux arachides')
    sejour.refresh_from_db()
    assert sejour.notes == 'Allergique aux arachides'


def test_reservation_notes_action_via_api(hotel, room_type, reception_user):
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=1),
        client_nom='Rakoto',
    )
    client = APIClient()
    client.force_authenticate(user=reception_user)

    response = client.post(
        f'/api/reservations/reservations/{reservation.id}/notes/', {'notes': 'Étage élevé'}, format='json',
    )

    assert response.status_code == 200
    assert response.data['notes'] == 'Étage élevé'


def test_sejour_notes_action_via_api(room, reception_user):
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    client = APIClient()
    client.force_authenticate(user=reception_user)

    response = client.post(
        f'/api/reservations/sejours/{sejour.id}/notes/', {'notes': 'Réveil 6h'}, format='json',
    )

    assert response.status_code == 200
    assert response.data['notes'] == 'Réveil 6h'


def test_reservation_notes_action_refused_for_gouvernante(hotel, room_type, gouvernante_user):
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=1),
        client_nom='Rakoto',
    )
    client = APIClient()
    client.force_authenticate(user=gouvernante_user)

    response = client.post(
        f'/api/reservations/reservations/{reservation.id}/notes/', {'notes': 'Test'}, format='json',
    )

    assert response.status_code == 403


def test_create_reservation_links_client(hotel, room_type):
    profil = Client.objects.create(hotel=hotel, nom='Rakoto', vip=True)
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=1),
        client_nom='Rakoto', client=profil,
    )
    assert reservation.client_id == profil.id


def test_create_reservation_refuses_client_from_other_hotel(hotel, room_type):
    autre_hotel = Hotel.objects.create(code=Hotel.Code.MAJUNGA, nom='Majunga', ville='Majunga')
    profil = Client.objects.create(hotel=autre_hotel, nom='Rakoto')
    with pytest.raises(ReservationError):
        create_reservation(
            hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=1),
            client_nom='Rakoto', client=profil,
        )


def test_check_in_walkin_links_client(room, reception_user):
    profil = Client.objects.create(hotel=room.hotel, nom='Rakoto')
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Rakoto', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user, client=profil,
    )
    assert sejour.client_id == profil.id
    assert sejour.folio.client_id == profil.id


def test_check_in_reservation_carries_over_linked_client(hotel, room_type, room, reception_user):
    profil = Client.objects.create(hotel=hotel, nom='Rakoto')
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=1),
        client_nom='Rakoto', client=profil,
    )
    sejour = check_in_reservation(reservation, room, reception_user)
    assert sejour.client_id == profil.id


def test_open_folio_comptant_links_client(hotel):
    profil = Client.objects.create(hotel=hotel, nom='Client de passage')
    folio = open_folio_comptant(hotel=hotel, client_nom='Client de passage', client=profil)
    assert folio.client_id == profil.id


def test_open_folio_comptant_refuses_client_from_other_hotel(hotel):
    autre_hotel = Hotel.objects.create(code=Hotel.Code.MAJUNGA, nom='Majunga', ville='Majunga')
    profil = Client.objects.create(hotel=autre_hotel, nom='Rakoto')
    with pytest.raises(ReservationError):
        open_folio_comptant(hotel=hotel, client_nom='Rakoto', client=profil)


def test_update_reservation_client_links_and_unlinks(hotel, room_type):
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=1),
        client_nom='Rakoto',
    )
    profil = Client.objects.create(hotel=hotel, nom='Rakoto')

    update_reservation_client(reservation, client=profil)
    reservation.refresh_from_db()
    assert reservation.client_id == profil.id

    update_reservation_client(reservation, client=None)
    reservation.refresh_from_db()
    assert reservation.client_id is None


def test_update_reservation_client_refuses_other_hotel_client(hotel, room_type):
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=1),
        client_nom='Rakoto',
    )
    autre_hotel = Hotel.objects.create(code=Hotel.Code.MAJUNGA, nom='Majunga', ville='Majunga')
    profil = Client.objects.create(hotel=autre_hotel, nom='Rakoto')
    with pytest.raises(ReservationError):
        update_reservation_client(reservation, client=profil)


def test_update_sejour_client(room, reception_user):
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    profil = Client.objects.create(hotel=room.hotel, nom='Client')
    update_sejour_client(sejour, client=profil)
    sejour.refresh_from_db()
    assert sejour.client_id == profil.id


def test_reservation_link_client_action_via_api(hotel, room_type, reception_user):
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=1),
        client_nom='Rakoto',
    )
    profil = Client.objects.create(hotel=hotel, nom='Rakoto', vip=True)
    client = APIClient()
    client.force_authenticate(user=reception_user)

    response = client.post(
        f'/api/reservations/reservations/{reservation.id}/link-client/',
        {'client': profil.id}, format='json',
    )

    assert response.status_code == 200
    assert response.data['client'] == profil.id
    assert response.data['client_vip'] is True


def test_sejour_link_client_action_via_api(room, reception_user):
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    profil = Client.objects.create(hotel=room.hotel, nom='Client')
    client = APIClient()
    client.force_authenticate(user=reception_user)

    response = client.post(
        f'/api/reservations/sejours/{sejour.id}/link-client/', {'client': profil.id}, format='json',
    )

    assert response.status_code == 200
    assert response.data['client'] == profil.id


def test_reservation_link_client_action_refused_for_gouvernante(hotel, room_type, gouvernante_user):
    reservation = create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=1),
        client_nom='Rakoto',
    )
    client = APIClient()
    client.force_authenticate(user=gouvernante_user)

    response = client.post(
        f'/api/reservations/reservations/{reservation.id}/link-client/', {'client': None}, format='json',
    )

    assert response.status_code == 403


def test_create_reservation_action_via_api_with_client(hotel, room_type, reception_user):
    profil = Client.objects.create(hotel=hotel, nom='Rakoto')
    client = APIClient()
    client.force_authenticate(user=reception_user)

    response = client.post(
        '/api/reservations/reservations/',
        {
            'hotel': hotel.id, 'room_type': room_type.id, 'date_arrivee': str(TODAY),
            'date_depart': str(TODAY + timedelta(days=1)), 'client_nom': 'Rakoto', 'client': profil.id,
        },
        format='json',
    )

    assert response.status_code == 201
    assert response.data['client'] == profil.id
