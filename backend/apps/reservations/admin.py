from django.contrib import admin

from .models import Folio, LigneFolio, Paiement, Reservation, Sejour, SessionCaisse


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = (
        'client_nom', 'hotel', 'room_type', 'date_arrivee', 'date_depart', 'statut', 'source',
    )
    list_filter = ('hotel', 'statut', 'source')
    search_fields = ('client_nom', 'client_telephone', 'client_email')
    date_hierarchy = 'date_arrivee'


class LigneFolioInline(admin.TabularInline):
    model = LigneFolio
    extra = 0


class PaiementInline(admin.TabularInline):
    model = Paiement
    extra = 0


@admin.register(Sejour)
class SejourAdmin(admin.ModelAdmin):
    list_display = (
        'client_nom', 'hotel', 'room', 'date_arrivee_reelle', 'date_depart_prevue', 'statut',
    )
    list_filter = ('hotel', 'statut')
    search_fields = ('client_nom',)


@admin.register(Folio)
class FolioAdmin(admin.ModelAdmin):
    list_display = ('id', 'sejour', 'hotel', 'statut', 'total_lignes', 'total_paiements', 'solde')
    list_filter = ('hotel', 'statut')
    inlines = [LigneFolioInline, PaiementInline]


@admin.register(SessionCaisse)
class SessionCaisseAdmin(admin.ModelAdmin):
    list_display = (
        'caissier', 'hotel', 'statut', 'fond_ouverture', 'total_encaisse', 'fond_cloture_declare',
        'ecart', 'ouverte_at',
    )
    list_filter = ('hotel', 'statut')
