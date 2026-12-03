from django.contrib import admin

from apps.audit.models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "user", "action", "method", "path", "status_code")
    list_filter = ("action", "method", "status_code")
    search_fields = ("description", "path", "user__username")
    readonly_fields = tuple(field.name for field in AuditLog._meta.fields)
