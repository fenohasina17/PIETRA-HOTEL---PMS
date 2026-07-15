from rest_framework import serializers

from apps.clients.models import Client

from .models import Folio, LigneFolio, Paiement, Reservation, Sejour, SessionCaisse


class ReservationSerializer(serializers.ModelSerializer):
    nb_nuits = serializers.IntegerField(read_only=True)
    client = serializers.PrimaryKeyRelatedField(
        queryset=Client.objects.all(), required=False, allow_null=True,
    )
    client_vip = serializers.SerializerMethodField()

    class Meta:
        model = Reservation
        fields = [
            'id', 'hotel', 'room_type', 'room', 'date_arrivee', 'date_depart', 'nb_adultes',
            'nb_enfants', 'statut', 'client_nom', 'client_telephone', 'client_email', 'client',
            'client_vip', 'source', 'prix_nuit_applique', 'notes', 'nb_nuits', 'created_at',
        ]
        # statut ne change que via les actions cancel/check-in ; le prix est figé à la création.
        read_only_fields = ['statut', 'prix_nuit_applique', 'created_at']

    def get_client_vip(self, obj):
        return obj.client.vip if obj.client_id else None


class SejourSerializer(serializers.ModelSerializer):
    client = serializers.PrimaryKeyRelatedField(
        queryset=Client.objects.all(), required=False, allow_null=True,
    )
    client_vip = serializers.SerializerMethodField()

    class Meta:
        model = Sejour
        fields = [
            'id', 'hotel', 'reservation', 'room', 'date_arrivee_reelle', 'date_depart_prevue',
            'date_depart_reelle', 'nb_adultes', 'nb_enfants', 'client_nom', 'client', 'client_vip',
            'statut', 'notes',
        ]
        read_only_fields = ['statut', 'date_arrivee_reelle', 'date_depart_reelle']

    def get_client_vip(self, obj):
        return obj.client.vip if obj.client_id else None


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
        fields = [
            'id', 'folio', 'montant', 'mode_paiement', 'session_caisse', 'cree_par', 'date', 'notes',
        ]
        # session_caisse est déduite de la session ouverte du caissier par add_payment.
        read_only_fields = ['session_caisse', 'cree_par', 'date']


class SessionCaisseSerializer(serializers.ModelSerializer):
    total_par_mode = serializers.DictField(child=serializers.DecimalField(max_digits=10, decimal_places=2), read_only=True)
    total_encaisse = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    ecart = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True, allow_null=True)

    class Meta:
        model = SessionCaisse
        fields = [
            'id', 'hotel', 'caissier', 'statut', 'fond_ouverture', 'ouverte_at',
            'fond_cloture_declare', 'cloturee_at', 'notes',
            'total_par_mode', 'total_encaisse', 'ecart',
        ]
        # caissier est toujours l'utilisateur connecté (jamais fourni par le client) ; statut/
        # fond_cloture_declare/cloturee_at ne changent que via l'action close.
        read_only_fields = ['caissier', 'statut', 'ouverte_at', 'fond_cloture_declare', 'cloturee_at']


class FolioSerializer(serializers.ModelSerializer):
    lignes = LigneFolioSerializer(many=True, read_only=True)
    paiements = PaiementSerializer(many=True, read_only=True)
    total_lignes = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    total_paiements = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    solde = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    client = serializers.PrimaryKeyRelatedField(
        queryset=Client.objects.all(), required=False, allow_null=True,
    )

    class Meta:
        model = Folio
        fields = [
            'id', 'sejour', 'client_nom', 'client', 'hotel', 'statut', 'ouvert_at', 'cloture_at',
            'lignes', 'paiements', 'total_lignes', 'total_paiements', 'solde',
        ]
        read_only_fields = ['statut', 'ouvert_at', 'cloture_at']
