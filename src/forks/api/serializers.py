from rest_framework import serializers

from forks.models import Build, Fork, ForkRequest, validate_https_url


class BuildSerializer(serializers.ModelSerializer):
    class Meta:
        model = Build
        fields = ("id", "version", "windows_url", "linux_url", "macos_url")
        read_only_fields = fields


class ForkRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = ForkRequest
        fields = ("id", "name", "owner", "status", "requested_at")
        read_only_fields = ("id", "owner", "status", "requested_at")

    def validate_name(self, value):
        if Fork.objects.filter(name__iexact=value).exists():
            raise serializers.ValidationError("This fork name is already registered.")
        return value


class ForkSerializer(serializers.ModelSerializer):
    builds = BuildSerializer(many=True, read_only=True, default=list)
    status = serializers.CharField(read_only=True)

    class Meta:
        model = Fork
        fields = ("name", "builds", "owner", "status", "requested_at")
        read_only_fields = fields


class BuildKeySerializer(serializers.Serializer):
    fork_name = serializers.CharField(max_length=25)
    version = serializers.CharField(max_length=128)


class RegisterBuildSerializer(BuildKeySerializer):
    windows_url = serializers.URLField(max_length=2048, validators=[validate_https_url])
    linux_url = serializers.URLField(max_length=2048, validators=[validate_https_url])
    macos_url = serializers.URLField(max_length=2048, validators=[validate_https_url])
