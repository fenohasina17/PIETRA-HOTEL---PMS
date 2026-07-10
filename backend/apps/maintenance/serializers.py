from rest_framework import serializers

from .models import Intervention, MaintenanceTicket, PreventiveMaintenance


class MaintenanceTicketSerializer(serializers.ModelSerializer):
    class Meta:
        model = MaintenanceTicket
        fields = [
            'id', 'hotel', 'room', 'zone', 'categorie', 'priorite', 'statut',
            'declare_par', 'assigne_a', 'bloque_vente', 'description', 'cree_at', 'resolu_at',
        ]
        # declare_par est déduit de l'utilisateur connecté ; statut ne change que via l'action close
        # (apps.maintenance.services.close_ticket), qui répercute l'effet sur la chambre.
        read_only_fields = ['declare_par', 'statut', 'cree_at', 'resolu_at']


class InterventionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Intervention
        fields = [
            'id', 'ticket', 'technicien', 'date', 'duree_minutes', 'description', 'cout',
            'pieces_utilisees',
        ]


class PreventiveMaintenanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = PreventiveMaintenance
        fields = [
            'id', 'hotel', 'room', 'libelle_equipement', 'periodicite_jours', 'derniere_at',
            'prochaine_at',
        ]
