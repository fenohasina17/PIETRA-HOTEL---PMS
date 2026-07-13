from django.db import transaction
from django.utils import timezone

from apps.reservations.models import Folio, LigneFolio
from apps.reservations.services import add_folio_line

from .models import Commande, LigneCommande


class RestaurantError(Exception):
    """Raised when a requested order transition violates a business rule."""


def _to_quantite(value):
    try:
        quantite = int(value)
    except (TypeError, ValueError):
        raise RestaurantError(f'Quantité invalide : {value!r}.')
    if quantite <= 0:
        raise RestaurantError('La quantité doit être supérieure à zéro.')
    return quantite


def ouvrir_commande(*, hotel, folio, table='', user=None):
    if folio.hotel_id != hotel.id:
        raise RestaurantError("Ce folio n'appartient pas à cet hôtel.")
    if folio.statut != Folio.Statut.OUVERT:
        raise RestaurantError("Ce folio est clôturé, impossible d'ouvrir une commande dessus.")
    return Commande.objects.create(hotel=hotel, folio=folio, table=table)


def ajouter_ligne_commande(commande, plat, quantite=1, notes=''):
    if commande.statut != Commande.Statut.OUVERTE:
        raise RestaurantError("Cette commande est clôturée, impossible d'ajouter une ligne.")
    return LigneCommande.objects.create(
        commande=commande, plat=plat, quantite=_to_quantite(quantite), prix_unitaire=plat.prix,
        notes=notes,
    )


def retirer_ligne_commande(ligne):
    if ligne.commande.statut != Commande.Statut.OUVERTE:
        raise RestaurantError('Cette commande est clôturée, impossible de retirer une ligne.')
    ligne.delete()


@transaction.atomic
def cloturer_commande(commande, user=None):
    if commande.statut != Commande.Statut.OUVERTE:
        raise RestaurantError('Cette commande est déjà clôturée.')

    for ligne in commande.lignes.all():
        add_folio_line(
            commande.folio,
            type=LigneFolio.Type.RESTAURANT,
            libelle=f'{ligne.plat.nom} (commande #{commande.id})',
            montant_unitaire=ligne.prix_unitaire,
            quantite=ligne.quantite,
            user=user,
        )

    commande.statut = Commande.Statut.CLOTUREE
    commande.cloturee_at = timezone.now()
    commande.save(update_fields=['statut', 'cloturee_at'])
    return commande
