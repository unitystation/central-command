from rest_framework import serializers

from forks.models import Fork

from ..models import Character


class ApprovedForkField(serializers.SlugRelatedField):
    def __init__(self):
        super().__init__(slug_field="name", queryset=Fork.objects.filter(status=Fork.Status.APPROVED))

    def to_internal_value(self, data):
        if not isinstance(data, str):
            self.fail("invalid")
        queryset = self.get_queryset()
        assert queryset is not None
        try:
            return queryset.get(name__iexact=data)
        except Fork.DoesNotExist:
            self.fail("does_not_exist", slug_name="name", value=data)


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
