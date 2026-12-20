from collections.abc import Iterable
from typing import Any

from django.conf import settings
from django.core.cache import cache


def get_status_key(server_id: str) -> str:
    return f"server_status:{server_id}"


def set_server_status(server_id: str, status: dict[str, Any]) -> None:
    cache.set(get_status_key(server_id), status, timeout=settings.SERVER_STATUS_TTL_SECONDS)


def get_server_statuses(server_ids: Iterable[str]) -> dict[str, dict[str, Any]]:
    server_ids_by_key = {get_status_key(server_id): server_id for server_id in server_ids}
    cached = cache.get_many(server_ids_by_key.keys())
    return {server_ids_by_key[key]: status for key, status in cached.items()}
