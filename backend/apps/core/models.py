from django.contrib.auth.models import AbstractUser
from django.db import models

from .managers import HotelScopedQuerySet


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Hotel(TimeStampedModel):
    class Code(models.TextChoices):
        ANALAKELY = 'ANALAKELY', 'Analakely (Antananarivo)'
        AMBALAKOSOA = 'AMBALAKOSOA', 'Ambalakosoa (Fianarantsoa)'
        MAJUNGA = 'MAJUNGA', 'Majunga'

    code = models.CharField(max_length=20, choices=Code.choices, unique=True)
    nom = models.CharField(max_length=150)
    ville = models.CharField(max_length=100)
    categorie_etoiles = models.PositiveSmallIntegerField(
        null=True, blank=True, help_text="Vide pour un hôtel non étoilé."
    )
    adresse = models.TextField(blank=True)
    devise_defaut = models.CharField(max_length=3, default='MGA')
    fuseau_horaire = models.CharField(max_length=50, default='Indian/Antananarivo')

    class Meta:
        verbose_name = 'Hôtel'
        verbose_name_plural = 'Hôtels'
        ordering = ['nom']

    def __str__(self):
        return self.nom


class HotelFeature(models.Model):
    class Module(models.TextChoices):
        RESTAURANT = 'RESTAURANT', 'Restaurant'
        BOUTIQUE = 'BOUTIQUE', 'Boutique'
        PISCINE = 'PISCINE', 'Piscine'
        SPA = 'SPA', 'Spa'
        HAMMAM = 'HAMMAM', 'Hammam'
        SALLE_SPORT = 'SALLE_SPORT', 'Salle de sport'
        MASSAGE = 'MASSAGE', 'Massage'

    hotel = models.ForeignKey(Hotel, on_delete=models.CASCADE, related_name='features')
    module = models.CharField(max_length=20, choices=Module.choices)
    actif = models.BooleanField(default=True)

    objects = HotelScopedQuerySet.as_manager()

    class Meta:
        verbose_name = "Module d'hôtel"
        verbose_name_plural = "Modules d'hôtel"
        constraints = [
            models.UniqueConstraint(fields=['hotel', 'module'], name='unique_hotel_module')
        ]

    def __str__(self):
        return f'{self.hotel.code} · {self.get_module_display()}'


class Role(models.TextChoices):
    ADMIN = 'ADMIN', 'Administrateur'
    DIRECTION = 'DIRECTION', 'Direction'
    RECEPTION = 'RECEPTION', 'Réception'
    GOUVERNANTE = 'GOUVERNANTE', 'Gouvernante'
    FEMME_DE_CHAMBRE = 'FEMME_DE_CHAMBRE', 'Femme de chambre'
    TECHNICIEN = 'TECHNICIEN', 'Technicien'


class User(AbstractUser):
    hotel = models.ForeignKey(
        Hotel,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='users',
        help_text="Vide pour un compte direction/groupe avec accès à tous les hôtels.",
    )
    role = models.CharField(max_length=20, choices=Role.choices)

    class Meta:
        verbose_name = 'Utilisateur'
        verbose_name_plural = 'Utilisateurs'

    def __str__(self):
        return self.get_full_name() or self.username
