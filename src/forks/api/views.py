from typing import cast

from rest_framework.generics import CreateAPIView, ListAPIView

from accounts.models import Account
from forks.models import Fork

from .serializers import ForkSerializer


class RegisterForkView(CreateAPIView):
    """Register a fork for the authenticated account. No approval is required."""

    serializer_class = ForkSerializer
    queryset = Fork.objects.all()

    def perform_create(self, serializer):
        serializer.save(owner=cast(Account, self.request.user))


class ListOwnedForksView(ListAPIView):
    """List the authenticated account's fork registrations, including blacklist status."""

    serializer_class = ForkSerializer

    def get_queryset(self):
        return Fork.objects.filter(owner=cast(Account, self.request.user)).order_by("id")
