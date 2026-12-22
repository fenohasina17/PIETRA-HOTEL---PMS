from rest_framework import serializers

from .models import Client


class ClientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Client
        fields = ['id', 'hotel', 'nom', 'telephone', 'email', 'preferences', 'vip', 'notes', 'cree_at']
        read_only_fields = ['cree_at']
