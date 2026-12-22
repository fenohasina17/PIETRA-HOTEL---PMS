from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import DecimalField, F, Q, Sum
from django.db.models.functions import Coalesce

from apps.core.managers import HotelScopedQuerySet
from apps.core.models import Hotel, TimeStampedModel
from apps.rooms.models import Room, RoomType


class Reservation(TimeStampedModel):
    class Statut(models.TextChoices):
        EN_ATTENTE = 'EN_ATTENTE', 'En attente'
        CONFIRMEE = 'CONFIRMEE', 'Confirmée'
        ARRIVEE = 'ARRIVEE', 'Arrivée (convertie en séjour)'
        ANNULEE = 'ANNULEE', 'Annulée'
        NO_SHOW = 'NO_SHOW', 'No-show'

    class Source(models.TextChoices):
        DIRECT = 'DIRECT', 'Direct'
        TELEPHONE = 'TELEPHONE', 'Téléphone'
        EN_LIGNE = 'EN_LIGNE', 'En ligne'
        AGENCE = 'AGENCE', 'Agence'

    hotel = models.ForeignKey(Hotel, on_delete=models.CASCADE, related_name='reservations')
    room_type = models.ForeignKey(RoomType, on_delete=models.PROTECT, related_name='reservations')
    room = models.ForeignKey(
        Room,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reservations',
        help_text='Pré-attribution optionnelle ; la chambre définitive peut être choisie au check-in.',
    )
    date_arrivee = models.DateField()
    date_depart = models.DateField()
    nb_adultes = models.PositiveSmallIntegerField(default=1)
    nb_enfants = models.PositiveSmallIntegerField(default=0)
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.CONFIRMEE)
    client_nom = models.CharField(max_length=150)
    client_telephone = models.CharField(max_length=30, blank=True)
    client_email = models.EmailField(blank=True)
    source = models.CharField(max_length=20, choices=Source.choices, default=Source.DIRECT)
    prix_nuit_applique = models.DecimalField(max_digits=10, decimal_places=2)
    notes = models.TextField(blank=True)
    client = models.ForeignKey(
        'clients.Client', on_delete=models.SET_NULL, null=True, blank=True, related_name='reservations',
    )

    objects = HotelScopedQuerySet.as_manager()

    class Meta:
        verbose_name = 'Réservation'
        verbose_name_plural = 'Réservations'
        ordering = ['-date_arrivee']
        constraints = [
            models.CheckConstraint(
                condition=Q(date_depart__gt=F('date_arrivee')),
                name='reservation_date_depart_apres_arrivee',
            )
        ]

    def __str__(self):
        return f'{self.client_nom} · {self.date_arrivee} → {self.date_depart}'

    @property
    def nb_nuits(self):
        return (self.date_depart - self.date_arrivee).days


class Sejour(models.Model):
    class Statut(models.TextChoices):
        EN_COURS = 'EN_COURS', 'En cours'
        TERMINE = 'TERMINE', 'Terminé'

    hotel = models.ForeignKey(Hotel, on_delete=models.CASCADE, related_name='sejours')
    reservation = models.OneToOneField(
        Reservation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sejour',
        help_text='Vide pour un client sans réservation préalable (walk-in).',
    )
    room = models.ForeignKey(Room, on_delete=models.PROTECT, related_name='sejours')
    date_arrivee_reelle = models.DateTimeField(auto_now_add=True)
    date_depart_prevue = models.DateField()
    date_depart_reelle = models.DateTimeField(null=True, blank=True)
    nb_adultes = models.PositiveSmallIntegerField(default=1)
    nb_enfants = models.PositiveSmallIntegerField(default=0)
    client_nom = models.CharField(max_length=150)
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.EN_COURS)
    notes = models.TextField(blank=True)
    client = models.ForeignKey(
        'clients.Client', on_delete=models.SET_NULL, null=True, blank=True, related_name='sejours',
    )

    objects = HotelScopedQuerySet.as_manager()

    class Meta:
        verbose_name = 'Séjour'
        verbose_name_plural = 'Séjours'
        ordering = ['-date_arrivee_reelle']

    def __str__(self):
        return f'{self.client_nom} · Ch. {self.room.numero}'


class Folio(models.Model):
    class Statut(models.TextChoices):
        OUVERT = 'OUVERT', 'Ouvert'
        CLOTURE = 'CLOTURE', 'Clôturé'

    sejour = models.OneToOneField(
        Sejour,
        on_delete=models.CASCADE,
        related_name='folio',
        null=True,
        blank=True,
        help_text="Vide pour une vente comptant hors séjour (client de passage).",
    )
    client_nom = models.CharField(
        max_length=150,
        blank=True,
        help_text="Nom du client pour une vente comptant ; non utilisé quand sejour est renseigné "
        "(le nom vient alors de sejour.client_nom).",
    )
    hotel = models.ForeignKey(Hotel, on_delete=models.CASCADE, related_name='folios')
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.OUVERT)
    ouvert_at = models.DateTimeField(auto_now_add=True)
    cloture_at = models.DateTimeField(null=True, blank=True)
    client = models.ForeignKey(
        'clients.Client', on_delete=models.SET_NULL, null=True, blank=True, related_name='folios',
    )

    objects = HotelScopedQuerySet.as_manager()

    class Meta:
        verbose_name = 'Folio'
        verbose_name_plural = 'Folios'
        ordering = ['-ouvert_at']

    def __str__(self):
        return f'Folio #{self.pk} · {self.sejour or self.client_nom}'

    @property
    def total_lignes(self):
        return self.lignes.aggregate(
            total=Coalesce(
                Sum(F('quantite') * F('montant_unitaire')),
                Decimal('0'),
                output_field=DecimalField(max_digits=10, decimal_places=2),
            )
        )['total']

    @property
    def total_paiements(self):
        return self.paiements.aggregate(
            total=Coalesce(
                Sum('montant'), Decimal('0'), output_field=DecimalField(max_digits=10, decimal_places=2)
            )
        )['total']

    @property
    def solde(self):
        return self.total_lignes - self.total_paiements


class LigneFolio(models.Model):
    class Type(models.TextChoices):
        HEBERGEMENT = 'HEBERGEMENT', 'Hébergement'
        BOUTIQUE = 'BOUTIQUE', 'Boutique'
        ACTIVITE = 'ACTIVITE', 'Activité (piscine, spa, salle de sport...)'
        RESTAURANT = 'RESTAURANT', 'Restaurant'
        DIVERS = 'DIVERS', 'Divers'
        # Point d'ancrage générique de la facturation : les futurs modules ajoutent un choix
        # ici, sans jamais changer ce modèle.

    folio = models.ForeignKey(Folio, on_delete=models.CASCADE, related_name='lignes')
    type = models.CharField(max_length=20, choices=Type.choices, default=Type.DIVERS)
    libelle = models.CharField(max_length=200)
    quantite = models.PositiveSmallIntegerField(default=1)
    montant_unitaire = models.DecimalField(max_digits=10, decimal_places=2)
    date = models.DateField(auto_now_add=True)
    cree_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )

    class Meta:
        verbose_name = 'Ligne de folio'
        verbose_name_plural = 'Lignes de folio'
        ordering = ['date']

    def __str__(self):
        return f'{self.folio} · {self.libelle}'

    @property
    def montant_total(self):
        return self.quantite * self.montant_unitaire


class SessionCaisse(models.Model):
    class Statut(models.TextChoices):
        OUVERTE = 'OUVERTE', 'Ouverte'
        CLOTUREE = 'CLOTUREE', 'Clôturée'

    hotel = models.ForeignKey(Hotel, on_delete=models.CASCADE, related_name='sessions_caisse')
    caissier = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='sessions_caisse'
    )
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.OUVERTE)
    fond_ouverture = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    ouverte_at = models.DateTimeField(auto_now_add=True)
    fond_cloture_declare = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    cloturee_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    objects = HotelScopedQuerySet.as_manager()

    class Meta:
        verbose_name = 'Session de caisse'
        verbose_name_plural = 'Sessions de caisse'
        ordering = ['-ouverte_at']
        constraints = [
            models.UniqueConstraint(
                fields=['caissier'],
                condition=Q(statut='OUVERTE'),
                name='une_session_ouverte_par_caissier',
            )
        ]

    def __str__(self):
        return f'{self.caissier} · {self.hotel.code} · {self.get_statut_display()}'

    def _total_par_mode_queryset(self):
        return (
            self.paiements.values('mode_paiement')
            .annotate(total=Sum('montant'))
            .order_by('mode_paiement')
        )

    @property
    def total_par_mode(self):
        return {row['mode_paiement']: row['total'] for row in self._total_par_mode_queryset()}

    @property
    def total_encaisse(self):
        return self.paiements.aggregate(
            total=Coalesce(
                Sum('montant'), Decimal('0'), output_field=DecimalField(max_digits=10, decimal_places=2)
            )
        )['total']

    @property
    def ecart(self):
        if self.fond_cloture_declare is None:
            return None
        total_especes = self.total_par_mode.get('ESPECES', Decimal('0'))
        return self.fond_cloture_declare - (self.fond_ouverture + total_especes)


class Paiement(models.Model):
    class ModePaiement(models.TextChoices):
        ESPECES = 'ESPECES', 'Espèces'
        CARTE = 'CARTE', 'Carte bancaire'
        MOBILE_MONEY = 'MOBILE_MONEY', 'Mobile money'
        VIREMENT = 'VIREMENT', 'Virement'
        AUTRE = 'AUTRE', 'Autre'

    folio = models.ForeignKey(Folio, on_delete=models.CASCADE, related_name='paiements')
    montant = models.DecimalField(max_digits=10, decimal_places=2)
    mode_paiement = models.CharField(max_length=20, choices=ModePaiement.choices)
    session_caisse = models.ForeignKey(
        SessionCaisse,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='paiements',
        help_text="Session de caisse pendant laquelle le paiement a été encaissé.",
    )
    cree_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    date = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)

    class Meta:
        verbose_name = 'Paiement'
        verbose_name_plural = 'Paiements'
        ordering = ['-date']

    def __str__(self):
        return f'{self.folio} · {self.montant} ({self.get_mode_paiement_display()})'
