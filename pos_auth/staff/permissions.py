from rest_framework.permissions import BasePermission

class IsAdminOrManager(BasePermission):
    """
    Allows access only to users with staff_profile role admin or manager.
    """
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        staff = getattr(user, "staff_profile", None)
        if not staff:
            return False
        return staff.role in ("admin", "manager")
