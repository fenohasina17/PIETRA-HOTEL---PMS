from django.urls import path

from .views import ArriveesDepartsView, ChiffreAffairesView, DirectionView, OccupationView

urlpatterns = [
    path('occupation/', OccupationView.as_view(), name='report-occupation'),
    path('chiffre-affaires/', ChiffreAffairesView.as_view(), name='report-chiffre-affaires'),
    path('arrivees-departs/', ArriveesDepartsView.as_view(), name='report-arrivees-departs'),
    path('direction/', DirectionView.as_view(), name='report-direction'),
]
