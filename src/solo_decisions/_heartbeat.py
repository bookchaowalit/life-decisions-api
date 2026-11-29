"""Report a cron run to the uptime Worker (platform-cellkit SPEC-004, same behaviour).

``post(job, ok, failed)`` POSTs ``{ok, failed}`` to ``$MONITOR_URL/heartbeat/<job>`` with
``$HEARTBEAT_TOKEN``. Without either variable it does nothing. It never raises: a lost heartbeat
is logged by error type and never changes the run's outcome.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.parse
import urllib.request
from collections.abc import Mapping
from typing import IO, Any

USER_AGENT = "solo-decisions-publisher"  # the edge WAF answers 403 to Python-urllib
TIMEOUT = 15.0


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: IO[bytes],
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> urllib.request.Request | None:  # a 3xx must never carry the token elsewhere
        return None


def _open(request: urllib.request.Request, timeout: float) -> Any:
    return urllib.request.build_opener(_NoRedirect).open(request, timeout=timeout)


def post(
    job: str, ok: bool, failed: list[str], env: Mapping[str, str] | None = None
) -> None:
    env = os.environ if env is None else env
    url, token = env.get("MONITOR_URL"), env.get("HEARTBEAT_TOKEN")
    if not url or not token:
        return
    try:
        if urllib.parse.urlsplit(url).scheme != "https":
            print(
                json.dumps(
                    {
                        "event": "heartbeat.refused",
                        "reason": "MONITOR_URL must be https",
                    }
                ),
                file=sys.stderr,
            )
            return
        request = urllib.request.Request(
            f"{url.rstrip('/')}/heartbeat/{job}",
            data=json.dumps({"ok": ok, "failed": failed}).encode(),
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": USER_AGENT,
            },
            method="POST",
        )
        with _open(request, TIMEOUT):
            pass
    except Exception as exc:  # noqa: BLE001 - a lost heartbeat never changes the run
        print(
            json.dumps({"event": "heartbeat.failed", "error": type(exc).__name__}),
            file=sys.stderr,
        )
