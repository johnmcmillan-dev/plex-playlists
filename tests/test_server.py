import asyncio
from datetime import date

import pytest

from fakes import FakeEvent, FakeSection, FakeServer, t
from plex_playlists import server
from plex_playlists.client import PlexUnavailable


def test_tools_registered():
    names = {tool.name for tool in asyncio.run(server.app.list_tools())}
    assert names == {"play_history", "search_library", "similar_tracks", "list_playlists",
                     "get_playlist", "save_playlist"}


def test_save_tool_description_requires_confirmation():
    tools = {tool.name: tool for tool in asyncio.run(server.app.list_tools())}
    assert "confirm" in tools["save_playlist"].description.lower()


def _boom():
    raise PlexUnavailable("Can't reach Plex at http://h:32400")


def test_unreachable_plex_returns_readable_error(monkeypatch):
    monkeypatch.setattr(server, "_section", _boom)
    assert server.play_history_tool() == {"error": "Can't reach Plex at http://h:32400"}


@pytest.fixture
def fake(monkeypatch):
    sec = FakeSection([t(1, plays=4), t(2, plays=9)])
    srv = FakeServer()
    monkeypatch.setattr(server, "_section", lambda: sec)
    monkeypatch.setattr(server, "_server", lambda: srv)
    return sec, srv


def test_play_history_tool_returns_tracks(fake):
    out = server.play_history_tool(limit=1)
    assert [r["rating_key"] for r in out["tracks"]] == [2]


def test_bad_date_is_readable_error(fake):
    out = server.play_history_tool(since="last year")
    assert "YYYY-MM-DD" in out["error"]


def test_save_tool_error_is_readable(fake):
    out = server.save_playlist_tool(title="X", rating_keys=[99])
    assert "99" in out["error"]


def test_save_tool_creates(fake):
    _, srv = fake
    assert server.save_playlist_tool(title="Mix", rating_keys=[1, 2])["action"] == "created"
    assert srv.playlists_by_title["Mix"].keys == [1, 2]


def test_plexapi_error_after_connect_is_readable(monkeypatch):
    from plexapi.exceptions import BadRequest
    class Sec:
        def searchTracks(self, **kw):
            raise BadRequest("Unknown filter field 'track.mood'")
    monkeypatch.setattr(server, "_section", lambda: Sec())
    out = server.search_library_tool(mood="Mellow")
    assert "Plex" in out["error"] and "track.mood" in out["error"]


def test_lost_connection_after_connect_is_readable(monkeypatch):
    import requests
    class Sec:
        def searchTracks(self, **kw):
            raise requests.ConnectionError("down")
    monkeypatch.setattr(server, "_section", lambda: Sec())
    out = server.search_library_tool()
    assert "lost connection" in out["error"].lower()
