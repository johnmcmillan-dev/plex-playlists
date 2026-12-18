# plex-playlists

A Claude plugin (local MCP server) that builds **Plex music playlists from your own library and play history**. Playlists it saves show up in Plexamp right away.

You can ask Claude things like:
- "Make a playlist of my most-played tracks from 2026"
- "Most-played country from last year that I haven't played since September"
- "30 tracks that sound like *[song]*"
- "Refresh my *Weekly Rewind* playlist"

Claude shows you the track list first and only saves after you say yes.

## What it can do

| Tool | What it does |
|---|---|
| `play_history` | Most-played tracks. An optional date window counts only plays inside it. Can also filter by genre, artist, or "not played since". |
| `search_library` | Finds tracks by album genre, mood, artist, decade or rating. Results are a random sample by default. |
| `similar_tracks` | Finds tracks that sound like a given one, using Plex sonic analysis. |
| `list_playlists` / `get_playlist` | Lists or reads your existing music playlists. |
| `save_playlist` | Creates a playlist, or replaces one this plugin made earlier. |

**Safety:**
- It only uses tracks from your configured music library.
- It only ever writes playlists, nothing else.
- It won't touch a playlist you made yourself unless you explicitly confirm.
- It never edits smart playlists.
- Playlists it creates have `[plex-playlists]` at the start of their description. That's how it recognises its own, so leave the prefix alone.
- To replace a playlist, it saves the new version first and then deletes the old one. If you had the old one pinned in Plexamp, you'll need to pin it again.

## Requirements

- A Plex Media Server with a music library. Sonic analysis must be turned on for "sounds like" results.
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Claude Desktop or Claude Code, running on a computer that can reach your Plex server.

## Setup

### 1. Get your Plex token

1. In Plex Web, open any track.
2. Click **⋯ → Get Info → View XML**.
3. Copy the `X-Plex-Token=` value from the address bar.

Treat the token like a password.

### 2. Create the settings file

Create `Documents/plex-playlists/.env` in your home folder (for example `C:\Users\<you>\Documents\plex-playlists\.env`):

```
PLEX_URL=http://<plex-server-lan-ip>:32400
PLEX_TOKEN=<your token>
PLEX_MUSIC_SECTION=Music
```

- `PLEX_MUSIC_SECTION` is your music library's name exactly as Plex shows it.
- To keep the file somewhere else, set the `PLEX_ENV_FILE` environment variable to its full path.

### 3. Install the plugin

**Claude Desktop:** download `plex-playlists.plugin` from the [latest release](https://github.com/johnmcmillan-dev/plex-playlists/releases/latest) and open it in Claude Desktop to install it. Or build it yourself with `scripts/build_plugin.sh`.

**Claude Code:**
```
/plugin marketplace add johnmcmillan-dev/plex-playlists
/plugin install plex-playlists@plex-playlists
```

The first start downloads its Python dependencies, so the first request can take a minute.

### 4. Try it

Ask Claude to "list my Plex playlists".

## Troubleshooting

| Message | Fix |
|---|---|
| Can't reach Plex at … | The computer isn't on the same network as Plex (or the VPN is off), or `PLEX_URL` is wrong. |
| …rejected the token | Get a fresh `PLEX_TOKEN`. |
| …has no library named … / isn't a music library | Fix `PLEX_MUSIC_SECTION`. |
| No sonic matches | Sonic analysis hasn't run on that library or track yet. |
| Plex said: … unknown filter … | That filter isn't available on your Plex version. Try asking without it. |

**Windows notes:**
- **Microsoft Store version of Claude Desktop:** it may ignore servers added to `claude_desktop_config.json`. Install this as a plugin instead.
- **Antivirus or Defender ASR rules:** these can block uv's Python. If the plugin won't start, check Defender's Operational log for event 1121.

## Development

```
uv sync
uv run pytest
```

The repository is both the Python project and the plugin. `.claude-plugin/` holds the manifest and marketplace entry, `.mcp.json` starts the server through `src/run.py`, and `skills/` holds the playlist-building guidance for Claude.

## License

MIT
