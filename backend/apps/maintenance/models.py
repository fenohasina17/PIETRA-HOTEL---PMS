from django.conf import settings
from django.db import models

from apps.core.managers import HotelScopedQuerySet
from apps.core.models import Hotel
from apps.rooms.models import Room


class MaintenanceTicket(models.Model):
    class Categorie(models.TextChoices):
        PLOMBERIE = 'PLOMBERIE', 'Plomberie'
        ELEC = 'ELEC', 'Électricité'
        CLIM = 'CLIM', 'Climatisation'
        MOBILIER = 'MOBILIER', 'Mobilier'
        INFORMATIQUE = 'INFORMATIQUE', 'Informatique'
        AUTRE = 'AUTRE', 'Autre'

    class Priorite(models.TextChoices):
        BASSE = 'BASSE', 'Basse'
        NORMALE = 'NORMALE', 'Normale'
        HAUTE = 'HAUTE', 'Haute'
        URGENTE = 'URGENTE', 'Urgente'

    class Statut(models.TextChoices):
        OUVERT = 'OUVERT', 'Ouvert'
        ASSIGNE = 'ASSIGNE', 'Assigné'
        EN_COURS = 'EN_COURS', 'En cours'
        RESOLU = 'RESOLU', 'Résolu'
        CLOS = 'CLOS', 'Clos'

    hotel = models.ForeignKey(Hotel, on_delete=models.CASCADE, related_name='maintenance_tickets')
    room = models.ForeignKey(
        Room,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='maintenance_tickets',
        help_text="Vide si la panne concerne un espace commun (piscine, hall...).",
    )
    zone = models.CharField(
        max_length=100, blank=True, help_text="Libellé libre si pas de chambre (ex: Piscine)."
    )
    categorie = models.CharField(max_length=20, choices=Categorie.choices)
    priorite = models.CharField(max_length=20, choices=Priorite.choices, default=Priorite.NORMALE)
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.OUVERT)
    declare_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tickets_declares',
        help_text="Vide si le ticket a été généré automatiquement (maintenance préventive).",
    )
    assigne_a = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tickets_assignes',
    )
    bloque_vente = models.BooleanField(
        default=False,
        help_text="Si coché, la chambre passe hors-service (OOS) tant que le ticket est ouvert.",
    )
    description = models.TextField(blank=True)
    cree_at = models.DateTimeField(auto_now_add=True)
    resolu_at = models.DateTimeField(null=True, blank=True)

    objects = HotelScopedQuerySet.as_manager()

    class Meta:
        verbose_name = 'Ticket de maintenance'
        verbose_name_plural = 'Tickets de maintenance'
        ordering = ['-cree_at']

    def __str__(self):
        cible = self.room or self.zone or self.hotel
        return f'#{self.pk} · {cible} · {self.get_categorie_display()}'


class Intervention(models.Model):
    ticket = models.ForeignKey(
        MaintenanceTicket, on_delete=models.CASCADE, related_name='interventions'
    )
    technicien = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    date = models.DateField()
    duree_minutes = models.PositiveSmallIntegerField()
    description = models.TextField(blank=True)
    cout = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    pieces_utilisees = models.TextField(
        blank=True,
        help_text="Texte libre pour l'instant — deviendra un lien vers le stock (module boutique).",
    )

    class Meta:
        verbose_name = 'Intervention'
        verbose_name_plural = 'Interventions'
        ordering = ['-date']

    def __str__(self):
        return f'{self.ticket} · {self.technicien} · {self.date}'


class PreventiveMaintenance(models.Model):
    hotel = models.ForeignKey(
        Hotel, on_delete=models.CASCADE, related_name='preventive_maintenances'
    )
    room = models.ForeignKey(
        Room,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='preventive_maintenances',
    )
    libelle_equipement = models.CharField(
        max_length=150, help_text="Ex: Pompe piscine, filtre spa, résistance hammam..."
    )
    periodicite_jours = models.PositiveSmallIntegerField()
    derniere_at = models.DateField(null=True, blank=True)
    prochaine_at = models.DateField()

    objects = HotelScopedQuerySet.as_manager()

    class Meta:
        verbose_name = 'Maintenance préventive'
        verbose_name_plural = 'Maintenances préventives'
        ordering = ['prochaine_at']

    def __str__(self):
        return f'{self.libelle_equipement} ({self.hotel.code})'
