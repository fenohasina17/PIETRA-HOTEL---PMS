from rest_framework import viewsets
from rest_framework.views import APIView
from rest_framework.response import Response

from .models import Hotel, HotelFeature
from .permissions import BackOfficeOnly
from .serializers import HotelFeatureSerializer, HotelSerializer, UserSerializer
from .viewsets import HotelFilterMixin, HotelScopedViewSet


class HotelViewSet(viewsets.ReadOnlyModelViewSet):
    """Hôtels du groupe — sert notamment à peupler le sélecteur d'hôtel côté frontend."""

    serializer_class = HotelSerializer

    def get_queryset(self):
        user = self.request.user
        qs = Hotel.objects.all()
        if user.hotel_id:
            return qs.filter(id=user.hotel_id)
        return qs


class HotelFeatureViewSet(HotelFilterMixin, HotelScopedViewSet):
    queryset = HotelFeature.objects.select_related('hotel').all()
    serializer_class = HotelFeatureSerializer
    permission_classes = [BackOfficeOnly]


class MeView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)
