"""MCP server exposing Plex music playlist tools to Claude Desktop (stdio)."""
from __future__ import annotations

from datetime import date
from functools import lru_cache

import requests
from mcp.server.mcpserver import MCPServer
from plexapi.exceptions import PlexApiException

from . import playlists, queries
from .client import PlexUnavailable, connect, connect_server
from .config import load_config

app = MCPServer(
    name="plex-playlists",
    instructions=(
        "Build Plex music playlists from the user's own library and play history. "
        "Only use tracks returned by these tools (identified by rating_key). "
        "Always show the user the proposed track list and get their yes before calling save_playlist."
    ),
)


@lru_cache(maxsize=1)
def _server():
    return connect_server(load_config())


@lru_cache(maxsize=1)
def _section():
    cfg = load_config()
    return connect(cfg, server_factory=lambda url, token, timeout: _server())


def _reset_connection() -> None:
    """Forget the cached connection so the next call reconnects (e.g. after leaving the LAN)."""
    for f in (_server, _section):
        clear = getattr(f, "cache_clear", None)
        if clear:
            clear()


def _date(value: str | None, name: str) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"{name} must be a date like YYYY-MM-DD (got '{value}')")


def _safe(fn):
    try:
        return fn()
    except (PlexUnavailable, playlists.PlaylistError, ValueError) as e:
        return {"error": str(e)}
    except PlexApiException as e:
        return {"error": f"Plex said: {e}"}
    except requests.RequestException as e:
        _reset_connection()
        return {"error": f"Lost connection to Plex (is this computer on the home network?): {e}"}


@app.tool(name="play_history", description=(
    "Most-played tracks. since/until (YYYY-MM-DD) count only plays in that window; without them, "
    "lifetime play counts. not_played_since keeps tracks not played since that date. "
    "genre matches album genres. Returns {'tracks': [...]} sorted by play_count."))
def play_history_tool(since: str | None = None, until: str | None = None, genre: str | None = None,
                      artist: str | None = None, min_plays: int = 1, not_played_since: str | None = None,
                      limit: int = 100) -> dict:
    return _safe(lambda: {"tracks": queries.play_history(
        _section(), since=_date(since, "since"), until=_date(until, "until"), genre=genre, artist=artist,
        min_plays=min_plays, not_played_since=_date(not_played_since, "not_played_since"), limit=limit)})


@app.tool(name="search_library", description=(
    "Search the music library by album genre, track mood, artist (name contains), decade (e.g. 1990) "
    "or minimum user rating (0-10, 8 = 4 stars). sort defaults to 'random' for a fair sample; or use "
    "'track.viewCount:desc', 'track.userRating:desc', 'track.addedAt:desc'. Returns {'tracks': [...]}."))
def search_library_tool(genre: str | None = None, mood: str | None = None, artist: str | None = None,
                        decade: int | None = None, min_rating: float | None = None, sort: str = "random",
                        limit: int = 100) -> dict:
    return _safe(lambda: {"tracks": queries.search_library(
        _section(), genre=genre, mood=mood, artist=artist, decade=decade, min_rating=min_rating,
        sort=sort, limit=limit)})


@app.tool(name="similar_tracks", description=(
    "Tracks that sound like the given track (Plex sonic analysis). rating_key comes from another tool. "
    "Returns {'tracks': [...], 'note': ...}."))
def similar_tracks_tool(rating_key: int, limit: int = 40) -> dict:
    return _safe(lambda: queries.similar_tracks(_section(), rating_key, limit=limit))


@app.tool(name="list_playlists", description=(
    "List music playlists. owned=true means this connector created it and may replace it."))
def list_playlists_tool() -> dict:
    return _safe(lambda: {"playlists": playlists.list_playlists(_server())})


@app.tool(name="get_playlist", description="Tracks in a music playlist, by exact title.")
def get_playlist_tool(title: str) -> dict:
    return _safe(lambda: {"tracks": playlists.get_playlist(_server(), title)})


@app.tool(name="save_playlist", description=(
    "Create or replace a music playlist from rating_keys, in order. Only call after showing the user the "
    "track list and getting them to confirm. Replaces only playlists this connector created; "
    "set allow_overwrite_manual=true only if the user explicitly confirms replacing one they made themselves."))
def save_playlist_tool(title: str, rating_keys: list[int], description: str = "",
                       allow_overwrite_manual: bool = False) -> dict:
    return _safe(lambda: playlists.save_playlist(
        _server(), _section(), title, rating_keys, description, allow_overwrite_manual))


def main() -> None:
    app.run("stdio")


if __name__ == "__main__":
    main()
