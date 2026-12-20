from hashlib import sha256
from secrets import token_urlsafe
from uuid import uuid4

from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models

validate_discord_invite = RegexValidator(r"^[a-zA-Z0-9-]+$", "Enter only the invite code, the part after discord.gg/.")


def get_token_digest(token: str) -> str:
    return sha256(token.encode()).hexdigest()


class Server(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="servers")
    fork = models.ForeignKey("forks.Fork", on_delete=models.PROTECT, related_name="servers")
    name = models.CharField(max_length=64)
    description = models.TextField(max_length=2000, blank=True)
    discord_invite = models.CharField(max_length=32, blank=True, validators=[validate_discord_invite])
    passworded = models.BooleanField(default=False)
    whitelisted = models.BooleanField(default=False)
    token_digest = models.CharField(max_length=64, unique=True, editable=False)

    def __str__(self) -> str:
        return self.name

    def set_new_token(self) -> str:
        token = token_urlsafe(32)
        self.token_digest = get_token_digest(token)
        return token


def get_server_by_token(token: str) -> Server | None:
    return Server.objects.select_related("fork").filter(token_digest=get_token_digest(token)).first()
