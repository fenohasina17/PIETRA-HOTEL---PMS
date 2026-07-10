from rest_framework.routers import DefaultRouter

from .views import HotelFeatureViewSet, HotelViewSet

router = DefaultRouter()
router.register('hotels', HotelViewSet, basename='hotel')
router.register('hotel-features', HotelFeatureViewSet, basename='hotel-feature')

urlpatterns = router.urls
