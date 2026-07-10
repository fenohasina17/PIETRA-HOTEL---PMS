from decimal import Decimal

from django.db import transaction

from apps.core.utils import to_decimal
from apps.reservations.models import LigneFolio
from apps.reservations.services import add_folio_line

from .models import Article, MouvementStock


class BoutiqueError(Exception):
    """Raised when a requested stock/vente transition violates a business rule."""


def _to_quantite(value):
    try:
        quantite = int(value)
    except (TypeError, ValueError):
        raise BoutiqueError(f'Quantité invalide : {value!r}.')
    if quantite <= 0:
        raise BoutiqueError('La quantité doit être supérieure à zéro.')
    return quantite


def receive_stock(article, quantite, user, notes=''):
    quantite = _to_quantite(quantite)
    return MouvementStock.objects.create(
        article=article, type=MouvementStock.Type.ENTREE, quantite=Decimal(quantite),
        cree_par=user, notes=notes,
    )


def adjust_stock(article, quantite_delta, user, notes=''):
    try:
        quantite_delta = int(quantite_delta)
    except (TypeError, ValueError):
        raise BoutiqueError(f'Quantité invalide : {quantite_delta!r}.')
    if quantite_delta == 0:
        raise BoutiqueError("La correction d'inventaire ne peut pas être nulle.")
    return MouvementStock.objects.create(
        article=article, type=MouvementStock.Type.AJUSTEMENT, quantite=Decimal(quantite_delta),
        cree_par=user, notes=notes,
    )


@transaction.atomic
def sell_article(article, quantite, folio, user, prix_unitaire=None):
    quantite = _to_quantite(quantite)
    if article.stock_actuel < quantite:
        raise BoutiqueError(
            f"Stock insuffisant pour {article.nom} (disponible : {article.stock_actuel})."
        )

    prix = to_decimal(prix_unitaire) if prix_unitaire is not None else article.prix_vente

    ligne = add_folio_line(
        folio,
        type=LigneFolio.Type.BOUTIQUE,
        libelle=article.nom,
        montant_unitaire=prix,
        quantite=quantite,
        user=user,
    )
    MouvementStock.objects.create(
        article=article, type=MouvementStock.Type.VENTE, quantite=Decimal(-quantite),
        cree_par=user, ligne_folio=ligne,
    )
    return ligne
