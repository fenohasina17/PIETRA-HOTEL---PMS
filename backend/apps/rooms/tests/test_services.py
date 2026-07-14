from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.core.models import Hotel
from apps.housekeeping.models import HousekeepingTask
from apps.rooms.models import Room, RoomType, Saison
from apps.rooms.services import (
    RoomTransitionError,
    TarificationError,
    check_in,
    check_out,
    create_saison,
    get_prix_nuit,
    inspect,
    set_tarif_saisonnier,
    supprimer_tarif_saisonnier,
)

pytestmark = pytest.mark.django_db

TODAY = timezone.localdate()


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


def test_get_prix_nuit_falls_back_to_room_type_price_without_saison(room_type):
    assert get_prix_nuit(room_type, TODAY) == room_type.prix_nuit


def test_get_prix_nuit_uses_seasonal_override_within_range(hotel, room_type):
    saison = create_saison(
        hotel=hotel, nom='Haute saison', date_debut=TODAY, date_fin=TODAY + timedelta(days=30),
    )
    set_tarif_saisonnier(saison, room_type, Decimal('200000'))

    assert get_prix_nuit(room_type, TODAY) == Decimal('200000')
    assert get_prix_nuit(room_type, TODAY + timedelta(days=31)) == room_type.prix_nuit


def test_set_tarif_saisonnier_accepts_raw_string_amount(hotel, room_type):
    # Même leçon que pour add_folio_line : une valeur brute venant de request.data doit être
    # coercée en Decimal avant d'être stockée/comparée.
    saison = create_saison(hotel=hotel, nom='Basse saison', date_debut=TODAY, date_fin=TODAY)
    set_tarif_saisonnier(saison, room_type, '85000')
    assert get_prix_nuit(room_type, TODAY) == Decimal('85000')


def test_create_saison_refuses_overlap_for_same_hotel(hotel):
    create_saison(hotel=hotel, nom='Saison A', date_debut=TODAY, date_fin=TODAY + timedelta(days=10))
    with pytest.raises(TarificationError):
        create_saison(
            hotel=hotel, nom='Saison B', date_debut=TODAY + timedelta(days=5),
            date_fin=TODAY + timedelta(days=15),
        )


def test_create_saison_allows_non_overlapping_ranges_and_other_hotels(hotel):
    create_saison(hotel=hotel, nom='Saison A', date_debut=TODAY, date_fin=TODAY + timedelta(days=10))
    # Pas de chevauchement : nuit d'après.
    create_saison(
        hotel=hotel, nom='Saison B', date_debut=TODAY + timedelta(days=11),
        date_fin=TODAY + timedelta(days=20),
    )
    # Même dates mais un autre hôtel : pas un chevauchement.
    autre_hotel = Hotel.objects.create(code=Hotel.Code.MAJUNGA, nom='Majunga', ville='Majunga')
    create_saison(hotel=autre_hotel, nom='Saison A', date_debut=TODAY, date_fin=TODAY + timedelta(days=10))
    assert Saison.objects.count() == 3


def test_create_saison_refuses_end_before_start(hotel):
    with pytest.raises(TarificationError):
        create_saison(hotel=hotel, nom='Invalide', date_debut=TODAY, date_fin=TODAY - timedelta(days=1))


def test_set_tarif_saisonnier_refuses_room_type_from_other_hotel(hotel, room_type):
    autre_hotel = Hotel.objects.create(code=Hotel.Code.MAJUNGA, nom='Majunga', ville='Majunga')
    autre_room_type = RoomType.objects.create(hotel=autre_hotel, code='STD', nom='Standard')
    saison = create_saison(hotel=hotel, nom='Haute saison', date_debut=TODAY, date_fin=TODAY)
    with pytest.raises(TarificationError):
        set_tarif_saisonnier(saison, autre_room_type, Decimal('100000'))


def test_supprimer_tarif_saisonnier_falls_back_to_base_price(hotel, room_type):
    saison = create_saison(hotel=hotel, nom='Haute saison', date_debut=TODAY, date_fin=TODAY)
    tarif = set_tarif_saisonnier(saison, room_type, Decimal('200000'))
    supprimer_tarif_saisonnier(tarif)
    assert get_prix_nuit(room_type, TODAY) == room_type.prix_nuit


def test_create_saison_action_via_api(hotel, admin_user):
    # Test au niveau vue (leçon des Lots 6/7) : create() est surchargé pour passer par le
    # service create_saison(), pas juste par le ModelViewSet par défaut. La tarification est
    # une action back-office (Lot 12) — reception_user n'y a plus accès, on authentifie donc
    # avec admin_user pour tester la logique métier, pas les permissions (couvertes ailleurs).
    client = APIClient()
    client.force_authenticate(user=admin_user)
    response = client.post(
        '/api/rooms/saisons/',
        {'hotel': hotel.id, 'nom': 'Haute saison', 'date_debut': str(TODAY), 'date_fin': str(TODAY)},
        format='json',
    )
    assert response.status_code == 201
    assert response.data['nom'] == 'Haute saison'
    assert response.data['tarifs'] == []


def test_definir_tarif_action_via_api_reflete_le_nouveau_tarif(hotel, room_type, admin_user):
    # SaisonViewSet.queryset fait un prefetch_related('tarifs__room_type') : sans le
    # refresh_from_db() dans la vue, la réponse renverrait les tarifs mis en cache *avant*
    # l'appel (donc vide), comme pour le bug corrigé au Lot 7 sur CommandeViewSet.
    # admin_user (pas reception_user) : la tarification est back-office depuis le Lot 12.
    saison = create_saison(hotel=hotel, nom='Haute saison', date_debut=TODAY, date_fin=TODAY)
    client = APIClient()
    client.force_authenticate(user=admin_user)

    response = client.post(
        f'/api/rooms/saisons/{saison.id}/definir-tarif/',
        {'room_type': room_type.id, 'prix_nuit': '200000'},
        format='json',
    )

    assert response.status_code == 200
    assert len(response.data['tarifs']) == 1
    assert Decimal(response.data['tarifs'][0]['prix_nuit']) == Decimal('200000')


def test_saison_create_refused_for_reception(hotel, reception_user):
    client = APIClient()
    client.force_authenticate(user=reception_user)
    response = client.post(
        '/api/rooms/saisons/',
        {'hotel': hotel.id, 'nom': 'Haute saison', 'date_debut': str(TODAY), 'date_fin': str(TODAY)},
        format='json',
    )
    assert response.status_code == 403


def test_room_type_create_refused_for_gouvernante(hotel, gouvernante_user):
    client = APIClient()
    client.force_authenticate(user=gouvernante_user)
    response = client.post(
        '/api/rooms/room-types/',
        {'hotel': hotel.id, 'code': 'DLX', 'nom': 'Deluxe', 'prix_nuit': 150000},
        format='json',
    )
    assert response.status_code == 403


def test_room_type_create_allowed_for_admin(hotel, admin_user):
    client = APIClient()
    client.force_authenticate(user=admin_user)
    response = client.post(
        '/api/rooms/room-types/',
        {'hotel': hotel.id, 'code': 'DLX', 'nom': 'Deluxe', 'prix_nuit': 150000},
        format='json',
    )
    assert response.status_code == 201


def test_room_check_in_action_allowed_for_reception(room, reception_user):
    client = APIClient()
    client.force_authenticate(user=reception_user)
    response = client.post(f'/api/rooms/rooms/{room.id}/check-in/', {}, format='json')
    assert response.status_code == 200


def test_room_check_in_action_refused_for_gouvernante(room, gouvernante_user):
    client = APIClient()
    client.force_authenticate(user=gouvernante_user)
    response = client.post(f'/api/rooms/rooms/{room.id}/check-in/', {}, format='json')
    assert response.status_code == 403


def test_room_inspect_action_allowed_for_gouvernante(room, gouvernante_user):
    client = APIClient()
    client.force_authenticate(user=gouvernante_user)
    response = client.post(f'/api/rooms/rooms/{room.id}/inspect/', {'approved': True}, format='json')
    assert response.status_code == 200


def test_room_inspect_action_refused_for_reception(room, reception_user):
    client = APIClient()
    client.force_authenticate(user=reception_user)
    response = client.post(f'/api/rooms/rooms/{room.id}/inspect/', {'approved': True}, format='json')
    assert response.status_code == 403
