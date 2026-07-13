from django.conf import settings
from django.db import models
from django.db.models import F, Q

from apps.core.managers import HotelScopedQuerySet
from apps.core.models import Hotel, TimeStampedModel


class RoomType(models.Model):
    hotel = models.ForeignKey(Hotel, on_delete=models.CASCADE, related_name='room_types')
    code = models.CharField(max_length=20)
    nom = models.CharField(max_length=100)
    capacite_adulte = models.PositiveSmallIntegerField(default=2)
    capacite_enfant = models.PositiveSmallIntegerField(default=0)
    description = models.TextField(blank=True)
    prix_nuit = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    objects = HotelScopedQuerySet.as_manager()

    class Meta:
        verbose_name = 'Type de chambre'
        verbose_name_plural = 'Types de chambre'
        constraints = [
            models.UniqueConstraint(fields=['hotel', 'code'], name='unique_hotel_room_type_code')
        ]
        ordering = ['hotel', 'nom']

    def __str__(self):
        return f'{self.hotel.code} · {self.nom}'


class Saison(models.Model):
    """Période tarifaire (haute saison, basse saison...) propre à un hôtel.

    Ne porte pas de prix elle-même : chaque type de chambre qui a un tarif différent pendant
    cette période a sa propre ligne dans TarifSaisonnier. Un type de chambre sans ligne pour une
    saison donnée reste facturé à son RoomType.prix_nuit habituel (voir services.get_prix_nuit).
    """

    hotel = models.ForeignKey(Hotel, on_delete=models.CASCADE, related_name='saisons')
    nom = models.CharField(max_length=100)
    date_debut = models.DateField()
    date_fin = models.DateField()

    objects = HotelScopedQuerySet.as_manager()

    class Meta:
        verbose_name = 'Saison'
        verbose_name_plural = 'Saisons'
        ordering = ['hotel', 'date_debut']
        constraints = [
            models.CheckConstraint(
                condition=Q(date_fin__gte=F('date_debut')),
                name='saison_date_fin_apres_ou_egale_debut',
            )
        ]

    def __str__(self):
        return f'{self.hotel.code} · {self.nom} ({self.date_debut} → {self.date_fin})'


class TarifSaisonnier(models.Model):
    saison = models.ForeignKey(Saison, on_delete=models.CASCADE, related_name='tarifs')
    room_type = models.ForeignKey(
        RoomType, on_delete=models.CASCADE, related_name='tarifs_saisonniers'
    )
    prix_nuit = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        verbose_name = 'Tarif saisonnier'
        verbose_name_plural = 'Tarifs saisonniers'
        ordering = ['saison', 'room_type']
        constraints = [
            models.UniqueConstraint(
                fields=['saison', 'room_type'], name='unique_tarif_par_saison_et_type_chambre'
            )
        ]

    def __str__(self):
        return f'{self.saison} · {self.room_type.nom} · {self.prix_nuit}'


class Room(TimeStampedModel):
    class Occupation(models.TextChoices):
        VACANT = 'VACANT', 'Vacante'
        OCCUPE = 'OCCUPE', 'Occupée'
        ARRIVEE_PREVUE = 'ARRIVEE_PREVUE', 'Arrivée prévue'
        DEPART_PREVU = 'DEPART_PREVU', 'Départ prévu'

    class Proprete(models.TextChoices):
        PROPRE = 'PROPRE', 'Propre'
        SALE = 'SALE', 'Sale'
        EN_COURS = 'EN_COURS', 'Ménage en cours'
        INSPECTEE = 'INSPECTEE', 'Inspectée'

    class Disponibilite(models.TextChoices):
        EN_SERVICE = 'EN_SERVICE', 'En service'
        OOS = 'OOS', 'Hors service (temporaire)'
        OOO = 'OOO', 'Hors service (travaux)'

    hotel = models.ForeignKey(Hotel, on_delete=models.CASCADE, related_name='rooms')
    room_type = models.ForeignKey(RoomType, on_delete=models.PROTECT, related_name='rooms')
    numero = models.CharField(max_length=10)
    etage = models.CharField(max_length=10, blank=True)
    occupation = models.CharField(
        max_length=20, choices=Occupation.choices, default=Occupation.VACANT
    )
    proprete = models.CharField(
        max_length=20, choices=Proprete.choices, default=Proprete.PROPRE
    )
    disponibilite = models.CharField(
        max_length=20, choices=Disponibilite.choices, default=Disponibilite.EN_SERVICE
    )
    derniere_inspection_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    objects = HotelScopedQuerySet.as_manager()

    class Meta:
        verbose_name = 'Chambre'
        verbose_name_plural = 'Chambres'
        constraints = [
            models.UniqueConstraint(fields=['hotel', 'numero'], name='unique_hotel_room_numero')
        ]
        ordering = ['hotel', 'etage', 'numero']

    def __str__(self):
        return f'{self.hotel.code} · Ch. {self.numero}'

    @property
    def est_vendable(self):
        return self.disponibilite == self.Disponibilite.EN_SERVICE

    @property
    def est_attribuable(self):
        return self.est_vendable and self.proprete in (
            self.Proprete.PROPRE,
            self.Proprete.INSPECTEE,
        )


class RoomStateLog(models.Model):
    class Axe(models.TextChoices):
        OCCUPATION = 'OCCUPATION', 'Occupation'
        PROPRETE = 'PROPRETE', 'Propreté'
        DISPONIBILITE = 'DISPONIBILITE', 'Disponibilité'

    class Source(models.TextChoices):
        MANUEL = 'MANUEL', 'Manuel'
        CHECKIN = 'CHECKIN', 'Check-in'
        CHECKOUT = 'CHECKOUT', 'Check-out'
        MENAGE = 'MENAGE', 'Ménage'
        CONTROLE = 'CONTROLE', "Contrôle qualité"
        TICKET_MAINTENANCE = 'TICKET_MAINTENANCE', 'Ticket de maintenance'
        PREVENTIF = 'PREVENTIF', 'Maintenance préventive'

    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='state_logs')
    axe = models.CharField(max_length=20, choices=Axe.choices)
    ancienne_valeur = models.CharField(max_length=30)
    nouvelle_valeur = models.CharField(max_length=30)
    auteur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    source = models.CharField(max_length=30, choices=Source.choices, default=Source.MANUEL)
    horodatage = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Historique d'état de chambre"
        verbose_name_plural = "Historique d'état des chambres"
        ordering = ['-horodatage']

    def __str__(self):
        return f'{self.room} · {self.axe} {self.ancienne_valeur} → {self.nouvelle_valeur}'
