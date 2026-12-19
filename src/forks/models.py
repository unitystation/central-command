from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.db import IntegrityError, models, transaction
from django.db.models.functions import Lower
from django.utils import timezone

from .validators import ForkNameValidator

validate_https_url = URLValidator(schemes=["https"])


class Fork(models.Model):
    class Status(models.TextChoices):
        APPROVED = "approved"
        BLACKLISTED = "blacklisted"

    name = models.CharField(max_length=25, primary_key=True, validators=[ForkNameValidator()])
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="forks")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.APPROVED)
    requested_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(Lower("name"), name="forks_unique_name"),
        ]

    def __str__(self) -> str:
        return self.name


class ForkRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending"
        REJECTED = "rejected"

    name = models.CharField(max_length=25, validators=[ForkNameValidator()])
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="fork_requests")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    requested_at = models.DateTimeField(default=timezone.now, editable=False)

    def __str__(self) -> str:
        return self.name

    @transaction.atomic
    def approve(self) -> Fork:
        requests = ForkRequest.objects.filter(name__iexact=self.name, status=self.Status.PENDING)
        pending = {item.pk: item for item in requests.select_for_update().order_by("pk")}
        if self.pk not in pending:
            raise ValidationError("This request is no longer pending.")
        selected = pending[self.pk]
        try:
            fork = Fork.objects.create(name=selected.name, owner=selected.owner, requested_at=selected.requested_at)
        except IntegrityError as exc:
            raise ValidationError("This fork name is already registered.") from exc
        requests.exclude(pk=self.pk).update(status=self.Status.REJECTED)
        self.delete()
        return fork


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
