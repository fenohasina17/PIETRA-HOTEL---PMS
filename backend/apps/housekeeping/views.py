from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.models import User
from apps.core.permissions import HousekeepingManagement
from apps.core.viewsets import HotelScopedViewSet
from apps.rooms.services import RoomTransitionError

from . import services
from .models import HousekeepingTask
from .serializers import HousekeepingTaskSerializer


class HousekeepingTaskViewSet(HotelScopedViewSet):
    queryset = HousekeepingTask.objects.select_related('room', 'assignee').all()
    serializer_class = HousekeepingTaskSerializer
    permission_classes = [HousekeepingManagement]

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params
        hotel_id = params.get('hotel')
        if hotel_id:
            qs = qs.filter(room__hotel_id=hotel_id)
        for field in ('room', 'statut', 'date', 'assignee'):
            value = params.get(field)
            if value:
                qs = qs.filter(**{field: value})
        return qs

    @action(detail=True, methods=['post'])
    def assign(self, request, pk=None):
        task = self.get_object()
        assignee_id = request.data.get('assignee')
        assignee = get_object_or_404(User, pk=assignee_id) if assignee_id else request.user
        try:
            services.assign(task, assignee, request.user)
        except RoomTransitionError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(task).data)

    @action(detail=True, methods=['post'], url_path='validate')
    def validate_task(self, request, pk=None):
        task = self.get_object()
        try:
            services.validate(task, request.user)
        except RoomTransitionError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(task).data)
