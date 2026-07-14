from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.models import Hotel
from apps.core.permissions import BackOfficeOnly, ReceptionOperations
from apps.core.viewsets import HotelFilterMixin, HotelScopedViewSet
from apps.reservations.models import Folio

from . import services
from .models import Commande, LigneCommande, Plat
from .serializers import CommandeSerializer, PlatSerializer
from .services import RestaurantError


class PlatViewSet(HotelFilterMixin, HotelScopedViewSet):
    queryset = Plat.objects.select_related('hotel').all()
    serializer_class = PlatSerializer
    permission_classes = [BackOfficeOnly]

    def get_queryset(self):
        qs = super().get_queryset()
        categorie = self.request.query_params.get('categorie')
        if categorie:
            qs = qs.filter(categorie=categorie)
        return qs


class CommandeViewSet(HotelFilterMixin, HotelScopedViewSet):
    queryset = Commande.objects.select_related('hotel', 'folio').prefetch_related('lignes').all()
    serializer_class = CommandeSerializer
    permission_classes = [ReceptionOperations]

    def get_queryset(self):
        qs = super().get_queryset()
        statut = self.request.query_params.get('statut')
        if statut:
            qs = qs.filter(statut=statut)
        return qs

    def create(self, request, *args, **kwargs):
        hotel = Hotel.objects.filter(pk=request.data.get('hotel')).first()
        folio = Folio.objects.filter(pk=request.data.get('folio')).first()
        if hotel is None or folio is None:
            return Response(
                {'detail': 'hotel et folio sont requis.'}, status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            commande = services.ouvrir_commande(
                hotel=hotel, folio=folio, table=request.data.get('table', ''), user=request.user,
            )
        except RestaurantError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        output = self.get_serializer(commande)
        headers = self.get_success_headers(output.data)
        return Response(output.data, status=status.HTTP_201_CREATED, headers=headers)

    @action(detail=True, methods=['post'], url_path='ajouter-ligne')
    def ajouter_ligne(self, request, pk=None):
        commande = self.get_object()
        plat = Plat.objects.filter(pk=request.data.get('plat')).first()
        if plat is None:
            return Response({'detail': 'Plat introuvable.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            services.ajouter_ligne_commande(
                commande, plat, quantite=request.data.get('quantite', 1),
                notes=request.data.get('notes', ''),
            )
        except RestaurantError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        # self.get_object() vient d'une queryset avec prefetch_related('lignes') : sans ce
        # refresh, la ligne qu'on vient de créer n'apparaîtrait pas dans la réponse (le cache
        # de prefetch, lui, ne se rafraîchit pas tout seul).
        commande.refresh_from_db()
        return Response(self.get_serializer(commande).data)

    @action(detail=True, methods=['post'], url_path='retirer-ligne')
    def retirer_ligne(self, request, pk=None):
        commande = self.get_object()
        ligne = LigneCommande.objects.filter(
            pk=request.data.get('ligne_id'), commande=commande,
        ).first()
        if ligne is None:
            return Response({'detail': 'Ligne introuvable.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            services.retirer_ligne_commande(ligne)
        except RestaurantError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        commande.refresh_from_db()
        return Response(self.get_serializer(commande).data)

    @action(detail=True, methods=['post'])
    def cloturer(self, request, pk=None):
        commande = self.get_object()
        try:
            services.cloturer_commande(commande, user=request.user)
        except RestaurantError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        commande.refresh_from_db()
        return Response(self.get_serializer(commande).data)
