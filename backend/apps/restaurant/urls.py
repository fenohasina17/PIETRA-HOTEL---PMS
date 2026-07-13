from rest_framework.routers import DefaultRouter

from .views import CommandeViewSet, PlatViewSet

router = DefaultRouter()
router.register('plats', PlatViewSet, basename='plat')
router.register('commandes', CommandeViewSet, basename='commande')

urlpatterns = router.urls
