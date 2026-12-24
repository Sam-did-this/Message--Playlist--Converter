#!/usr/bin/env python3
"""Remove every playlist from your Spotify library.

    python clear_playlists.py                    list only, removes nothing
    python clear_playlists.py --delete           back up the list, confirm, remove
    python clear_playlists.py --delete --mine    only playlists you created
    python clear_playlists.py --delete --keep "Dec" "Gym"
                                                 keep these (exact name or ID)
    python clear_playlists.py --env /path/.env   use a specific .env file

Needs: pip install spotipy python-dotenv
"""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import spotipy
from dotenv import load_dotenv
from spotipy.oauth2 import SpotifyOAuth

ENV_LOCATIONS = [
    Path.cwd() / ".env",
    Path(__file__).resolve().parent / ".env",
]
# Own token file, so the login of your other Spotify script is left alone.
TOKEN_CACHE = Path.home() / ".cache/spotify-clear-playlists.json"
BACKUP_DIR = Path.home() / "spotify-backups"

SCOPES = " ".join([
    "playlist-read-private",
    "playlist-read-collaborative",
    "playlist-modify-public",
    "playlist-modify-private",
])
BATCH_SIZE = 40  # Spotify's maximum per request


def load_credentials(env_path):
    """Read the .env file and return (client_id, client_secret, redirect_uri)."""
    if env_path and not env_path.is_file():
        sys.exit(f"No .env file at {env_path}")
    path = env_path or next((p for p in ENV_LOCATIONS if p.is_file()), None)
    if path:
        load_dotenv(path)
        print(f"Using credentials from {path}")

    values = []
    for name in ("CLIENT_ID", "CLIENT_SECRET", "REDIRECT_URI"):
        value = os.getenv(f"SPOTIPY_{name}") or os.getenv(f"SPOTIFY_{name}")
        if not value:
            sys.exit(f"SPOTIPY_{name} (or SPOTIFY_{name}) not found. "
                     "Point to the right file with --env /path/to/.env")
        values.append(value)
    return values


def connect(env_path):
    client_id, client_secret, redirect_uri = load_credentials(env_path)
    TOKEN_CACHE.parent.mkdir(parents=True, exist_ok=True)
    auth = SpotifyOAuth(
        client_id=client_id,
        client_secret=client_secret,
        redirect_uri=redirect_uri,
        scope=SCOPES,
        cache_handler=spotipy.CacheFileHandler(cache_path=str(TOKEN_CACHE)),
        open_browser=False,  # the server has no browser
    )
    return spotipy.Spotify(auth_manager=auth)


def get_playlists(sp):
    """Return every playlist in the library, following all pages."""
    playlists = []
    page = sp.current_user_playlists(limit=50)
    while page:
        playlists += [p for p in page["items"] if p]
        page = sp.next(page) if page["next"] else None
    return playlists


def select(playlists, user_id, only_mine, keep):
    keep = {k.casefold() for k in keep}
    return [
        p for p in playlists
        if not (only_mine and p["owner"]["id"] != user_id)
        and p["name"].casefold() not in keep
        and p["id"].casefold() not in keep
    ]


def save_backup(playlists):
    """Save names, descriptions and links (not the songs) before removing."""
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    path = BACKUP_DIR / f"playlists-{datetime.now():%Y%m%d-%H%M%S}.json"
    rows = [
        {
            "name": p["name"],
            "description": p.get("description"),
            "owner": p["owner"]["id"],
            "uri": p["uri"],
            "url": p.get("external_urls", {}).get("spotify"),
        }
        for p in playlists
    ]
    path.write_text(json.dumps(rows, indent=2, ensure_ascii=False), "utf-8")
    path.chmod(0o600)
    return path


def remove(sp, playlists):
    # Spotify replaced DELETE /playlists/{id}/followers with DELETE /me/library
    # in Feb 2026. spotipy's unfollow method still calls the old one, so this
    # uses spotipy's lower-level _delete with the new address.
    for start in range(0, len(playlists), BATCH_SIZE):
        batch = playlists[start:start + BATCH_SIZE]
        sp._delete("me/library", uris=",".join(p["uri"] for p in batch))
        print(f"Removed {start + len(batch)}/{len(playlists)}")


def main():
    parser = argparse.ArgumentParser(
        description="Remove every playlist from your Spotify library.")
    parser.add_argument("--delete", action="store_true",
                        help="really remove them (default: only list)")
    parser.add_argument("--mine", action="store_true",
                        help="only playlists you created")
    parser.add_argument("--keep", nargs="+", default=[], metavar="NAME",
                        help="playlist names or IDs to keep")
    parser.add_argument("--env", type=Path, help="path to the .env file")
    args = parser.parse_args()

    sp = connect(args.env)
    user = sp.current_user()
    print(f"Account: {user.get('display_name') or user['id']} ({user['id']})\n")

    playlists = get_playlists(sp)
    targets = select(playlists, user["id"], args.mine, args.keep)
    for p in targets:
        owner = "you" if p["owner"]["id"] == user["id"] else p["owner"]["id"]
        print(f"  {p['name']}  [{owner}]")
    print(f"\n{len(targets)} to remove, {len(playlists) - len(targets)} kept")

    if not targets:
        return
    if not args.delete:
        print("Nothing was removed. Add --delete to remove them.")
        return

    print(f"List saved to {save_backup(targets)}")
    if input(f"Type {len(targets)} to remove these playlists: ").strip() != str(len(targets)):
        sys.exit("Cancelled, nothing was removed.")
    remove(sp, targets)
    print("Done.")


if __name__ == "__main__":
    try:
        main()
    except spotipy.SpotifyException as error:
        sys.exit(f"Spotify error {error.http_status}: {error.msg}")
    except (KeyboardInterrupt, EOFError):
        sys.exit("\nStopped.")
