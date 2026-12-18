from datetime import date, datetime

from fakes import FakeEvent, FakeSection, t
from plex_playlists.queries import play_history, search_library, similar_tracks
from plex_playlists.tracks import clamp_limit, track_to_dict
from fakes import FakeTrack


def keys(rows):
    return [r["rating_key"] for r in rows]


def test_track_to_dict_handles_missing_fields():
    d = track_to_dict(FakeTrack(ratingKey=1, title="A", year=None, genres=[], lastViewedAt=None,
                                viewCount=None, grandparentTitle=None, duration=None))
    assert d["year"] is None and d["genres"] == [] and d["play_count"] == 0
    assert d["last_played"] is None and d["artist"] is None and d["duration_s"] is None


def test_track_to_dict_fields():
    d = track_to_dict(t(7, plays=3, last="2026-05-04T10:00:00", genres=["Folk"], moods=["Mellow"]))
    assert d == {"rating_key": 7, "title": "Song 7", "artist": "Artist", "album": "Album", "year": 2000,
                 "genres": ["Folk"], "moods": ["Mellow"], "play_count": 3, "last_played": "2026-05-04",
                 "added": None, "duration_s": 180}


def test_limit_clamped():
    assert clamp_limit(0) == 1 and clamp_limit(9999) == 500 and clamp_limit(40) == 40


def test_play_history_sorted_by_plays_and_min_plays_sent_to_plex():
    s = FakeSection([t(1, plays=9), t(2, plays=20), t(3, plays=0)])
    out = play_history(s)
    assert keys(out) == [2, 1]
    assert s.search_calls[0]["track.viewCount>>"] == 0  # '>>' is strict: >0 means played at least once


def test_play_history_not_played_since_filters():
    s = FakeSection([t(1, plays=9, last="2026-06-01"), t(2, plays=20, last="2026-12-10"),
                     t(3, plays=5, last="2026-05-01")])
    assert keys(play_history(s, not_played_since=date(2026, 9, 1))) == [1, 3]


def test_play_history_genre_uses_album_genre_filter():
    s = FakeSection([t(1, plays=3, genres=["Country"]), t(2, plays=3, genres=["Rock"])])
    assert keys(play_history(s, genre="country")) == [1]
    assert s.search_calls[0]["album.genre"] == "country"


def test_play_history_window_counts_plays_inside_dates():
    tracks = [t(1, plays=50), t(2, plays=2), t(3, plays=9)]
    ev = [FakeEvent(2, datetime(2025, 3, 1)), FakeEvent(2, datetime(2025, 4, 1)),
          FakeEvent(1, datetime(2025, 5, 1)), FakeEvent(3, datetime(2026, 2, 1))]
    s = FakeSection(tracks, ev)
    out = play_history(s, since=date(2025, 1, 1), until=date(2025, 12, 31))
    assert keys(out) == [2, 1]
    assert [r["play_count"] for r in out] == [2, 1]
    assert s.history_calls == [datetime(2025, 1, 1)]


def test_play_history_window_with_genre_intersects():
    s = FakeSection([t(1, genres=["Folk"]), t(2, genres=["Rock"])],
                    [FakeEvent(1, datetime(2025, 3, 1)), FakeEvent(2, datetime(2025, 3, 1))])
    assert keys(play_history(s, since=date(2025, 1, 1), genre="Folk")) == [1]


def test_play_history_limit():
    s = FakeSection([t(i, plays=i) for i in range(1, 20)])
    assert len(play_history(s, limit=5)) == 5


def test_search_library_passes_filters():
    s = FakeSection([t(1, genres=["Folk"], moods=["Mellow"]), t(2, genres=["Folk"])])
    out = search_library(s, genre="Folk", mood="Mellow", decade=1990, min_rating=8)
    assert keys(out) == [1]
    f = s.search_calls[0]
    assert f["album.decade"] == 1990 and f["track.userRating>>"] == 7.5


def test_similar_tracks_returns_matches():
    seed = t(1, similar=[t(2), t(3)])
    res = similar_tracks(FakeSection([seed]), 1, limit=1)
    assert keys(res["tracks"]) == [2] and res["note"] is None


def test_similar_tracks_without_sonic_analysis_returns_note():
    res = similar_tracks(FakeSection([t(1, sonic_error=True)]), 1)
    assert res["tracks"] == [] and "sonic analysis" in res["note"].lower()


def test_similar_tracks_unknown_seed():
    res = similar_tracks(FakeSection([]), 42)
    assert res["tracks"] == [] and "42" in res["note"]


def test_play_history_window_fetches_in_chunks():
    tracks = [t(i) for i in range(1, 451)]
    s = FakeSection(tracks, [FakeEvent(i, datetime(2025, 3, 1)) for i in range(1, 451)])
    calls = []
    orig = s.fetchItems
    s.fetchItems = lambda ks: (calls.append(len(ks)), orig(ks))[1]
    out = play_history(s, since=date(2025, 1, 1), limit=500)
    assert len(out) == 450 and max(calls) <= 100


def test_play_history_min_plays_counts_tracks_played_exactly_that_often():
    s = FakeSection([t(1, plays=1), t(2, plays=5), t(3, plays=4)])
    assert keys(play_history(s)) == [2, 3, 1]
    assert keys(play_history(s, min_plays=5)) == [2]


def test_play_history_window_skips_events_without_key():
    s = FakeSection([t(1)], [FakeEvent(None, datetime(2025, 3, 1)), FakeEvent(1, datetime(2025, 3, 1))])
    assert keys(play_history(s, since=date(2025, 1, 1))) == [1]


def test_play_history_window_ignores_other_library_items():
    s = FakeSection([t(1)], [FakeEvent(1, datetime(2025, 3, 1)), FakeEvent(9, datetime(2025, 3, 1))],
                    foreign=[FakeTrack(9, librarySectionID=2)])
    assert keys(play_history(s, since=date(2025, 1, 1))) == [1]


def test_search_library_default_sort_is_random():
    s = FakeSection([t(1)])
    search_library(s, genre="Folk")
    assert s.sorts == ["random"]


def test_search_library_sort_passthrough():
    s = FakeSection([t(1)])
    search_library(s, sort="track.viewCount:desc")
    assert s.sorts == ["track.viewCount:desc"]


def test_similar_tracks_seed_from_other_library_rejected():
    s = FakeSection([], foreign=[FakeTrack(9, librarySectionID=2, similar=[FakeTrack(10, librarySectionID=2)])])
    res = similar_tracks(s, 9)
    assert res["tracks"] == [] and "9" in res["note"]


def test_similar_tracks_drops_results_from_other_libraries():
    seed = t(1, similar=[t(2), FakeTrack(3, librarySectionID=2)])
    assert keys(similar_tracks(FakeSection([seed]), 1)["tracks"]) == [2]


def test_track_year_falls_back_to_album_year():
    assert track_to_dict(FakeTrack(1, year=None, parentYear=1994))["year"] == 1994
