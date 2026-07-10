from django.contrib import admin

from .models import CreneauReservation, Prestation, Ressource


@admin.register(Ressource)
class RessourceAdmin(admin.ModelAdmin):
    list_display = ('nom', 'hotel', 'type', 'capacite')
    list_filter = ('hotel', 'type')


@admin.register(Prestation)
class PrestationAdmin(admin.ModelAdmin):
    list_display = ('nom', 'hotel', 'type', 'prix', 'duree_minutes', 'necessite_creneau')
    list_filter = ('hotel', 'type', 'necessite_creneau')


@admin.register(CreneauReservation)
class CreneauReservationAdmin(admin.ModelAdmin):
    list_display = ('ressource', 'prestation', 'folio', 'debut', 'fin', 'statut')
    list_filter = ('hotel', 'statut', 'ressource')
    date_hierarchy = 'debut'
