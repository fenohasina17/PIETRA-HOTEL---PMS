from django.contrib import admin

from .models import Room, RoomStateLog, RoomType, Saison, TarifSaisonnier


@admin.register(RoomType)
class RoomTypeAdmin(admin.ModelAdmin):
    list_display = ('nom', 'hotel', 'code', 'capacite_adulte', 'capacite_enfant', 'prix_nuit')
    list_filter = ('hotel',)
    search_fields = ('nom', 'code')


class TarifSaisonnierInline(admin.TabularInline):
    model = TarifSaisonnier
    extra = 0


@admin.register(Saison)
class SaisonAdmin(admin.ModelAdmin):
    list_display = ('nom', 'hotel', 'date_debut', 'date_fin')
    list_filter = ('hotel',)
    search_fields = ('nom',)
    inlines = [TarifSaisonnierInline]


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = (
        'numero', 'hotel', 'room_type', 'etage', 'occupation', 'proprete', 'disponibilite',
    )
    list_filter = ('hotel', 'occupation', 'proprete', 'disponibilite')
    search_fields = ('numero',)


@admin.register(RoomStateLog)
class RoomStateLogAdmin(admin.ModelAdmin):
    list_display = ('room', 'axe', 'ancienne_valeur', 'nouvelle_valeur', 'source', 'horodatage')
    list_filter = ('axe', 'source')
    date_hierarchy = 'horodatage'
    readonly_fields = [f.name for f in RoomStateLog._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
