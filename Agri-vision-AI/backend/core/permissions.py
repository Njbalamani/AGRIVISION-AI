from rest_framework.permissions import BasePermission, SAFE_METHODS

ADMIN_ROLES = {"SUPER_ADMIN", "AGRICULTURAL_ADMIN"}
PRIVILEGED_ROLES = {"SUPER_ADMIN", "AGRICULTURAL_ADMIN", "AGRICULTURAL_EXPERT"}


class RolePermission(BasePermission):
    allowed_roles = ()

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and getattr(request.user, "role", None) in self.allowed_roles
        )


class IsSuperAdmin(RolePermission):
    allowed_roles = {"SUPER_ADMIN"}


class IsAdministrator(RolePermission):
    allowed_roles = ADMIN_ROLES


class IsExpert(RolePermission):
    allowed_roles = {"AGRICULTURAL_EXPERT"}


class IsAdminOrExpert(RolePermission):
    allowed_roles = PRIVILEGED_ROLES


class IsFarmer(RolePermission):
    allowed_roles = {"FARMER"}


class IsResearcher(RolePermission):
    allowed_roles = {"RESEARCHER"}


class IsAdministratorOrFarmer(RolePermission):
    allowed_roles = ADMIN_ROLES | {"FARMER"}


class IsAdministratorOrExpertOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        return getattr(request.user, "role", None) in PRIVILEGED_ROLES


class IsOwnerOrPrivileged(BasePermission):
    def has_object_permission(self, request, view, obj):
        if getattr(request.user, "role", None) in PRIVILEGED_ROLES:
            return True
        owner = getattr(obj, "user", None)
        if owner is None:
            owner = getattr(getattr(obj, "owner", None), "user", None)
        return owner == request.user
