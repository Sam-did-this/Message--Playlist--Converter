# Playlist Message Converter

Two command line scripts for Spotify:

| Script | What it does |
|---|---|
| `main.py` | Turns a long message into playlists. Each playlist holds one piece of the text in its description, plus a cover image. |
| `clear_playlists.py` | Removes playlists from your library, all of them or only some. |

## Quick use

Run these inside the project folder with the virtual environment active (`source .venv/bin/activate`).

**Send a message**

```bash
python main.py --file message.txt                      # .txt, .docx or .odt
python main.py --file message.txt --title "My title"   # same title on every playlist
python main.py                                         # paste the text, Enter, Ctrl+D
python main.py --file unsent.txt --start 4             # continue after a failure
```

**Remove playlists**

```bash
python clear_playlists.py                              # only list them, removes nothing
python clear_playlists.py --delete                     # remove all of them
python clear_playlists.py --delete --mine              # only the ones you created
python clear_playlists.py --delete --keep "Name 1" "Name 2"   # keep these
```

## Read this before you run it

- **Playlists are created public.** Anyone can read the message in the descriptions.
- **Used images are deleted** from the images folder after they upload. Work with copies.
- **You need one unused image per playlist.** Each playlist holds up to 512 characters, so a 1,400 character message needs 3 images.
- **`clear_playlists.py` also removes playlists you only follow**, unless you add `--mine`. It asks you to type the number of playlists before it removes anything.
- **The backup is only a list.** Names, descriptions and links are saved in `~/spotify-backups`, not the songs.
- **Never share or push `.env`.** It holds the keys of your Spotify app.

## Setup (only once)

**1. Create a Spotify app** in the [Developer Dashboard](https://developer.spotify.com/dashboard). Add this redirect URI: `http://127.0.0.1:8888/callback`

**2. Install**

```bash
git clone https://github.com/Sam-did-this/Message--Playlist--Converter.git
cd Message--Playlist--Converter
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**3. Add your keys**

```bash
cp .env.example .env
```

| Variable in `.env` | What to put |
|---|---|
| `SPOTIPY_CLIENT_ID` | Client ID of your Spotify app |
| `SPOTIPY_CLIENT_SECRET` | Client Secret of your Spotify app |
| `SPOTIPY_REDIRECT_URI` | The same redirect URI as in the dashboard |
| `IMAGES_FOLDER` | Folder inside this project with the covers (default `./images`) |
| `SPOTIFY_USER_ID` | Your Spotify user ID (optional, not used yet) |

**4. Add cover images** (`.jpg`, `.jpeg`, `.png`, `.webp`) to the images folder. Only `main.py` needs them.

**5. Log in.** Each script asks you to log in the first time.

- `main.py` opens the browser. On a server with no browser, connect with `ssh -L 8888:127.0.0.1:8888 your-server`, then open the login link on your computer.
- `clear_playlists.py` prints a link. Open it, approve, then copy the full address of the page you land on and paste it in the terminal. It's normal if that page doesn't load.

## The parts

| File | Job |
|---|---|
| `main.py` | Reads the message, creates the playlists, uploads the covers, retries if Spotify fails |
| `message_processor.py` | Cuts the message into pieces and makes the titles |
| `image_registry.py` | Remembers used images, so a cover is never repeated |
| `config.py` | Settings: limits, waiting times, folders |
| `clear_playlists.py` | Lists, backs up and removes playlists. Works alone, it only needs `.env` |
| `used_images.json` | Created by `main.py`: the list of used images |
| `unsent.txt` | Created by `main.py` only if a run fails: the text that is still missing |

## Known limits

- The text is cut at exactly 512 characters, so a word can be split between two playlists.
- Line breaks become spaces.
- Old `.doc` files don't work. Save them as `.docx` or `.odt`.
- `--test` rewrites the playlists listed in `TEST_PLAYLIST_IDS` (`config.py`). Put your own IDs there first.

## Examples and possible results

### Sending a message

![Terminal run next to the Spotify library](docs/demo-split.gif)

**It worked**

```text
Message length: 1395 chars
Chunks created: 3
  [1] title='Test'  desc_len=512
  [2] title='Test'  desc_len=512
  [3] title='Test'  desc_len=368
Unused images available: 53

[1/3] 'Test'
    done  ← cover-11.jpg  (logged, deleted)
[2/3] 'Test'
    done  ← cover-12.jpg  (logged, deleted)
[3/3] 'Test'
    done  ← cover-13.jpg  (logged, deleted)

Done. Check used_images.json to verify the log.
```

**Not enough images.** Nothing was created. Add more images and run it again.

```text
Need 3 unused images, only 1 available.
```

**It failed in the middle.** Copy the last line it prints to send the rest.

```text
  FAILED on part 2: ReadTimeout: ...
  That playlist was not created (check Spotify for a stray one).
  Remaining text saved to unsent.txt. Resume with:
    python main.py --file unsent.txt --start 2
```

### Removing playlists

**Only listing**

```text
Account: Your Name (your-id)

  Test  [you]
  Road trip  [another-user]

2 to remove, 0 kept
Nothing was removed. Add --delete to remove them.
```

**Removing**

```text
2 to remove, 0 kept
List saved to /home/you/spotify-backups/playlists-20261224-101500.json
Type 2 to remove these playlists: 2
Removed 2/2
Done.
```

**You typed something else**

```text
Cancelled, nothing was removed.
```

**Keys not found.** Check that `.env` is in the project folder, or add `--env /path/to/.env`.

```text
SPOTIPY_CLIENT_ID (or SPOTIFY_CLIENT_ID) not found. Point to the right file with --env /path/to/.env
```
