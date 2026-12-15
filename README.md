# Pingus 8th AF - Launcher

The launcher for **Pingu's The 8th Airforce**, the B-17 mod for IL-2 Sturmovik: Great Battles. It is a fork of
Pingu's Jungle Hawks launcher and works the same way: it downloads The 8th Airforce into your `MODS` folder, mounts it
when you press Play and puts the game's own files back when IL-2 closes.

## Install

Download this branch as a zip (green **Code** button, **Download ZIP**), unzip it anywhere and run
`Start Mighty 8th Launcher.bat`. [Python 3.10+](https://www.python.org/downloads/) must be installed. The launcher
updates itself from this branch when it starts.

1. **Install:** tick **The 8th Airforce - B-17** and press **Install Ticked**. Optional add-ons: Impact FX (single
   player only) and 54 HSD squadron skins by 19 credited authors (https://hsd-online.net, **Credits** button).
   The **Pingu's Jungle Hawks launcher** row gets and starts the Jungle Hawks launcher; SRS radio is handled the same way.
2. **Settings:** your IL-2 folder (found on Steam automatically), **Enable modes = 1**, **Desktop shortcut**.
3. **Play:** **PLAY SINGLEPLAYER** or **PLAY MULTIPLAYER**. **Choose mods** picks what loads with the 8th.

The 8th Airforce never loads together with Jungle Hawks, the standalone Better BoX AI or the standalone Sound
Rework: it has its own AI and sound rework, and it uses the same Pe-2 ser.35 slot as Jungle Hawks' B-17.

The launcher uses the same `MODS` folder as JSGME, with JSGME's own logs and backups. Do not replace The 8th Airforce
folder while it is enabled in JSGME: the game keeps the old files. Play mounts it again when it finds that.

## Multiplayer

The server and every player need the same The 8th Airforce version. **Play Multiplayer**:
- puts the 8th's own `[multiplayer]` and `[plugins]` lines into the mounted `gbml.ini` (your copy in MODS is not changed);
- mounts The 8th Airforce again when the game holds older loader or plugin files than the installed folder;
- does not start IL-2 when a plugin file still differs or `planeint.ini` has no `multiplayer=1`;
- reads `bin\game\gbml_log.txt` while IL-2 runs and lists OK / FAIL: planeint version, plugins loaded, fingerprint, join.

Server admins: **Settings, Check server** compares a dedicated server folder with your install (modes, loader and
plugin files, `gbml.ini` `[server]` / `[server_plugins]`, plane scripts, last start in `gbml_server_log.txt`). It only
reads. The server's log must end its start with `server: 3 plugin(s) running, 0 refused or failed`.

## Credits

Launcher, mod and art: Pingu. Art uses The 8th Airforce's loading screens and logo and Pingu's USAAF officer's cap
from his campaign manager. HSD skins: their 19 authors (list in `docs/HSD_SKINS_CREDITS.txt`). SRS: IL-2 SimpleRadio
Standalone by riaanjutte. Naval AI and AAA in the mod: Stonehouse. Sound rework: VSM (licensed, credited).
IL-2 Sturmovik: Great Battles is by 1C Game Studios.

Support Pingu: https://buymeacoffee.com/pingu565
