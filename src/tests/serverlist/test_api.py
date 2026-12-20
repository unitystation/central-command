from django.core.cache import cache
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import Account
from forks.models import Build, Fork
from serverlist.models import Server


def get_heartbeat_payload(token: str, build_version: str) -> dict[str, object]:
    return {
        "token": token,
        "build_version": build_version,
        "address": "127.0.0.1",
        "port": 7777,
        "current_map": "SquareStation",
        "game_mode": "Secret",
        "ingame_time": "12:00",
        "round_time": "5",
        "player_count": 3,
        "player_count_max": 45,
        "fps": 60,
        "good_file_version": "0.31.0",
    }


class ServerListTests(APITestCase):
    def setUp(self) -> None:
        self.owner = Account.objects.create_user(
            email="owner@example.com",
            password="password123",  # noqa: S106 - test-only credential
            unique_identifier="owner",
            username="Owner",
        )
        self.fork = Fork.objects.create(name="Unitystation", owner=self.owner)
        self.other_fork = Fork.objects.create(name="OtherFork", owner=self.owner)
        self.build = self.add_build(self.fork, "100")
        self.add_build(self.other_fork, "200")

    def tearDown(self) -> None:
        cache.clear()

    def add_build(self, fork: Fork, version: str) -> Build:
        return Build.objects.create(
            fork=fork,
            version=version,
            windows_url=f"https://{fork.name}.example/{version}/win.zip",
            linux_url=f"https://{fork.name}.example/{version}/linux.zip",
            macos_url=f"https://{fork.name}.example/{version}/mac.zip",
        )

    def add_server(self, name: str, fork: Fork, whitelisted: bool = True) -> tuple[Server, str]:
        server = Server(name=name, owner=self.owner, fork=fork, whitelisted=whitelisted)
        token = server.set_new_token()
        server.save()
        return server, token

    def send_heartbeat(self, token: str, build_version: str):
        return self.client.post(
            reverse("serverlist:heartbeat"), get_heartbeat_payload(token, build_version), format="json"
        )

    def test_heartbeat_only_accepts_builds_of_the_servers_own_fork(self) -> None:
        _, token = self.add_server("Main", self.fork)

        self.assertEqual(self.send_heartbeat(token, "200").status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.send_heartbeat(token, "100").status_code, status.HTTP_204_NO_CONTENT)

    def test_public_list_shows_live_whitelisted_servers_of_approved_forks_with_registered_downloads(self) -> None:
        _, listed = self.add_server("Listed", self.fork)
        _, not_whitelisted = self.add_server("Not whitelisted", self.fork, whitelisted=False)
        _, blacklisted = self.add_server("Blacklisted fork", self.other_fork)
        self.add_server("No heartbeat", self.fork)
        self.send_heartbeat(listed, "100")
        self.send_heartbeat(not_whitelisted, "100")
        self.send_heartbeat(blacklisted, "200")
        self.other_fork.status = Fork.Status.BLACKLISTED
        self.other_fork.save()

        response = self.client.get(reverse("serverlist:list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([entry["server"]["name"] for entry in response.json()], ["Listed"])
        self.assertEqual(response.json()[0]["build"]["windows_url"], self.build.windows_url)

    def test_only_the_owner_can_edit_a_server(self) -> None:
        server, _ = self.add_server("Main", self.fork)
        stranger = Account.objects.create_user(
            email="stranger@example.com",
            password="password123",  # noqa: S106 - test-only credential
            unique_identifier="stranger",
            username="Stranger",
        )
        self.client.force_authenticate(stranger)

        response = self.client.patch(reverse("serverlist:detail", args=[server.id]), {"name": "Mine now"})

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        server.refresh_from_db()
        self.assertEqual(server.name, "Main")
