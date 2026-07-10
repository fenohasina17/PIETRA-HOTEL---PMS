from django.contrib import admin

from .models import Intervention, MaintenanceTicket, PreventiveMaintenance


class InterventionInline(admin.TabularInline):
    model = Intervention
    extra = 0


@admin.register(MaintenanceTicket)
class MaintenanceTicketAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'hotel', 'room', 'zone', 'categorie', 'priorite', 'statut', 'bloque_vente',
        'cree_at',
    )
    list_filter = ('hotel', 'categorie', 'priorite', 'statut', 'bloque_vente')
    search_fields = ('zone', 'description')
    date_hierarchy = 'cree_at'
    inlines = [InterventionInline]


@admin.register(PreventiveMaintenance)
class PreventiveMaintenanceAdmin(admin.ModelAdmin):
    list_display = (
        'libelle_equipement', 'hotel', 'room', 'periodicite_jours', 'derniere_at', 'prochaine_at',
    )
    list_filter = ('hotel',)
    date_hierarchy = 'prochaine_at'
