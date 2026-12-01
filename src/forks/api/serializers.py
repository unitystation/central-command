from rest_framework import serializers

from forks.models import Fork


class ForkSerializer(serializers.ModelSerializer):
    class Meta:
        model = Fork
        fields = ("id", "name", "domain", "owner", "status", "requested_at")
        read_only_fields = ("id", "owner", "status", "requested_at")

    def validate_domain(self, value: str) -> str:
        return value.lower().rstrip(".")
