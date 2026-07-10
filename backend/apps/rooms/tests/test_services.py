import pytest

from apps.housekeeping.models import HousekeepingTask
from apps.rooms.models import Room
from apps.rooms.services import RoomTransitionError, check_in, check_out, inspect

pytestmark = pytest.mark.django_db


def test_check_in_succeeds_when_room_clean_and_in_service(room, reception_user):
    check_in(room, reception_user)
    room.refresh_from_db()
    assert room.occupation == Room.Occupation.OCCUPE


def test_check_in_refused_when_room_dirty(room, reception_user):
    room.proprete = Room.Proprete.SALE
    room.save()
    with pytest.raises(RoomTransitionError):
        check_in(room, reception_user)


def test_check_in_refused_when_room_oos(room, reception_user):
    room.disponibilite = Room.Disponibilite.OOS
    room.save()
    with pytest.raises(RoomTransitionError):
        check_in(room, reception_user)


def test_check_out_marks_room_dirty_and_creates_blanc_task(room, reception_user):
    check_in(room, reception_user)
    check_out(room, reception_user)
    room.refresh_from_db()
    assert room.occupation == Room.Occupation.VACANT
    assert room.proprete == Room.Proprete.SALE
    task = HousekeepingTask.objects.get(room=room)
    assert task.type == HousekeepingTask.Type.BLANC
    assert task.duree_estimee_min == 45


def test_check_out_refused_when_room_already_vacant(room, reception_user):
    with pytest.raises(RoomTransitionError):
        check_out(room, reception_user)


def test_inspect_marks_room_inspected_when_approved(room, reception_user):
    inspect(room, reception_user, approved=True)
    room.refresh_from_db()
    assert room.proprete == Room.Proprete.INSPECTEE
    assert room.derniere_inspection_at is not None


def test_inspect_sends_room_back_to_dirty_when_rejected(room, reception_user):
    inspect(room, reception_user, approved=False)
    room.refresh_from_db()
    assert room.proprete == Room.Proprete.SALE


def test_assign_and_validate_cleaning_cycle(room, reception_user):
    check_in(room, reception_user)
    check_out(room, reception_user)
    task = HousekeepingTask.objects.get(room=room)

    from apps.housekeeping.services import assign, validate

    assign(task, reception_user, reception_user)
    room.refresh_from_db()
    assert room.proprete == Room.Proprete.EN_COURS

    validate(task, reception_user)
    room.refresh_from_db()
    assert room.proprete == Room.Proprete.PROPRE
    task.refresh_from_db()
    assert task.statut == HousekeepingTask.Statut.TERMINEE
