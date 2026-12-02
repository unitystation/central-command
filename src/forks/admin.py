from django.contrib import admin

from .models import Build, Fork


@admin.register(Fork)
class ForkAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "status", "requested_at")
    list_filter = ("status",)
    search_fields = ("name", "owner__email", "owner__unique_identifier")
    list_select_related = ("owner",)


@admin.register(Build)
class BuildAdmin(admin.ModelAdmin):
    list_display = ("fork", "version", "windows_url", "linux_url", "macos_url")
    search_fields = ("fork__name", "version")
    list_select_related = ("fork",)
