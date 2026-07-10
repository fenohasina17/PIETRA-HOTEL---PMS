from rest_framework.routers import DefaultRouter

from .views import ArticleViewSet, MouvementStockViewSet

router = DefaultRouter()
router.register('articles', ArticleViewSet, basename='article')
router.register('mouvements', MouvementStockViewSet, basename='mouvement-stock')

urlpatterns = router.urls
