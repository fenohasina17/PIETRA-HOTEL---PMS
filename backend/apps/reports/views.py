from datetime import timedelta

from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.models import Hotel
from apps.core.permissions import FinancialAccess
from apps.reservations.serializers import ReservationSerializer, SejourSerializer

from . import services


def _resolve_hotel(request):
    """Même logique que HotelFilterMixin/HotelScopedViewSet, pour des vues sans queryset :
    un compte rattaché à un hôtel (réception, gouvernante...) est cantonné à celui-ci ; un
    compte direction (hotel=None) voit tout, ou peut filtrer via ?hotel=<id>.
    """
    hotel_id = request.query_params.get('hotel') or request.user.hotel_id
    if not hotel_id:
        return None
    return Hotel.objects.filter(pk=hotel_id).first()


def _resolve_hotels_accessibles(request):
    if request.user.hotel_id:
        return Hotel.objects.filter(pk=request.user.hotel_id)
    return Hotel.objects.all()


def _resolve_period(request, default_days=7):
    today = timezone.localdate()
    date_debut = (
        parse_date(request.query_params.get('date_debut', ''))
        or today - timedelta(days=default_days - 1)
    )
    date_fin = parse_date(request.query_params.get('date_fin', '')) or today
    return date_debut, date_fin


class OccupationView(APIView):
    permission_classes = [FinancialAccess]

    def get(self, request):
        hotel = _resolve_hotel(request)
        date_debut, date_fin = _resolve_period(request)
        if date_fin < date_debut:
            return Response(
                {'detail': 'date_fin doit être postérieure ou égale à date_debut.'}, status=400,
            )
        return Response(
            services.taux_occupation_par_jour(hotel=hotel, date_debut=date_debut, date_fin=date_fin)
        )


class ChiffreAffairesView(APIView):
    permission_classes = [FinancialAccess]

    def get(self, request):
        hotel = _resolve_hotel(request)
        date_debut, date_fin = _resolve_period(request)
        if date_fin < date_debut:
            return Response(
                {'detail': 'date_fin doit être postérieure ou égale à date_debut.'}, status=400,
            )
        return Response(services.ca_par_type(hotel=hotel, date_debut=date_debut, date_fin=date_fin))


class ArriveesDepartsView(APIView):
    permission_classes = [FinancialAccess]

    def get(self, request):
        hotel = _resolve_hotel(request)
        jour = parse_date(request.query_params.get('date', '')) or timezone.localdate()
        return Response({
            'arrivees': ReservationSerializer(
                services.arrivees_du_jour(hotel=hotel, jour=jour), many=True,
            ).data,
            'departs': SejourSerializer(
                services.departs_du_jour(hotel=hotel, jour=jour), many=True,
            ).data,
            'vip_en_cours': services.vip_en_cours(hotel=hotel),
        })


class DirectionView(APIView):
    permission_classes = [FinancialAccess]

    def get(self, request):
        date_debut, date_fin = _resolve_period(request)
        if date_fin < date_debut:
            return Response(
                {'detail': 'date_fin doit être postérieure ou égale à date_debut.'}, status=400,
            )
        hotels = _resolve_hotels_accessibles(request)
        return Response(
            services.occupation_et_ca_par_hotel(hotels=hotels, date_debut=date_debut, date_fin=date_fin)
        )
