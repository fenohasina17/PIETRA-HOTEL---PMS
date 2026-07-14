from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.permissions import MaintenanceManagement, MaintenanceTicketAccess
from apps.core.viewsets import HotelFilterMixin, HotelScopedViewSet

from . import services
from .models import Intervention, MaintenanceTicket, PreventiveMaintenance
from .serializers import (
    InterventionSerializer,
    MaintenanceTicketSerializer,
    PreventiveMaintenanceSerializer,
)


class MaintenanceTicketViewSet(HotelScopedViewSet):
    queryset = MaintenanceTicket.objects.select_related(
        'hotel', 'room', 'declare_par', 'assigne_a'
    ).all()
    serializer_class = MaintenanceTicketSerializer
    permission_classes = [MaintenanceTicketAccess]

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params
        for field in ('hotel', 'room', 'statut', 'categorie', 'priorite', 'bloque_vente'):
            value = params.get(field)
            if value:
                qs = qs.filter(**{field: value})
        return qs

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        ticket = services.open_ticket(
            hotel=data['hotel'],
            declare_par=request.user,
            categorie=data['categorie'],
            room=data.get('room'),
            zone=data.get('zone', ''),
            priorite=data.get('priorite'),
            bloque_vente=data.get('bloque_vente', False),
            description=data.get('description', ''),
        )
        output = self.get_serializer(ticket)
        headers = self.get_success_headers(output.data)
        return Response(output.data, status=status.HTTP_201_CREATED, headers=headers)

    @action(detail=True, methods=['post'])
    def close(self, request, pk=None):
        ticket = self.get_object()
        try:
            services.close_ticket(ticket, request.user)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(ticket).data)


class InterventionViewSet(viewsets.ModelViewSet):
    queryset = Intervention.objects.select_related('ticket', 'technicien').all()
    serializer_class = InterventionSerializer
    permission_classes = [MaintenanceManagement]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.hotel_id:
            qs = qs.filter(ticket__hotel_id=user.hotel_id)
        ticket_id = self.request.query_params.get('ticket')
        if ticket_id:
            qs = qs.filter(ticket_id=ticket_id)
        return qs


class PreventiveMaintenanceViewSet(HotelFilterMixin, HotelScopedViewSet):
    queryset = PreventiveMaintenance.objects.select_related('hotel', 'room').all()
    serializer_class = PreventiveMaintenanceSerializer
    permission_classes = [MaintenanceManagement]
