from django.db.models import Q
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.permissions import ReceptionOperations
from apps.core.viewsets import HotelFilterMixin, HotelScopedViewSet
from apps.reservations.models import Reservation, Sejour
from apps.reservations.serializers import ReservationSerializer, SejourSerializer

from .models import Client
from .serializers import ClientSerializer


class ClientViewSet(HotelFilterMixin, HotelScopedViewSet):
    queryset = Client.objects.select_related('hotel').all()
    serializer_class = ClientSerializer
    permission_classes = [ReceptionOperations]

    def get_queryset(self):
        qs = super().get_queryset()
        search = self.request.query_params.get('search')
        if search:
            qs = qs.filter(
                Q(nom__icontains=search) | Q(telephone__icontains=search) | Q(email__icontains=search)
            )
        return qs

    @action(detail=True, methods=['get'])
    def historique(self, request, pk=None):
        client = self.get_object()
        return Response({
            'reservations': ReservationSerializer(
                Reservation.objects.filter(client=client), many=True,
            ).data,
            'sejours': SejourSerializer(
                Sejour.objects.filter(client=client), many=True,
            ).data,
        })
