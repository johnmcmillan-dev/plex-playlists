"""The only module that talks to the Plex server over the network."""
from __future__ import annotations

import requests
from plexapi.exceptions import NotFound, Unauthorized
from plexapi.server import PlexServer

from .config import Config


class PlexUnavailable(Exception):
    """Plex could not be reached, the token was rejected, or the library is missing."""


def connect_server(cfg: Config, server_factory=PlexServer):
    try:
        return server_factory(cfg.url, cfg.token, timeout=10)
    except Unauthorized as e:
        raise PlexUnavailable(f"Plex at {cfg.url} rejected the token (check PLEX_TOKEN): {e}") from e
    except requests.RequestException as e:
        raise PlexUnavailable(
            f"Can't reach Plex at {cfg.url} (is this computer on the home network?): {e}"
        ) from e


def connect(cfg: Config, server_factory=PlexServer):
    """Return the configured music library section."""
    server = connect_server(cfg, server_factory)
    try:
        section = server.library.section(cfg.music_section)
    except NotFound as e:
        raise PlexUnavailable(
            f"Plex at {cfg.url} has no library named '{cfg.music_section}' (check PLEX_MUSIC_SECTION)"
        ) from e
    if getattr(section, "TYPE", None) != "artist":
        raise PlexUnavailable(f"'{cfg.music_section}' isn't a music library (check PLEX_MUSIC_SECTION)")
    return section
