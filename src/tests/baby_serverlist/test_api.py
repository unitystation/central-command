from datetime import UTC, datetime, timedelta
from uuid import uuid4

from django.core.cache import cache
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import Account
from baby_serverlist.models import BabyServer
from central_command.settings import BABY_SERVER_STATUS_TTL_SECONDS
from commons.cache import (
    get_baby_server_heartbeat,
    get_baby_server_status,
    set_baby_server_heartbeat,
    set_baby_server_status,
)
from forks.models import Build, Fork


def _sample_status_payload(server_token: str) -> dict[str, object]:
    return {
        "ServerToken": server_token,
        "Passworded": False,
        "ServerName": "Unitystation - Playtest Server",
        "ForkName": "UnityStationDevelop",
        "BuildVersion": 25103114,
        "CurrentMap": "MainStations/SquareStation.json",
        "GameMode": "Secret",
        "IngameTime": "a lot",
        "RoundTime": "0",
        "PlayerCount": 0,
        "PlayerCountMax": 45,
        "ServerIP": "127.0.0.1",
        "ServerPort": 7777,
        "fps": 98,
        "GoodFileVersion": "0.31.0",
    }


class BabyServerAPITests(APITestCase):
    def setUp(self) -> None:
        self.user = Account.objects.create_user(
            email="owner@example.com",
            password="password123",  # noqa: S106 - test-only credential
            unique_identifier="owner",
            username="Owner",
        )
        self.other_user = Account.objects.create_user(
            email="other@example.com",
            password="password123",  # noqa: S106 - test-only credential
            unique_identifier="otheruser",
            username="Other",
        )
        self.fork = Fork.objects.create(name="UnityStationDevelop", owner=self.user, status=Fork.Status.APPROVED)
        self.build = Build.objects.create(
            fork=self.fork,
            version="25103114",
            windows_url="https://example.com/win.zip",
            macos_url="https://example.com/osx.zip",
            linux_url="https://example.com/linux.zip",
        )

    def tearDown(self) -> None:
        cache.clear()

    def test_create_baby_server_returns_token(self) -> None:
        self.client.force_authenticate(self.user)

        response = self.client.post(reverse("baby_serverlist:create"), {"fork": self.fork.pk})

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        payload = response.json()
        self.assertIn("serverlist_token", payload)
        self.assertTrue(BabyServer.objects.filter(id=payload["id"]).exists())
        self.assertEqual(BabyServer.objects.get(id=payload["id"]).fork, self.fork)

    def test_create_baby_server_requires_approved_fork(self) -> None:
        self.client.force_authenticate(self.user)
        for fork_status in (Fork.Status.PENDING, Fork.Status.BLACKLISTED):
            fork = Fork.objects.create(name="Unavailable", owner=self.user, status=fork_status)
            with self.subTest(fork_status=fork_status):
                response = self.client.post(reverse("baby_serverlist:create"), {"fork": fork.pk})
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        for payload in ({}, {"fork": None}, {"fork": 999999}):
            with self.subTest(payload=payload):
                response = self.client.post(reverse("baby_serverlist:create"), payload, format="json")
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(BabyServer.objects.exists())

    def test_create_baby_server_can_use_another_owners_approved_fork(self) -> None:
        self.client.force_authenticate(self.other_user)
        response = self.client.post(reverse("baby_serverlist:create"), {"fork": self.fork.pk})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        server = BabyServer.objects.get(id=response.json()["id"])
        self.assertEqual(server.owner, self.other_user)
        self.assertEqual(server.fork, self.fork)

    def test_regenerate_token_changes_token_for_owner(self) -> None:
        self.client.force_authenticate(self.user)
        baby_server = BabyServer.objects.create(owner=self.user)
        original_token = baby_server.serverlist_token

        response = self.client.post(
            reverse("baby_serverlist:regenerate-token"),
            {"server_id": str(baby_server.id)},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        baby_server.refresh_from_db()
        self.assertNotEqual(original_token, baby_server.serverlist_token)

    def test_regenerate_token_rejects_non_owner(self) -> None:
        baby_server = BabyServer.objects.create(owner=self.user)
        self.client.force_authenticate(self.other_user)

        response = self.client.post(
            reverse("baby_serverlist:regenerate-token"),
            {"server_id": str(baby_server.id)},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_regenerate_token_not_found_returns_404(self) -> None:
        self.client.force_authenticate(self.user)

        response = self.client.post(
            reverse("baby_serverlist:regenerate-token"),
            {"server_id": str(uuid4())},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_post_server_status_stores_payload_in_cache(self) -> None:
        baby_server = BabyServer.objects.create(owner=self.user, whitelisted=True, fork=self.fork)
        payload = _sample_status_payload(baby_server.serverlist_token)

        response = self.client.post(
            reverse("baby_serverlist:report-status"),
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        cached_status = get_baby_server_status(str(baby_server.id))
        self.assertIsNotNone(cached_status)
        cached_status = cached_status or {}
        self.assertNotIn("ServerToken", cached_status)
        self.assertEqual(cached_status["ServerName"], payload["ServerName"])
        expected_downloads = {
            "WinDownload": self.build.windows_url,
            "OSXDownload": self.build.macos_url,
            "LinuxDownload": self.build.linux_url,
        }
        for field, url in expected_downloads.items():
            self.assertEqual(cached_status[field], url)

        response = self.client.get(reverse("baby_serverlist:list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for field, url in expected_downloads.items():
            self.assertEqual(response.json()["servers"][0][field], url)

        cached_heartbeat = get_baby_server_heartbeat(str(baby_server.id))
        self.assertIsNotNone(cached_heartbeat)

    def test_post_server_status_uses_registered_fork_name(self) -> None:
        baby_server = BabyServer.objects.create(owner=self.user, fork=self.fork)
        for fork_name in ("ImpersonatedFork", None):
            payload = _sample_status_payload(baby_server.serverlist_token)
            if fork_name is None:
                payload.pop("ForkName")
            else:
                payload["ForkName"] = fork_name
            with self.subTest(fork_name=fork_name):
                response = self.client.post(reverse("baby_serverlist:report-status"), payload, format="json")
                self.assertEqual(response.status_code, status.HTTP_200_OK)
                cached_status = get_baby_server_status(str(baby_server.id)) or {}
                self.assertEqual(cached_status["ForkName"], self.fork.name)

    def test_post_server_status_accepts_string_build_version(self) -> None:
        self.build.version = "1.2.3-rc.1"
        self.build.save(update_fields=["version"])
        baby_server = BabyServer.objects.create(owner=self.user, fork=self.fork)
        payload = _sample_status_payload(baby_server.serverlist_token)
        payload["BuildVersion"] = self.build.version
        response = self.client.post(reverse("baby_serverlist:report-status"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        cached_status = get_baby_server_status(str(baby_server.id)) or {}
        self.assertEqual(cached_status["BuildVersion"], self.build.version)

    def test_post_server_status_rejects_missing_or_unapproved_fork(self) -> None:
        for fork_status in (None, Fork.Status.PENDING, Fork.Status.BLACKLISTED):
            baby_server = BabyServer.objects.create(owner=self.user, fork=self.fork if fork_status else None)
            if fork_status:
                self.fork.status = fork_status
                self.fork.save(update_fields=["status"])
            with self.subTest(fork_status=fork_status):
                response = self.client.post(
                    reverse("baby_serverlist:report-status"),
                    _sample_status_payload(baby_server.serverlist_token),
                    format="json",
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIsNone(get_baby_server_status(str(baby_server.id)))
                self.assertIsNone(get_baby_server_heartbeat(str(baby_server.id)))

    def test_post_server_status_rejects_unknown_build_without_refreshing_cache(self) -> None:
        baby_server = BabyServer.objects.create(owner=self.user, fork=self.fork)
        server_id = str(baby_server.id)
        previous_status = {"ServerName": "Previous status"}
        previous_heartbeat = (datetime.now(tz=UTC) - timedelta(seconds=5)).isoformat()
        set_baby_server_status(server_id, previous_status)
        set_baby_server_heartbeat(server_id, previous_heartbeat)
        payload = _sample_status_payload(baby_server.serverlist_token)
        payload["BuildVersion"] = "unknown"
        response = self.client.post(reverse("baby_serverlist:report-status"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(get_baby_server_status(server_id), previous_status)
        self.assertEqual(get_baby_server_heartbeat(server_id), previous_heartbeat)

    def test_post_server_status_requires_valid_build_version(self) -> None:
        baby_server = BabyServer.objects.create(owner=self.user, fork=self.fork)
        invalid_versions: tuple[object, ...] = (None, "", [], {})
        for version in invalid_versions:
            with self.subTest(version=version):
                payload = _sample_status_payload(baby_server.serverlist_token)
                payload["BuildVersion"] = version
                response = self.client.post(reverse("baby_serverlist:report-status"), payload, format="json")
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIsNone(get_baby_server_status(str(baby_server.id)))
                self.assertIsNone(get_baby_server_heartbeat(str(baby_server.id)))
        payload = _sample_status_payload(baby_server.serverlist_token)
        payload.pop("BuildVersion")
        response = self.client.post(reverse("baby_serverlist:report-status"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIsNone(get_baby_server_status(str(baby_server.id)))
        self.assertIsNone(get_baby_server_heartbeat(str(baby_server.id)))

    def test_deleting_fork_preserves_server_and_rejects_heartbeats(self) -> None:
        baby_server = BabyServer.objects.create(owner=self.user, fork=self.fork)
        self.fork.delete()
        baby_server.refresh_from_db()
        self.assertIsNone(baby_server.fork_id)
        response = self.client.post(
            reverse("baby_serverlist:report-status"),
            _sample_status_payload(baby_server.serverlist_token),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIsNone(get_baby_server_status(str(baby_server.id)))
        self.assertIsNone(get_baby_server_heartbeat(str(baby_server.id)))

    def test_post_server_status_rejects_build_from_another_fork(self) -> None:
        other_fork = Fork.objects.create(name="OtherFork", owner=self.other_user, status=Fork.Status.APPROVED)
        baby_server = BabyServer.objects.create(owner=self.user, fork=other_fork)
        payload = _sample_status_payload(baby_server.serverlist_token)
        response = self.client.post(reverse("baby_serverlist:report-status"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIsNone(get_baby_server_status(str(baby_server.id)))
        self.assertIsNone(get_baby_server_heartbeat(str(baby_server.id)))

    def test_post_server_status_ignores_supplied_download_urls(self) -> None:
        baby_server = BabyServer.objects.create(owner=self.user, fork=self.fork)
        payload = _sample_status_payload(baby_server.serverlist_token)
        for field in ("WinDownload", "OSXDownload", "LinuxDownload"):
            payload[field] = "https://untrusted.example/download.zip"
        response = self.client.post(reverse("baby_serverlist:report-status"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        cached_status = get_baby_server_status(str(baby_server.id)) or {}
        self.assertEqual(cached_status["WinDownload"], self.build.windows_url)
        self.assertEqual(cached_status["OSXDownload"], self.build.macos_url)
        self.assertEqual(cached_status["LinuxDownload"], self.build.linux_url)

    def test_post_server_status_uses_build_from_registered_fork_when_versions_match(self) -> None:
        other_fork = Fork.objects.create(name="OtherFork", owner=self.other_user, status=Fork.Status.APPROVED)
        Build.objects.create(
            fork=other_fork,
            version=self.build.version,
            windows_url="https://other.example/win.zip",
            macos_url="https://other.example/osx.zip",
            linux_url="https://other.example/linux.zip",
        )
        baby_server = BabyServer.objects.create(owner=self.user, fork=self.fork)
        response = self.client.post(
            reverse("baby_serverlist:report-status"),
            _sample_status_payload(baby_server.serverlist_token),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        cached_status = get_baby_server_status(str(baby_server.id)) or {}
        self.assertEqual(cached_status["ForkName"], self.fork.name)

    def test_post_server_status_rejects_invalid_token(self) -> None:
        baby_server = BabyServer.objects.create(owner=self.user)
        payload = _sample_status_payload("invalid-token")

        response = self.client.post(
            reverse("baby_serverlist:report-status"),
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        cached_status = get_baby_server_status(str(baby_server.id))
        self.assertIsNone(cached_status)

    def test_list_owned_baby_servers_live_flag(self) -> None:
        self.client.force_authenticate(self.user)
        baby_server = BabyServer.objects.create(owner=self.user)

        response = self.client.get(reverse("baby_serverlist:list-owned"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.json()[0]["live"])

        set_baby_server_heartbeat(str(baby_server.id), datetime.now(tz=UTC).isoformat())

        response = self.client.get(reverse("baby_serverlist:list-owned"))
        self.assertTrue(response.json()[0]["live"])

        stale_time = datetime.now(tz=UTC) - timedelta(seconds=BABY_SERVER_STATUS_TTL_SECONDS + 1)
        set_baby_server_heartbeat(str(baby_server.id), stale_time.isoformat())

        response = self.client.get(reverse("baby_serverlist:list-owned"))
        self.assertFalse(response.json()[0]["live"])

    def test_list_baby_servers_returns_whitelisted_status(self) -> None:
        baby_server = BabyServer.objects.create(owner=self.user, whitelisted=True)
        status_data = _sample_status_payload(baby_server.serverlist_token)
        status_without_token = status_data.copy()
        status_without_token.pop("ServerToken")

        set_baby_server_status(str(baby_server.id), status_without_token)

        response = self.client.get(reverse("baby_serverlist:list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        payload = response.json()
        self.assertIn("servers", payload)
        self.assertEqual(len(payload["servers"]), 1)
        self.assertEqual(payload["servers"][0]["ServerName"], status_without_token["ServerName"])

    def test_list_baby_servers_ignores_non_whitelisted(self) -> None:
        non_whitelisted = BabyServer.objects.create(owner=self.user, whitelisted=False)
        set_baby_server_status(str(non_whitelisted.id), {"ServerName": "Hidden"})

        response = self.client.get(reverse("baby_serverlist:list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json(), {"servers": []})

    def test_baby_server_is_live_respects_heartbeat_ttl(self) -> None:
        baby_server = BabyServer.objects.create(owner=self.user)

        fresh_time = datetime.now(tz=UTC) - timedelta(seconds=BABY_SERVER_STATUS_TTL_SECONDS - 1)
        set_baby_server_heartbeat(str(baby_server.id), fresh_time.isoformat())
        self.assertTrue(baby_server.is_live())

        stale_time = datetime.now(tz=UTC) - timedelta(seconds=BABY_SERVER_STATUS_TTL_SECONDS + 1)
        set_baby_server_heartbeat(str(baby_server.id), stale_time.isoformat())
        stored = get_baby_server_heartbeat(str(baby_server.id))
        self.assertEqual(stored, stale_time.isoformat())
        self.assertFalse(baby_server.is_live())
