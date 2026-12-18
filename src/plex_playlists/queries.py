"""Read-only queries against a Plex music library section."""
from __future__ import annotations

from collections import Counter
from datetime import date, datetime, time

from plexapi.exceptions import BadRequest, NotFound

from .tracks import DEFAULT_LIMIT, clamp_limit, fetch_tracks, in_section, track_to_dict

NO_SONIC = "No sonic matches — sonic analysis may not have run on this library (or this track) yet."


def _filters(genre=None, artist=None, mood=None, decade=None, min_rating=None) -> dict:
    f = {}
    if genre:
        f["album.genre"] = genre  # Plex keeps genres on albums; tracks rarely carry their own
    if artist:
        f["artist.title"] = artist
    if mood:
        f["track.mood"] = mood
    if decade:
        f["album.decade"] = int(decade)
    if min_rating is not None:
        f["track.userRating>>"] = float(min_rating) - 0.5  # '>>' is strict; ratings move in steps of 1
    return f


def _start(d: date) -> datetime:
    return datetime.combine(d, time.min)


def play_history(section, since: date | None = None, until: date | None = None, genre: str | None = None,
                 artist: str | None = None, min_plays: int = 1, not_played_since: date | None = None,
                 limit: int = DEFAULT_LIMIT) -> list[dict]:
    """Most-played tracks. With since/until, counts only plays inside that window."""
    limit = clamp_limit(limit)
    if since or until:
        events = section.history(mindate=_start(since) if since else None)
        end = _start(until).replace(hour=23, minute=59, second=59) if until else None
        counts = Counter(int(e.ratingKey) for e in events
                         if getattr(e, "ratingKey", None) is not None and e.viewedAt is not None
                         and (end is None or e.viewedAt <= end))
        counts = Counter({k: n for k, n in counts.items() if n >= min_plays})
        if genre or artist:
            allowed = {int(x.ratingKey) for x in section.searchTracks(filters=_filters(genre, artist))}
            counts = Counter({k: n for k, n in counts.items() if k in allowed})
        tracks = fetch_tracks(section, list(counts))
        rows = []
        for k, n in counts.items():
            if k in tracks:  # removed tracks and other libraries' items are skipped
                d = track_to_dict(tracks[k])
                d["play_count"] = n
                rows.append(d)
    else:
        f = _filters(genre, artist)
        f["track.viewCount>>"] = max(1, int(min_plays)) - 1  # '>>' is strict greater-than
        rows = [track_to_dict(x) for x in section.searchTracks(filters=f)]
    if not_played_since:
        cutoff = not_played_since.isoformat()
        rows = [r for r in rows if r["last_played"] is None or r["last_played"] < cutoff]
    rows.sort(key=lambda r: (-r["play_count"], r["artist"] or "", r["title"] or ""))
    return rows[:limit]


def search_library(section, genre: str | None = None, mood: str | None = None, artist: str | None = None,
                   decade: int | None = None, min_rating: float | None = None,
                   sort: str = "random", limit: int = DEFAULT_LIMIT) -> list[dict]:
    """sort: 'random' (default, a fair sample), or a Plex sort like 'track.viewCount:desc'."""
    f = _filters(genre, artist, mood, decade, min_rating)
    found = section.searchTracks(filters=f, sort=sort or "random", maxresults=clamp_limit(limit))
    return [track_to_dict(x) for x in found][: clamp_limit(limit)]


def similar_tracks(section, rating_key: int, limit: int = 40) -> dict:
    missing = {"tracks": [], "note": f"Track {rating_key} isn't in this music library."}
    try:
        seed = section.fetchItem(int(rating_key))
    except NotFound:
        return missing
    if not in_section(section, seed):
        return missing
    try:
        found = seed.sonicallySimilar(limit=clamp_limit(limit))
    except (BadRequest, NotFound):
        return {"tracks": [], "note": NO_SONIC}
    found = [x for x in found if in_section(section, x)]
    if not found:
        return {"tracks": [], "note": NO_SONIC}
    return {"tracks": [track_to_dict(x) for x in found], "note": None}
