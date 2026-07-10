from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.boutique.models import Article
from apps.boutique.services import receive_stock, sell_article
from apps.reservations.models import Folio, LigneFolio
from apps.reservations.services import (
    ReservationError,
    add_folio_line,
    add_payment,
    check_in_walkin,
    cloturer_folio_comptant,
    open_folio_comptant,
    open_session,
)

pytestmark = pytest.mark.django_db

TODAY = timezone.localdate()


def test_open_folio_comptant_creates_folio_without_sejour(hotel):
    folio = open_folio_comptant(hotel=hotel, client_nom='Client de passage')
    assert folio.sejour_id is None
    assert folio.client_nom == 'Client de passage'
    assert folio.statut == Folio.Statut.OUVERT


def test_cloturer_folio_comptant_refuses_if_solde_positive(hotel):
    folio = open_folio_comptant(hotel=hotel, client_nom='Client')
    add_folio_line(
        folio, type=LigneFolio.Type.DIVERS, libelle='Souvenir', montant_unitaire=Decimal('10000'),
    )
    with pytest.raises(ReservationError):
        cloturer_folio_comptant(folio)


def test_cloturer_folio_comptant_succeeds_when_paid(hotel, reception_user):
    open_session(hotel=hotel, caissier=reception_user)
    folio = open_folio_comptant(hotel=hotel, client_nom='Client')
    add_folio_line(
        folio, type=LigneFolio.Type.DIVERS, libelle='Souvenir', montant_unitaire=Decimal('10000'),
    )
    add_payment(folio, montant=Decimal('10000'), mode_paiement='ESPECES', user=reception_user)

    cloturer_folio_comptant(folio)
    folio.refresh_from_db()
    assert folio.statut == Folio.Statut.CLOTURE
    assert folio.cloture_at is not None


def test_cloturer_folio_comptant_refuses_if_has_sejour(room, reception_user):
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    with pytest.raises(ReservationError):
        cloturer_folio_comptant(sejour.folio)


def test_cloturer_folio_comptant_twice_raises(hotel):
    folio = open_folio_comptant(hotel=hotel, client_nom='Client')
    cloturer_folio_comptant(folio)
    with pytest.raises(ReservationError):
        cloturer_folio_comptant(folio)


def test_sell_article_works_on_folio_comptant(hotel, reception_user):
    article = Article.objects.create(hotel=hotel, code='EAU', nom='Eau', prix_vente=Decimal('5000'))
    receive_stock(article, 5, reception_user)
    folio = open_folio_comptant(hotel=hotel, client_nom='Client')

    ligne = sell_article(article, 1, folio, reception_user)

    assert ligne.montant_total == Decimal('5000')
    assert article.stock_actuel == Decimal('4')


def test_comptant_action_creates_folio_via_api(hotel, reception_user):
    # Test au niveau vue (pas juste la couche services) : c'est ici qu'a été trouvé un bug
    # réel (self.get_success_headers indisponible sur un ReadOnlyModelViewSet), invisible
    # dans les tests service-only, repéré seulement en testant en navigateur.
    client = APIClient()
    client.force_authenticate(user=reception_user)
    response = client.post(
        '/api/reservations/folios/comptant/', {'hotel': hotel.id, 'client_nom': 'Test API'},
        format='json',
    )
    assert response.status_code == 201
    assert response.data['client_nom'] == 'Test API'
    assert response.data['sejour'] is None
