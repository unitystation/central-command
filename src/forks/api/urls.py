from django.urls import path

from .views import ListOwnedForksView, RegisterForkView, TransferForkOwnershipView

app_name = "forks"
urlpatterns = [
    path("register/", RegisterForkView.as_view(), name="register"),
    path("owned/", ListOwnedForksView.as_view(), name="list-owned"),
    path("transfer-ownership", TransferForkOwnershipView.as_view(), name="transfer-ownership"),
]
