"""Plugin entry point: put the package on the path and start the MCP server over stdio."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from plex_playlists.server import main  # noqa: E402

if __name__ == "__main__":
    main()
