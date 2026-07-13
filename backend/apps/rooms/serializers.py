from rest_framework import serializers

from .models import Room, RoomStateLog, RoomType, Saison, TarifSaisonnier


class RoomTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = RoomType
        fields = [
            'id', 'hotel', 'code', 'nom', 'capacite_adulte', 'capacite_enfant', 'description',
            'prix_nuit',
        ]


class TarifSaisonnierSerializer(serializers.ModelSerializer):
    room_type_nom = serializers.CharField(source='room_type.nom', read_only=True)

    class Meta:
        model = TarifSaisonnier
        fields = ['id', 'saison', 'room_type', 'room_type_nom', 'prix_nuit']
        read_only_fields = ['saison']


class SaisonSerializer(serializers.ModelSerializer):
    tarifs = TarifSaisonnierSerializer(many=True, read_only=True)

    class Meta:
        model = Saison
        fields = ['id', 'hotel', 'nom', 'date_debut', 'date_fin', 'tarifs']
        # date_debut/date_fin ne se fixent qu'à la création (via SaisonViewSet.create(), qui
        # passe par le service create_saison() pour vérifier le non-chevauchement) ; les
        # changer après coup demande de supprimer/recréer la saison.
        read_only_fields = ['date_debut', 'date_fin']


class RoomSerializer(serializers.ModelSerializer):
    room_type_nom = serializers.CharField(source='room_type.nom', read_only=True)
    est_vendable = serializers.BooleanField(read_only=True)
    est_attribuable = serializers.BooleanField(read_only=True)

    class Meta:
        model = Room
        fields = [
            'id', 'hotel', 'room_type', 'room_type_nom', 'numero', 'etage',
            'occupation', 'proprete', 'disponibilite', 'derniere_inspection_at',
            'notes', 'est_vendable', 'est_attribuable',
        ]
        # occupation/proprete/disponibilite ne changent que via les actions dédiées
        # (check-in/out, inspect, ménage, tickets) qui passent par apps.rooms.services.
        read_only_fields = ['occupation', 'proprete', 'disponibilite', 'derniere_inspection_at']


class RoomStateLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = RoomStateLog
        fields = [
            'id', 'room', 'axe', 'ancienne_valeur', 'nouvelle_valeur', 'auteur', 'source',
            'horodatage',
        ]
        read_only_fields = fields
