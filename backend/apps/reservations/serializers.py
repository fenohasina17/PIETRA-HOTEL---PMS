from rest_framework import serializers

from .models import Folio, LigneFolio, Paiement, Reservation, Sejour


class ReservationSerializer(serializers.ModelSerializer):
    nb_nuits = serializers.IntegerField(read_only=True)

    class Meta:
        model = Reservation
        fields = [
            'id', 'hotel', 'room_type', 'room', 'date_arrivee', 'date_depart', 'nb_adultes',
            'nb_enfants', 'statut', 'client_nom', 'client_telephone', 'client_email', 'source',
            'prix_nuit_applique', 'notes', 'nb_nuits', 'created_at',
        ]
        # statut ne change que via les actions cancel/check-in ; le prix est figé à la création.
        read_only_fields = ['statut', 'prix_nuit_applique', 'created_at']


class SejourSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sejour
        fields = [
            'id', 'hotel', 'reservation', 'room', 'date_arrivee_reelle', 'date_depart_prevue',
            'date_depart_reelle', 'nb_adultes', 'nb_enfants', 'client_nom', 'statut', 'notes',
        ]
        read_only_fields = ['statut', 'date_arrivee_reelle', 'date_depart_reelle']


class LigneFolioSerializer(serializers.ModelSerializer):
    montant_total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = LigneFolio
        fields = [
            'id', 'folio', 'type', 'libelle', 'quantite', 'montant_unitaire', 'date', 'cree_par',
            'montant_total',
        ]
        read_only_fields = ['date', 'cree_par']


class PaiementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Paiement
        fields = ['id', 'folio', 'montant', 'mode_paiement', 'cree_par', 'date', 'notes']
        read_only_fields = ['cree_par', 'date']


class FolioSerializer(serializers.ModelSerializer):
    lignes = LigneFolioSerializer(many=True, read_only=True)
    paiements = PaiementSerializer(many=True, read_only=True)
    total_lignes = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    total_paiements = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    solde = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = Folio
        fields = [
            'id', 'sejour', 'hotel', 'statut', 'ouvert_at', 'cloture_at',
            'lignes', 'paiements', 'total_lignes', 'total_paiements', 'solde',
        ]
        read_only_fields = ['statut', 'ouvert_at', 'cloture_at']
