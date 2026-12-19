from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import redirect

from .models import Build, Fork, ForkRequest


@admin.register(Fork)
class ForkAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "status", "requested_at")
    list_filter = ("status",)
    search_fields = ("name", "owner__email", "owner__unique_identifier")
    list_select_related = ("owner",)

    def get_readonly_fields(self, request, obj=None):
        return ("name",) if obj else ()


@admin.register(ForkRequest)
class ForkRequestAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "status", "requested_at")
    list_filter = ("status",)
    search_fields = ("name", "owner__email", "owner__unique_identifier")
    list_select_related = ("owner",)
    readonly_fields = list_display
    actions = ("approve", "reject")

    def has_add_permission(self, request):
        return False

    def has_approve_permission(self, request):
        return self.has_change_permission(request) and request.user.has_perm("forks.add_fork")

    def change_view(self, request, object_id, form_url="", extra_context=None):
        actions = self.get_actions(request)
        if request.method == "POST":
            decision = request.POST.get("decision", "")
            action = actions.get(decision)
            if decision not in self.actions or action is None:
                raise PermissionDenied
            handler, _, _ = action
            handler(self, request, self.get_queryset(request).filter(pk=object_id))
            return redirect("admin:forks_forkrequest_changelist")

        context = {**(extra_context or {}), "can_approve": "approve" in actions}
        return super().change_view(request, object_id, form_url, context)

    @admin.action(description="Approve selected fork requests", permissions=["approve"])
    def approve(self, request, queryset):
        selected = list(queryset.filter(status=ForkRequest.Status.PENDING))
        if len({item.name.lower() for item in selected}) != len(selected):
            self.message_user(request, "Select only one owner per fork name.", messages.ERROR)
            return
        for item in selected:
            try:
                item.approve()
            except ValidationError as exc:
                self.message_user(request, exc.messages[0], messages.ERROR)

    @admin.action(description="Reject selected fork requests", permissions=["change"])
    def reject(self, request, queryset):
        queryset.filter(status=ForkRequest.Status.PENDING).update(status=ForkRequest.Status.REJECTED)


@admin.register(Build)
class BuildAdmin(admin.ModelAdmin):
    list_display = ("fork", "version", "windows_url", "linux_url", "macos_url")
    search_fields = ("fork__name", "version")
    list_select_related = ("fork",)
