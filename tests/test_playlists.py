import pytest

from fakes import FakePlaylist, FakeSection, FakeServer, FakeTrack, t
from plex_playlists.playlists import OWNER_TAG, PlaylistError, get_playlist, list_playlists, save_playlist


def sec(ks):
    return FakeSection([t(k) for k in ks])


def test_save_creates_new_with_owner_tag():
    srv = FakeServer()
    res = save_playlist(srv, sec([1, 2]), "Folk Rewind", [1, 2], "slow folk")
    assert res == {"title": "Folk Rewind", "track_count": 2, "action": "created"}
    assert srv.playlists_by_title["Folk Rewind"].summary == f"{OWNER_TAG} slow folk"


def test_save_rejects_unknown_keys_and_saves_nothing():
    srv = FakeServer()
    with pytest.raises(PlaylistError, match="99"):
        save_playlist(srv, sec([1]), "X", [1, 99])
    assert "X" not in srv.playlists_by_title


def test_save_rejects_empty_list():
    with pytest.raises(PlaylistError, match="no tracks"):
        save_playlist(FakeServer(), sec([1]), "X", [])


def test_save_rejects_blank_title():
    with pytest.raises(PlaylistError, match="title"):
        save_playlist(FakeServer(), sec([1]), "  ", [1])


def test_save_refuses_manual_playlist():
    srv = FakeServer(existing={"Road Trip": ("my own", [5])})
    with pytest.raises(PlaylistError, match="not created by this connector"):
        save_playlist(srv, sec([1]), "Road Trip", [1])
    assert srv.playlists_by_title["Road Trip"].keys == [5]


def test_save_overwrites_manual_when_allowed():
    srv = FakeServer(existing={"Road Trip": ("my own", [5])})
    res = save_playlist(srv, sec([1]), "Road Trip", [1], allow_overwrite_manual=True)
    assert res["action"] == "replaced" and srv.playlists_by_title["Road Trip"].keys == [1]


def test_save_refuses_smart_playlist_even_when_allowed():
    srv = FakeServer()
    srv.pls.append(FakePlaylist("Smart", OWNER_TAG, [FakeTrack(5)], smart=True, server=srv))
    with pytest.raises(PlaylistError, match="smart"):
        save_playlist(srv, sec([1]), "Smart", [1], allow_overwrite_manual=True)


def test_save_replaces_owned_playlist():
    srv = FakeServer(existing={"Weekly": (OWNER_TAG + " old", [5])})
    res = save_playlist(srv, sec([1, 2]), "Weekly", [1, 2], "new")
    assert res == {"title": "Weekly", "track_count": 2, "action": "replaced"}
    assert srv.playlists_by_title["Weekly"].keys == [1, 2]
    assert srv.playlists_by_title["Weekly"].summary == f"{OWNER_TAG} new"


def test_save_dedupes_preserving_order():
    srv = FakeServer()
    save_playlist(srv, sec([1, 2]), "D", [2, 1, 2])
    assert srv.playlists_by_title["D"].keys == [2, 1]


def test_list_playlists_marks_owned():
    srv = FakeServer(existing={"Mine": (OWNER_TAG, [1, 2]), "Hand": ("", [3])})
    assert sorted(list_playlists(srv), key=lambda r: r["title"]) == [
        {"title": "Hand", "track_count": 1, "owned": False},
        {"title": "Mine", "track_count": 2, "owned": True},
    ]


def test_get_playlist_returns_tracks_or_raises():
    srv = FakeServer(existing={"Mine": (OWNER_TAG, [1, 2])})
    assert [r["rating_key"] for r in get_playlist(srv, "Mine")] == [1, 2]
    with pytest.raises(PlaylistError, match="Nope"):
        get_playlist(srv, "Nope")


def test_save_rejects_items_from_other_libraries():
    movie = FakeTrack(50, type="movie", librarySectionID=3)
    other_music = FakeTrack(60, librarySectionID=2)
    s = FakeSection([t(1)], foreign=[movie, other_music])
    srv = FakeServer()
    with pytest.raises(PlaylistError) as e:
        save_playlist(srv, s, "X", [1, 50, 60])
    assert "50" in str(e.value) and "60" in str(e.value)
    assert srv.titles() == []


def test_replace_keeps_old_playlist_if_create_fails():
    srv = FakeServer(existing={"Weekly": (OWNER_TAG + " old", [5])}, fail_create=True)
    with pytest.raises(Exception):
        save_playlist(srv, sec([1]), "Weekly", [1])
    assert srv.playlists_by_title["Weekly"].keys == [5]


def test_replace_leaves_exactly_one_playlist_with_title():
    srv = FakeServer(existing={"Weekly": (OWNER_TAG + " old", [5, 5])})
    save_playlist(srv, sec([1, 2]), "Weekly", [1, 2])
    assert srv.titles() == ["Weekly"] and srv.playlists_by_title["Weekly"].keys == [1, 2]


def test_save_fetches_in_batches_of_100():
    s = sec(range(1, 251))
    calls = []
    orig = s.fetchItems
    s.fetchItems = lambda ks: (calls.append(len(ks)), orig(ks))[1]
    save_playlist(FakeServer(), s, "Big", list(range(1, 251)))
    assert max(calls) <= 100
