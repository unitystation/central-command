from rest_framework import serializers

from forks.models import Fork


class ForkSerializer(serializers.ModelSerializer):
    class Meta:
        model = Fork
        fields = ("id", "name", "domain", "owner", "blacklisted")
        read_only_fields = ("id", "owner", "blacklisted")

    def validate_domain(self, value: str) -> str:
        domain = value.lower().rstrip(".")
        if domain and Fork.objects.filter(domain__iexact=domain).exists():
            raise serializers.ValidationError("A fork with this domain is already registered.")
        return domain
