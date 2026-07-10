from rest_framework import serializers

from .models import Article, MouvementStock


class ArticleSerializer(serializers.ModelSerializer):
    stock_actuel = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = Article
        fields = [
            'id', 'hotel', 'code', 'nom', 'categorie', 'prix_vente', 'unite', 'seuil_alerte',
            'stock_actuel',
        ]


class MouvementStockSerializer(serializers.ModelSerializer):
    class Meta:
        model = MouvementStock
        fields = ['id', 'article', 'type', 'quantite', 'date', 'cree_par', 'notes', 'ligne_folio']
        read_only_fields = ['date', 'cree_par', 'ligne_folio']
