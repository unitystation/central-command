from rest_framework import serializers

from forks.models import Fork


class CreateBabyServerSerializer(serializers.Serializer):
    fork = serializers.PrimaryKeyRelatedField(queryset=Fork.objects.filter(status=Fork.Status.APPROVED))


class ServerStatusSerializer(serializers.Serializer):
    ServerToken = serializers.CharField()
    Passworded = serializers.BooleanField()
    ServerName = serializers.CharField()
    ForkName = serializers.CharField(read_only=True)
    BuildVersion = serializers.CharField(max_length=128)
    CurrentMap = serializers.CharField()
    GameMode = serializers.CharField()
    IngameTime = serializers.CharField()
    RoundTime = serializers.CharField()
    PlayerCount = serializers.IntegerField()
    PlayerCountMax = serializers.IntegerField()
    ServerIP = serializers.CharField()
    ServerPort = serializers.IntegerField()
    fps = serializers.IntegerField()
    GoodFileVersion = serializers.CharField()


class CachedServerStatusSerializer(serializers.Serializer):
    Passworded = serializers.BooleanField()
    ServerName = serializers.CharField()
    ForkName = serializers.CharField()
    BuildVersion = serializers.CharField(max_length=128)
    CurrentMap = serializers.CharField()
    GameMode = serializers.CharField()
    IngameTime = serializers.CharField()
    RoundTime = serializers.CharField()
    PlayerCount = serializers.IntegerField()
    PlayerCountMax = serializers.IntegerField()
    ServerIP = serializers.CharField()
    ServerPort = serializers.IntegerField()
    WinDownload = serializers.CharField()
    OSXDownload = serializers.CharField()
    LinuxDownload = serializers.CharField()
    fps = serializers.IntegerField()
    GoodFileVersion = serializers.CharField()


class OwnedBabyServerSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    whitelisted = serializers.BooleanField()
    live = serializers.BooleanField()
    status = CachedServerStatusSerializer(allow_null=True)


class BabyServerTokenSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    serverlist_token = serializers.CharField()
    whitelisted = serializers.BooleanField()


class BabyServerStatusListSerializer(serializers.Serializer):
    servers = CachedServerStatusSerializer(many=True)


class RegenerateServerlistTokenSerializer(serializers.Serializer):
    server_id = serializers.UUIDField()
