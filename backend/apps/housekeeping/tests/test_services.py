import pytest
from rest_framework.test import APIClient

from apps.housekeeping.models import HousekeepingTask
from apps.housekeeping.services import assign, create_task, validate

pytestmark = pytest.mark.django_db


@pytest.fixture
def task(room):
    return create_task(room, HousekeepingTask.Type.BLANC)


def test_assign_refused_for_femme_de_chambre(task, femme_de_chambre_user):
    client = APIClient()
    client.force_authenticate(user=femme_de_chambre_user)
    response = client.post(f'/api/housekeeping/tasks/{task.id}/assign/', {}, format='json')
    assert response.status_code == 403


def test_assign_allowed_for_gouvernante(task, gouvernante_user):
    client = APIClient()
    client.force_authenticate(user=gouvernante_user)
    response = client.post(f'/api/housekeeping/tasks/{task.id}/assign/', {}, format='json')
    assert response.status_code == 200
    task.refresh_from_db()
    assert task.statut == HousekeepingTask.Statut.EN_COURS


def test_validate_refused_for_femme_de_chambre(task, gouvernante_user, femme_de_chambre_user):
    assign(task, gouvernante_user, gouvernante_user)
    client = APIClient()
    client.force_authenticate(user=femme_de_chambre_user)
    response = client.post(f'/api/housekeeping/tasks/{task.id}/validate/', {}, format='json')
    assert response.status_code == 403


def test_validate_allowed_for_gouvernante(task, gouvernante_user):
    assign(task, gouvernante_user, gouvernante_user)
    client = APIClient()
    client.force_authenticate(user=gouvernante_user)
    response = client.post(f'/api/housekeeping/tasks/{task.id}/validate/', {}, format='json')
    assert response.status_code == 200
    task.refresh_from_db()
    assert task.statut == HousekeepingTask.Statut.TERMINEE


def test_list_tasks_allowed_for_femme_de_chambre(task, femme_de_chambre_user):
    # Lecture ouverte à tout le monde (rôle réduit = pas de mutation, pas privée de visibilité).
    client = APIClient()
    client.force_authenticate(user=femme_de_chambre_user)
    response = client.get('/api/housekeeping/tasks/')
    assert response.status_code == 200


def test_assign_allowed_for_admin(task, admin_user):
    client = APIClient()
    client.force_authenticate(user=admin_user)
    response = client.post(f'/api/housekeeping/tasks/{task.id}/assign/', {}, format='json')
    assert response.status_code == 200
