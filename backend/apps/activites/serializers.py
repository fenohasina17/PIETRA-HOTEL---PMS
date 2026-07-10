from rest_framework import serializers

from .models import CreneauReservation, Prestation, Ressource


class RessourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ressource
        fields = ['id', 'hotel', 'nom', 'type', 'capacite']


class PrestationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Prestation
        fields = ['id', 'hotel', 'type', 'nom', 'prix', 'duree_minutes', 'necessite_creneau']


class CreneauReservationSerializer(serializers.ModelSerializer):
    class Meta:
        model = CreneauReservation
        fields = [
            'id', 'hotel', 'prestation', 'ressource', 'folio', 'debut', 'fin', 'statut',
            'ligne_folio', 'notes',
        ]
        # fin est calculée à partir de la durée de la prestation ; statut ne change que via
        # l'action annuler ; ligne_folio est déduite par reserver_creneau.
        read_only_fields = ['fin', 'statut', 'ligne_folio']
