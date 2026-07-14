from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.activites.models import CreneauReservation, Prestation, Ressource
from apps.activites.services import ActiviteError, annuler_creneau, reserver_creneau, vendre_prestation
from apps.reservations.services import check_in_walkin

pytestmark = pytest.mark.django_db

TODAY = timezone.localdate()
NOW = timezone.now().replace(minute=0, second=0, microsecond=0) + timedelta(days=1)


@pytest.fixture
def folio(room, reception_user):
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=2),
        user=reception_user,
    )
    return sejour.folio


@pytest.fixture
def prestation_piscine(hotel):
    return Prestation.objects.create(
        hotel=hotel, type='PISCINE', nom='Entrée piscine', prix=Decimal('20000'),
    )


@pytest.fixture
def prestation_massage(hotel):
    return Prestation.objects.create(
        hotel=hotel, type='MASSAGE', nom='Massage 60 min', prix=Decimal('80000'), duree_minutes=60,
        necessite_creneau=True,
    )


@pytest.fixture
def cabine(hotel):
    return Ressource.objects.create(hotel=hotel, nom='Cabine 1', type='MASSAGE', capacite=1)


def test_vendre_prestation_posts_folio_line(prestation_piscine, folio, reception_user):
    solde_avant = folio.solde
    ligne = vendre_prestation(prestation_piscine, folio, reception_user, quantite=2)
    assert ligne.montant_total == Decimal('40000')
    assert folio.solde == solde_avant + Decimal('40000')


def test_vendre_prestation_refuses_when_necessite_creneau(prestation_massage, folio, reception_user):
    with pytest.raises(ActiviteError):
        vendre_prestation(prestation_massage, folio, reception_user)


def test_reserver_creneau_succeeds_and_bills_folio(prestation_massage, cabine, folio, reception_user):
    solde_avant = folio.solde
    creneau = reserver_creneau(prestation_massage, cabine, folio, NOW, reception_user)
    assert creneau.fin == NOW + timedelta(minutes=60)
    assert creneau.ligne_folio is not None
    assert folio.solde == solde_avant + Decimal('80000')


def test_reserver_creneau_refuses_when_not_necessite_creneau(prestation_piscine, cabine, folio, reception_user):
    with pytest.raises(ActiviteError):
        reserver_creneau(prestation_piscine, cabine, folio, NOW, reception_user)


def test_reserver_creneau_refuses_conflict_at_capacity_one(prestation_massage, cabine, folio, reception_user):
    reserver_creneau(prestation_massage, cabine, folio, NOW, reception_user)
    with pytest.raises(ActiviteError):
        reserver_creneau(prestation_massage, cabine, folio, NOW + timedelta(minutes=30), reception_user)


def test_reserver_creneau_allows_two_simultaneous_at_capacity_two(
    prestation_massage, folio, reception_user, hotel,
):
    salle = Ressource.objects.create(hotel=hotel, nom='Salle hammam', type='HAMMAM', capacite=2)
    reserver_creneau(prestation_massage, salle, folio, NOW, reception_user)
    creneau2 = reserver_creneau(prestation_massage, salle, folio, NOW, reception_user)
    assert creneau2.id is not None


def test_annuler_creneau_frees_resource_for_new_booking(prestation_massage, cabine, folio, reception_user):
    creneau = reserver_creneau(prestation_massage, cabine, folio, NOW, reception_user)
    annuler_creneau(creneau, reception_user)
    nouveau = reserver_creneau(prestation_massage, cabine, folio, NOW, reception_user)
    assert nouveau.statut == CreneauReservation.Statut.CONFIRME


def test_annuler_creneau_twice_raises(prestation_massage, cabine, folio, reception_user):
    creneau = reserver_creneau(prestation_massage, cabine, folio, NOW, reception_user)
    annuler_creneau(creneau, reception_user)
    with pytest.raises(ActiviteError):
        annuler_creneau(creneau, reception_user)


def test_prestation_create_refused_for_reception(hotel, reception_user):
    client = APIClient()
    client.force_authenticate(user=reception_user)
    response = client.post(
        '/api/activites/prestations/',
        {'hotel': hotel.id, 'type': 'PISCINE', 'nom': 'Entrée piscine', 'prix': 20000},
        format='json',
    )
    assert response.status_code == 403


def test_prestation_create_allowed_for_admin(hotel, admin_user):
    client = APIClient()
    client.force_authenticate(user=admin_user)
    response = client.post(
        '/api/activites/prestations/',
        {'hotel': hotel.id, 'type': 'PISCINE', 'nom': 'Entrée piscine', 'prix': 20000},
        format='json',
    )
    assert response.status_code == 201


def test_prestation_vendre_action_allowed_for_reception(prestation_piscine, folio, reception_user):
    client = APIClient()
    client.force_authenticate(user=reception_user)
    response = client.post(
        f'/api/activites/prestations/{prestation_piscine.id}/vendre/',
        {'folio': folio.id, 'quantite': 1}, format='json',
    )
    assert response.status_code == 200


def test_ressource_create_refused_for_reception(hotel, reception_user):
    client = APIClient()
    client.force_authenticate(user=reception_user)
    response = client.post(
        '/api/activites/ressources/',
        {'hotel': hotel.id, 'nom': 'Cabine 2', 'type': 'MASSAGE', 'capacite': 1},
        format='json',
    )
    assert response.status_code == 403
