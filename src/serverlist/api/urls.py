from django.urls import path

from .views import (
    HeartbeatView,
    OwnedServerListView,
    RegenerateServerTokenView,
    ServerDetailView,
    ServerListCreateView,
)

app_name = "serverlist"
urlpatterns = [
    path("", ServerListCreateView.as_view(), name="list"),
    path("owned/", OwnedServerListView.as_view(), name="list-owned"),
    path("heartbeat/", HeartbeatView.as_view(), name="heartbeat"),
    path("<uuid:pk>/", ServerDetailView.as_view(), name="detail"),
    path("<uuid:pk>/regenerate-token/", RegenerateServerTokenView.as_view(), name="regenerate-token"),
]
