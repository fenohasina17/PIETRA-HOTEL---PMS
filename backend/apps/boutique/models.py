from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import DecimalField, Sum
from django.db.models.functions import Coalesce

from apps.core.managers import HotelScopedQuerySet
from apps.core.models import Hotel
from apps.reservations.models import LigneFolio


class Article(models.Model):
    class Categorie(models.TextChoices):
        BOUTIQUE = 'BOUTIQUE', 'Boutique'
        PIECE_MAINTENANCE = 'PIECE_MAINTENANCE', 'Pièce de maintenance'
        AUTRE = 'AUTRE', 'Autre'

    hotel = models.ForeignKey(Hotel, on_delete=models.CASCADE, related_name='articles')
    code = models.CharField(max_length=30)
    nom = models.CharField(max_length=150)
    categorie = models.CharField(max_length=20, choices=Categorie.choices, default=Categorie.BOUTIQUE)
    prix_vente = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    unite = models.CharField(max_length=20, default='unité')
    seuil_alerte = models.PositiveSmallIntegerField(
        null=True, blank=True, help_text="Quantité minimale avant alerte de réapprovisionnement."
    )

    objects = HotelScopedQuerySet.as_manager()

    class Meta:
        verbose_name = 'Article'
        verbose_name_plural = 'Articles'
        constraints = [
            models.UniqueConstraint(fields=['hotel', 'code'], name='unique_hotel_article_code')
        ]
        ordering = ['hotel', 'nom']

    def __str__(self):
        return f'{self.hotel.code} · {self.nom}'

    @property
    def stock_actuel(self):
        return self.mouvements.aggregate(
            total=Coalesce(
                Sum('quantite'), Decimal('0'), output_field=DecimalField(max_digits=10, decimal_places=2)
            )
        )['total']


class MouvementStock(models.Model):
    class Type(models.TextChoices):
        ENTREE = 'ENTREE', 'Entrée'
        VENTE = 'VENTE', 'Vente'
        AJUSTEMENT = 'AJUSTEMENT', 'Ajustement'

    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name='mouvements')
    type = models.CharField(max_length=20, choices=Type.choices)
    quantite = models.DecimalField(
        max_digits=10, decimal_places=2,
        help_text='Positive pour une entrée, négative pour une sortie (vente, casse...).',
    )
    date = models.DateTimeField(auto_now_add=True)
    cree_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    notes = models.TextField(blank=True)
    ligne_folio = models.ForeignKey(
        LigneFolio,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='mouvements_stock',
        help_text='Ligne de facturation associée, si ce mouvement vient d\'une vente.',
    )

    class Meta:
        verbose_name = 'Mouvement de stock'
        verbose_name_plural = 'Mouvements de stock'
        ordering = ['-date']

    def __str__(self):
        return f'{self.article} · {self.get_type_display()} · {self.quantite}'
