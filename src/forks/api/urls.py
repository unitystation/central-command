from django.urls import path

from .views import (
    AddBuildView,
    BuildDownloadView,
    ListOwnedForksView,
    RegisterForkView,
    RemoveBuildView,
    TransferForkOwnershipView,
    UpdateBuildView,
)

app_name = "forks"
urlpatterns = [
    path("register/", RegisterForkView.as_view(), name="register"),
    path("owned/", ListOwnedForksView.as_view(), name="list-owned"),
    path("build-download", BuildDownloadView.as_view(), name="build-download"),
    path("add-build", AddBuildView.as_view(), name="add-build"),
    path("update-build", UpdateBuildView.as_view(), name="update-build"),
    path("remove-build", RemoveBuildView.as_view(), name="remove-build"),
    path("transfer-ownership", TransferForkOwnershipView.as_view(), name="transfer-ownership"),
]
