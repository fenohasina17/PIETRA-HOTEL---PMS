from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.maintenance.models import MaintenanceTicket, PreventiveMaintenance
from apps.maintenance.services import open_ticket


class Command(BaseCommand):
    help = (
        "Génère un ticket de maintenance pour chaque équipement dont l'échéance "
        "préventive (prochaine_at) est atteinte, et reprogramme l'échéance suivante. "
        "À lancer quotidiennement via cron."
    )

    def handle(self, *args, **options):
        today = timezone.localdate()
        due = PreventiveMaintenance.objects.filter(prochaine_at__lte=today)
        created = 0
        for pm in due:
            open_ticket(
                hotel=pm.hotel,
                declare_par=None,
                categorie=MaintenanceTicket.Categorie.AUTRE,
                room=pm.room,
                zone=pm.libelle_equipement,
                description=f'Maintenance préventive planifiée : {pm.libelle_equipement}',
            )
            pm.derniere_at = today
            pm.prochaine_at = today + timedelta(days=pm.periodicite_jours)
            pm.save(update_fields=['derniere_at', 'prochaine_at'])
            created += 1

        self.stdout.write(self.style.SUCCESS(f'{created} ticket(s) de maintenance préventive créé(s).'))
