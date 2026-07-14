from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.permissions import ReceptionOperations
from apps.core.viewsets import HotelFilterMixin, HotelScopedViewSet
from apps.reservations.models import Sejour

from . import services
from .models import AssistanceRequest
from .serializers import AssistanceRequestSerializer
from .services import AssistanceError


class AssistanceRequestViewSet(HotelFilterMixin, HotelScopedViewSet):
    queryset = AssistanceRequest.objects.select_related('hotel', 'sejour', 'cree_par').all()
    serializer_class = AssistanceRequestSerializer
    permission_classes = [ReceptionOperations]

    def get_queryset(self):
        qs = super().get_queryset()
        sejour_id = self.request.query_params.get('sejour')
        if sejour_id:
            qs = qs.filter(sejour_id=sejour_id)
        return qs

    def create(self, request, *args, **kwargs):
        sejour = Sejour.objects.filter(pk=request.data.get('sejour')).first()
        if sejour is None:
            return Response({'detail': 'Séjour introuvable.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            demande = services.create_request(
                sejour, description=request.data.get('description', ''), user=request.user,
            )
        except AssistanceError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        output = self.get_serializer(demande)
        headers = self.get_success_headers(output.data)
        return Response(output.data, status=status.HTTP_201_CREATED, headers=headers)

    @action(detail=True, methods=['post'])
    def start(self, request, pk=None):
        demande = self.get_object()
        try:
            services.start_request(demande, user=request.user)
        except AssistanceError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(demande).data)

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        demande = self.get_object()
        try:
            services.complete_request(demande, user=request.user)
        except AssistanceError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(demande).data)
