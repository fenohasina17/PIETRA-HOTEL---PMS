from django.conf import settings
from django.db import models

from apps.core.managers import HotelScopedQuerySet
from apps.rooms.models import Room

# Durée estimée par défaut (en minutes) selon le type de tâche de ménage.
DUREE_ESTIMEE_PAR_DEFAUT = {
    'BLANC': 45,
    'RECOUCHE': 15,
    'REFRESH': 20,
}


class HousekeepingTaskQuerySet(HotelScopedQuerySet):
    def for_user(self, user):
        if getattr(user, 'hotel_id', None) is None:
            return self
        return self.filter(room__hotel_id=user.hotel_id)


class HousekeepingTask(models.Model):
    class Type(models.TextChoices):
        BLANC = 'BLANC', 'Blanc (départ)'
        RECOUCHE = 'RECOUCHE', 'Recouche (séjour continu)'
        REFRESH = 'REFRESH', 'Refresh (après travaux)'

    class Statut(models.TextChoices):
        A_FAIRE = 'A_FAIRE', 'À faire'
        EN_COURS = 'EN_COURS', 'En cours'
        TERMINEE = 'TERMINEE', 'Terminée'
        CONTROLEE = 'CONTROLEE', 'Contrôlée'

    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='housekeeping_tasks')
    date = models.DateField()
    type = models.CharField(max_length=20, choices=Type.choices)
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='housekeeping_tasks',
    )
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.A_FAIRE)
    debut_at = models.DateTimeField(null=True, blank=True)
    fin_at = models.DateTimeField(null=True, blank=True)
    duree_estimee_min = models.PositiveSmallIntegerField()
    notes = models.TextField(blank=True)

    objects = HousekeepingTaskQuerySet.as_manager()

    class Meta:
        verbose_name = 'Tâche de ménage'
        verbose_name_plural = 'Tâches de ménage'
        ordering = ['date', 'room']

    def __str__(self):
        return f'{self.room} · {self.get_type_display()} ({self.date})'
