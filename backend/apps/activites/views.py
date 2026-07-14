from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.permissions import BackOfficeOnly, ReceptionOperations
from apps.core.viewsets import HotelFilterMixin, HotelScopedViewSet
from apps.reservations.models import Folio

from . import services
from .models import CreneauReservation, Prestation, Ressource
from .serializers import CreneauReservationSerializer, PrestationSerializer, RessourceSerializer
from .services import ActiviteError


class RessourceViewSet(HotelFilterMixin, HotelScopedViewSet):
    queryset = Ressource.objects.select_related('hotel').all()
    serializer_class = RessourceSerializer
    permission_classes = [BackOfficeOnly]


class PrestationViewSet(HotelFilterMixin, HotelScopedViewSet):
    queryset = Prestation.objects.select_related('hotel').all()
    serializer_class = PrestationSerializer

    def get_permissions(self):
        if self.action == 'vendre':
            return [ReceptionOperations()]
        return [BackOfficeOnly()]

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params
        type_ = params.get('type')
        if type_:
            qs = qs.filter(type=type_)
        necessite_creneau = params.get('necessite_creneau')
        if necessite_creneau is not None:
            qs = qs.filter(necessite_creneau=necessite_creneau.lower() in ('true', '1'))
        return qs

    @action(detail=True, methods=['post'])
    def vendre(self, request, pk=None):
        prestation = self.get_object()
        folio = Folio.objects.filter(pk=request.data.get('folio')).first()
        if folio is None:
            return Response({'detail': 'Folio introuvable.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            services.vendre_prestation(
                prestation, folio, request.user, quantite=request.data.get('quantite', 1),
            )
        except ActiviteError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(prestation).data)


class CreneauReservationViewSet(HotelFilterMixin, HotelScopedViewSet):
    queryset = CreneauReservation.objects.select_related(
        'hotel', 'prestation', 'ressource', 'folio'
    ).all()
    serializer_class = CreneauReservationSerializer
    permission_classes = [ReceptionOperations]

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params
        for field in ('ressource', 'statut'):
            value = params.get(field)
            if value:
                qs = qs.filter(**{field: value})
        return qs

    def create(self, request, *args, **kwargs):
        prestation = Prestation.objects.filter(pk=request.data.get('prestation')).first()
        ressource = Ressource.objects.filter(pk=request.data.get('ressource')).first()
        folio = Folio.objects.filter(pk=request.data.get('folio')).first()
        if prestation is None or ressource is None or folio is None:
            return Response(
                {'detail': 'prestation, ressource et folio sont requis.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        debut = parse_datetime(request.data.get('debut') or '')
        if debut is None:
            return Response(
                {'detail': 'debut (ISO 8601) est requis.'}, status=status.HTTP_400_BAD_REQUEST,
            )
        if timezone.is_naive(debut):
            debut = timezone.make_aware(debut)
        try:
            creneau = services.reserver_creneau(
                prestation, ressource, folio, debut, request.user,
                duree_minutes=request.data.get('duree_minutes'),
            )
        except ActiviteError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        output = self.get_serializer(creneau)
        headers = self.get_success_headers(output.data)
        return Response(output.data, status=status.HTTP_201_CREATED, headers=headers)

    @action(detail=True, methods=['post'])
    def annuler(self, request, pk=None):
        creneau = self.get_object()
        try:
            services.annuler_creneau(creneau, request.user)
        except ActiviteError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(creneau).data)
