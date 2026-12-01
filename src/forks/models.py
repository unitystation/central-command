from django.conf import settings
from django.core.validators import DomainNameValidator
from django.db import models
from django.db.models.functions import Lower


class Fork(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending"
        APPROVED = "approved"
        BLACKLISTED = "blacklisted"

    name = models.CharField(max_length=25)
    domain = models.CharField(max_length=253, validators=[DomainNameValidator()])
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="forks")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    requested_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(Lower("name"), condition=~models.Q(status="pending"), name="forks_unique_name"),
            models.UniqueConstraint(Lower("domain"), condition=~models.Q(status="pending"), name="forks_unique_domain"),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.domain})" if self.domain else self.name

    def clean(self):
        super().clean()
        self.domain = self.domain.lower().rstrip(".")
