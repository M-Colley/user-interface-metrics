"""Unit tests of robots_status (RFC 9309) with a patched fetch; no network access."""

import pytest

pytest.importorskip("playwright")
pytest.importorskip("protego")

from uim import capture as cap

ROBOTS = "User-agent: *\nDisallow: /private\n\nUser-agent: badbot\nDisallow: /\n"


def patch(monkeypatch, status, body=""):
    seen = []

    def fetch(url, timeout):
        seen.append(url)
        return status, body

    monkeypatch.setattr(cap, "_fetch_robots", fetch)
    return seen


def test_allowed_and_disallowed_paths(monkeypatch):
    seen = patch(monkeypatch, 200, ROBOTS)
    assert cap.robots_status("https://example.org/page") == "allowed"
    assert cap.robots_status("https://example.org/private/x") == "disallowed"
    assert seen[0] == "https://example.org/robots.txt"


def test_user_agent_groups(monkeypatch):
    patch(monkeypatch, 200, ROBOTS)
    assert cap.robots_status("https://example.org/page", user_agent="badbot") == "disallowed"


@pytest.mark.parametrize("status", [404, 410, 403])
def test_client_errors_mean_allowed(monkeypatch, status):
    patch(monkeypatch, status)
    assert cap.robots_status("https://example.org/private") == "allowed"


@pytest.mark.parametrize("status", [500, 503, None])
def test_server_errors_and_network_errors_mean_unreachable(monkeypatch, status):
    patch(monkeypatch, status)
    assert cap.robots_status("https://example.org/") == "unreachable"


def test_robots_url_keeps_scheme_and_port(monkeypatch):
    seen = patch(monkeypatch, 404)
    cap.robots_status("http://example.org:8080/a/b?q=1")
    assert seen == ["http://example.org:8080/robots.txt"]


def test_wildcards_and_longest_match(monkeypatch):
    patch(monkeypatch, 200, "User-agent: *\nDisallow: /*\n")
    assert cap.robots_status("https://example.org/") == "disallowed"
    patch(monkeypatch, 200, "User-agent: *\nAllow: /$\nDisallow: /\n")
    assert cap.robots_status("https://example.org/") == "allowed"
    assert cap.robots_status("https://example.org/page") == "disallowed"
