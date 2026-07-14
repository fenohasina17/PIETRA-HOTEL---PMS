from rest_framework import serializers

from .models import AssistanceRequest


class AssistanceRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = AssistanceRequest
        fields = [
            'id', 'hotel', 'sejour', 'description', 'statut', 'cree_par', 'cree_at',
            'debut_at', 'fin_at',
        ]
        read_only_fields = ['hotel', 'statut', 'cree_par', 'cree_at', 'debut_at', 'fin_at']
