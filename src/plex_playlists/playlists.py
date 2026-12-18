"""Playlist reads and the one write this connector is allowed to make."""
from __future__ import annotations

from .tracks import fetch_tracks, track_to_dict

OWNER_TAG = "[plex-playlists]"


class PlaylistError(ValueError):
    pass


def _audio_playlists(server):
    return server.playlists(playlistType="audio")


def _find(server, title: str):
    for pl in _audio_playlists(server):
        if pl.title == title:
            return pl
    return None


def _owned(pl) -> bool:
    return (pl.summary or "").startswith(OWNER_TAG)


def list_playlists(server) -> list[dict]:
    return [{"title": pl.title, "track_count": pl.leafCount or 0, "owned": _owned(pl)}
            for pl in _audio_playlists(server)]


def get_playlist(server, title: str) -> list[dict]:
    pl = _find(server, title)
    if pl is None:
        raise PlaylistError(f"No music playlist named '{title}'.")
    return [track_to_dict(x) for x in pl.items()]


def save_playlist(server, section, title: str, rating_keys: list[int], description: str = "",
                  allow_overwrite_manual: bool = False) -> dict:
    title = (title or "").strip()
    if not title:
        raise PlaylistError("Playlist title can't be blank.")
    keys = list(dict.fromkeys(int(k) for k in rating_keys))
    if not keys:
        raise PlaylistError("There are no tracks to save.")

    found = fetch_tracks(section, keys)
    missing = [k for k in keys if k not in found]
    if missing:
        raise PlaylistError(f"These tracks aren't in the music library, nothing was saved: {missing}")
    tracks = [found[k] for k in keys]
    summary = f"{OWNER_TAG} {description}".strip()

    existing = _find(server, title)
    if existing is None:
        pl = server.createPlaylist(title, items=tracks)
        pl.editSummary(summary)
        return {"title": title, "track_count": len(tracks), "action": "created"}

    if existing.smart:
        raise PlaylistError(f"'{title}' is a smart playlist; pick a different title.")
    if not _owned(existing) and not allow_overwrite_manual:
        raise PlaylistError(
            f"'{title}' exists and was not created by this connector. Pick another title, "
            "or confirm with the user before replacing it (allow_overwrite_manual=True)."
        )
    # Build the new playlist first; only then remove the old one. If creating fails, the old
    # playlist is untouched. (Plex allows two playlists with the same title for that moment.)
    pl = server.createPlaylist(title, items=tracks)
    pl.editSummary(summary)
    try:
        existing.delete()
    except Exception as e:
        raise PlaylistError(
            f"Saved the new '{title}', but couldn't remove the old one, so there are now two "
            f"playlists with that title. Delete the older one in Plexamp. ({e})"
        ) from e
    return {"title": title, "track_count": len(tracks), "action": "replaced"}
