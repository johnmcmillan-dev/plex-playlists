import pytest
import requests
from plexapi.exceptions import Unauthorized
from plex_playlists.config import Config
from plex_playlists.client import connect, PlexUnavailable


def test_connect_wraps_network_errors():
    def boom(url, token, timeout):
        raise requests.ConnectionError("refused")
    with pytest.raises(PlexUnavailable, match="http://h:32400"):
        connect(Config("http://h:32400", "t", "Music"), server_factory=boom)


def test_connect_wraps_bad_token():
    def bad(url, token, timeout):
        raise Unauthorized("401")
    with pytest.raises(PlexUnavailable, match="token"):
        connect(Config("http://h:32400", "t", "Music"), server_factory=bad)


def test_connect_returns_named_section():
    class Lib:
        def section(self, name):
            return f"section:{name}"
    Lib.section = lambda self, name: type("S", (), {"TYPE": "artist", "name": name})()
    class Srv:
        library = Lib()
    assert connect(Config("u", "t", "Tunes"), server_factory=lambda u, t, timeout: Srv()).name == "Tunes"


def test_connect_rejects_non_music_library():
    class Sec:
        TYPE = "movie"
    class Lib:
        def section(self, name):
            return Sec()
    class Srv:
        library = Lib()
    with pytest.raises(PlexUnavailable, match="isn't a music library"):
        connect(Config("u", "t", "Movies"), server_factory=lambda u, t, timeout: Srv())


def test_autoreload_disabled_for_plexapi_objects():
    import plex_playlists  # noqa: F401  (sets the env var on import)
    from plexapi import CONFIG
    assert CONFIG.get("plexapi.autoreload", True, bool) is False
