from django.utils.dateparse import parse_date
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.models import Hotel
from apps.core.permissions import BackOfficeOnly, HousekeepingManagement, ReceptionOperations
from apps.core.viewsets import HotelFilterMixin, HotelScopedViewSet

from . import services
from .models import Room, RoomStateLog, RoomType, Saison, TarifSaisonnier
from .serializers import (
    RoomSerializer,
    RoomStateLogSerializer,
    RoomTypeSerializer,
    SaisonSerializer,
)
from .services import RoomTransitionError, TarificationError


class RoomTypeViewSet(HotelFilterMixin, HotelScopedViewSet):
    queryset = RoomType.objects.select_related('hotel').all()
    serializer_class = RoomTypeSerializer
    permission_classes = [BackOfficeOnly]


class RoomViewSet(HotelFilterMixin, HotelScopedViewSet):
    queryset = Room.objects.select_related('hotel', 'room_type').all()
    serializer_class = RoomSerializer

    def get_permissions(self):
        if self.action in ('check_in', 'check_out'):
            return [ReceptionOperations()]
        if self.action == 'inspect':
            return [HousekeepingManagement()]
        # CRUD de l'inventaire de chambres (create/update/destroy) : configuration
        # back-office, pas une action de guichet ou de ménage.
        return [BackOfficeOnly()]

    @action(detail=True, methods=['post'], url_path='check-in')
    def check_in(self, request, pk=None):
        room = self.get_object()
        try:
            services.check_in(room, request.user)
        except RoomTransitionError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(room).data)

    @action(detail=True, methods=['post'], url_path='check-out')
    def check_out(self, request, pk=None):
        room = self.get_object()
        try:
            services.check_out(room, request.user)
        except RoomTransitionError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(room).data)

    @action(detail=True, methods=['post'])
    def inspect(self, request, pk=None):
        room = self.get_object()
        approved = bool(request.data.get('approved', True))
        services.inspect(room, request.user, approved=approved)
        return Response(self.get_serializer(room).data)


class SaisonViewSet(HotelFilterMixin, HotelScopedViewSet):
    queryset = Saison.objects.select_related('hotel').prefetch_related('tarifs__room_type').all()
    serializer_class = SaisonSerializer
    permission_classes = [BackOfficeOnly]

    def create(self, request, *args, **kwargs):
        hotel = Hotel.objects.filter(pk=request.data.get('hotel')).first()
        date_debut = parse_date(str(request.data.get('date_debut', '')))
        date_fin = parse_date(str(request.data.get('date_fin', '')))
        if hotel is None or date_debut is None or date_fin is None:
            return Response(
                {'detail': 'hotel, date_debut et date_fin (AAAA-MM-JJ) sont requis.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            saison = services.create_saison(
                hotel=hotel, nom=request.data.get('nom', ''), date_debut=date_debut,
                date_fin=date_fin,
            )
        except TarificationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        output = self.get_serializer(saison)
        headers = self.get_success_headers(output.data)
        return Response(output.data, status=status.HTTP_201_CREATED, headers=headers)

    @action(detail=True, methods=['post'], url_path='definir-tarif')
    def definir_tarif(self, request, pk=None):
        saison = self.get_object()
        room_type = RoomType.objects.filter(pk=request.data.get('room_type')).first()
        if room_type is None:
            return Response(
                {'detail': 'Type de chambre introuvable.'}, status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            services.set_tarif_saisonnier(saison, room_type, request.data.get('prix_nuit'))
        except TarificationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        # Queryset avec prefetch_related('tarifs__room_type') : sans ce refresh, le tarif qu'on
        # vient de créer/modifier n'apparaîtrait pas dans la réponse (cf. le bug du Lot 7).
        saison.refresh_from_db()
        return Response(self.get_serializer(saison).data)

    @action(detail=True, methods=['post'], url_path='supprimer-tarif')
    def supprimer_tarif(self, request, pk=None):
        saison = self.get_object()
        tarif = TarifSaisonnier.objects.filter(
            pk=request.data.get('tarif_id'), saison=saison,
        ).first()
        if tarif is None:
            return Response({'detail': 'Tarif introuvable.'}, status=status.HTTP_400_BAD_REQUEST)
        services.supprimer_tarif_saisonnier(tarif)
        saison.refresh_from_db()
        return Response(self.get_serializer(saison).data)


class RoomStateLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = RoomStateLog.objects.select_related('room', 'auteur').all()
    serializer_class = RoomStateLogSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.hotel_id:
            qs = qs.filter(room__hotel_id=user.hotel_id)
        room_id = self.request.query_params.get('room')
        if room_id:
            qs = qs.filter(room_id=room_id)
        return qs
