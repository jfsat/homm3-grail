# Grail

*A HoMM3 trainer.* Grail is a companion trainer for **Heroes of Might and Magic III**: Shadow of Death, Complete, HD Mod and Horn of the Abyss. It runs on Windows, and on Linux next to a game running under Wine, Proton or Lutris.

## Download

Grab the latest build from the [Releases page](../../releases/latest):

| Platform | File |
|---|---|
| Windows | `Grail.exe` |
| Linux (x86-64) | `Grail-linux-x86_64` (`chmod +x` it after downloading) |

There's nothing to install, and you don't need Python. Put the file wherever you like and double-click it. The trainer finds the running game and connects to it automatically. It also keeps checking in the background, so you can start the trainer before or after the game.

**Updates:** when a new release comes out, a banner offers to install it, and **Install & Restart** swaps in the new version. The footer link checks on demand. Your favourites and theme are kept in `%APPDATA%\Grail` (Windows) or `~/.config/grail` (Linux), so updates don't touch them.

> **Antivirus note:** the executable isn't code-signed, and it edits another program's memory, which is exactly what game trainers do. Windows SmartScreen or Defender may warn about it. If that happens, choose *More info → Run anyway* or add an exclusion. You can check the download against `SHA256SUMS.txt` on the release.

> **Linux note:** most distros block one process from reading another's memory (`kernel.yama.ptrace_scope`). If that happens, the trainer offers to relax the setting until the next reboot, which asks for your password through `pkexec`. You can also do it yourself: `sudo sysctl -w kernel.yama.ptrace_scope=0`.

## Features

- **Hero stats:** refill or lock movement and mana; set primary skills or add +10/+50 to each.
- **Secondary skills:** teach your favourite set or all 28 (30 in HotA) at Expert, set any skill's level from a checklist, and freeze skills on a hero.
- **Army:** put any creature and stack size in each of the 7 slots, set every stack to 9,999, or load a preset power army.
- **Spellbook:** teach favourite spells or all 70, or pick individual spells from a checklist grouped by school and level.
- **Artifacts:** edit every equipment slot, toggle war machines and the spell book, add artifacts to the backpack, and use quick gear presets.
- **Forge:** trade backpack artifacts for catalog artifacts on a points system, and inspect and assemble combination artifacts.
- **Resources:** fill the current player's resources or set custom amounts. In hot-seat games this follows whoever's turn it is.
- **Inventory safety:** clean up corrupted backpack slots, and snapshot or restore a hero's inventory.
- Light and dark themes. The window fits a 1280×720 screen.

## Running from source

The trainer uses only the Python 3 standard library (`tkinter` and `ctypes`).

```
python homm3_gui.py
```

On Windows, `run_trainer.bat` finds or installs Python for you. On Linux, `run_trainer.sh` checks for `python3-tk` and the ptrace setting, then starts the trainer. `debug_linux.py` prints diagnostics if the trainer can't find the game under Wine. Copies run from source don't update themselves: use `git pull`.

## Building and releasing

```
pip install -r requirements-dev.txt
pyinstaller --noconfirm Grail.spec     # -> dist/Grail(.exe)
```

To publish a release:

1. Bump `__version__` in `version.py` and commit.
2. Tag and push: `git tag v1.2.0 && git push origin main v1.2.0`.
3. GitHub Actions (`.github/workflows/release.yml`) builds the Windows and Linux executables and publishes them as a release. Installed trainers will then offer the update.

## Project layout

| File | Purpose |
|---|---|
| `homm3_gui.py` | The tkinter application |
| `homm3_memory.py` | Memory engine: Win32 `ReadProcessMemory`/`WriteProcessMemory`, or `/proc/<pid>/mem` under Wine on Linux |
| `game_data.py` | Skills, spells, creatures, artifacts (SoD and HotA) |
| `presets.json` | Default favourites and resource amounts (shipped inside the executable) |
| `app_paths.py` | Locations of bundled resources and per-user settings |
| `updater.py` | Self-update from GitHub Releases |
| `version.py` | Version number and the GitHub repository used for updates |
| `Grail.spec` | PyInstaller build definition |
| `assets/`, `tools/make_icon.py` | App icon and the script that draws it |
