from typing import cast

from django.db import transaction
from drf_spectacular.utils import OpenApiParameter, OpenApiTypes, extend_schema
from rest_framework.exceptions import ValidationError
from rest_framework.generics import CreateAPIView, GenericAPIView, ListAPIView, get_object_or_404
from rest_framework.response import Response

from accounts.models import Account
from forks.models import Fork

from .serializers import ForkSerializer, TransferForkOwnershipSerializer


class RegisterForkView(CreateAPIView):
    """Submit a pending fork registration for the authenticated account."""

    serializer_class = ForkSerializer
    queryset = Fork.objects.all()

    def perform_create(self, serializer):
        serializer.save(owner=cast(Account, self.request.user))


class ListOwnedForksView(ListAPIView):
    """List the authenticated account's fork registrations, including their status."""

    serializer_class = ForkSerializer

    def get_queryset(self):
        return Fork.objects.filter(owner=cast(Account, self.request.user)).order_by("id")


class TransferForkOwnershipView(GenericAPIView):
    """Transfer a fork to another account. Only the current owner can transfer it."""

    serializer_class = TransferForkOwnershipSerializer

    def get_queryset(self):
        return Fork.objects.select_for_update().filter(owner=cast(Account, self.request.user))

    @extend_schema(
        request=None,
        parameters=[
            OpenApiParameter("X-Fork-Name", OpenApiTypes.STR, OpenApiParameter.HEADER, required=True),
            OpenApiParameter("X-New-Owner", OpenApiTypes.STR, OpenApiParameter.HEADER, required=True),
        ],
        responses={200: ForkSerializer},
    )
    @transaction.atomic
    def post(self, request, *args, **kwargs):
        data = {}

        if "X-Fork-Name" in request.headers:
            data["fork_name"] = request.headers["X-Fork-Name"]
        if "X-New-Owner" in request.headers:
            data["new_owner"] = request.headers["X-New-Owner"]

        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        try:
            fork = get_object_or_404(self.get_queryset(), name__iexact=serializer.validated_data["fork_name"])
        except Fork.MultipleObjectsReturned:
            raise ValidationError({"fork_name": "Multiple owned forks have this name; rename them before transferring."})

        fork.owner = serializer.validated_data["new_owner"]
        fork.save(update_fields=["owner"])
        return Response(ForkSerializer(fork, context=self.get_serializer_context()).data)
