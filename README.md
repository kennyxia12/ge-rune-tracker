# Rune Tracker

A small always-on-top overlay for Path of Exile 2. It tracks which runes are propagating
during a Grand Expedition and suggests which ones to look for next.

Tracking is manual: you click the runes. The app does not read the game's memory or
screen, and it sends no input to the game.

## Download

1. Download [RuneTracker.zip](https://github.com/kennyxia12/ge-rune-tracker/releases/latest/download/RuneTracker.zip).
2. Right-click it and choose **Extract All**.
3. Open the `RuneTracker` folder and run `RuneTracker.exe`. Keep it in that folder, because it
   needs the files next to it.

It needs Windows, but not Python.

The app isn't code-signed, so Windows may warn that the publisher is unknown. To run it
anyway, choose **More info**, then **Run anyway**.

## Is it safe?

Yes. All of the code is in this repository, and GitHub builds the download from it using
[this workflow](.github/workflows/release.yml). You can see every build under
[Actions](https://github.com/kennyxia12/ge-rune-tracker/actions).

The app doesn't connect to the internet. It saves only your settings, current runes and
the overlay's position, in `%APPDATA%\RuneTracker`.

Antivirus tools sometimes flag new, unsigned apps like this one by mistake. Windows Defender
flagged v0.2.0, which was a single `.exe` that unpacked itself when it ran. Some malware is
packaged the same way. Since v0.2.1 the app comes as a normal folder instead. If your antivirus
flags a newer version, please
[open an issue](https://github.com/kennyxia12/ge-rune-tracker/issues).

If you'd rather not run the `.exe`, you can run the code yourself.

## Run it from the code

1. Install [Python](https://www.python.org/downloads/) 3.12 or newer.
2. [Download the code](https://github.com/kennyxia12/ge-rune-tracker/archive/refs/heads/main.zip)
   and unzip it.
3. Open the unzipped folder, the one with `README.md` in it. Right-click an empty space and
   choose **Open in Terminal**.
4. Run these commands. You only need to do this once.

   ```powershell
   python -m venv .venv
   .venv\Scripts\pip install -e .
   ```

5. Start the app. Next time, this is the only step you need.

   ```powershell
   .venv\Scripts\rune-tracker
   ```

If you move the folder, delete the `.venv` folder inside it and repeat step 4.

## Use it

Run the game in windowed fullscreen.

- Click a rune when it propagates. Click it again to remove it.
- **New map** clears the runes. **Undo** reverts any change, including New map.
- Drag the top bar to move the overlay. **–** shrinks it to a button and **×** quits.
- `Ctrl+R` shows or hides the overlay while the game is focused.
- Hover over a rune for details. An asterisk means it has a note.

## Settings

Click **⚙** to change the show/hide hotkey and choose which sections appear. The hotkey can
be `F1`-`F24`, or a letter or digit with `Ctrl`, `Alt` or `Win`.

The hotkey works only while Path of Exile 2 is focused, so other programs can use the same
keys. You can turn that off in settings. The hotkey then works everywhere, and no other program
receives those keys while the app runs.

## Change the runes

Download [`runes.json`](src/rune_tracker/data/runes.json), put it in the same folder as
`RuneTracker.exe`, edit it and restart the app. If you run the app from the code, edit
`src/rune_tracker/data/runes.json` instead.

Tiers are opinions, not game facts. To add a rune, copy this into the `runes` list:

```json
{
  "name": "Example",
  "tier": "B",
  "color": "purple",
  "effect": "what it does",
  "notes": "",
  "verified": false
}
```

- `tier` is `SS`, `S`, `A`, `B` or `C`, and `color` is `gold`, `purple` or `blue`.
- `verified` says whether the effect has been confirmed in game.
- `priority` sets the order within a tier. Runes it leaves out come last and
  count as equal, so they simply appear in file order. A tier works this way.

If the file has a mistake, the app says what is wrong when it starts.

## How it works

| Part | Job |
| --- | --- |
| `core/catalog.py` | Loads and validates the rune file, and sorts it best rune first |
| `core/tracker.py` | Holds the set of active runes and the undo history |
| `core/recommend.py` | Picks the first missing runes and counts core progress |
| `storage.py` | Saves state and reads settings in `%APPDATA%\RuneTracker` |
| `ui/overlay.py` | Draws the window and passes clicks to the tracker |
| `ui/placement.py` | Dragging, and staying on screen when the size changes |
| `ui/settings_dialog.py` | The settings window |
| `ui/hotkey.py` | Registers the global hotkey with Windows |
| `ui/game_focus.py` | Notices when the game gains or loses focus |
| `app.py` | Connects the parts |

`core` never imports Qt, and a test enforces that. After each click the window redraws
itself from the tracker, so the two can't disagree.

## Develop

Follow [Run it from the code](#run-it-from-the-code), then install the development tools and
run the checks:

```powershell
.venv\Scripts\pip install -e ".[dev]"
.venv\Scripts\pytest
.venv\Scripts\ruff check .
.venv\Scripts\ruff format --check .
```

To publish a new version, push a version tag. GitHub Actions then tests the code, builds
`RuneTracker.zip` and adds it to a draft release. Scan the zip, then publish the draft.

```powershell
git tag v0.3.0
git push origin v0.3.0
```

## License

[MIT](LICENSE)
