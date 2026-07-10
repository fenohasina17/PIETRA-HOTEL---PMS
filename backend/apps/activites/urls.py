from rest_framework.routers import DefaultRouter

from .views import CreneauReservationViewSet, PrestationViewSet, RessourceViewSet

router = DefaultRouter()
router.register('prestations', PrestationViewSet, basename='prestation')
router.register('ressources', RessourceViewSet, basename='ressource')
router.register('creneaux', CreneauReservationViewSet, basename='creneau-reservation')

urlpatterns = router.urls
