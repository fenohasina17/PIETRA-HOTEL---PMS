from django.conf import settings
from django.db import models

from apps.core.managers import HotelScopedQuerySet
from apps.core.models import Hotel
from apps.reservations.models import Sejour


class AssistanceRequest(models.Model):
    class Statut(models.TextChoices):
        A_FAIRE = 'A_FAIRE', 'À faire'
        EN_COURS = 'EN_COURS', 'En cours'
        TERMINEE = 'TERMINEE', 'Terminée'

    hotel = models.ForeignKey(Hotel, on_delete=models.CASCADE, related_name='demandes_assistance')
    sejour = models.ForeignKey(Sejour, on_delete=models.CASCADE, related_name='demandes_assistance')
    description = models.TextField()
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.A_FAIRE)
    cree_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
    )
    cree_at = models.DateTimeField(auto_now_add=True)
    debut_at = models.DateTimeField(null=True, blank=True)
    fin_at = models.DateTimeField(null=True, blank=True)

    objects = HotelScopedQuerySet.as_manager()

    class Meta:
        verbose_name = "Demande d'assistance"
        verbose_name_plural = "Demandes d'assistance"
        ordering = ['-cree_at']

    def __str__(self):
        return f'{self.sejour.client_nom} · {self.description[:40]}'
