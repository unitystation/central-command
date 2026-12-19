from django.urls import path

from .views import (
    ListOwnedForkRequestsView,
    ListOwnedForksView,
    RegisterBuildView,
    RegisterForkView,
    RemoveBuildView,
)

app_name = "forks"
urlpatterns = [
    path("register/", RegisterForkView.as_view(), name="register"),
    path("owned/", ListOwnedForksView.as_view(), name="list-owned"),
    path("requests/", ListOwnedForkRequestsView.as_view(), name="list-requests"),
    path("add-build", RegisterBuildView.as_view(), name="add-build"),
    path("remove-build", RemoveBuildView.as_view(), name="remove-build"),
]
