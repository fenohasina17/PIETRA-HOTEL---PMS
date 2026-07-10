from rest_framework import serializers

from .models import HousekeepingTask


class HousekeepingTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = HousekeepingTask
        fields = [
            'id', 'room', 'date', 'type', 'assignee', 'statut', 'debut_at', 'fin_at',
            'duree_estimee_min', 'notes',
        ]
        # statut/debut_at/fin_at ne changent que via les actions assign/validate,
        # qui répercutent aussi l'état de propreté de la chambre (apps.rooms.services).
        read_only_fields = ['statut', 'debut_at', 'fin_at']
