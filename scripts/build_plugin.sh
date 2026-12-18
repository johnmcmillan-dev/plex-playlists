#!/usr/bin/env bash
# Build dist/plex-playlists.plugin (a zip Claude Desktop can install) from the committed files.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p dist
rm -f dist/plex-playlists.plugin
git archive --format=zip -o dist/plex-playlists.plugin HEAD \
  .claude-plugin .mcp.json skills src README.md LICENSE
echo "Built dist/plex-playlists.plugin"
