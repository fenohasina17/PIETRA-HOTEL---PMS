from rest_framework.routers import DefaultRouter

from .views import FolioViewSet, ReservationViewSet, SejourViewSet

router = DefaultRouter()
router.register('reservations', ReservationViewSet, basename='reservation')
router.register('sejours', SejourViewSet, basename='sejour')
router.register('folios', FolioViewSet, basename='folio')

urlpatterns = router.urls
