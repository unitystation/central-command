from typing import cast

from django.db import transaction
from drf_spectacular.utils import OpenApiParameter, OpenApiTypes, extend_schema
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.generics import CreateAPIView, GenericAPIView, ListAPIView, get_object_or_404
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from accounts.models import Account
from forks.models import Build, Fork

from .serializers import (
    AddBuildSerializer,
    BuildDownloadRequestSerializer,
    BuildDownloadSerializer,
    BuildKeySerializer,
    BuildSerializer,
    ForkSerializer,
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


BUILD_KEY_PARAMETERS = [
    OpenApiParameter("X-Fork-Name", OpenApiTypes.STR, OpenApiParameter.HEADER, required=True),
    OpenApiParameter("X-Version", OpenApiTypes.STR, OpenApiParameter.HEADER, required=True),
]


def build_download_parameters(required):
    return [
        OpenApiParameter(header, OpenApiTypes.URI, OpenApiParameter.HEADER, required=required)
        for header in ("X-Windows-URL", "X-Linux-URL", "X-MacOS-URL")
    ]


class BuildDownloadView(GenericAPIView):
    """Return a platform's download URL for a version of an approved fork. Public endpoint."""

    serializer_class = BuildDownloadRequestSerializer
    permission_classes = (AllowAny,)

    @extend_schema(
        parameters=[
            *BUILD_KEY_PARAMETERS,
            OpenApiParameter(
                "X-Platform",
                OpenApiTypes.STR,
                OpenApiParameter.HEADER,
                required=True,
                enum=["windows", "linux", "macos"],
            ),
        ],
        responses={200: BuildDownloadSerializer},
    )
    def get(self, request, *args, **kwargs):
        headers = {"X-Fork-Name": "fork_name", "X-Version": "version", "X-Platform": "platform"}
        data = {field: request.headers[header] for header, field in headers.items() if header in request.headers}
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        fork = get_object_or_404(Fork.objects.filter(status=Fork.Status.APPROVED), name__iexact=data["fork_name"])
        build = get_object_or_404(fork.builds, version=data["version"])
        return Response({"download_url": getattr(build, f"{data['platform']}_url")})


class OwnedBuildView(GenericAPIView):
    """Resolve build requests against the authenticated account's forks."""

    serializer_class = BuildKeySerializer

    def get_queryset(self):
        return Fork.objects.select_for_update().filter(owner=cast(Account, self.request.user))

    def get_build_data(self, request):
        headers = {
            "X-Fork-Name": "fork_name",
            "X-Version": "version",
            "X-Windows-URL": "windows_url",
            "X-Linux-URL": "linux_url",
            "X-MacOS-URL": "macos_url",
        }
        data = {field: request.headers[header] for header, field in headers.items() if header in request.headers}
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data

    def get_owned_fork(self, data):
        try:
            return get_object_or_404(self.get_queryset(), name__iexact=data["fork_name"])
        except Fork.MultipleObjectsReturned:
            raise ValidationError(
                {"fork_name": "Multiple owned forks have this name; rename them before managing builds."}
            )


class AddBuildView(OwnedBuildView):
    """Add a version with Windows, Linux, and macOS downloads to an owned fork."""

    serializer_class = AddBuildSerializer

    @extend_schema(
        request=None,
        parameters=BUILD_KEY_PARAMETERS + build_download_parameters(required=True),
        responses={201: BuildSerializer},
    )
    @transaction.atomic
    def post(self, request, *args, **kwargs):
        data = self.get_build_data(request)
        fork = self.get_owned_fork(data)
        if fork.builds.filter(version=data["version"]).exists():
            raise ValidationError({"version": "This fork already has a build with this version."})
        build = Build.objects.create(fork=fork, **{key: value for key, value in data.items() if key != "fork_name"})
        return Response(BuildSerializer(build).data, status=status.HTTP_201_CREATED)


class UpdateBuildView(OwnedBuildView):
    """Update one or more download URLs for an existing version of an owned fork."""

    serializer_class = UpdateBuildSerializer

    @extend_schema(
        request=None,
        parameters=BUILD_KEY_PARAMETERS + build_download_parameters(required=False),
        responses={200: BuildSerializer},
    )
    @transaction.atomic
    def post(self, request, *args, **kwargs):
        data = self.get_build_data(request)
        fork = self.get_owned_fork(data)
        build = get_object_or_404(fork.builds, version=data["version"])
        updates = {key: value for key, value in data.items() if key not in ("fork_name", "version")}
        for field, value in updates.items():
            setattr(build, field, value)
        build.save(update_fields=list(updates))
        return Response(BuildSerializer(build).data)


class RemoveBuildView(OwnedBuildView):
    """Remove an existing version from an owned fork."""

    @extend_schema(request=None, parameters=BUILD_KEY_PARAMETERS, responses={204: None})
    @transaction.atomic
    def post(self, request, *args, **kwargs):
        data = self.get_build_data(request)
        fork = self.get_owned_fork(data)
        build = get_object_or_404(fork.builds, version=data["version"])
        build.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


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
