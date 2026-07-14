from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.core.models import Hotel
from apps.reservations.models import Folio
from apps.reservations.services import check_in_walkin, open_folio_comptant
from apps.restaurant.models import Commande, Plat
from apps.restaurant.services import (
    RestaurantError,
    ajouter_ligne_commande,
    cloturer_commande,
    ouvrir_commande,
    retirer_ligne_commande,
)

pytestmark = pytest.mark.django_db

TODAY = timezone.localdate()


@pytest.fixture
def plat(hotel):
    return Plat.objects.create(hotel=hotel, categorie='PLAT', nom='Poulet coco', prix=Decimal('25000'))


@pytest.fixture
def folio_sejour(room, reception_user):
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    return sejour.folio


def test_ouvrir_commande_refuses_wrong_hotel(folio_sejour):
    autre_hotel = Hotel.objects.create(code=Hotel.Code.MAJUNGA, nom='Majunga', ville='Majunga')
    with pytest.raises(RestaurantError):
        ouvrir_commande(hotel=autre_hotel, folio=folio_sejour)


def test_ouvrir_commande_refuses_closed_folio(hotel, folio_sejour):
    folio_sejour.statut = Folio.Statut.CLOTURE
    folio_sejour.save()
    with pytest.raises(RestaurantError):
        ouvrir_commande(hotel=hotel, folio=folio_sejour)


def test_ajouter_et_retirer_ligne(hotel, folio_sejour, plat):
    commande = ouvrir_commande(hotel=hotel, folio=folio_sejour, table='Table 5')
    ligne = ajouter_ligne_commande(commande, plat, quantite=2)
    assert ligne.prix_unitaire == plat.prix
    assert ligne.montant_total == Decimal('50000')
    assert commande.total == Decimal('50000')

    retirer_ligne_commande(ligne)
    assert commande.lignes.count() == 0


def test_cloturer_commande_poste_les_lignes_de_folio(hotel, folio_sejour, plat):
    commande = ouvrir_commande(hotel=hotel, folio=folio_sejour, table='Table 5')
    ajouter_ligne_commande(commande, plat, quantite=2)
    solde_avant = folio_sejour.solde

    cloturer_commande(commande)

    commande.refresh_from_db()
    assert commande.statut == Commande.Statut.CLOTUREE
    assert commande.cloturee_at is not None
    assert folio_sejour.solde == solde_avant + Decimal('50000')


def test_cloturer_commande_twice_raises(hotel, folio_sejour, plat):
    commande = ouvrir_commande(hotel=hotel, folio=folio_sejour)
    ajouter_ligne_commande(commande, plat, quantite=1)
    cloturer_commande(commande)
    with pytest.raises(RestaurantError):
        cloturer_commande(commande)


def test_ajouter_ligne_refuses_after_cloture(hotel, folio_sejour, plat):
    commande = ouvrir_commande(hotel=hotel, folio=folio_sejour)
    ajouter_ligne_commande(commande, plat, quantite=1)
    cloturer_commande(commande)
    with pytest.raises(RestaurantError):
        ajouter_ligne_commande(commande, plat, quantite=1)


def test_retirer_ligne_refuses_after_cloture(hotel, folio_sejour, plat):
    commande = ouvrir_commande(hotel=hotel, folio=folio_sejour)
    ligne = ajouter_ligne_commande(commande, plat, quantite=1)
    cloturer_commande(commande)
    with pytest.raises(RestaurantError):
        retirer_ligne_commande(ligne)


def test_commande_works_on_folio_comptant(hotel, plat):
    folio = open_folio_comptant(hotel=hotel, client_nom='Client de passage')
    commande = ouvrir_commande(hotel=hotel, folio=folio, table='Bar')
    ajouter_ligne_commande(commande, plat, quantite=1)
    cloturer_commande(commande)
    assert folio.solde == plat.prix


def test_create_commande_action_via_api(hotel, folio_sejour, reception_user):
    # Test au niveau vue, pas juste la couche services (leçon du Lot 6 : un bug réel n'était
    # visible qu'en appelant l'endpoint, invisible dans des tests service-only).
    client = APIClient()
    client.force_authenticate(user=reception_user)
    response = client.post(
        '/api/restaurant/commandes/',
        {'hotel': hotel.id, 'folio': folio_sejour.id, 'table': 'Table 3'},
        format='json',
    )
    assert response.status_code == 201
    assert response.data['table'] == 'Table 3'
    assert response.data['statut'] == 'OUVERTE'


def test_ajouter_ligne_action_via_api_reflete_la_nouvelle_ligne(hotel, folio_sejour, plat, reception_user):
    # CommandeViewSet.queryset fait un prefetch_related('lignes') : sans refresh_from_db()
    # dans la vue avant de sérialiser, la réponse renverrait les lignes mises en cache
    # *avant* l'ajout (donc vide), alors que la ligne est bien créée en base. Un test au
    # niveau service (comme ceux ci-dessus) ne passe jamais par cette queryset avec prefetch
    # et ne peut donc pas détecter ce genre de régression.
    commande = ouvrir_commande(hotel=hotel, folio=folio_sejour, table='Table 5')
    client = APIClient()
    client.force_authenticate(user=reception_user)

    response = client.post(
        f'/api/restaurant/commandes/{commande.id}/ajouter-ligne/',
        {'plat': plat.id, 'quantite': 2},
        format='json',
    )

    assert response.status_code == 200
    assert len(response.data['lignes']) == 1
    assert response.data['lignes'][0]['quantite'] == 2
    assert Decimal(response.data['total']) == Decimal('50000')


def test_plat_create_refused_for_reception(hotel, reception_user):
    client = APIClient()
    client.force_authenticate(user=reception_user)
    response = client.post(
        '/api/restaurant/plats/',
        {'hotel': hotel.id, 'categorie': 'PLAT', 'nom': 'Poulet coco', 'prix': 25000},
        format='json',
    )
    assert response.status_code == 403


def test_plat_create_allowed_for_admin(hotel, admin_user):
    client = APIClient()
    client.force_authenticate(user=admin_user)
    response = client.post(
        '/api/restaurant/plats/',
        {'hotel': hotel.id, 'categorie': 'PLAT', 'nom': 'Poulet coco', 'prix': 25000},
        format='json',
    )
    assert response.status_code == 201


def test_commande_create_refused_for_gouvernante(hotel, folio_sejour, gouvernante_user):
    client = APIClient()
    client.force_authenticate(user=gouvernante_user)
    response = client.post(
        '/api/restaurant/commandes/',
        {'hotel': hotel.id, 'folio': folio_sejour.id, 'table': 'Table 3'},
        format='json',
    )
    assert response.status_code == 403
