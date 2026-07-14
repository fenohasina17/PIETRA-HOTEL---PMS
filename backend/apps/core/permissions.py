from rest_framework.permissions import SAFE_METHODS, BasePermission

from .models import Role

BACK_OFFICE_ROLES = {Role.ADMIN, Role.DIRECTION}


def role_permission(*, allowed_roles=(), safe_methods_open=True, exempt_actions=()):
    """Construit une classe de permission basée sur ``request.user.role``.

    Une factory plutôt qu'une classe paramétrable directement : DRF instancie
    ``permission_classes`` sans arguments (``get_permissions()`` fait
    ``[p() for p in self.permission_classes]``), donc la configuration doit être
    figée à la définition de la classe, pas passée à l'instanciation.

    ADMIN/DIRECTION passent toujours — c'est le bypass back-office standard sur
    lequel toutes les autres règles de rôle sont additives.

    ``safe_methods_open=True`` laisse GET/HEAD/OPTIONS ouverts à tout utilisateur
    authentifié (la lecture est ouverte par défaut, seules les mutations sont
    filtrées) ; passer ``False`` verrouille aussi la lecture (caisse, folios,
    rapports — ces données restent invisibles aux rôles non listés, même en
    consultation).

    ``exempt_actions`` dispense certaines actions du contrôle de rôle (ex: 'create'
    pour signaler un ticket de maintenance — n'importe qui peut repérer une panne,
    seul le technicien la referme).
    """
    allowed = {*allowed_roles}
    exempt = {*exempt_actions}

    class _RolePermission(BasePermission):
        def has_permission(self, request, view):
            user = request.user
            if not (user and user.is_authenticated):
                return False
            if user.role in BACK_OFFICE_ROLES:
                return True
            # getattr(..., None) : les APIView simples (apps.reports) n'ont pas
            # d'attribut `action` — exempt_actions n'a alors jamais d'effet, sans cas
            # particulier à écrire.
            if getattr(view, 'action', None) in exempt:
                return True
            if safe_methods_open and request.method in SAFE_METHODS:
                return True
            return user.role in allowed

    return _RolePermission


ReceptionOperations = role_permission(allowed_roles={Role.RECEPTION})
"""Réservations, séjours, ventes comptant, encaissements, commandes restaurant,
créneaux d'activités : le guichet. Lecture ouverte à tout le monde (le planning est
visible même par les rôles qui n'y touchent pas)."""

HousekeepingManagement = role_permission(allowed_roles={Role.GOUVERNANTE})
"""Supervision du ménage : assigner une tâche, valider un travail terminé. La femme
de chambre garde l'accès en lecture (elle voit ses tâches) mais pas ces mutations."""

MaintenanceManagement = role_permission(allowed_roles={Role.TECHNICIEN})
"""Journal de travail technique (interventions, maintenance préventive) : réservé au
technicien, aucune exemption de création ici (contrairement aux tickets)."""

MaintenanceTicketAccess = role_permission(
    allowed_roles={Role.TECHNICIEN}, exempt_actions={'create'},
)
"""Signaler un ticket est le travail de n'importe qui (réception, gouvernante...) ;
le clôturer (et le modifier/supprimer) reste réservé au technicien."""

BackOfficeOnly = role_permission(allowed_roles=set())
"""Catalogues et tarification (types de chambre, saisons/tarifs, articles, plats,
ressources, toggles de modules par hôtel) : configuration réservée à ADMIN/DIRECTION.
Lecture ouverte — les autres rôles doivent pouvoir parcourir ces catalogues pour
vendre, sans pouvoir les modifier."""

FinancialAccess = role_permission(allowed_roles={Role.RECEPTION}, safe_methods_open=False)
"""Sessions de caisse, folios, rapports : aucune visibilité, même en lecture, pour
la gouvernante/femme de chambre/technicien — ces données n'ont aucune utilité
métier pour ces rôles. Seule la réception (son propre travail de guichet) et
ADMIN/DIRECTION y accèdent."""
