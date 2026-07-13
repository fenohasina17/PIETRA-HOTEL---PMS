from django.db import models

from apps.core.managers import HotelScopedQuerySet
from apps.core.models import Hotel
from apps.reservations.models import Folio


class Plat(models.Model):
    class Categorie(models.TextChoices):
        ENTREE = 'ENTREE', 'Entrée'
        PLAT = 'PLAT', 'Plat'
        DESSERT = 'DESSERT', 'Dessert'
        BOISSON = 'BOISSON', 'Boisson'
        AUTRE = 'AUTRE', 'Autre'

    hotel = models.ForeignKey(Hotel, on_delete=models.CASCADE, related_name='plats')
    categorie = models.CharField(max_length=20, choices=Categorie.choices, default=Categorie.PLAT)
    nom = models.CharField(max_length=150)
    prix = models.DecimalField(max_digits=10, decimal_places=2)

    objects = HotelScopedQuerySet.as_manager()

    class Meta:
        verbose_name = 'Plat'
        verbose_name_plural = 'Plats'
        ordering = ['hotel', 'categorie', 'nom']

    def __str__(self):
        return f'{self.hotel.code} · {self.nom}'


class Commande(models.Model):
    class Statut(models.TextChoices):
        OUVERTE = 'OUVERTE', 'Ouverte'
        CLOTUREE = 'CLOTUREE', 'Clôturée'

    hotel = models.ForeignKey(Hotel, on_delete=models.CASCADE, related_name='commandes')
    folio = models.ForeignKey(
        Folio,
        on_delete=models.CASCADE,
        related_name='commandes',
        help_text="Folio à facturer — d'un séjour ou d'une vente comptant, indifféremment.",
    )
    table = models.CharField(
        max_length=100, blank=True, help_text='Libellé libre : "Table 5", "Room service Ch. 203"...',
    )
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.OUVERTE)
    ouverte_at = models.DateTimeField(auto_now_add=True)
    cloturee_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    objects = HotelScopedQuerySet.as_manager()

    class Meta:
        verbose_name = 'Commande'
        verbose_name_plural = 'Commandes'
        ordering = ['-ouverte_at']

    def __str__(self):
        return f'Commande #{self.pk} · {self.table or self.folio}'

    @property
    def total(self):
        return sum((ligne.montant_total for ligne in self.lignes.all()), start=0)


class LigneCommande(models.Model):
    commande = models.ForeignKey(Commande, on_delete=models.CASCADE, related_name='lignes')
    plat = models.ForeignKey(Plat, on_delete=models.PROTECT, related_name='lignes_commande')
    quantite = models.PositiveSmallIntegerField(default=1)
    prix_unitaire = models.DecimalField(max_digits=10, decimal_places=2)
    notes = models.TextField(blank=True)

    class Meta:
        verbose_name = 'Ligne de commande'
        verbose_name_plural = 'Lignes de commande'
        ordering = ['id']

    def __str__(self):
        return f'{self.commande} · {self.plat.nom} x{self.quantite}'

    @property
    def montant_total(self):
        return self.quantite * self.prix_unitaire
