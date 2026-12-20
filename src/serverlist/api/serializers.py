from rest_framework import serializers

from forks.api.serializers import ApprovedForkField, BuildSerializer
from serverlist.models import Server


class ServerSerializer(serializers.ModelSerializer):
    fork = ApprovedForkField()

    class Meta:
        model = Server
        fields: tuple[str, ...] = ("id", "name", "fork", "description", "discord_invite", "passworded", "whitelisted")
        read_only_fields = ("id", "whitelisted")


class ServerWithTokenSerializer(ServerSerializer):
    token = serializers.CharField(read_only=True)

    class Meta(ServerSerializer.Meta):
        fields = (*ServerSerializer.Meta.fields, "token")


class LiveStatusSerializer(serializers.Serializer):
    build_version = serializers.CharField(max_length=128)
    address = serializers.CharField(max_length=255)
    port = serializers.IntegerField(min_value=1, max_value=65535)
    current_map = serializers.CharField(max_length=128)
    game_mode = serializers.CharField(max_length=64)
    ingame_time = serializers.CharField(max_length=64)
    round_time = serializers.CharField(max_length=64)
    player_count = serializers.IntegerField(min_value=0)
    player_count_max = serializers.IntegerField(min_value=0)
    fps = serializers.IntegerField(min_value=0)
    good_file_version = serializers.CharField(max_length=64)


class HeartbeatSerializer(LiveStatusSerializer):
    token = serializers.CharField()


class LiveServerSerializer(serializers.Serializer):
    server = ServerSerializer()
    status = LiveStatusSerializer()
    build = BuildSerializer()


class OwnedServerSerializer(serializers.Serializer):
    server = ServerSerializer()
    status = LiveStatusSerializer(allow_null=True)
