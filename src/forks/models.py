from django.conf import settings
from django.core.validators import DomainNameValidator
from django.db import models
from django.db.models.functions import Lower


class Fork(models.Model):
    name = models.CharField(max_length=124, unique=True)
    domain = models.CharField(max_length=253, blank=True, validators=[DomainNameValidator()])
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="forks")
    blacklisted = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(Lower("domain"), condition=~models.Q(domain=""), name="forks_unique_domain")
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.domain})" if self.domain else self.name

    def clean(self):
        super().clean()
        self.domain = self.domain.lower().rstrip(".")
