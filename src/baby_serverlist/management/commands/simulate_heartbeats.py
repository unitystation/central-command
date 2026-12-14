import json
import math
import time

from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from django.core.management.base import BaseCommand, CommandError

from baby_serverlist.models import BabyServer
from forks.models import Fork


class Command(BaseCommand):
    help = "Send sample heartbeats to a running development server. Stop with Ctrl+C."

    def add_arguments(self, parser):
        parser.add_argument("server_id", help="Registered server UUID.")
        parser.add_argument("--url", default="http://127.0.0.1:8000", help="Central Command base URL.")
        parser.add_argument(
            "--build-version", help="Registered build version; defaults to the most recently added build."
        )
        parser.add_argument("--interval", type=float, default=5, help="Seconds between heartbeats (default: 5).")
        parser.add_argument("--count", type=int, default=0, help="Number of heartbeats; 0 runs until stopped.")

    def handle(self, *args, **options):
        interval = options["interval"]
        count = options["count"]
        if not math.isfinite(interval) or interval <= 0 or count < 0:
            raise CommandError("Positive finite values only.")
        url = options["url"].rstrip("/") + "/baby-serverlist/status/"
        if urlsplit(url).scheme not in {"http", "https"}:
            raise CommandError("URL must use http or https.")
        try:
            server = BabyServer.objects.select_related("fork").get(pk=options["server_id"])
        except BabyServer.DoesNotExist:
            raise CommandError("Server not found.")
        if server.fork is None or server.fork.status != Fork.Status.APPROVED:
            raise CommandError("Server must be linked to an approved fork.")
        builds = server.fork.builds.all()
        if options["build_version"]:
            builds = builds.filter(version=options["build_version"])
        build = builds.order_by("-pk").first()
        if build is None:
            raise CommandError("No registered build found. Register a build for the server's fork first.")
        self.stdout.write(f"Sending heartbeats for {server.id}, fork {server.fork.name}, build {build.version}.")
        if not server.whitelisted:
            self.stdout.write("Server is not whitelisted; it will only appear in its owner's server list.")
        started = time.monotonic()
        sent = 0
        try:
            while count == 0 or sent < count:
                elapsed = int(time.monotonic() - started)
                payload = {
                    "ServerToken": server.serverlist_token,
                    "Passworded": False,
                    "ServerName": "Heartbeat Test",
                    "BuildVersion": build.version,
                    "CurrentMap": "MainStations/SquareStation.json",
                    "GameMode": "Secret",
                    "IngameTime": "12:00",
                    "RoundTime": str(elapsed),
                    "PlayerCount": 5 + sent % 10,
                    "PlayerCountMax": 45,
                    "ServerIP": "127.0.0.1",
                    "ServerPort": 7777,
                    "fps": 60,
                    "GoodFileVersion": "0.31.0",
                }
                request = Request(  # noqa: S310 - URL scheme restricted to http/https above
                    url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST"
                )
                try:
                    with urlopen(request, timeout=10) as response:  # noqa: S310 - URL scheme checked above
                        self.stdout.write(
                            f"Heartbeat {sent + 1}: HTTP {response.status}, {payload['PlayerCount']} players."
                        )
                except HTTPError as exc:
                    raise CommandError(f"Heartbeat rejected: HTTP {exc.code}. Check the server logs.") from exc
                except (URLError, TimeoutError) as exc:
                    raise CommandError("Could not reach Central Command.") from exc
                sent += 1
                if count == 0 or sent < count:
                    time.sleep(interval)
        except KeyboardInterrupt:
            self.stdout.write("Stopped sending heartbeats.")
