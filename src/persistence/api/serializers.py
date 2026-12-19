from rest_framework import serializers

from forks.api.serializers import ApprovedForkField

from ..models import Character


class CompatibleCharactersRequestSerializer(serializers.Serializer):
    fork_compatibility = ApprovedForkField()
    character_sheet_version = serializers.CharField(max_length=10)


class CharacterSerializer(serializers.ModelSerializer):
    fork_compatibility = ApprovedForkField()

    class Meta:
        model = Character
        fields = ("id", "account", "fork_compatibility", "public", "character_sheet_version", "data", "last_updated")

        read_only_fields: tuple[str, ...] = ("id", "last_updated")


class UpdateCharacterSerializer(CharacterSerializer):
    class Meta(CharacterSerializer.Meta):
        read_only_fields = ("id", "account", "last_updated")
