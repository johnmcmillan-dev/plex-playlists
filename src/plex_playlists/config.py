"""Settings for the Plex connector, read from the environment or a .env file."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping


@dataclass(frozen=True)
class Config:
    url: str
    token: str
    music_section: str = "Music"


def _env_files() -> list[Path]:
    """Where to look for .env: PLEX_ENV_FILE, Documents\\plex-playlists, then next to the code."""
    files = []
    if os.environ.get("PLEX_ENV_FILE"):
        files.append(Path(os.environ["PLEX_ENV_FILE"]))
    files.append(Path(os.path.expanduser("~")) / "Documents" / "plex-playlists" / ".env")
    here = Path(__file__).resolve()
    files += [here.parents[2] / ".env", here.parents[1] / ".env"]
    return files


def load_config(env: Mapping[str, str] | None = None) -> Config:
    if env is None:
        from dotenv import load_dotenv

        # First match wins; real environment variables always take precedence.
        for candidate in _env_files():
            if candidate.is_file():
                load_dotenv(candidate, override=False)
                break
        env = os.environ
    url = (env.get("PLEX_URL") or "").strip().rstrip("/")
    token = (env.get("PLEX_TOKEN") or "").strip()
    if not url:
        raise ValueError("PLEX_URL is not set (add it to .env)")
    if not token:
        raise ValueError("PLEX_TOKEN is not set (add it to .env)")
    section = (env.get("PLEX_MUSIC_SECTION") or "Music").strip() or "Music"
    return Config(url=url, token=token, music_section=section)
