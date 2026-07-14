from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.core.models import Hotel
from apps.reservations.models import LigneFolio
from apps.reservations.services import (
    add_folio_line,
    check_in_walkin,
    check_out_sejour,
    create_reservation,
)
from apps.reports.services import (
    arrivees_du_jour,
    ca_par_type,
    departs_du_jour,
    occupation_et_ca_par_hotel,
    taux_occupation_par_jour,
)

pytestmark = pytest.mark.django_db

TODAY = timezone.localdate()

# direction_user est maintenant un fixture partagé dans conftest.py (Lot 12).


def test_taux_occupation_counts_ongoing_stay_but_not_departure_day(room, reception_user):
    check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client',
        date_depart_prevue=TODAY + timedelta(days=2), user=reception_user,
    )

    jours = taux_occupation_par_jour(hotel=room.hotel, date_debut=TODAY, date_fin=TODAY + timedelta(days=2))

    assert jours[0]['chambres_occupees'] == 1  # aujourd'hui : occupée
    assert jours[1]['chambres_occupees'] == 1  # demain : toujours occupée
    assert jours[2]['chambres_occupees'] == 0  # jour du départ prévu : pas comptée
    assert jours[0]['chambres_total'] == 1
    assert jours[0]['taux'] == 1.0


def test_taux_occupation_excludes_ooo_rooms_from_total(hotel, room_type, room):
    from apps.rooms.models import Room

    Room.objects.create(hotel=hotel, room_type=room_type, numero='999', disponibilite=Room.Disponibilite.OOO)

    jours = taux_occupation_par_jour(hotel=hotel, date_debut=TODAY, date_fin=TODAY)
    assert jours[0]['chambres_total'] == 1  # la chambre 999 (OOO) n'est pas comptée


def test_taux_occupation_stops_counting_after_actual_checkout(room, reception_user):
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client',
        date_depart_prevue=TODAY + timedelta(days=3), user=reception_user,
    )
    check_out_sejour(sejour, reception_user)

    jours = taux_occupation_par_jour(hotel=room.hotel, date_debut=TODAY, date_fin=TODAY)
    assert jours[0]['chambres_occupees'] == 0  # parti aujourd'hui : ne compte plus


def test_ca_par_type_groups_by_type_within_period(room, reception_user):
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    add_folio_line(
        sejour.folio, type=LigneFolio.Type.DIVERS, libelle='Minibar', montant_unitaire=Decimal('10000'),
        quantite=1, user=reception_user,
    )

    ca = ca_par_type(hotel=room.hotel, date_debut=TODAY, date_fin=TODAY)
    assert ca[LigneFolio.Type.HEBERGEMENT] > 0
    assert ca[LigneFolio.Type.DIVERS] == Decimal('10000')


def test_arrivees_et_departs_du_jour(hotel, room_type, room, reception_user):
    create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=1),
        client_nom='Arrivée test',
    )
    check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Départ test', date_depart_prevue=TODAY,
        user=reception_user,
    )

    arrivees = arrivees_du_jour(hotel=hotel, jour=TODAY)
    departs = departs_du_jour(hotel=hotel, jour=TODAY)
    assert arrivees.count() == 1
    assert arrivees.first().client_nom == 'Arrivée test'
    assert departs.count() == 1
    assert departs.first().client_nom == 'Départ test'


def test_occupation_et_ca_par_hotel_gives_one_row_per_hotel(hotel, room, reception_user):
    autre_hotel = Hotel.objects.create(code=Hotel.Code.MAJUNGA, nom='Majunga', ville='Majunga')
    check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )

    resultats = occupation_et_ca_par_hotel(hotels=[hotel, autre_hotel], date_debut=TODAY, date_fin=TODAY)

    assert {r['hotel'] for r in resultats} == {hotel.id, autre_hotel.id}
    ligne_hotel = next(r for r in resultats if r['hotel'] == hotel.id)
    assert ligne_hotel['taux_occupation_moyen'] == 1.0
    assert ligne_hotel['ca_total'] > 0


def test_occupation_view_scopes_to_own_hotel_via_api(room, reception_user):
    client = APIClient()
    client.force_authenticate(user=reception_user)
    check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )

    response = client.get(f'/api/reports/occupation/?date_debut={TODAY}&date_fin={TODAY}')
    assert response.status_code == 200
    assert response.data[0]['chambres_occupees'] == 1


def test_direction_view_sees_all_hotels(hotel, room, reception_user, direction_user):
    autre_hotel = Hotel.objects.create(code=Hotel.Code.MAJUNGA, nom='Majunga', ville='Majunga')
    check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )

    client = APIClient()
    client.force_authenticate(user=direction_user)
    response = client.get(f'/api/reports/direction/?date_debut={TODAY}&date_fin={TODAY}')

    assert response.status_code == 200
    assert {row['hotel'] for row in response.data} == {hotel.id, autre_hotel.id}


def test_direction_view_scopes_hotel_bound_user_to_their_own_hotel(hotel, room, reception_user):
    Hotel.objects.create(code=Hotel.Code.MAJUNGA, nom='Majunga', ville='Majunga')
    client = APIClient()
    client.force_authenticate(user=reception_user)

    response = client.get(f'/api/reports/direction/?date_debut={TODAY}&date_fin={TODAY}')

    assert response.status_code == 200
    assert {row['hotel'] for row in response.data} == {hotel.id}


def test_occupation_view_refused_for_gouvernante_even_for_read(hotel, gouvernante_user):
    client = APIClient()
    client.force_authenticate(user=gouvernante_user)
    response = client.get(f'/api/reports/occupation/?hotel={hotel.id}&date_debut={TODAY}&date_fin={TODAY}')
    assert response.status_code == 403


def test_occupation_view_allowed_for_reception(hotel, reception_user):
    client = APIClient()
    client.force_authenticate(user=reception_user)
    response = client.get(f'/api/reports/occupation/?hotel={hotel.id}&date_debut={TODAY}&date_fin={TODAY}')
    assert response.status_code == 200
