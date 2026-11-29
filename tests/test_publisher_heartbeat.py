"""The publisher reports each run to the uptime Worker as heartbeat decisions-publisher."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any, cast

import pytest

from solo_decisions import _heartbeat, publisher

MONITOR = {"MONITOR_URL": "https://monitor.test/", "HEARTBEAT_TOKEN": "hb"}


def test_post_sends_job_body_token_and_agent(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[Any] = []

    class Resp:
        def __enter__(self) -> Resp:
            return self

        def __exit__(self, *a: object) -> None:
            return None

    def fake(request: urllib.request.Request, timeout: float) -> Resp:
        calls.append(
            (
                request.full_url,
                request.get_header("Authorization"),
                request.get_header("User-agent"),
                json.loads(cast(bytes, request.data)),
                timeout,
            )
        )
        return Resp()

    monkeypatch.setattr(_heartbeat, "_open", fake)
    _heartbeat.post("decisions-publisher", True, [], MONITOR)
    assert calls == [
        (
            "https://monitor.test/heartbeat/decisions-publisher",
            "Bearer hb",
            "solo-decisions-publisher",
            {"ok": True, "failed": []},
            15.0,
        )
    ]


def test_post_skips_without_config_or_https_and_never_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def boom(request: Any, timeout: float) -> Any:
        raise urllib.error.URLError("down")

    monkeypatch.setattr(_heartbeat, "_open", boom)
    _heartbeat.post("j", True, [], {})
    _heartbeat.post(
        "j", True, [], {"MONITOR_URL": "http://m.test", "HEARTBEAT_TOKEN": "hb"}
    )
    _heartbeat.post("j", True, [], MONITOR)  # network error: logged, not raised


@pytest.fixture
def sent(monkeypatch: pytest.MonkeyPatch) -> list[Any]:
    calls: list[Any] = []
    monkeypatch.setattr(
        _heartbeat,
        "post",
        lambda job, ok, failed, env=None: calls.append((job, ok, failed)),
    )
    return calls


def test_main_reports_missing_config(
    monkeypatch: pytest.MonkeyPatch, sent: list[Any]
) -> None:
    monkeypatch.delenv("DECISIONS_PUBLISHER_TOKEN", raising=False)
    monkeypatch.delenv("EMPIRE_PLATFORM_URL", raising=False)
    assert publisher.main([]) == 2
    assert sent == [("decisions-publisher", False, ["config"])]


@pytest.mark.parametrize(("result", "ok"), [((0, []), True), ((1, ["publish"]), False)])
def test_main_reports_outcome(
    monkeypatch: pytest.MonkeyPatch,
    sent: list[Any],
    result: tuple[int, list[str]],
    ok: bool,
) -> None:
    monkeypatch.setattr(publisher, "_main", lambda argv: result)
    assert publisher.main([]) == result[0]
    assert sent == [("decisions-publisher", ok, result[1])]


def test_main_crash_reports_and_reraises(
    monkeypatch: pytest.MonkeyPatch, sent: list[Any]
) -> None:
    def boom(argv: Any) -> Any:
        raise ValueError("not json")

    monkeypatch.setattr(publisher, "_main", boom)
    with pytest.raises(ValueError, match="not json"):
        publisher.main([])
    assert sent == [("decisions-publisher", False, ["crash"])]


def test_main_db_config_exit_reports_config(
    monkeypatch: pytest.MonkeyPatch, sent: list[Any]
) -> None:
    def no_db(argv: Any) -> Any:
        raise SystemExit("set DECISIONS_DATABASE_URL")

    monkeypatch.setattr(publisher, "_main", no_db)
    with pytest.raises(SystemExit):
        publisher.main([])
    assert sent == [("decisions-publisher", False, ["config"])]


def test_main_help_sends_nothing(
    monkeypatch: pytest.MonkeyPatch, sent: list[Any]
) -> None:
    def helped(argv: Any) -> Any:
        raise SystemExit(0)

    monkeypatch.setattr(publisher, "_main", helped)
    with pytest.raises(SystemExit):
        publisher.main(["--help"])
    assert sent == []
