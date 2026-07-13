from rest_framework import serializers

from .models import Commande, LigneCommande, Plat


class PlatSerializer(serializers.ModelSerializer):
    class Meta:
        model = Plat
        fields = ['id', 'hotel', 'categorie', 'nom', 'prix']


class LigneCommandeSerializer(serializers.ModelSerializer):
    montant_total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = LigneCommande
        fields = ['id', 'commande', 'plat', 'quantite', 'prix_unitaire', 'notes', 'montant_total']
        # prix_unitaire est figé au moment de l'ajout (snapshot du prix du plat).
        read_only_fields = ['prix_unitaire']


class CommandeSerializer(serializers.ModelSerializer):
    lignes = LigneCommandeSerializer(many=True, read_only=True)
    total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = Commande
        fields = [
            'id', 'hotel', 'folio', 'table', 'statut', 'ouverte_at', 'cloturee_at', 'notes',
            'lignes', 'total',
        ]
        read_only_fields = ['statut', 'ouverte_at', 'cloturee_at']
