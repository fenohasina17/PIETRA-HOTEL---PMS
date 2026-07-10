from rest_framework.routers import DefaultRouter

from .views import InterventionViewSet, MaintenanceTicketViewSet, PreventiveMaintenanceViewSet

router = DefaultRouter()
router.register('tickets', MaintenanceTicketViewSet, basename='maintenance-ticket')
router.register('interventions', InterventionViewSet, basename='intervention')
router.register('preventive', PreventiveMaintenanceViewSet, basename='preventive-maintenance')

urlpatterns = router.urls
