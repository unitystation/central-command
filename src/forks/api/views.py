from typing import cast

from django.conf import settings
from django.db import transaction
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.generics import CreateAPIView, GenericAPIView, ListAPIView, get_object_or_404
from rest_framework.response import Response

from accounts.models import Account
from forks.models import Build, Fork, ForkRequest

from .serializers import (
    BuildKeySerializer,
    BuildSerializer,
    ForkRequestSerializer,
    ForkSerializer,
    RegisterBuildSerializer,
)


class RegisterForkView(CreateAPIView):
    """Submit a pending fork registration for the authenticated account."""

    serializer_class = ForkRequestSerializer
    queryset = ForkRequest.objects.all()

    @transaction.atomic
    def perform_create(self, serializer):
        owner = Account.objects.select_for_update().get(pk=self.request.user.pk)
        pending_requests = ForkRequest.objects.filter(owner=owner, status=ForkRequest.Status.PENDING)
        if pending_requests.filter(name__iexact=serializer.validated_data["name"]).exists():
            raise ValidationError({"name": ["You already have a pending request for this fork name."]})
        if pending_requests.count() >= settings.MAX_PENDING_FORK_REQUESTS:
            message = f"You already have {settings.MAX_PENDING_FORK_REQUESTS} pending fork requests. Wait until they are reviewed."
            raise ValidationError({"non_field_errors": [message]})
        serializer.save(owner=owner)


class ListOwnedForksView(ListAPIView):
    """List the authenticated account's forks and their builds."""

    serializer_class = ForkSerializer

    def get_queryset(self):
        owner = cast(Account, self.request.user)
        return Fork.objects.filter(owner=owner).prefetch_related("builds").order_by("requested_at", "name")


class ListOwnedForkRequestsView(ListAPIView):
    """List the authenticated account's fork requests and their review status."""

    serializer_class = ForkRequestSerializer

    def get_queryset(self):
        owner = cast(Account, self.request.user)
        return ForkRequest.objects.filter(owner=owner).order_by("requested_at", "id")


def get_owned_approved_fork(request, fork_name):
    forks = Fork.objects.select_for_update().filter(owner=cast(Account, request.user), status=Fork.Status.APPROVED)
    return get_object_or_404(forks, name__iexact=fork_name)


class RegisterBuildView(GenericAPIView):
    """Add a version with Windows, Linux, and macOS downloads to an owned fork."""

    serializer_class = RegisterBuildSerializer

    @extend_schema(responses={201: BuildSerializer})
    @transaction.atomic
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        fork = get_owned_approved_fork(request, data["fork_name"])
        if fork.builds.filter(version=data["version"]).exists():
            raise ValidationError({"version": "This fork already has a build with this version."})
        build = Build.objects.create(fork=fork, **{key: value for key, value in data.items() if key != "fork_name"})
        return Response(BuildSerializer(build).data, status=status.HTTP_201_CREATED)


class RemoveBuildView(GenericAPIView):
    """Remove an existing version from an owned fork."""

    serializer_class = BuildKeySerializer

    @extend_schema(responses={204: None})
    @transaction.atomic
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        fork = get_owned_approved_fork(request, data["fork_name"])
        build = get_object_or_404(fork.builds, version=data["version"])
        build.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
