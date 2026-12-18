"""Small stand-ins shaped like plexapi objects, so tests need no live Plex."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Tag:
    tag: str


class FakeBadRequest(Exception):
    pass


@dataclass
class FakeTrack:
    ratingKey: int
    title: str = "Song"
    grandparentTitle: str | None = "Artist"
    parentTitle: str | None = "Album"
    year: int | None = 2000
    genres: list = field(default_factory=list)
    moods: list = field(default_factory=list)
    viewCount: int | None = 0
    lastViewedAt: datetime | None = None
    addedAt: datetime | None = None
    duration: int | None = 180000
    similar: list = field(default_factory=list)
    sonic_error: bool = False
    type: str = "track"
    librarySectionID: int = 1
    parentYear: int | None = None

    @property
    def _data(self):
        class D:  # mimics the raw XML element plexapi keeps
            pass
        d = D()
        d.attrib = {"parentYear": str(self.parentYear)} if self.parentYear else {}
        return d

    def sonicallySimilar(self, limit=None, **kw):
        if self.sonic_error:
            from plexapi.exceptions import BadRequest
            raise BadRequest("no sonic analysis")
        return self.similar[:limit] if limit else list(self.similar)


@dataclass
class FakeEvent:
    ratingKey: int
    viewedAt: datetime


def t(key, plays=0, last=None, genres=(), moods=(), artist="Artist", **kw):
    """Build a FakeTrack; `last` is an ISO date string."""
    return FakeTrack(
        ratingKey=key,
        title=f"Song {key}",
        grandparentTitle=artist,
        viewCount=plays,
        lastViewedAt=datetime.fromisoformat(last) if last else None,
        genres=[Tag(g) for g in genres],
        moods=[Tag(m) for m in moods],
        **kw,
    )


class FakeSection:
    """Records the filters it was searched with; returns tracks matching the simple ones."""

    key = 1
    TYPE = "artist"

    def __init__(self, tracks, events=(), foreign=()):
        self.tracks = {tr.ratingKey: tr for tr in tracks}
        # Items in other libraries: real fetchItem(s) hits /library/metadata and still returns them.
        self.foreign = {tr.ratingKey: tr for tr in foreign}
        self.sorts = []
        self.events = list(events)
        self.search_calls = []
        self.history_calls = []

    def searchTracks(self, filters=None, sort=None, maxresults=None, **kw):
        filters = filters or {}
        self.search_calls.append(filters)
        self.sorts.append(sort)
        out = list(self.tracks.values())
        g = filters.get("album.genre")
        if g:
            out = [x for x in out if g.lower() in [y.tag.lower() for y in x.genres]]
        a = filters.get("artist.title")
        if a:
            out = [x for x in out if (x.grandparentTitle or "").lower() == a.lower()]
        m = filters.get("track.mood")
        if m:
            out = [x for x in out if m.lower() in [y.tag.lower() for y in x.moods]]
        vc = filters.get("track.viewCount>>")  # plexapi '>>' is strictly greater-than
        if vc is not None:
            out = [x for x in out if (x.viewCount or 0) > vc]
        if any(k.endswith(">>=") for k in filters):
            raise AssertionError("'>>=' is strict greater-than in plexapi; use '>>' with an adjusted value")
        return out

    def history(self, maxresults=None, mindate=None):
        self.history_calls.append(mindate)
        return [e for e in self.events if mindate is None or e.viewedAt >= mindate]

    def fetchItem(self, key):
        from plexapi.exceptions import NotFound
        every = {**self.foreign, **self.tracks}
        if int(key) not in every:
            raise NotFound(f"{key}")
        return every[int(key)]

    def fetchItems(self, keys):
        every = {**self.foreign, **self.tracks}
        return [every[k] for k in keys if k in every]


class FakePlaylist:
    def __init__(self, title, summary="", tracks=(), smart=False, server=None):
        self.title, self.summary, self.smart = title, summary, smart
        self._items = list(tracks)
        self._server = server

    def delete(self):
        self._server.pls.remove(self)

    @property
    def keys(self):
        return [int(x.ratingKey) for x in self._items]

    @property
    def leafCount(self):
        return len(self._items)

    def items(self):
        return list(self._items)

    def editSummary(self, summary, locked=True):
        self.summary = summary


class FakeServer:
    def __init__(self, existing=None, fail_create=False):
        """existing: {title: (summary, [ratingKeys])}"""
        self.pls = [FakePlaylist(title, summ, [FakeTrack(k) for k in ks], server=self)
                    for title, (summ, ks) in (existing or {}).items()]
        self.fail_create = fail_create

    @property
    def playlists_by_title(self):
        return {p.title: p for p in self.pls}

    def titles(self):
        return [p.title for p in self.pls]

    def playlists(self, playlistType=None, **kw):
        return list(self.pls)

    def createPlaylist(self, title, items=None, **kw):
        if self.fail_create:
            from plexapi.exceptions import BadRequest
            raise BadRequest("boom")
        if not items:
            raise ValueError("Plex needs at least one item")
        pl = FakePlaylist(title, "", items, server=self)
        self.pls.append(pl)
        return pl
