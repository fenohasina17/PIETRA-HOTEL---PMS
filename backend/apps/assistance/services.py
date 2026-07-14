from django.utils import timezone

from apps.reservations.models import Sejour

from .models import AssistanceRequest


class AssistanceError(Exception):
    """Raised when a requested assistance-request transition violates a business rule."""


def create_request(sejour, *, description, user=None):
    if sejour.statut != Sejour.Statut.EN_COURS:
        raise AssistanceError('Ce séjour est terminé, impossible de créer une demande.')
    if not description.strip():
        raise AssistanceError('La description ne peut pas être vide.')
    return AssistanceRequest.objects.create(
        hotel=sejour.hotel, sejour=sejour, description=description, cree_par=user,
    )


def start_request(demande, user=None):
    if demande.statut != AssistanceRequest.Statut.A_FAIRE:
        raise AssistanceError(f'Cette demande est au statut {demande.get_statut_display()}, impossible de la démarrer.')
    demande.statut = AssistanceRequest.Statut.EN_COURS
    demande.debut_at = timezone.now()
    demande.save(update_fields=['statut', 'debut_at'])
    return demande


def complete_request(demande, user=None):
    if demande.statut != AssistanceRequest.Statut.EN_COURS:
        raise AssistanceError(f'Cette demande est au statut {demande.get_statut_display()}, impossible de la terminer.')
    demande.statut = AssistanceRequest.Statut.TERMINEE
    demande.fin_at = timezone.now()
    demande.save(update_fields=['statut', 'fin_at'])
    return demande
