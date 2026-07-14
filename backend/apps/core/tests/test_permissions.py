import pytest
from django.contrib.auth.models import AnonymousUser
from rest_framework.test import APIRequestFactory

from apps.core.models import Role
from apps.core.permissions import role_permission

pytestmark = pytest.mark.django_db

factory = APIRequestFactory()


class _DummyView:
    """N'expose que ce que has_permission() lit sur une vue : .action (facultatif, absent
    sur les APIView simples comme apps.reports)."""

    action = None


def _has_permission(permission_class, user, *, method='GET', action=None):
    request = factory.generic(method, '/')
    request.user = user
    view = _DummyView()
    view.action = action
    return permission_class().has_permission(request, view)


def test_admin_bypasses_any_restriction(admin_user):
    permission_class = role_permission(allowed_roles=set())
    assert _has_permission(permission_class, admin_user, method='POST') is True


def test_direction_bypasses_any_restriction(direction_user):
    permission_class = role_permission(allowed_roles=set())
    assert _has_permission(permission_class, direction_user, method='POST') is True


def test_unauthenticated_user_always_rejected():
    permission_class = role_permission(allowed_roles={Role.RECEPTION})
    assert _has_permission(permission_class, AnonymousUser(), method='GET') is False


def test_safe_methods_open_by_default_for_any_authenticated_role(gouvernante_user):
    permission_class = role_permission(allowed_roles={Role.RECEPTION})
    assert _has_permission(permission_class, gouvernante_user, method='GET') is True


def test_safe_methods_locked_when_disabled(gouvernante_user):
    permission_class = role_permission(allowed_roles={Role.RECEPTION}, safe_methods_open=False)
    assert _has_permission(permission_class, gouvernante_user, method='GET') is False


def test_unsafe_method_rejected_for_role_outside_allowed(gouvernante_user):
    permission_class = role_permission(allowed_roles={Role.RECEPTION})
    assert _has_permission(permission_class, gouvernante_user, method='POST') is False


def test_unsafe_method_allowed_for_role_in_allowed(reception_user):
    permission_class = role_permission(allowed_roles={Role.RECEPTION})
    assert _has_permission(permission_class, reception_user, method='POST') is True


def test_exempt_actions_bypass_role_check_only_for_that_action(gouvernante_user):
    permission_class = role_permission(allowed_roles={Role.TECHNICIEN}, exempt_actions={'create'})
    assert _has_permission(permission_class, gouvernante_user, method='POST', action='create') is True
    assert _has_permission(permission_class, gouvernante_user, method='POST', action='close') is False
