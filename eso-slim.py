#!/usr/bin/env python3
#
# The Elder Scrolls Online - Slim (Windows / Linux / Steam Deck / macOS)
# By APHONIC
#
# Copyright © 2026 @APHONlC. All rights reserved. See LICENSE.md.
# Run it with --help for the options.

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime

VERSION = "1.0"
APP_ID = "306130"
GAME_DIR_NAME = os.path.join("Zenimax Online", "The Elder Scrolls Online")
LANGUAGES = {
    "en": "English",
    "de": "German",
    "fr": "French",
    "es": "Spanish",
    "jp": "Japanese",
    "ru": "Russian",
    "zh": "Chinese (Simplified)",
}
OWN_VOICE = {"en", "de", "fr", "jp"}
PC_PROCESSES = ("eso64.exe", "bethesda.net_launcher.exe")
MAC_PROCESSES = ("eso",)
VOICE_RE = re.compile(r"^vo_([a-z]{2})$")
LANGUAGE_RE = re.compile(r'^SET LastPlatformLanguage "([a-zA-Z]{2})"', re.M)
ENGLISH_VO_RE = re.compile(r'^SET SelectedEnglishVOLanguage "(\d)"', re.M)


def human(size):
    value = float(size)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            return ("%d %s" % (value, unit)) if unit == "B" else ("%.1f %s" % (value, unit))
        value /= 1024


def folder_size(path):
    total = 0
    for root, _, files in os.walk(path):
        for name in files:
            full = os.path.join(root, name)
            if not os.path.islink(full):
                try:
                    total += os.path.getsize(full)
                except OSError:
                    pass
    return total


def home():
    return os.path.expanduser("~")


def steam_roots():
    roots = []
    if sys.platform.startswith("win"):
        try:
            import winreg
            for hive, key in ((winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam"),
                              (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam")):
                try:
                    with winreg.OpenKey(hive, key) as handle:
                        for value in ("SteamPath", "InstallPath"):
                            try:
                                roots.append(winreg.QueryValueEx(handle, value)[0])
                            except OSError:
                                pass
                except OSError:
                    pass
        except ImportError:
            pass
        for env in ("ProgramFiles(x86)", "ProgramFiles"):
            if os.environ.get(env):
                roots.append(os.path.join(os.environ[env], "Steam"))
    elif sys.platform == "darwin":
        roots.append(os.path.join(home(), "Library", "Application Support", "Steam"))
    else:
        roots += [
            os.path.join(home(), ".steam", "steam"),
            os.path.join(home(), ".steam", "root"),
            os.path.join(home(), ".local", "share", "Steam"),
            os.path.join(home(), ".var", "app", "com.valvesoftware.Steam", ".local", "share", "Steam"),
        ]
    seen, out = set(), []
    for root in roots:
        if root and os.path.isdir(root):
            real = os.path.realpath(root)
            if real not in seen:
                seen.add(real)
                out.append(real)
    return out


def steam_libraries():
    libraries = []
    for root in steam_roots():
        libraries.append(root)
        vdf = os.path.join(root, "steamapps", "libraryfolders.vdf")
        try:
            with open(vdf, encoding="utf-8", errors="replace") as handle:
                for path in re.findall(r'"path"\s+"([^"]+)"', handle.read()):
                    libraries.append(path.replace("\\\\", "\\"))
        except OSError:
            pass
    seen, out = set(), []
    for library in libraries:
        real = os.path.realpath(library)
        if real not in seen and os.path.isdir(real):
            seen.add(real)
            out.append(real)
    return out


def is_game_dir(path):
    return os.path.isfile(os.path.join(path, "depot", "eso.mnf"))


def find_game_dirs():
    candidates = [os.path.join(library, "steamapps", "common", GAME_DIR_NAME) for library in steam_libraries()]
    if sys.platform.startswith("win"):
        for env in ("ProgramFiles(x86)", "ProgramFiles"):
            if os.environ.get(env):
                candidates.append(os.path.join(os.environ[env], GAME_DIR_NAME))
    elif sys.platform == "darwin":
        candidates.append(os.path.join(home(), "Library", "Application Support", GAME_DIR_NAME))
        candidates.append(os.path.join("/Applications", GAME_DIR_NAME))
    seen, out = set(), []
    for path in candidates:
        real = os.path.realpath(path)
        if real not in seen and is_game_dir(real):
            seen.add(real)
            out.append(real)
    return out


def settings_files(game_dir):
    docs = []
    if sys.platform.startswith("win"):
        profile = os.environ.get("USERPROFILE", home())
        docs += [os.path.join(profile, "Documents"), os.path.join(profile, "OneDrive", "Documents")]
    elif sys.platform == "darwin":
        docs.append(os.path.join(home(), "Documents"))
    else:
        steamapps = os.path.dirname(os.path.dirname(os.path.dirname(game_dir)))
        docs.append(os.path.join(steamapps, "compatdata", APP_ID, "pfx", "drive_c", "users", "steamuser", "Documents"))
        for library in steam_libraries():
            docs.append(os.path.join(library, "steamapps", "compatdata", APP_ID, "pfx", "drive_c", "users", "steamuser", "Documents"))
    found = []
    for doc in docs:
        for server in ("live", "pts"):
            path = os.path.join(doc, "Elder Scrolls Online", server, "UserSettings.txt")
            if os.path.isfile(path) and path not in found:
                found.append(path)
    return found


def read_language(game_dir):
    for path in settings_files(game_dir):
        try:
            with open(path, encoding="utf-8", errors="replace") as handle:
                text = handle.read()
        except OSError:
            continue
        match = LANGUAGE_RE.search(text)
        if match:
            english_vo = ENGLISH_VO_RE.search(text)
            return match.group(1).lower(), bool(english_vo and english_vo.group(1) != "0"), path
    return None, False, None


def voice_for(language, english_vo=False):
    if english_vo or language not in OWN_VOICE:
        return "en"
    return language


def game_running():
    names = set(MAC_PROCESSES if sys.platform == "darwin" else PC_PROCESSES)
    try:
        if sys.platform.startswith("win"):
            output = subprocess.run(["tasklist", "/fo", "csv", "/nh"], capture_output=True, text=True, timeout=20).stdout
            running = {line.split('","')[0].strip('"').lower() for line in output.splitlines() if line}
        elif sys.platform == "darwin":
            output = subprocess.run(["ps", "-axo", "comm"], capture_output=True, text=True, timeout=20).stdout
            running = {os.path.basename(line.strip()).lower() for line in output.splitlines()}
        else:
            running = set()
            for pid in os.listdir("/proc"):
                if pid.isdigit():
                    try:
                        with open(os.path.join("/proc", pid, "cmdline"), "rb") as handle:
                            for part in handle.read().split(b"\0"):
                                if part:
                                    running.add(os.path.basename(part.decode("utf-8", "replace").replace("\\", "/")).lower())
                    except OSError:
                        pass
    except (OSError, subprocess.SubprocessError):
        return None
    return sorted(names & running)


def other_client(game_dir):
    mac_client = os.path.join(game_dir, "game_mac")
    pc_client = os.path.join(game_dir, "game", "client", "eso64.exe")
    if sys.platform == "darwin":
        return None, None
    if os.path.isfile(pc_client) and os.path.isdir(mac_client):
        return mac_client, "the Mac client (Windows and Linux never load it)"
    return None, None


def build_plan(game_dir, default, keep, keep_other_client):
    voices = {}
    for name in sorted(os.listdir(game_dir)):
        match = VOICE_RE.match(name)
        if match and os.path.isdir(os.path.join(game_dir, name)):
            voices[match.group(1)] = os.path.join(game_dir, name)
    keep_voices = {voice_for(default[0], default[1])} | {voice_for(code) for code in keep}
    if keep_voices.isdisjoint(voices):
        keep_voices.add("en")
    plan, kept, notes = [], [], []
    for code, path in voices.items():
        item = (path, "voice-over: " + LANGUAGES.get(code, code))
        (kept if code in keep_voices else plan).append(item)
    if voices and not kept:
        kept, plan = plan, []
        notes.append("None of the voice-over folders you keep is installed, so every voice-over folder stays.")
    for code in sorted(keep_voices):
        if code not in voices:
            notes.append("No vo_%s folder is installed. The game or launcher downloads it when that language is chosen." % code)
    if not keep_other_client:
        path, why = other_client(game_dir)
        if path:
            plan.append((path, "other platform: " + why))
    if sys.platform == "darwin" and os.path.isdir(os.path.join(game_dir, "game", "client")):
        notes.append("On a Mac the Windows client stays, since Wine, CrossOver or Whisky may run it.")
    return plan, kept, notes


def print_plan(game_dir, plan, kept, notes, default):
    print("\nGame folder: " + game_dir)
    language, english_vo = default
    print("Game language: %s%s" % (LANGUAGES.get(language, language), " (English voices)" if english_vo else ""))
    total = 0
    if kept:
        print("\nKept:")
        for path, what in kept:
            print("  %-32s %10s  %s" % (os.path.basename(path), human(folder_size(path)), what))
    print("\nCan go:")
    if not plan:
        print("  nothing")
    for path, what in plan:
        size = folder_size(path)
        total += size
        print("  %-32s %10s  %s" % (os.path.relpath(path, game_dir), human(size), what))
    for note in notes:
        print("Note: " + note)
    print("\nNever touched: the shared archives in depot (every text language, every zone and DLC, and other players'")
    print("gear live there, and the archives are signed and patched in place), vo_soundsets, and the game's own client.")
    return total


def confirm(question, assume_yes):
    if assume_yes:
        return True
    try:
        return input(question + " [y/N] ").strip().lower() in ("y", "yes")
    except EOFError:
        return False


def ask_language(detected):
    codes = list(LANGUAGES)
    print("\nLanguages:")
    for index, code in enumerate(codes, 1):
        print("  %d. %s (%s)%s" % (index, LANGUAGES[code], code, "  <- your game" if code == detected else ""))
    return codes


def pick_codes(text, codes):
    out = []
    for part in re.split(r"[,\s]+", text.strip().lower()):
        if not part or part in ("0", "none"):
            continue
        if part.isdigit() and 1 <= int(part) <= len(codes):
            out.append(codes[int(part) - 1])
        elif part in LANGUAGES:
            out.append(part)
        else:
            raise ValueError(part)
    return out


def state_dir():
    if sys.platform.startswith("win"):
        base = os.environ.get("LOCALAPPDATA", home())
    elif sys.platform == "darwin":
        base = os.path.join(home(), "Library", "Application Support")
    else:
        base = os.environ.get("XDG_STATE_HOME") or os.path.join(home(), ".local", "state")
    return os.path.join(base, "eso-slim")


def write_log(entry):
    folder = state_dir()
    try:
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "eso-slim.log"), "a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry) + "\n")
        return os.path.join(folder, "eso-slim.log")
    except OSError:
        return None


def same_drive(a, b):
    try:
        return os.stat(a).st_dev == os.stat(b).st_dev
    except OSError:
        return False


def apply_plan(game_dir, plan, backup):
    done = []
    target_root = None
    if backup:
        os.makedirs(backup, exist_ok=True)
        if same_drive(game_dir, backup):
            print("\nThe backup folder is on the same drive as the game, so moving frees no space there.")
        target_root = os.path.join(backup, "eso-slim-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
        os.makedirs(target_root)
    for path, what in plan:
        relative = os.path.relpath(path, game_dir)
        size = folder_size(path)
        try:
            if target_root:
                destination = os.path.join(target_root, relative)
                os.makedirs(os.path.dirname(destination), exist_ok=True)
                shutil.move(path, destination)
            else:
                shutil.rmtree(path)
        except PermissionError:
            print("  %s: no permission. Close the game and launcher, or run this as administrator." % relative)
            continue
        except OSError as error:
            print("  %s: %s" % (relative, error))
            continue
        done.append({"path": relative, "what": what, "bytes": size})
        print("  %s %s (%s)" % ("moved" if target_root else "removed", relative, human(size)))
    if target_root:
        with open(os.path.join(target_root, "eso-slim-manifest.json"), "w", encoding="utf-8") as handle:
            json.dump({"tool": "eso-slim " + VERSION, "game_dir": game_dir, "date": datetime.now().isoformat(timespec="seconds"),
                       "moved": done}, handle, indent=2)
    return done, target_root


def restore(backup, game_dir_arg):
    manifests = []
    if os.path.isfile(os.path.join(backup, "eso-slim-manifest.json")):
        manifests.append(backup)
    else:
        for name in sorted(os.listdir(backup)):
            if os.path.isfile(os.path.join(backup, name, "eso-slim-manifest.json")):
                manifests.append(os.path.join(backup, name))
    if len(manifests) != 1:
        print("Point --restore at one eso-slim-DATE folder (found %d)." % len(manifests))
        return 1
    folder = manifests[0]
    with open(os.path.join(folder, "eso-slim-manifest.json"), encoding="utf-8") as handle:
        manifest = json.load(handle)
    game_dir = game_dir_arg or manifest.get("game_dir")
    if not game_dir or not is_game_dir(game_dir):
        print("The game folder in the manifest was not found. Pass it with --game-dir.")
        return 1
    status = 0
    for item in manifest.get("moved", []):
        source = os.path.join(folder, item["path"])
        destination = os.path.join(game_dir, item["path"])
        if os.path.exists(destination):
            print("  %s is already back in the game folder, left as it is." % item["path"])
            continue
        if not os.path.exists(source):
            print("  %s is missing from the backup." % item["path"])
            status = 1
            continue
        os.makedirs(os.path.dirname(destination), exist_ok=True)
        shutil.move(source, destination)
        print("  restored " + item["path"])
    return status


def main():
    parser = argparse.ArgumentParser(
        prog="eso-slim",
        description="Frees disk space in an Elder Scrolls Online install by removing whole folders the game never reads on "
                    "this machine: voice-over languages you do not keep, and the client for the other platform. "
                    "It shows the plan first and changes nothing until you confirm.")
    parser.add_argument("--scan", action="store_true", help="only show what can go, change nothing")
    parser.add_argument("--game-dir", help="the game folder (found through Steam and the launcher folders by default)")
    parser.add_argument("--default", help="the language you play in (en, de, fr, es, jp, ru, zh); read from your game settings by default")
    parser.add_argument("--keep", help="other languages whose voice-over you keep, by code or list number, comma separated, or none")
    parser.add_argument("--english-voices", action="store_true", help="you play with English voices in another language")
    parser.add_argument("--keep-other-client", action="store_true", help="keep the other platform's client")
    parser.add_argument("--backup", metavar="DIR", help="move the folders into a new eso-slim-DATE folder inside DIR instead of deleting them "
                                                        "(pick another drive, or no space is freed)")
    parser.add_argument("--restore", metavar="DIR", help="put back the folders from an eso-slim-DATE backup")
    parser.add_argument("--yes", action="store_true", help="skip the questions")
    parser.add_argument("--version", action="version", version="eso-slim " + VERSION)
    args = parser.parse_args()

    running = game_running()
    if running:
        print("Close the game and its launcher first (running: %s)." % ", ".join(running))
        return 1

    if args.restore:
        return restore(args.restore, args.game_dir)

    if args.game_dir:
        game_dirs = [os.path.realpath(args.game_dir)] if is_game_dir(args.game_dir) else []
        if not game_dirs:
            print("That folder has no depot/eso.mnf, so it is not an Elder Scrolls Online install: " + args.game_dir)
            return 1
    else:
        game_dirs = find_game_dirs()
        if not game_dirs:
            print("No Elder Scrolls Online install was found. Pass the folder with --game-dir.")
            return 1
        if len(game_dirs) > 1:
            print("More than one install was found. Pick one with --game-dir:")
            for path in game_dirs:
                print("  " + path)
            return 1
    game_dir = game_dirs[0]

    detected, english_vo, source = read_language(game_dir)
    language = (args.default or detected or "").lower()
    english_vo = english_vo or args.english_voices
    codes = list(LANGUAGES)
    if not args.scan and not args.default and not args.yes:
        ask_language(detected)
        if source:
            print("Read from " + source)
        try:
            answer = input("Which language do you play in? [%s] " % (detected or "en")).strip()
        except EOFError:
            answer = ""
        if answer:
            try:
                language = pick_codes(answer, codes)[0]
            except (ValueError, IndexError):
                print("Unknown language: " + answer)
                return 1
    language = language or "en"
    if language not in LANGUAGES:
        print("Unknown language: %s (use one of %s)" % (language, ", ".join(codes)))
        return 1

    keep = []
    if args.keep is not None:
        try:
            keep = pick_codes(args.keep, codes)
        except ValueError as error:
            print("Unknown language: %s" % error)
            return 1
    elif not args.scan and not args.yes:
        try:
            answer = input("Keep the voice-over of other languages too? Numbers or codes, comma separated, or Enter for none: ")
        except EOFError:
            answer = ""
        try:
            keep = pick_codes(answer, codes)
        except ValueError as error:
            print("Unknown language: %s" % error)
            return 1

    plan, kept, notes = build_plan(game_dir, (language, english_vo), keep, args.keep_other_client)
    total = print_plan(game_dir, plan, kept, notes, (language, english_vo))
    if not plan:
        print("\nNothing to free.")
        return 0
    print("\nTotal: %s" % human(total))
    if args.scan:
        print("Scan only, nothing changed.")
        return 0
    if not args.backup:
        print("\nThe folders are deleted. Steam's Verify integrity of game files, or the launcher's Repair, downloads them again.")
    if not confirm("Go ahead?", args.yes):
        print("Nothing changed.")
        return 0

    before = shutil.disk_usage(game_dir).free
    done, target = apply_plan(game_dir, plan, args.backup)
    after = shutil.disk_usage(game_dir).free
    log = write_log({"date": datetime.now().isoformat(timespec="seconds"), "game_dir": game_dir, "language": language,
                     "keep": keep, "backup": target, "done": done})
    print("\nFree space on the game drive: %s -> %s" % (human(before), human(after)))
    if target:
        print("Backup: %s (put it back with --restore)" % target)
    if log:
        print("Log: " + log)
    print("A game update may bring some of these folders back. Run this again after updates.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nStopped.")
        sys.exit(130)
