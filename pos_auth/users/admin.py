from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

User = get_user_model()


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("id", "username", "email", "get_role", "is_active", "is_staff")
    search_fields = ("email", "username", "first_name", "last_name")
    ordering = ("email",)

    def get_role(self, obj):
        # Show role from Staff profile
        if hasattr(obj, "staff_profile"):
            return obj.staff_profile.role
        return "—"
    get_role.short_description = "Role"  # column title
