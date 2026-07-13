from django.contrib import admin

from .models import Commande, LigneCommande, Plat


class LigneCommandeInline(admin.TabularInline):
    model = LigneCommande
    extra = 0


@admin.register(Plat)
class PlatAdmin(admin.ModelAdmin):
    list_display = ('nom', 'hotel', 'categorie', 'prix')
    list_filter = ('hotel', 'categorie')
    search_fields = ('nom',)


@admin.register(Commande)
class CommandeAdmin(admin.ModelAdmin):
    list_display = ('id', 'hotel', 'table', 'folio', 'statut', 'total', 'ouverte_at')
    list_filter = ('hotel', 'statut')
    inlines = [LigneCommandeInline]
