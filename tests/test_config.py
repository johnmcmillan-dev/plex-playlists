import pytest
from plex_playlists.config import load_config


def test_load_config_defaults_section():
    cfg = load_config({"PLEX_URL": "http://h:32400", "PLEX_TOKEN": "t"})
    assert cfg.music_section == "Music"
    assert cfg.url == "http://h:32400" and cfg.token == "t"


def test_load_config_missing_token_raises():
    with pytest.raises(ValueError, match="PLEX_TOKEN"):
        load_config({"PLEX_URL": "http://h:32400"})


def test_load_config_missing_url_raises():
    with pytest.raises(ValueError, match="PLEX_URL"):
        load_config({"PLEX_TOKEN": "t"})


def test_load_config_reads_documents_env_file(tmp_path, monkeypatch):
    for k in ("PLEX_URL", "PLEX_TOKEN", "PLEX_MUSIC_SECTION", "PLEX_ENV_FILE"):
        monkeypatch.delenv(k, raising=False)
    d = tmp_path / "Documents" / "plex-playlists"
    d.mkdir(parents=True)
    (d / ".env").write_text("PLEX_URL=http://10.0.0.5:32400\nPLEX_TOKEN=abc\nPLEX_MUSIC_SECTION=Tunes\n")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    cfg = load_config()
    assert (cfg.url, cfg.token, cfg.music_section) == ("http://10.0.0.5:32400", "abc", "Tunes")


def test_load_config_env_file_override(tmp_path, monkeypatch):
    for k in ("PLEX_URL", "PLEX_TOKEN", "PLEX_MUSIC_SECTION"):
        monkeypatch.delenv(k, raising=False)
    f = tmp_path / "custom.env"
    f.write_text("PLEX_URL=http://x:1\nPLEX_TOKEN=t2\n")
    monkeypatch.setenv("PLEX_ENV_FILE", str(f))
    monkeypatch.setenv("HOME", str(tmp_path / "nohome"))
    assert load_config().token == "t2"
