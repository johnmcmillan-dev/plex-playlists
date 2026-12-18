---
name: plex-playlists
description: This skill should be used when the user asks to "make a playlist", "build a Plex playlist", "create a Plexamp mix", "what have I been listening to", "songs that sound like this", "refresh my weekly mix", or otherwise wants playlists built from their Plex music library or play history.
---

# Building Plex playlists

Use the plex connector tools. Every track must come from those tools (identified by `rating_key`); never invent or suggest tracks outside the library.

## Workflow

1. Turn the request into tool calls:
   - Play history ("most played", "last year", "haven't heard in a while") → `play_history` with `since`/`until`/`not_played_since` as YYYY-MM-DD.
   - Style or era ("90s country", "mellow folk") → `search_library` with genre/mood/decade; keep the default random sort for a fair pool.
   - "Sounds like X" → find X's rating_key with a search, then `similar_tracks`.
   - Combine calls when the ask mixes these, then curate from the pool.
2. Curate: vary artists (avoid more than 2–3 tracks per artist unless asked), keep the requested length or track count, and order for flow.
3. Show the proposed list as a numbered table (title, artist, album/year) with total count and approximate length. Ask for a yes before saving.
4. Save with `save_playlist` only after the user confirms. Pass a short description of what the mix is.
5. If `save_playlist` refuses because the title belongs to a hand-made playlist, ask whether to pick another title or replace it; set `allow_overwrite_manual` only on an explicit yes.

## Errors

Relay tool `error` messages plainly. "Can't reach Plex" usually means the laptop is off the home network. A "Plex said: …" error naming a filter means that filter isn't available on this server; retry without it and say so.
