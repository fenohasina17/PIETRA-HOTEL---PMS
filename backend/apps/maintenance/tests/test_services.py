import pytest

from apps.housekeeping.models import HousekeepingTask
from apps.maintenance.models import MaintenanceTicket
from apps.maintenance.services import close_ticket, open_ticket
from apps.rooms.models import Room
from apps.rooms.services import RoomTransitionError, check_in

pytestmark = pytest.mark.django_db


def test_open_blocking_ticket_sets_room_oos_and_blocks_checkin(room, reception_user):
    open_ticket(
        hotel=room.hotel,
        declare_par=reception_user,
        categorie=MaintenanceTicket.Categorie.CLIM,
        room=room,
        bloque_vente=True,
    )
    room.refresh_from_db()
    assert room.disponibilite == Room.Disponibilite.OOS

    with pytest.raises(RoomTransitionError):
        check_in(room, reception_user)


def test_open_non_blocking_ticket_leaves_room_sellable(room, reception_user):
    open_ticket(
        hotel=room.hotel,
        declare_par=reception_user,
        categorie=MaintenanceTicket.Categorie.MOBILIER,
        room=room,
        bloque_vente=False,
    )
    room.refresh_from_db()
    assert room.disponibilite == Room.Disponibilite.EN_SERVICE


def test_close_ticket_reopens_room_and_creates_refresh_task(room, reception_user):
    ticket = open_ticket(
        hotel=room.hotel,
        declare_par=reception_user,
        categorie=MaintenanceTicket.Categorie.CLIM,
        room=room,
        bloque_vente=True,
    )
    close_ticket(ticket, reception_user)
    room.refresh_from_db()
    assert room.disponibilite == Room.Disponibilite.EN_SERVICE
    assert room.proprete == Room.Proprete.SALE
    assert HousekeepingTask.objects.filter(room=room, type=HousekeepingTask.Type.REFRESH).exists()

    ticket.refresh_from_db()
    assert ticket.statut == MaintenanceTicket.Statut.CLOS
    assert ticket.resolu_at is not None


def test_close_ticket_twice_raises(room, reception_user):
    ticket = open_ticket(
        hotel=room.hotel,
        declare_par=reception_user,
        categorie=MaintenanceTicket.Categorie.CLIM,
        room=room,
        bloque_vente=True,
    )
    close_ticket(ticket, reception_user)
    with pytest.raises(ValueError):
        close_ticket(ticket, reception_user)
