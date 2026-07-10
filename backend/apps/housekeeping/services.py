from django.db import transaction
from django.utils import timezone

from apps.rooms.models import Room, RoomStateLog
from apps.rooms.services import RoomTransitionError, set_proprete

from .models import DUREE_ESTIMEE_PAR_DEFAUT, HousekeepingTask


def create_task(room, task_type, *, date=None, duree_estimee_min=None, notes=''):
    return HousekeepingTask.objects.create(
        room=room,
        date=date or timezone.localdate(),
        type=task_type,
        duree_estimee_min=duree_estimee_min or DUREE_ESTIMEE_PAR_DEFAUT[task_type],
        notes=notes,
    )


@transaction.atomic
def assign(task, assignee, user):
    if task.statut not in (HousekeepingTask.Statut.A_FAIRE, HousekeepingTask.Statut.EN_COURS):
        raise RoomTransitionError(
            f"Impossible d'assigner une tâche au statut {task.get_statut_display()}."
        )
    task.assignee = assignee
    task.statut = HousekeepingTask.Statut.EN_COURS
    task.debut_at = task.debut_at or timezone.now()
    task.save(update_fields=['assignee', 'statut', 'debut_at'])
    set_proprete(task.room, Room.Proprete.EN_COURS, user, source=RoomStateLog.Source.MENAGE)
    return task


@transaction.atomic
def validate(task, user):
    if task.statut != HousekeepingTask.Statut.EN_COURS:
        raise RoomTransitionError(
            "Seule une tâche en cours peut être validée."
        )
    task.statut = HousekeepingTask.Statut.TERMINEE
    task.fin_at = timezone.now()
    task.save(update_fields=['statut', 'fin_at'])
    set_proprete(task.room, Room.Proprete.PROPRE, user, source=RoomStateLog.Source.MENAGE)
    return task
