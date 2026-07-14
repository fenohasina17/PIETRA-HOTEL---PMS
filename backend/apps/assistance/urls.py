from rest_framework.routers import DefaultRouter

from .views import AssistanceRequestViewSet

router = DefaultRouter()
router.register('requests', AssistanceRequestViewSet, basename='assistance-request')

urlpatterns = router.urls
