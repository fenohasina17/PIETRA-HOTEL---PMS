from django.contrib import admin

from .models import Article, MouvementStock


class MouvementStockInline(admin.TabularInline):
    model = MouvementStock
    extra = 0
    readonly_fields = ['date']


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ('nom', 'hotel', 'code', 'categorie', 'prix_vente', 'stock_actuel')
    list_filter = ('hotel', 'categorie')
    search_fields = ('nom', 'code')
    inlines = [MouvementStockInline]


@admin.register(MouvementStock)
class MouvementStockAdmin(admin.ModelAdmin):
    list_display = ('article', 'type', 'quantite', 'date', 'cree_par')
    list_filter = ('type', 'article__hotel')
    date_hierarchy = 'date'
