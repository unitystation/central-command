from django.contrib import admin
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect

from .models import Server


@admin.register(Server)
class ServerAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "fork", "whitelisted", "passworded")
    list_filter = ("whitelisted", "fork")
    search_fields = ("id", "name", "owner__email", "owner__unique_identifier")
    list_select_related = ("owner", "fork")
    readonly_fields = ("id",)
    change_form_template = "admin/serverlist/server/change_form.html"

    def show_new_token(self, request: HttpRequest, token: str) -> None:
        self.message_user(request, f"New server token: {token} Copy it now, it won't be shown again.")

    def save_model(self, request: HttpRequest, obj: Server, form, change: bool) -> None:
        if not obj.token_digest:
            self.show_new_token(request, obj.set_new_token())
        super().save_model(request, obj, form, change)

    def response_change(self, request: HttpRequest, obj: Server) -> HttpResponse:
        if "_regenerate_token" in request.POST:
            self.show_new_token(request, obj.set_new_token())
            obj.save(update_fields=["token_digest"])
            return HttpResponseRedirect(request.path)
        return super().response_change(request, obj)
