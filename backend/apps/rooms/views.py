from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.viewsets import HotelFilterMixin, HotelScopedViewSet

from . import services
from .models import Room, RoomStateLog, RoomType
from .serializers import RoomSerializer, RoomStateLogSerializer, RoomTypeSerializer
from .services import RoomTransitionError


class RoomTypeViewSet(HotelFilterMixin, HotelScopedViewSet):
    queryset = RoomType.objects.select_related('hotel').all()
    serializer_class = RoomTypeSerializer


class RoomViewSet(HotelFilterMixin, HotelScopedViewSet):
    queryset = Room.objects.select_related('hotel', 'room_type').all()
    serializer_class = RoomSerializer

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
