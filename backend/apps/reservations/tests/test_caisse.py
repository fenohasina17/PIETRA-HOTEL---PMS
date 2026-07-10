from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.reservations.models import SessionCaisse
from apps.reservations.services import (
    ReservationError,
    add_payment,
    check_in_walkin,
    close_session,
    open_session,
)

pytestmark = pytest.mark.django_db


def test_open_session_succeeds(hotel, reception_user):
    session = open_session(hotel=hotel, caissier=reception_user, fond_ouverture=Decimal('20000'))
    assert session.statut == SessionCaisse.Statut.OUVERTE
    assert session.fond_ouverture == Decimal('20000')


def test_open_session_refused_if_already_open(hotel, reception_user):
    open_session(hotel=hotel, caissier=reception_user)
    with pytest.raises(ReservationError):
        open_session(hotel=hotel, caissier=reception_user)


def test_close_session_refused_if_not_open(hotel, reception_user):
    session = open_session(hotel=hotel, caissier=reception_user)
    close_session(session, fond_cloture_declare=Decimal('20000'))
    with pytest.raises(ReservationError):
        close_session(session, fond_cloture_declare=Decimal('20000'))


def test_add_payment_attaches_to_open_session(hotel, room, reception_user):
    session = open_session(hotel=hotel, caissier=reception_user, fond_ouverture=Decimal('10000'))
    sejour = check_in_walkin(
        hotel=hotel, room=room, client_nom='Client',
        date_depart_prevue=timezone.localdate() + timedelta(days=1), user=reception_user,
    )
    paiement = add_payment(
        sejour.folio, montant=Decimal('30000'), mode_paiement='ESPECES', user=reception_user,
    )
    assert paiement.session_caisse_id == session.id


def test_close_session_computes_totals_and_ecart(hotel, room, reception_user):
    session = open_session(hotel=hotel, caissier=reception_user, fond_ouverture=Decimal('10000'))
    sejour = check_in_walkin(
        hotel=hotel, room=room, client_nom='Client',
        date_depart_prevue=timezone.localdate() + timedelta(days=1), user=reception_user,
    )
    add_payment(sejour.folio, montant=Decimal('30000'), mode_paiement='ESPECES', user=reception_user)
    add_payment(sejour.folio, montant=Decimal('15000'), mode_paiement='CARTE', user=reception_user)

    assert session.total_par_mode == {'ESPECES': Decimal('30000'), 'CARTE': Decimal('15000')}
    assert session.total_encaisse == Decimal('45000')
    assert session.ecart is None  # pas encore clôturée

    # fond attendu en espèces = 10000 (ouverture) + 30000 (espèces encaissées) = 40000
    close_session(session, fond_cloture_declare=Decimal('39500'))
    assert session.ecart == Decimal('-500')


def test_open_and_close_session_accept_raw_string_amounts(hotel, reception_user):
    # Reproduit ce que la vue reçoit réellement via request.data.get(...) (pas de passage par un
    # serializer DRF, donc pas de coercion automatique en Decimal) — a fait planter l'écart avant
    # correction (str - Decimal).
    session = open_session(hotel=hotel, caissier=reception_user, fond_ouverture='50000')
    assert session.fond_ouverture == Decimal('50000')

    close_session(session, fond_cloture_declare='50000')
    assert session.ecart == Decimal('0')
