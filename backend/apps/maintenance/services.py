from django.db import transaction
from django.utils import timezone

from apps.housekeeping.models import HousekeepingTask
from apps.housekeeping.services import create_task
from apps.rooms.models import Room, RoomStateLog
from apps.rooms.services import set_disponibilite, set_proprete

from .models import MaintenanceTicket


@transaction.atomic
def open_ticket(
    *, hotel, declare_par, categorie, room=None, zone='', priorite=None, bloque_vente=False,
    description='',
):
    ticket = MaintenanceTicket.objects.create(
        hotel=hotel,
        declare_par=declare_par,
        categorie=categorie,
        room=room,
        zone=zone,
        priorite=priorite or MaintenanceTicket.Priorite.NORMALE,
        bloque_vente=bloque_vente,
        description=description,
    )
    if bloque_vente and room is not None:
        set_disponibilite(
            room, Room.Disponibilite.OOS, declare_par,
            source=RoomStateLog.Source.TICKET_MAINTENANCE,
        )
    return ticket


@transaction.atomic
def close_ticket(ticket, user):
    if ticket.statut == MaintenanceTicket.Statut.CLOS:
        raise ValueError('Le ticket est déjà clos.')

    ticket.statut = MaintenanceTicket.Statut.CLOS
    ticket.resolu_at = timezone.now()
    ticket.save(update_fields=['statut', 'resolu_at'])

    if ticket.bloque_vente and ticket.room is not None:
        set_disponibilite(
            ticket.room, Room.Disponibilite.EN_SERVICE, user,
            source=RoomStateLog.Source.TICKET_MAINTENANCE,
        )
        # On renettoie toujours après des travaux, même si la chambre était déjà propre.
        set_proprete(
            ticket.room, Room.Proprete.SALE, user,
            source=RoomStateLog.Source.TICKET_MAINTENANCE,
        )
        create_task(ticket.room, HousekeepingTask.Type.REFRESH)

    return ticket
