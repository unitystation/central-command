from django.conf import settings
from django.core.validators import URLValidator
from django.db import models
from django.db.models.functions import Lower

validate_https_url = URLValidator(schemes=["https"])


class Fork(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending"
        APPROVED = "approved"
        BLACKLISTED = "blacklisted"

    name = models.CharField(max_length=25)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="forks")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    requested_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(Lower("name"), condition=~models.Q(status="pending"), name="forks_unique_name"),
        ]

    def __str__(self) -> str:
        return self.name


class Build(models.Model):
    fork = models.ForeignKey(Fork, on_delete=models.CASCADE, related_name="builds")
    version = models.CharField(max_length=128)
    windows_url = models.URLField(max_length=2048, validators=[validate_https_url])
    linux_url = models.URLField(max_length=2048, validators=[validate_https_url])
    macos_url = models.URLField(max_length=2048, validators=[validate_https_url])

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(fields=["fork", "version"], name="forks_unique_build_version"),
        ]

    def __str__(self) -> str:
        return f"{self.fork.name} {self.version}"
