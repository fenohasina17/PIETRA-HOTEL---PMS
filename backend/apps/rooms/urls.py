from rest_framework.routers import DefaultRouter

from .views import RoomStateLogViewSet, RoomTypeViewSet, RoomViewSet, SaisonViewSet

router = DefaultRouter()
router.register('room-types', RoomTypeViewSet, basename='room-type')
router.register('rooms', RoomViewSet, basename='room')
router.register('room-state-logs', RoomStateLogViewSet, basename='room-state-log')
router.register('saisons', SaisonViewSet, basename='saison')

urlpatterns = router.urls
