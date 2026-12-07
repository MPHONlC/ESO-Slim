# The Elder Scrolls Online - Slim

A script for Windows, Linux, Steam Deck and macOS that frees disk space in an Elder Scrolls Online install. It removes whole folders the game never reads on your machine: the voice-over of languages you don't keep, and the client for the other platform.

It shows the plan first and changes nothing until you say yes.

> [!WARNING]
> Close the game and its launcher first. The script stops if either is running.

## What it removes

- **Voice-over folders** (`vo_de`, `vo_fr`, `vo_jp`, ...) for languages you don't keep. Your own language's voice-over always stays. Spanish, Russian and Chinese use the English voices, so `vo_en` stays for them, and when "English voices" is on in the game.
- **The Mac client** (`game_mac`, about 400 MB) on Windows and Linux. Those systems run the Windows client, `game/client/eso64.exe`, and never load the Mac one. On a Mac nothing of the Windows client is removed, since Wine, CrossOver or Whisky may run it.

On Steam the game installs only one voice-over language, so there it usually frees the Mac client only. Installs from the game's own launcher can collect several voice-over folders over time.

## Requirements

- The Elder Scrolls Online, from Steam or the game's own launcher
- Python 3.8 or newer
  - Linux and Steam Deck: already installed.
  - macOS: run `xcode-select --install` once if `python3` is missing.
  - Windows: [python.org](https://www.python.org/downloads/), with "Add python.exe to PATH" ticked.

## How to use it

1. Close the game and its launcher.
2. Run it:
   - Linux / Steam Deck: `bash eso-slim.sh`
   - macOS: double-click `eso-slim.command`
   - Windows: double-click `eso-slim.cmd`
3. It finds the game through Steam (Flatpak and extra libraries too) and the launcher's default folder, and reads your game language from `UserSettings.txt`.
4. Confirm your language, pick any other languages whose voice-over you want to keep (or none), check the list and answer `y`.

### Options

| Option | What it does |
|---|---|
| `--scan` | only shows what can go |
| `--game-dir DIR` | the game folder, when it isn't found on its own |
| `--default en` | the language you play in: `en`, `de`, `fr`, `es`, `jp`, `ru` or `zh` |
| `--keep fr,de` | other languages whose voice-over stays, or `none` |
| `--english-voices` | you play another language with English voices |
| `--keep-other-client` | keeps the Mac client |
| `--backup DIR` | moves the folders into a new `eso-slim-DATE` folder in DIR instead of deleting them. Pick another drive, or no space is freed |
| `--restore DIR` | puts the folders from a backup back |
| `--yes` | skips the questions |

Each run adds a line to a log: `~/.local/state/eso-slim/eso-slim.log` on Linux, `%LOCALAPPDATA%\eso-slim\` on Windows, `~/Library/Application Support/eso-slim/` on macOS.

## Undo

- With `--backup`: run it again with `--restore` and the backup folder.
- Without it: Steam's **Properties > Installed Files > Verify integrity of game files**, or the launcher's **Repair**, downloads the folders again.

## Known issues

- A game update can bring the Mac client back. Run the script again after updates.
- Removing the English voice-over while playing German, French or Japanese hasn't been tested on a full install. If the game asks to download it, let it, or keep English with `--keep en`.

## License

Copyright &#169; 2026 @APHONlC. All rights reserved. See LICENSE.md

## Support

If you'd like to support my work, you can buy me a coffee.

[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-aph0nlc-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/aph0nlc)
