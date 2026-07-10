from django.db import models

from apps.core.managers import HotelScopedQuerySet
from apps.core.models import Hotel
from apps.reservations.models import Folio, LigneFolio


class ActiviteType(models.TextChoices):
    PISCINE = 'PISCINE', 'Piscine'
    SALLE_SPORT = 'SALLE_SPORT', 'Salle de sport'
    SPA = 'SPA', 'Spa'
    HAMMAM = 'HAMMAM', 'Hammam'
    MASSAGE = 'MASSAGE', 'Massage'


class Ressource(models.Model):
    """Cabine, salle ou équipement partagé nécessitant un planning (spa/hammam/massage)."""

    hotel = models.ForeignKey(Hotel, on_delete=models.CASCADE, related_name='ressources')
    nom = models.CharField(max_length=100)
    type = models.CharField(
        max_length=20,
        choices=[(t, l) for t, l in ActiviteType.choices if t in ('SPA', 'HAMMAM', 'MASSAGE')],
    )
    capacite = models.PositiveSmallIntegerField(
        default=1, help_text='Nombre de créneaux simultanés possibles sur cette ressource.'
    )

    objects = HotelScopedQuerySet.as_manager()

    class Meta:
        verbose_name = 'Ressource'
        verbose_name_plural = 'Ressources'
        ordering = ['hotel', 'nom']

    def __str__(self):
        return f'{self.hotel.code} · {self.nom}'


class Prestation(models.Model):
    hotel = models.ForeignKey(Hotel, on_delete=models.CASCADE, related_name='prestations')
    type = models.CharField(max_length=20, choices=ActiviteType.choices)
    nom = models.CharField(max_length=150)
    prix = models.DecimalField(max_digits=10, decimal_places=2)
    duree_minutes = models.PositiveSmallIntegerField(
        null=True, blank=True, help_text='Pertinent uniquement si necessite_creneau.'
    )
    necessite_creneau = models.BooleanField(
        default=False,
        help_text='Coché pour spa/hammam/massage (rendez-vous) ; décoché pour piscine/salle de '
        'sport (accès vendu directement, sans réservation de créneau).',
    )

    objects = HotelScopedQuerySet.as_manager()

    class Meta:
        verbose_name = 'Prestation'
        verbose_name_plural = 'Prestations'
        ordering = ['hotel', 'type', 'nom']

    def __str__(self):
        return f'{self.hotel.code} · {self.nom}'


class CreneauReservation(models.Model):
    class Statut(models.TextChoices):
        CONFIRME = 'CONFIRME', 'Confirmé'
        ANNULE = 'ANNULE', 'Annulé'

    hotel = models.ForeignKey(Hotel, on_delete=models.CASCADE, related_name='creneaux')
    prestation = models.ForeignKey(Prestation, on_delete=models.PROTECT, related_name='creneaux')
    ressource = models.ForeignKey(Ressource, on_delete=models.PROTECT, related_name='creneaux')
    folio = models.ForeignKey(Folio, on_delete=models.CASCADE, related_name='creneaux_activites')
    debut = models.DateTimeField()
    fin = models.DateTimeField()
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.CONFIRME)
    ligne_folio = models.ForeignKey(
        LigneFolio,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='creneaux',
        help_text="Ligne de facturation associée, postée à la réservation.",
    )
    notes = models.TextField(blank=True)

    objects = HotelScopedQuerySet.as_manager()

    class Meta:
        verbose_name = 'Créneau réservé'
        verbose_name_plural = 'Créneaux réservés'
        ordering = ['debut']

    def __str__(self):
        return f'{self.ressource} · {self.debut:%Y-%m-%d %H:%M} · {self.get_statut_display()}'
