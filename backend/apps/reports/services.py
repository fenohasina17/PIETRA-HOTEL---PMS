from datetime import timedelta
from decimal import Decimal

from django.db.models import DecimalField, F, Q, Sum
from django.db.models.functions import Coalesce

from apps.core.models import Hotel
from apps.reservations.models import LigneFolio, Reservation, Sejour
from apps.rooms.models import Room


def taux_occupation_par_jour(*, hotel, date_debut, date_fin):
    """Occupation jour par jour sur la période, au sens "nuitée vendue" (une chambre compte
    comme occupée pour une nuit si le séjour couvre cette nuit — le jour du départ ne compte
    plus, qu'il soit prévu ou déjà effectué, exactement comme le nombre de nuits facturées).

    `hotel=None` agrège toutes les chambres tous hôtels confondus.
    """
    rooms_qs = Room.objects.all()
    if hotel is not None:
        rooms_qs = rooms_qs.filter(hotel=hotel)
    chambres_total = rooms_qs.exclude(disponibilite=Room.Disponibilite.OOO).count()

    sejours_qs = Sejour.objects.all()
    if hotel is not None:
        sejours_qs = sejours_qs.filter(hotel=hotel)

    resultats = []
    jour = date_debut
    while jour <= date_fin:
        chambres_occupees = (
            sejours_qs.filter(date_arrivee_reelle__date__lte=jour)
            .filter(
                Q(date_depart_reelle__isnull=True, date_depart_prevue__gt=jour)
                | Q(date_depart_reelle__date__gt=jour)
            )
            .values('room')
            .distinct()
            .count()
        )
        taux = (chambres_occupees / chambres_total) if chambres_total else 0
        resultats.append({
            'date': jour,
            'chambres_occupees': chambres_occupees,
            'chambres_total': chambres_total,
            'taux': round(taux, 4),
        })
        jour += timedelta(days=1)
    return resultats


def ca_par_type(*, hotel, date_debut, date_fin):
    qs = LigneFolio.objects.filter(date__range=(date_debut, date_fin))
    if hotel is not None:
        qs = qs.filter(folio__hotel=hotel)
    rows = (
        qs.values('type')
        .annotate(
            total=Coalesce(
                Sum(F('quantite') * F('montant_unitaire')),
                Decimal('0'),
                output_field=DecimalField(max_digits=12, decimal_places=2),
            )
        )
        .order_by('type')
    )
    return {row['type']: row['total'] for row in rows}


def arrivees_du_jour(*, hotel, jour):
    qs = Reservation.objects.filter(
        date_arrivee=jour,
        statut__in=[Reservation.Statut.CONFIRMEE, Reservation.Statut.EN_ATTENTE],
    )
    if hotel is not None:
        qs = qs.filter(hotel=hotel)
    return qs


def departs_du_jour(*, hotel, jour):
    qs = Sejour.objects.filter(date_depart_prevue=jour, statut=Sejour.Statut.EN_COURS)
    if hotel is not None:
        qs = qs.filter(hotel=hotel)
    return qs


def vip_en_cours(*, hotel):
    qs = Sejour.objects.filter(statut=Sejour.Statut.EN_COURS, client__vip=True)
    if hotel is not None:
        qs = qs.filter(hotel=hotel)
    return qs.count()


def occupation_et_ca_par_hotel(*, hotels=None, date_debut, date_fin):
    """Vue direction : une ligne par hôtel plutôt qu'un chiffre unique agrégé — comparer
    Analakely/Ambalakosoa/Majunga entre eux est le point de cette vue, pas de moyenne globale.
    """
    if hotels is None:
        hotels = Hotel.objects.all()

    resultats = []
    for hotel in hotels:
        jours = taux_occupation_par_jour(hotel=hotel, date_debut=date_debut, date_fin=date_fin)
        taux_moyen = (sum(j['taux'] for j in jours) / len(jours)) if jours else 0
        ca = ca_par_type(hotel=hotel, date_debut=date_debut, date_fin=date_fin)
        resultats.append({
            'hotel': hotel.id,
            'hotel_nom': hotel.nom,
            'taux_occupation_moyen': round(taux_moyen, 4),
            'ca_total': sum(ca.values(), Decimal('0')),
            'ca_par_type': ca,
        })
    return resultats
