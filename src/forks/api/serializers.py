from rest_framework import serializers

from accounts.models import Account
from forks.models import Build, Fork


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


class BuildDownloadRequestSerializer(BuildKeySerializer):
    platform = serializers.ChoiceField(choices=("windows", "linux", "macos"))


class BuildDownloadSerializer(serializers.Serializer):
    download_url = serializers.URLField(max_length=2048)


class AddBuildSerializer(BuildKeySerializer):
    windows_url = serializers.URLField(max_length=2048)
    linux_url = serializers.URLField(max_length=2048)
    macos_url = serializers.URLField(max_length=2048)


class UpdateBuildSerializer(BuildKeySerializer):
    windows_url = serializers.URLField(max_length=2048, required=False)
    linux_url = serializers.URLField(max_length=2048, required=False)
    macos_url = serializers.URLField(max_length=2048, required=False)

    def validate(self, attrs):
        if not any(field in attrs for field in ("windows_url", "linux_url", "macos_url")):
            raise serializers.ValidationError("Provide at least one download URL to update.")
        return attrs


class TransferForkOwnershipSerializer(serializers.Serializer):
    fork_name = serializers.CharField(max_length=25)
    new_owner = serializers.PrimaryKeyRelatedField(queryset=Account.objects.all())
