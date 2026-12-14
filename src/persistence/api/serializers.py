from rest_framework import serializers

from forks.models import Fork

from ..models import Character


class CompatibleCharactersRequestSerializer(serializers.Serializer):
    fork_compatibility = serializers.PrimaryKeyRelatedField(queryset=Fork.objects.all())
    character_sheet_version = serializers.CharField(max_length=10)


class CharacterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Character
        fields = ("id", "account", "fork_compatibility", "public", "character_sheet_version", "data", "last_updated")

        read_only_fields = ("id", "last_updated")


class UpdateCharacterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Character
        fields = ("id", "account", "fork_compatibility", "public", "character_sheet_version", "data", "last_updated")

        read_only_fields = ("id", "account", "last_updated")
