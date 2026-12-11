from typing import cast

from django.db import transaction
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.generics import CreateAPIView, GenericAPIView, ListAPIView, get_object_or_404
from rest_framework.response import Response

from accounts.models import Account
from forks.models import Build, Fork

from .serializers import (
    BuildKeySerializer,
    BuildSerializer,
    ForkSerializer,
    RegisterBuildSerializer,
    TransferForkOwnershipSerializer,
    UpdateBuildSerializer,
)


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
        return Fork.objects.filter(owner=cast(Account, self.request.user)).prefetch_related("builds").order_by("id")


def get_owned_fork(request, fork_name):
    forks = Fork.objects.select_for_update().filter(owner=cast(Account, request.user))
    try:
        return get_object_or_404(forks, name__iexact=fork_name)
    except Fork.MultipleObjectsReturned:
        raise ValidationError({"fork_name": "Multiple owned forks have this name; rename them before managing builds."})


class RegisterBuildView(GenericAPIView):
    """Add a version with Windows, Linux, and macOS downloads to an owned fork."""

    serializer_class = RegisterBuildSerializer

    @extend_schema(responses={201: BuildSerializer})
    @transaction.atomic
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        fork = get_owned_fork(request, data["fork_name"])
        if fork.builds.filter(version=data["version"]).exists():
            raise ValidationError({"version": "This fork already has a build with this version."})
        build = Build.objects.create(fork=fork, **{key: value for key, value in data.items() if key != "fork_name"})
        return Response(BuildSerializer(build).data, status=status.HTTP_201_CREATED)


class UpdateBuildView(GenericAPIView):
    """Update one or more download URLs for an existing version of an owned fork."""

    serializer_class = UpdateBuildSerializer

    @extend_schema(responses={200: BuildSerializer})
    @transaction.atomic
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        fork = get_owned_fork(request, data["fork_name"])
        build = get_object_or_404(fork.builds, version=data["version"])
        updates = {key: value for key, value in data.items() if key not in ("fork_name", "version")}
        for field, value in updates.items():
            setattr(build, field, value)
        build.save(update_fields=list(updates))
        return Response(BuildSerializer(build).data)


class RemoveBuildView(GenericAPIView):
    """Remove an existing version from an owned fork."""

    serializer_class = BuildKeySerializer

    @extend_schema(responses={204: None})
    @transaction.atomic
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        fork = get_owned_fork(request, data["fork_name"])
        build = get_object_or_404(fork.builds, version=data["version"])
        build.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class TransferForkOwnershipView(GenericAPIView):
    """Transfer a fork to another account. Only the current owner can transfer it."""

    serializer_class = TransferForkOwnershipSerializer

    def get_queryset(self):
        return Fork.objects.select_for_update().filter(owner=cast(Account, self.request.user))

    @extend_schema(responses={200: ForkSerializer})
    @transaction.atomic
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            fork = get_object_or_404(self.get_queryset(), name__iexact=serializer.validated_data["fork_name"])
        except Fork.MultipleObjectsReturned:
            raise ValidationError({"fork_name": "Multiple owned forks have this name; rename them before transferring."})

        fork.owner = serializer.validated_data["new_owner"]
        fork.save(update_fields=["owner"])
        return Response(ForkSerializer(fork, context=self.get_serializer_context()).data)
