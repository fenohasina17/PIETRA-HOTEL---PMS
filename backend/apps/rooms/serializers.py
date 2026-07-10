from rest_framework import serializers

from .models import Room, RoomStateLog, RoomType


class RoomTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = RoomType
        fields = [
            'id', 'hotel', 'code', 'nom', 'capacite_adulte', 'capacite_enfant', 'description',
            'prix_nuit',
        ]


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
