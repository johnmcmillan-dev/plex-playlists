"""Turn plexapi tracks into plain dicts Claude can read."""
from __future__ import annotations

DEFAULT_LIMIT = 100
MAX_LIMIT = 500


def clamp_limit(n: int) -> int:
    return max(1, min(MAX_LIMIT, int(n)))


BATCH = 100  # plexapi pages /library/metadata lookups at 100; stay at or under it


def in_section(section, item) -> bool:
    """True only for tracks that live in this music library (fetchItem(s) searches the whole server)."""
    return getattr(item, "type", None) == "track" and getattr(item, "librarySectionID", None) == section.key


def fetch_tracks(section, keys: list[int]) -> dict:
    """ratingKey -> track, for keys that are tracks in this library; others are simply absent."""
    out = {}
    for i in range(0, len(keys), BATCH):
        for x in section.fetchItems(keys[i:i + BATCH]):
            if in_section(section, x):
                out[int(x.ratingKey)] = x
    return out


def _year(t):
    y = getattr(t, "year", None)
    if y:
        return y
    raw = getattr(getattr(t, "_data", None), "attrib", {}) or {}
    try:
        return int(raw.get("parentYear")) if raw.get("parentYear") else None
    except ValueError:
        return None


def _iso(dt):
    return dt.date().isoformat() if dt else None


def track_to_dict(t) -> dict:
    duration = getattr(t, "duration", None)
    return {
        "rating_key": int(t.ratingKey),
        "title": t.title,
        "artist": getattr(t, "grandparentTitle", None),
        "album": getattr(t, "parentTitle", None),
        "year": _year(t),
        "genres": [g.tag for g in (getattr(t, "genres", None) or [])],
        "moods": [m.tag for m in (getattr(t, "moods", None) or [])],
        "play_count": getattr(t, "viewCount", None) or 0,
        "last_played": _iso(getattr(t, "lastViewedAt", None)),
        "added": _iso(getattr(t, "addedAt", None)),
        "duration_s": round(duration / 1000) if duration else None,
    }
