from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.boutique.models import Article, MouvementStock
from apps.boutique.services import BoutiqueError, adjust_stock, receive_stock, sell_article
from apps.reservations.services import check_in_walkin

pytestmark = pytest.mark.django_db

TODAY = timezone.localdate()


@pytest.fixture
def article(hotel):
    return Article.objects.create(hotel=hotel, code='EAU', nom="Bouteille d'eau", prix_vente=Decimal('5000'))


def test_receive_stock_increases_stock_actuel(article, reception_user):
    receive_stock(article, 10, reception_user)
    assert article.stock_actuel == Decimal('10')


def test_receive_stock_rejects_zero_or_negative(article, reception_user):
    with pytest.raises(BoutiqueError):
        receive_stock(article, 0, reception_user)
    with pytest.raises(BoutiqueError):
        receive_stock(article, -3, reception_user)


def test_adjust_stock_applies_signed_delta(article, reception_user):
    receive_stock(article, 10, reception_user)
    adjust_stock(article, -2, reception_user, notes='Casse')
    assert article.stock_actuel == Decimal('8')


def test_sell_article_refused_when_stock_insufficient(article, room, reception_user):
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    with pytest.raises(BoutiqueError):
        sell_article(article, 1, sejour.folio, reception_user)


def test_sell_article_posts_folio_line_and_decrements_stock(article, room, reception_user):
    receive_stock(article, 5, reception_user)
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    folio = sejour.folio
    solde_avant = folio.solde

    ligne = sell_article(article, 2, folio, reception_user)

    assert article.stock_actuel == Decimal('3')
    assert ligne.montant_total == Decimal('10000')
    assert folio.solde == solde_avant + Decimal('10000')

    mouvement = MouvementStock.objects.get(type=MouvementStock.Type.VENTE)
    assert mouvement.quantite == Decimal('-2')
    assert mouvement.ligne_folio_id == ligne.id


def test_sell_article_accepts_price_override(article, room, reception_user):
    receive_stock(article, 5, reception_user)
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    ligne = sell_article(article, 1, sejour.folio, reception_user, prix_unitaire='4000')
    assert ligne.montant_unitaire == Decimal('4000')


def test_article_create_refused_for_reception(hotel, reception_user):
    client = APIClient()
    client.force_authenticate(user=reception_user)
    response = client.post(
        '/api/boutique/articles/',
        {'hotel': hotel.id, 'code': 'SODA', 'nom': 'Soda', 'prix_vente': 6000},
        format='json',
    )
    assert response.status_code == 403


def test_article_create_allowed_for_admin(hotel, admin_user):
    client = APIClient()
    client.force_authenticate(user=admin_user)
    response = client.post(
        '/api/boutique/articles/',
        {'hotel': hotel.id, 'code': 'SODA', 'nom': 'Soda', 'prix_vente': 6000},
        format='json',
    )
    assert response.status_code == 201


def test_article_receive_action_refused_for_reception(article, reception_user):
    client = APIClient()
    client.force_authenticate(user=reception_user)
    response = client.post(
        f'/api/boutique/articles/{article.id}/receive/', {'quantite': 5}, format='json',
    )
    assert response.status_code == 403


def test_article_sell_action_allowed_for_reception(article, room, reception_user):
    receive_stock(article, 5, reception_user)
    sejour = check_in_walkin(
        hotel=room.hotel, room=room, client_nom='Client', date_depart_prevue=TODAY + timedelta(days=1),
        user=reception_user,
    )
    client = APIClient()
    client.force_authenticate(user=reception_user)
    response = client.post(
        f'/api/boutique/articles/{article.id}/sell/',
        {'quantite': 1, 'folio': sejour.folio.id}, format='json',
    )
    assert response.status_code == 200
