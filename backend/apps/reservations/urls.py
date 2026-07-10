from rest_framework.routers import DefaultRouter

from .views import FolioViewSet, ReservationViewSet, SejourViewSet, SessionCaisseViewSet

router = DefaultRouter()
router.register('reservations', ReservationViewSet, basename='reservation')
router.register('sejours', SejourViewSet, basename='sejour')
router.register('folios', FolioViewSet, basename='folio')
router.register('sessions-caisse', SessionCaisseViewSet, basename='session-caisse')

urlpatterns = router.urls
