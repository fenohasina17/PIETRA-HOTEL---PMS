import pytest

from apps.core.models import Hotel, Role
from apps.rooms.models import Room, RoomType


@pytest.fixture
def hotel(db):
    return Hotel.objects.create(
        code=Hotel.Code.ANALAKELY, nom='Analakely', ville='Antananarivo', categorie_etoiles=3
    )


@pytest.fixture
def room_type(hotel):
    return RoomType.objects.create(hotel=hotel, code='STD', nom='Standard', prix_nuit=100000)


@pytest.fixture
def room(hotel, room_type):
    return Room.objects.create(hotel=hotel, room_type=room_type, numero='101', etage='1')


@pytest.fixture
def reception_user(hotel, django_user_model):
    return django_user_model.objects.create_user(
        username='reception', password='pass1234', hotel=hotel, role=Role.RECEPTION
    )
