from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.permissions import BackOfficeOnly, ReceptionOperations
from apps.core.viewsets import HotelFilterMixin, HotelScopedViewSet
from apps.reservations.models import Folio
from apps.reservations.services import ReservationError

from . import services
from .models import Article, MouvementStock
from .serializers import ArticleSerializer, MouvementStockSerializer
from .services import BoutiqueError


class ArticleViewSet(HotelFilterMixin, HotelScopedViewSet):
    queryset = Article.objects.select_related('hotel').all()
    serializer_class = ArticleSerializer

    def get_permissions(self):
        if self.action == 'sell':
            return [ReceptionOperations()]
        # receive/adjust (corrections de stock) restent back-office : un impact
        # financier direct, pas une opération de guichet au quotidien.
        return [BackOfficeOnly()]

    def get_queryset(self):
        qs = super().get_queryset()
        categorie = self.request.query_params.get('categorie')
        if categorie:
            qs = qs.filter(categorie=categorie)
        return qs

    @action(detail=True, methods=['post'])
    def receive(self, request, pk=None):
        article = self.get_object()
        try:
            services.receive_stock(
                article, request.data.get('quantite'), request.user,
                notes=request.data.get('notes', ''),
            )
        except BoutiqueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(article).data)

    @action(detail=True, methods=['post'])
    def adjust(self, request, pk=None):
        article = self.get_object()
        try:
            services.adjust_stock(
                article, request.data.get('quantite_delta'), request.user,
                notes=request.data.get('notes', ''),
            )
        except BoutiqueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(article).data)

    @action(detail=True, methods=['post'])
    def sell(self, request, pk=None):
        article = self.get_object()
        folio = Folio.objects.filter(pk=request.data.get('folio')).first()
        if folio is None:
            return Response({'detail': 'Folio introuvable.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            services.sell_article(
                article, request.data.get('quantite'), folio, request.user,
                prix_unitaire=request.data.get('prix_unitaire'),
            )
        except (BoutiqueError, ReservationError) as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(article).data)


class MouvementStockViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = MouvementStock.objects.select_related('article', 'cree_par').all()
    serializer_class = MouvementStockSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.hotel_id:
            qs = qs.filter(article__hotel_id=user.hotel_id)
        article_id = self.request.query_params.get('article')
        if article_id:
            qs = qs.filter(article_id=article_id)
        return qs
