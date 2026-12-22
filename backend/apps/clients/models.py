from django.db import models

from apps.core.managers import HotelScopedQuerySet
from apps.core.models import Hotel


class Client(models.Model):
    hotel = models.ForeignKey(Hotel, on_delete=models.CASCADE, related_name='clients')
    nom = models.CharField(max_length=150)
    telephone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    preferences = models.TextField(blank=True)
    vip = models.BooleanField(default=False)
    notes = models.TextField(blank=True)
    cree_at = models.DateTimeField(auto_now_add=True)

    objects = HotelScopedQuerySet.as_manager()

    class Meta:
        verbose_name = 'Client'
        verbose_name_plural = 'Clients'
        ordering = ['nom']

    def __str__(self):
        return f'{self.nom} · {self.hotel.code}'
