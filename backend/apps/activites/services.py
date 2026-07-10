from datetime import timedelta

from django.db import transaction

from apps.reservations.models import LigneFolio
from apps.reservations.services import add_folio_line

from .models import CreneauReservation


class ActiviteError(Exception):
    """Raised when a requested prestation sale/booking violates a business rule."""


def _to_quantite(value):
    try:
        quantite = int(value)
    except (TypeError, ValueError):
        raise ActiviteError(f'Quantité invalide : {value!r}.')
    if quantite <= 0:
        raise ActiviteError('La quantité doit être supérieure à zéro.')
    return quantite


def vendre_prestation(prestation, folio, user, quantite=1):
    if prestation.necessite_creneau:
        raise ActiviteError(
            f'{prestation.nom} nécessite une réservation de créneau (reserver_creneau).'
        )
    quantite = _to_quantite(quantite)
    return add_folio_line(
        folio,
        type=LigneFolio.Type.ACTIVITE,
        libelle=prestation.nom,
        montant_unitaire=prestation.prix,
        quantite=quantite,
        user=user,
    )


@transaction.atomic
def reserver_creneau(prestation, ressource, folio, debut, user, duree_minutes=None):
    if not prestation.necessite_creneau:
        raise ActiviteError(f'{prestation.nom} se vend directement (vendre_prestation).')

    duree = duree_minutes or prestation.duree_minutes
    if not duree:
        raise ActiviteError("Durée manquante pour ce créneau.")
    fin = debut + timedelta(minutes=duree)

    conflits = CreneauReservation.objects.filter(
        ressource=ressource, statut=CreneauReservation.Statut.CONFIRME, debut__lt=fin, fin__gt=debut,
    ).count()
    if conflits >= ressource.capacite:
        raise ActiviteError(
            f"{ressource.nom} est déjà complet sur ce créneau (capacité {ressource.capacite})."
        )

    creneau = CreneauReservation.objects.create(
        hotel=ressource.hotel, prestation=prestation, ressource=ressource, folio=folio,
        debut=debut, fin=fin,
    )
    ligne = add_folio_line(
        folio,
        type=LigneFolio.Type.ACTIVITE,
        libelle=f'{prestation.nom} ({debut:%d/%m %H:%M})',
        montant_unitaire=prestation.prix,
        quantite=1,
        user=user,
    )
    creneau.ligne_folio = ligne
    creneau.save(update_fields=['ligne_folio'])
    return creneau


def annuler_creneau(creneau, user):
    if creneau.statut == CreneauReservation.Statut.ANNULE:
        raise ActiviteError('Ce créneau est déjà annulé.')
    creneau.statut = CreneauReservation.Statut.ANNULE
    creneau.save(update_fields=['statut'])
    return creneau
