from django.contrib import admin
from django.urls import include, path

from apps.core.auth_views import LoginView, LogoutView, RefreshView
from apps.core.views import MeView

urlpatterns = [
    path('admin/', admin.site.urls),

    path('api/auth/login/', LoginView.as_view(), name='auth-login'),
    path('api/auth/refresh/', RefreshView.as_view(), name='auth-refresh'),
    path('api/auth/logout/', LogoutView.as_view(), name='auth-logout'),
    path('api/auth/me/', MeView.as_view(), name='auth-me'),

    path('api/core/', include('apps.core.urls')),
    path('api/rooms/', include('apps.rooms.urls')),
    path('api/housekeeping/', include('apps.housekeeping.urls')),
    path('api/maintenance/', include('apps.maintenance.urls')),
    path('api/clients/', include('apps.clients.urls')),
    path('api/reservations/', include('apps.reservations.urls')),
    path('api/boutique/', include('apps.boutique.urls')),
    path('api/activites/', include('apps.activites.urls')),
    path('api/restaurant/', include('apps.restaurant.urls')),
    path('api/reports/', include('apps.reports.urls')),
    path('api/assistance/', include('apps.assistance.urls')),
]
