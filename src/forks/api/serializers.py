from rest_framework import serializers

from forks.models import Build, Fork, validate_https_url


class BuildSerializer(serializers.ModelSerializer):
    class Meta:
        model = Build
        fields = ("id", "version", "windows_url", "linux_url", "macos_url")
        read_only_fields = fields


class ForkSerializer(serializers.ModelSerializer):
    builds = BuildSerializer(many=True, read_only=True)

    class Meta:
        model = Fork
        fields = ("id", "name", "builds", "owner", "status", "requested_at")
        read_only_fields = ("id", "owner", "status", "requested_at")


class BuildKeySerializer(serializers.Serializer):
    fork_name = serializers.CharField(max_length=25)
    version = serializers.CharField(max_length=128)


class RegisterBuildSerializer(BuildKeySerializer):
    windows_url = serializers.URLField(max_length=2048, validators=[validate_https_url])
    linux_url = serializers.URLField(max_length=2048, validators=[validate_https_url])
    macos_url = serializers.URLField(max_length=2048, validators=[validate_https_url])
