from django.contrib import admin

from .models import Fork


@admin.register(Fork)
class ForkAdmin(admin.ModelAdmin):
    list_display = ("name", "domain", "owner", "blacklisted")
    list_filter = ("blacklisted",)
    search_fields = ("name", "domain", "owner__email", "owner__unique_identifier")
    list_select_related = ("owner",)
