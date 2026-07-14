from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.assistance.models import AssistanceRequest
from apps.assistance.services import (
    AssistanceError,
    complete_request,
    create_request,
    start_request,
)
from apps.reservations.services import check_in_walkin, check_out_sejour

pytestmark = pytest.mark.django_db

TODAY = timezone.localdate()


@pytest.fixture
def sejour(room, reception_user):
    return check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )


def test_create_request_defaults_to_a_faire(sejour, reception_user):
    demande = create_request(sejour, description='Réveil à 6h', user=reception_user)
    assert demande.statut == AssistanceRequest.Statut.A_FAIRE
    assert demande.hotel_id == sejour.hotel_id
    assert demande.cree_par == reception_user


def test_create_request_refuses_empty_description(sejour):
    with pytest.raises(AssistanceError):
        create_request(sejour, description='   ')


def test_create_request_refuses_when_sejour_terminated(sejour, reception_user):
    check_out_sejour(sejour, reception_user)
    with pytest.raises(AssistanceError):
        create_request(sejour, description='Taxi')


def test_start_request_transitions_and_sets_debut_at(sejour):
    demande = create_request(sejour, description='Serviettes supplémentaires')
    start_request(demande)
    demande.refresh_from_db()
    assert demande.statut == AssistanceRequest.Statut.EN_COURS
    assert demande.debut_at is not None


def test_start_request_rejects_when_not_a_faire(sejour):
    demande = create_request(sejour, description='Serviettes')
    start_request(demande)
    with pytest.raises(AssistanceError):
        start_request(demande)


def test_complete_request_transitions_and_sets_fin_at(sejour):
    demande = create_request(sejour, description='Bagagerie')
    start_request(demande)
    complete_request(demande)
    demande.refresh_from_db()
    assert demande.statut == AssistanceRequest.Statut.TERMINEE
    assert demande.fin_at is not None


def test_complete_request_rejects_when_not_en_cours(sejour):
    demande = create_request(sejour, description='Bagagerie')
    with pytest.raises(AssistanceError):
        complete_request(demande)


def test_create_request_action_via_api(sejour, reception_user):
    client = APIClient()
    client.force_authenticate(user=reception_user)
    response = client.post(
        '/api/assistance/requests/', {'sejour': sejour.id, 'description': 'Réveil 6h'}, format='json',
    )
    assert response.status_code == 201
    assert response.data['statut'] == 'A_FAIRE'
    assert response.data['description'] == 'Réveil 6h'


def test_create_request_action_via_api_rejects_empty_description(sejour, reception_user):
    client = APIClient()
    client.force_authenticate(user=reception_user)
    response = client.post(
        '/api/assistance/requests/', {'sejour': sejour.id, 'description': ''}, format='json',
    )
    assert response.status_code == 400


def test_start_and_complete_actions_via_api(sejour, reception_user):
    client = APIClient()
    client.force_authenticate(user=reception_user)
    create_response = client.post(
        '/api/assistance/requests/', {'sejour': sejour.id, 'description': 'Taxi'}, format='json',
    )
    demande_id = create_response.data['id']

    start_response = client.post(f'/api/assistance/requests/{demande_id}/start/')
    assert start_response.status_code == 200
    assert start_response.data['statut'] == 'EN_COURS'

    complete_response = client.post(f'/api/assistance/requests/{demande_id}/complete/')
    assert complete_response.status_code == 200
    assert complete_response.data['statut'] == 'TERMINEE'


def test_complete_action_via_api_rejects_out_of_order(sejour, reception_user):
    client = APIClient()
    client.force_authenticate(user=reception_user)
    create_response = client.post(
        '/api/assistance/requests/', {'sejour': sejour.id, 'description': 'Colis'}, format='json',
    )
    demande_id = create_response.data['id']

    response = client.post(f'/api/assistance/requests/{demande_id}/complete/')
    assert response.status_code == 400


def test_create_request_action_refused_for_gouvernante(sejour, gouvernante_user):
    client = APIClient()
    client.force_authenticate(user=gouvernante_user)
    response = client.post(
        '/api/assistance/requests/', {'sejour': sejour.id, 'description': 'Taxi'}, format='json',
    )
    assert response.status_code == 403


def test_list_requests_allowed_for_gouvernante_read(sejour, hotel, gouvernante_user):
    create_request(sejour, description='Taxi')
    client = APIClient()
    client.force_authenticate(user=gouvernante_user)
    response = client.get(f'/api/assistance/requests/?hotel={hotel.id}')
    assert response.status_code == 200
