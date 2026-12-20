from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.generics import GenericAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from forks.models import Build, Fork
from serverlist.models import Server, get_server_by_token
from serverlist.status import get_server_statuses, set_server_status

from .serializers import (
    HeartbeatSerializer,
    LiveServerSerializer,
    OwnedServerSerializer,
    ServerSerializer,
    ServerWithTokenSerializer,
)


def get_builds_by_fork_and_version(forks: set[str], versions: set[str]) -> dict[tuple[str, str], Build]:
    builds = Build.objects.filter(fork__in=forks, version__in=versions)
    return {(build.fork_id, build.version): build for build in builds}


@extend_schema_view(
    get=extend_schema(
        description="List whitelisted servers of approved forks that sent a heartbeat recently. Public.",  # TODO: once everything is ready, there will be no more whitelist. RELEASE THE KRAKEN!
        responses=LiveServerSerializer(many=True),
    ),
    post=extend_schema(
        description="Register a server for the authenticated account. The token is only shown here.",
        request=ServerSerializer,
        responses={201: ServerWithTokenSerializer},
    ),
)
class ServerListCreateView(GenericAPIView):
    """List live servers or register a new one."""

    serializer_class = ServerSerializer

    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]
        return super().get_permissions()

    def get(self, request, *args, **kwargs):
        servers = list(Server.objects.filter(whitelisted=True, fork__status=Fork.Status.APPROVED))
        statuses = get_server_statuses(str(server.id) for server in servers)
        forks = {server.fork_id for server in servers}
        versions = {server_status["build_version"] for server_status in statuses.values()}
        builds = get_builds_by_fork_and_version(forks, versions)

        live_servers = []
        for server in servers:
            server_status = statuses.get(str(server.id))
            if server_status is None:
                continue
            build = builds.get((server.fork_id, server_status["build_version"]))
            if build is None:
                continue
            live_servers.append({"server": server, "status": server_status, "build": build})

        return Response(LiveServerSerializer(live_servers, many=True).data)

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        server = Server(owner_id=request.user.pk, **serializer.validated_data)
        token = server.set_new_token()
        server.save()
        return Response({**ServerSerializer(server).data, "token": token}, status=status.HTTP_201_CREATED)


@extend_schema(responses=OwnedServerSerializer(many=True))
class OwnedServerListView(GenericAPIView):
    """List the authenticated account's servers with their latest status, if any."""

    def get(self, request, *args, **kwargs):
        servers = list(Server.objects.filter(owner_id=request.user.pk).order_by("name"))
        statuses = get_server_statuses(str(server.id) for server in servers)
        owned_servers = [{"server": server, "status": statuses.get(str(server.id))} for server in servers]
        return Response(OwnedServerSerializer(owned_servers, many=True).data)


class ServerDetailView(RetrieveUpdateDestroyAPIView):
    """View, edit or delete one of the authenticated account's servers."""

    serializer_class = ServerSerializer

    def get_queryset(self):
        return Server.objects.filter(owner_id=self.request.user.pk)


@extend_schema(request=None, responses=ServerWithTokenSerializer)
class RegenerateServerTokenView(GenericAPIView):
    """Replace one of the authenticated account's server tokens. The old token stops working."""

    def get_queryset(self):
        return Server.objects.filter(owner_id=self.request.user.pk)

    def post(self, request, *args, **kwargs):
        server = self.get_object()
        token = server.set_new_token()
        server.save(update_fields=["token_digest"])
        return Response({**ServerSerializer(server).data, "token": token})


@extend_schema(responses={204: None})
class HeartbeatView(GenericAPIView):
    """Report a server's live status with its token. Public."""

    serializer_class = HeartbeatSerializer
    permission_classes = (AllowAny,)

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        server_status = dict(serializer.validated_data)
        token = server_status.pop("token")

        server = get_server_by_token(token)
        if server is None:
            raise ValidationError({"token": ["Invalid server token."]})
        if server.fork.status != Fork.Status.APPROVED:
            raise PermissionDenied("This server's fork is blacklisted.")
        if not server.fork.builds.filter(version=server_status["build_version"]).exists():
            message = f"No build with this version is registered for the fork {server.fork.name}."
            raise ValidationError({"build_version": [message]})

        set_server_status(str(server.id), server_status)
        return Response(status=status.HTTP_204_NO_CONTENT)
