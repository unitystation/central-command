from rest_framework import serializers

from accounts.models import Account
from forks.models import Fork


class ForkSerializer(serializers.ModelSerializer):
    class Meta:
        model = Fork
        fields = ("id", "name", "domain", "owner", "status", "requested_at")
        read_only_fields = ("id", "owner", "status", "requested_at")

    def validate_domain(self, value: str) -> str:
        return value.lower().rstrip(".")


class TransferForkOwnershipSerializer(serializers.Serializer):
    fork_name = serializers.CharField(max_length=25)
    new_owner = serializers.PrimaryKeyRelatedField(queryset=Account.objects.all())
