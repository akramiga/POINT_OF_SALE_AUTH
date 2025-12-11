from django.contrib import admin
from .models import Staff

@admin.register(Staff)
class StaffAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "role", "is_active", "invited")
    list_filter = ("role", "is_active")
    search_fields = ("user__email", "user__username")
