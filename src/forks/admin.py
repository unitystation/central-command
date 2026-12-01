from django.contrib import admin

from .models import Fork


@admin.register(Fork)
class ForkAdmin(admin.ModelAdmin):
    list_display = ("name", "domain", "owner", "status", "requested_at")
    list_filter = ("status",)
    search_fields = ("name", "domain", "owner__email", "owner__unique_identifier")
    list_select_related = ("owner",)
