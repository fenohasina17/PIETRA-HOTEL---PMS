import pytest
from rest_framework.test import APIClient

from apps.clients.models import Client
from apps.core.models import Hotel

pytestmark = pytest.mark.django_db


def test_create_client_via_api(hotel, reception_user):
    client = APIClient()
    client.force_authenticate(user=reception_user)
    response = client.post(
        '/api/clients/clients/',
        {'hotel': hotel.id, 'nom': 'Rakoto', 'telephone': '0341234567', 'vip': True},
        format='json',
    )
    assert response.status_code == 201
    assert response.data['nom'] == 'Rakoto'
    assert response.data['vip'] is True


def test_list_clients_scoped_to_hotel(hotel, reception_user):
    Client.objects.create(hotel=hotel, nom='Rakoto')
    autre_hotel = Hotel.objects.create(code=Hotel.Code.MAJUNGA, nom='Majunga', ville='Majunga')
    Client.objects.create(hotel=autre_hotel, nom='Autre client')

    client = APIClient()
    client.force_authenticate(user=reception_user)
    response = client.get(f'/api/clients/clients/?hotel={hotel.id}')

    assert response.status_code == 200
    noms = {c['nom'] for c in response.data['results']}
    assert noms == {'Rakoto'}


def test_search_filters_by_nom_telephone_email(hotel, reception_user):
    Client.objects.create(hotel=hotel, nom='Rakoto', telephone='0341234567')
    Client.objects.create(hotel=hotel, nom='Rabe', email='rabe@example.com')

    client = APIClient()
    client.force_authenticate(user=reception_user)

    response = client.get(f'/api/clients/clients/?hotel={hotel.id}&search=rabe')
    assert response.status_code == 200
    assert [c['nom'] for c in response.data['results']] == ['Rabe']

    response = client.get(f'/api/clients/clients/?hotel={hotel.id}&search=0341234567')
    assert [c['nom'] for c in response.data['results']] == ['Rakoto']


def test_historique_action_returns_reservations_and_sejours(hotel, room_type, reception_user):
    from datetime import timedelta

    from django.utils import timezone

    from apps.reservations.services import create_reservation

    TODAY = timezone.localdate()
    profil = Client.objects.create(hotel=hotel, nom='Rakoto')
    create_reservation(
        hotel=hotel, room_type=room_type, date_arrivee=TODAY, date_depart=TODAY + timedelta(days=1),
        client_nom='Rakoto', client=profil,
    )

    client = APIClient()
    client.force_authenticate(user=reception_user)
    response = client.get(f'/api/clients/clients/{profil.id}/historique/')

    assert response.status_code == 200
    assert len(response.data['reservations']) == 1
    assert response.data['sejours'] == []


def test_client_management_refused_for_gouvernante(hotel, gouvernante_user):
    client = APIClient()
    client.force_authenticate(user=gouvernante_user)
    response = client.post(
        '/api/clients/clients/', {'hotel': hotel.id, 'nom': 'Rakoto'}, format='json',
    )
    assert response.status_code == 403


def test_client_read_allowed_for_gouvernante(hotel, gouvernante_user):
    Client.objects.create(hotel=hotel, nom='Rakoto')
    client = APIClient()
    client.force_authenticate(user=gouvernante_user)
    response = client.get(f'/api/clients/clients/?hotel={hotel.id}')
    assert response.status_code == 200
