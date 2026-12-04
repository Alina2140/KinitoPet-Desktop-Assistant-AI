# KinitoPET — Python Virtual Assistant

A free, open-source desktop companion inspired by **KinitoPET**. Kinito lives on your screen as a small floating character: he talks, wanders around, asks questions, opens safe websites, plays music, and keeps you company while you work.

> **Platform:** Built and tested on **Windows 10/11**. Some features (TTS via `balcon.exe`, opening programs from the Desktop, window minimize / window grab) are Windows-specific. The core app may run on other OSes with reduced functionality.

---

## Table of contents

1. [Features](#features)
2. [Quick start (5 minutes)](#quick-start-5-minutes)
3. [How to use Kinito](#how-to-use-kinito)
4. [Project structure](#project-structure)
5. [Optional features & dependencies](#optional-features--dependencies)
6. [Troubleshooting](docs/TROUBLESHOOTING.md)
7. [For developers](#for-developers)
8. [Documentation](#documentation)
9. [License & attribution](#license--attribution)

---

## Features

| Feature | Description |
|---------|-------------|
| **Floating desktop friend** | Transparent window; drag Kinito anywhere on screen |
| **Text-to-speech** | Speaks lines aloud (Balcon TTS + pyttsx3 fallback) |
| **Speech bubbles** | Interactive buttons and text boxes for replies |
| **Random questions** | 30+ conversation topics while idle |
| **AI chat (Ollama)** | Free-form chat via local Ollama model; optional AI idle lines |
| **Chat voice input** | Mic in chat (push-to-talk or auto-listen); local Whisper STT |
| **Right-click menu** | Grouped Modes / Settings / Actions, plus chat and goodbye |
| **Safe browser** | Opens whitelisted HTTPS sites in a small window (or your default browser) |
| **Camera** | Optional webcam view (requires OpenCV) |
| **Music player** | Folder playlist with play/pause, skip, volume, shuffle & repeat |
| **Hug** | Hug sprites + sweet lines |
| **Idle animations** | Blinking, reading, fancy hat mode, sleep sprites |
| **Reminders** | Timer with sound after X minutes |
| **Ambient nudges** | Occasional Windows-style reminder popups (hydrate, stretch, …); toggle in Settings |
| **Screen comments** | Rare comments on what’s on screen (Ollama vision optional); toggle in Settings |
| **Terminal** | Rare `cmd.exe` window that types spooky commands; toggle in Settings |
| **Persistent memory** | Remembers facts about you; edit or clear them in Settings |
| **Mini-games** | Tic-tac-toe, memory, battleships, snake, tetris, connect four, hangman, minesweeper, RPS, trivia, and more (right-click → **Actions** → **Play Game**) |
| **Paint** | Retro drawing window; save PNGs and browse them (right-click → **Actions** → **Paint**) |
| **Sticky notes** | Place little notes on your desktop and manage them in a list (right-click → **Actions** → **Sticky Notes**) |
| **Mini pets** | Small companion pets (mini Kinito, Jade, Sam) that wander the desktop, follow Kinito, and dance to music |

---

## Quick start (5 minutes)

### What you need

- **Windows 10 or 11**
- **Python 3.14** (recommended) — [python.org/downloads](https://www.python.org/downloads/)
  - During install, check **“Add python.exe to PATH”**
- This repository folder, including the **`gameAssets`** directory (sprites, sounds, `balcon.exe`)

### Steps

```powershell
# 1. Open PowerShell and go to the project folder
cd C:\path\to\KinitoPET-Python-Virtual-Assistant

# 2. Create a virtual environment (keeps dependencies isolated)
python -m venv .venv

# 3. Activate it
.\.venv\Scripts\Activate.ps1

# 4. Install dependencies
pip install -r requirements.txt

# 5. Start Kinito
python Kinito.py
```

If PowerShell blocks activation, run once:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

**First launch:** Kinito appears at a random position, says a startup line, and begins idle movement after a few seconds.

For a **full beginner walkthrough** (screenshots-level detail), see **[docs/INSTALL.md](docs/INSTALL.md)**.

---

## How to use Kinito

### Mouse controls

| Action | What happens |
|--------|----------------|
| **Left-click + drag** | Move Kinito around the screen |
| **Right-click** | Open the action menu |

### Right-click menu

Top level:

- **Modes** — Sleep / Wake up, Focus / Unfocus, Focus Timer
- **Settings** — toggles, volumes, AI model, music folder, pets, appearance, Memories, Forget, Credits, and more
- **Actions** — Reminder, Tell Time, Known Since, Sing, Poem, Fun Fact, Visit Website, Play Music, Play Game, Paint, Sticky Notes, Hug, Pet
- **Chat** — free-form conversation with a local Ollama model (see below)
- **Goodbye** — farewell line, then closes the app

While sleeping or in focus mode, the top menu shows exit controls directly (**Wake up** / **Unfocus**, plus **Focus Timer** in focus mode) instead of the full Modes / Settings / Actions list.

Submenus (same pattern as **Play Game**):

- **Modes → Sleep / Wake up** — nap mode (sleep animations); label switches while sleeping
- **Modes → Focus / Unfocus** — quiet mode; label switches while active
- **Modes → Focus Timer** — set / adjust / end a focus countdown (focus mode only)
- **Settings → Turn on/off** — feature toggles (Screen Effects, ambient Reminders, App Awareness, Screen Comments, Paint Recall, Note Popups, Ad Popups, Pets, Snoring, Window Play, TTS, Emoji picker, Special Days, Mood, …)
- **Settings → Websites** — open whitelisted sites in Kinito's own window or your default browser
- **Settings → TTS Volume / SFX Volume** — adjust speech and sound-effect volume
- **Settings → AI Model** — pick which Ollama model powers the chat
- **Settings → Music Folder** — choose the folder for the music player playlist
- **Settings → Saved Websites** — manage saved site shortcuts
- **Settings → Adjust colors / Text size** — customize bubble colors and font size
- **Settings → Activities** — tune how often spontaneous activities happen
- **Settings → Cursor** — pick a normal cursor or Kinito-themed cursors
- **Settings → Pets** — open the pet manager (see [Mini pets](#mini-pets))
- **Settings → Reset Mood** — reset Kinito’s mood system (when enabled)
- **Settings → Menu Buttons** — show/hide individual menu entries
- **Settings → Memories** — open an editor for saved facts and notes (`memory.json`); edit values, delete rows, then **Save**
- **Settings → Forget** — clear all saved memory after a confirmation dialog
- **Settings → Credits** — attribution links
- **Actions → Set Reminder** — type minutes (e.g. `15`); Kinito reminds you with sound + speech
- **Actions → Tell Time** — speaks the current time
- **Actions → Known Since** — Kinito tells you how long you have known each other
- **Actions → Sing / Poem** — recites a random song or poem (some include background music)
- **Actions → Fun Fact** — random fact
- **Actions → Visit Website** — pick a category (Animals, Knowledge, Games, Horror, Surprise Me)
- **Actions → Play Music** — open Kinito’s music player for the chosen music folder (play/pause, skip, volume, shuffle, repeat)
- **Actions → Play Game** — mini-games (quick games and board games, including Snake and Tetris)
- **Actions → Paint** — draw (pencil, eraser, spray, shapes) or view saved PNGs
- **Actions → Sticky Notes** — create a new sticky note on your desktop or open the notes list
- **Actions → Hug** — hug pose sprites + hug line
- **Actions → Pet** — summon a mini pet (see [Mini pets](#mini-pets))

### Spontaneous speech

While idle, Kinito may:

- Ask a random question (answer with buttons or a text field)
- Say a short AI-generated line (when Ollama is running)
- Offer to open the camera, browser, music, or a hug
- Read a short story or wisdom quote
- Do a “fancy” show with a top hat sprite
- Show an **ambient nudge** as a small Windows-style popup (wellness or clingy reminders; random screen position, always fully visible). Toggle under **Settings → Turn On/Off → Reminders**
- Occasionally comment on the screen (**Screen Comments**; uses Ollama vision when available, otherwise a short fallback line)
- Summon a mini pet to wander the desktop (see [Mini pets](#mini-pets))
- Rarely pop up a fake ad image and act surprised (**Ad Popups**; toggle in Settings)

Click the buttons in the speech bubble to respond. Press **Enter** in text boxes to submit.

### Mini pets

Kinito can call small companion pets onto your desktop — mini versions of Kinito, Jade and Sam.

- **Summon one yourself:** right-click Kinito → **Actions → Pet**, or use the summon buttons in **Settings → Pets**
- **On his own:** Kinito occasionally summons (and later sends home) a pet while idle — toggle under **Settings → Turn on/off → Pets**
- **What they do:** pets follow Kinito around, wander off and return, rest, hop, chase your cursor for a bit, dance when music plays, play with each other, and sleep when Kinito sleeps
- **Interacting:** drag a pet around with the left mouse button (with a little *bomp* sound); right-click a pet → **Send away** to send it off-screen

**Settings → Pets** opens the pet manager:

- Enable/disable each pet sprite individually
- **Max pets** slider — how many can be on screen at once
- **Have them here right at startup** — pets appear as soon as Kinito starts
- **Summon** buttons per sprite, **Summon pet** (random), and **Send all home**

All pet preferences are saved in `userMedia/settings.json`.

<details>
<summary><h3 style="display: inline;">Easter eggs (intentional behavior)</h3> (spoiler warning — click to expand)</summary>

Some choices trigger **KinitoPET-style surprises** — not bugs:

<details>
<summary><strong>Declining a poem or secret image</strong> (spoiler warning — click to expand)</summary>

**Declining a poem** (**No**) or **declining a secret image** (**Not now**) can cause certain intended things to happen. It needs `pyautogui` installed.

</details>

<details style="margin-bottom: 0;">
<summary><strong>Window Play</strong> (spoiler warning — click to expand)</summary>

**Window Play** (Settings, on by default): Kinito may rarely reach out with a hand sprite, grab a window edge, and slide it (or sometimes minimize it). Windows stay on the virtual desktop so they remain reachable. While he is dragging, you can take over the window yourself — he lets go and does not keep pulling. Turn **Window Play** off in Settings if you prefer a quieter desktop.

</details>

<details style="margin-top: 0;">
<summary><strong>Terminal</strong> (spoiler warning — click to expand)</summary>

Very rarely, a small window that looks like `C:\Windows\system32\cmd.exe` pops up and starts typing creepy-looking commands by itself — things like copying your "soul", watching your screen, or refusing to let you go.

**Nothing bad can happen.** The window is pure theater: it displays scripted text only. No commands are executed, no files are read or deleted, nothing is sent anywhere. It closes on its own after a few seconds, and you can close it at any time via its X button.

Toggle it under **Settings → Turn On/Off → Terminal** (on by default). If you want a peek at the possible fake commands before they surprise you, they all live in [`content/terminal_scripts.py`](content/terminal_scripts.py).

</details>

</details>

### Browser safety

Kinito only opens URLs from a **manual whitelist** in `content/allowed_sites.py`. Navigation to other HTTPS sites is blocked inside the built-in browser window.

---

## Project structure

```
KinitoPET-Python-Virtual-Assistant/
├── Kinito.py              # Entry point — run this file
├── kinito/                  # Application code
│   ├── app.py               # Main window & lifecycle
│   ├── speech.py            # TTS, speech bubbles, menu
│   ├── speech_chat.py       # Multi-turn chat bubble UI
│   ├── bubble_ui.py         # Chamfered bubble chrome & buttons
│   ├── movement.py          # Drag, wander, idle animations
│   ├── assets.py            # Paths to gameAssets files
│   ├── llm/                 # Ollama client & config
│   └── features/            # Browser, camera, music, hug, llm, programs, content, games
├── content/                 # All dialogue & data (easy to edit!)
│   ├── dialogue.py          # Questions, buttons, response lines
│   ├── dialog_registry.py   # Links questions → UI → actions
│   ├── questions.py         # Pool of random questions
│   ├── allowed_sites.py     # Browser whitelist
│   ├── facts.py, poems.py, stories.py, ...
│   └── site_validator.py    # URL safety checks
├── gameAssets/              # Sprites, MP3s, balcon.exe (required)
├── tests/                   # Automated tests (800+)
├── docs/                    # Detailed guides
├── requirements.txt         # Runtime dependencies
└── requirements-dev.txt     # pytest, ruff (for contributors)
```

---

## Optional features & dependencies

| Package | Purpose | If missing |
|---------|---------|------------|
| `pywebview` | Built-in browser window | Falls back to system default browser |
| `opencv-python` | Webcam feature | Camera questions still appear; opening camera shows a message |
| `faster-whisper` + `sounddevice` | Chat voice input (local STT) | Chat still works by typing; voice mode shows a message |
| `pyttsx3` | TTS fallback | Uses `balcon.exe` only |
| `pygame-ce` | Sound effects & MP3 | Required for sounds |
| `pyautogui` | Minimize windows (poem/image easter egg) | That easter egg silently fails |
| `Pillow` | Images / sprites | Required |
| **Ollama** (local) | AI chat & optional idle lines | Chat disabled; scripted lines still work |

On startup, Kinito prints optional dependency status to the console, e.g.:

```
Kinito optional deps: {'pywebview': 'ok', 'opencv': 'missing', 'balcon': 'ok', 'pyttsx3': 'ok', 'ollama': 'ok'}
```

### Ollama (AI chat)

1. Install [Ollama](https://ollama.com/) and start it (default: `http://127.0.0.1:11434`)
2. Pull a model, e.g. `ollama pull llama3.1:8b`
3. Right-click Kinito → **Chat**

Optional environment variables:

| Variable | Default | Purpose |
|----------|---------|---------|
| `OLLAMA_BASE_URL` | `http://127.0.0.1:11434` | Ollama API URL |
| `OLLAMA_MODEL` | `llama3.1:8b` | Model name |
| `OLLAMA_VISION_MODEL` | `llava` | Vision model for screen comments (`ollama pull llava`) |
| `OLLAMA_ENABLED` | `true` | Enable/disable AI features |
| `OLLAMA_IDLE_LINES` | `true` | AI-generated spontaneous lines |
| `OLLAMA_REPLACE_CHANCE` | `0.30` | Chance that any non-interactive spoken line is AI-generated |
| `OLLAMA_IDLE_CHANCE` | `0.30` | Legacy alias for `OLLAMA_REPLACE_CHANCE` |
| `OLLAMA_MAX_TOKENS_SHORT` | `256` | Max tokens for short lines and screen comments |
| `OLLAMA_MAX_TOKENS_LONG` | `1024` | Max tokens for chat replies, poems and long bubbles |
| `OLLAMA_KEEP_ALIVE` | `10m` | Keeps the model loaded in Ollama between requests |
| `OLLAMA_WARMUP` | `true` | Pre-load model on startup |

If Ollama is offline, Kinito falls back to the existing scripted dialogue in `content/`.

**What can become AI-generated:** startup/goodbye lines, poems, facts, jokes, stories, hugs, game reactions, reminder/time replies, idle remarks, and similar plain speech.

**What stays scripted:** menu prompts, yes/no questions with buttons, game pickers, credits, reminders input prompts, and other interactive dialog flows (so buttons still work).

### Memory (persistent user facts)

Kinito can remember personal facts across sessions — no database required.

- **Dialog answers** (name, favorite color, food, hobby, etc.) are saved automatically and those questions are not asked again.
- **Chat notes** are extracted in the background when Ollama is available (stable facts the user clearly stated).
- Files live in `gameAssets/userMedia/`:
  - `memory.json` — structured facts and notes (auto-managed)
  - `paintings/` — PNGs saved from **Actions → Paint**

These files are local only (listed in `.gitignore`) and are not uploaded to Git. You do **not** need to create them manually — Kinito creates `memory.json` automatically the first time something is saved (e.g. when you answer a name question or a memory follow-up). After cloning the repo, the `userMedia/` folder already exists; your personal memory starts empty until you use the app.

Right-click Kinito → **Settings** → **Memories** to open the memory editor (view, edit, or delete individual facts and notes, then **Save**).  
Right-click Kinito → **Settings** → **Forget** to clear saved memory — you will be asked to confirm first.

Dialog-based memory works without Ollama. Chat note extraction requires Ollama.

**Memory questions:** Kinito can ask interactive questions (textbox or Yes/No) during idle roaming. With Ollama, most AI-planned questions are open and random (day, mood, events, hypotheticals, etc.); only sometimes they follow up on known facts. Without Ollama, scripted template follow-ups are used when facts exist. Answers are saved to `memory.json`.

### gameAssets folder

The app expects a `gameAssets` folder next to `Kinito.py`:

```
gameAssets/
├── sprites/
│   ├── Standing/      # KinitoNormal.png + look-around variants
│   ├── Crouching/     # crouch pose + look-around variants
│   ├── Reading/       # Idle<Color>/ subfolders — one book color each
│   ├── ReadingGlasses/# IdleGlasses (+ optional color subfolders)
│   ├── Magic/         # Magic.png / Magic2.png magician pose
│   ├── Surfing/       # movement sprites
│   ├── Sleeping/
│   ├── Talking/
│   ├── Thinking/
│   └── Hugging/
├── Timer.mp3, Woosh.mp3, StartTalking.mp3, ...       # Sounds
├── programs/balcon.exe                               # Windows TTS (optional fallback: pyttsx3)
├── musicPlayer/                                      # Music player control icons
├── minis/                                            # Mini pet sprites (miniKinito.png, miniJade.png, ...)
├── ads/                                              # Images for rare fake ad popups
├── secretImages/                                     # Optional images for easter egg
└── userMedia/                                        # Personal data (gitignored)
    ├── memory.json                                   # Saved facts & notes (auto-created)
    ├── settings.json                                 # Local app settings
    └── paintings/                                    # Saved Paint PNGs
```

The `userMedia/` directory is created when Kinito starts. `memory.json` appears automatically when you first save a fact — nothing to copy or create by hand after `git clone`. The `paintings/` subfolder is created at startup (and again when saving a drawing).

If a sprite is missing, Kinito falls back to `Standing/KinitoNormal.png`.

---

## Troubleshooting

Common fixes (PATH, pip, Ollama, TTS, camera, …) live in **[docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)**.

---

## For developers

```powershell
pip install -r requirements-dev.txt
python -m pytest tests/ -q    # Run tests
ruff check .                  # Lint
ruff check --fix .            # Auto-fix lint issues
```

Architecture: one `FloatingAssistant` class in `kinito/app.py` combines **mixins** (speech, movement, browser, camera, …). Dialogue text lives in `content/` and is wired through `dialog_registry.py`.

---

## Documentation

| Document | Audience |
|----------|----------|
| **[docs/INSTALL.md](docs/INSTALL.md)** | Complete install guide for beginners |
| **[docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)** | Common install and runtime fixes |
| **[docs/EXTENDING.md](docs/EXTENDING.md)** | Add questions, sites, sprites, features |
| **[docs/GITHUB.md](docs/GITHUB.md)** | Publish or clone from GitHub |
| **[CONTRIBUTING.md](CONTRIBUTING.md)** | Pull requests & community guidelines |

---

## License & attribution

This project is released under the **[MIT License](LICENSE)** — free to use, modify, and share.

### Credits

| What | Who / where |
|------|-------------|
| **Kinito & KinitoPET** | [KinitoPET on Steam](https://store.steampowered.com/app/2075070/KinitoPET/) by **troy_en** |
| **Python template** | [TimTamCoder/KinitoPET-Python-Virtual-Assistant](https://github.com/TimTamCoder/KinitoPET-Python-Virtual-Assistant) by **TimTamCoder** |
| **Sprites / images** | Some assets from [The Spriters Resource — KinitoPET](https://www.spriters-resource.com/pc_computer/kinitopet/) |
| **Pixel art emojis** | [Kuteken Pixel Art Emoji](https://kuteken.itch.io/pixel-art-emoji) (CC0) |
| **Snake eat sound** | `crunch.wav` from [clear-code-projects/Snake](https://github.com/clear-code-projects/Snake) |
| **AI-assisted development** | Parts of this codebase were written, refactored, debugged, and tested with **[Cursor](https://cursor.com)** (AI-assisted IDE) and **[Devin](https://devin.ai)** by **Cognition** (AI software engineering assistant) |

This is a **fan-made** desktop assistant. It is not an official KinitoPET product and is not affiliated with the game's developers or publishers.

If you fork this project or build your own desktop friend from it, **please credit this repository**, [TimTamCoder's template](https://github.com/TimTamCoder/KinitoPET-Python-Virtual-Assistant), and mention **KinitoPET** as inspiration.

**In the app:** right-click Kinito → **Credits** to view attributions and open the links above.

---

**Enjoy your desktop companion!** If something is unclear, open an Issue on GitHub or improve the docs via Pull Request.
