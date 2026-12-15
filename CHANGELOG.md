Pingus 8th AF - Launcher - changelog

MOD

The 8th Airforce 1.6.19  (15 Dec 2026)
- Multiplayer: AI planes flown by a server now use this mod's AI, and server-flown B-17s the B-17 flight model.
  Before, the server used the stock AI and the Pe-2 flight model.
- AI attacks out of the sun and sun glare in AI aiming stay off on the server.
- B-17 default skin is now bare metal with blue cowlings; the olive one is still in the skin list as
  JH_B17E_Late_WT. Not seen in game before release.
- SERVER ADMINS: the server and every player must update together. Old and new versions do not match, and the
  server kicks players who do not match. Settings page, Check server, compares a dedicated server with your install.
- Tested offline only: the server program starts with all three plugins. No mission was flown on a server.

The 8th Airforce 1.6.18  (15 Dec 2026)
- Multiplayer fix: B-17 gunners (for example the top gunner) no longer float or sit out of place in multiplayer.
  The server must install this version too, with Mods ON (modes = 1 in data\startup.cfg).

The 8th Airforce 1.6.17  (15 Dec 2026)
- AI B-17s no longer dogfight: they keep their route or formation, weave gently when attacked out of formation and
  roll more slowly. B-17 wingmen follow the line the leader flew. Up to four B-17 boxes (40 aircraft) fly as one
  combat wing. 18 loading screens.

INSTALLER / LAUNCHER

1.0.0
- First version of Pingus 8th AF - Launcher, a fork of Pingu's Jungle Hawks launcher 1.0.29: same install, Play,
  Choose mods, VR, SRS, Plugins and Revert to vanilla, for The 8th Airforce only. Jungle Hawks' aircraft pages,
  handbooks, build tracks and cockpit overlay are not in it.
- Play Multiplayer sets the 8th's own [multiplayer] and [plugins] lines in the mounted gbml.ini, mounts The 8th
  Airforce again when the game holds older loader or plugin files than the installed folder (for example after the
  folder was replaced while it was enabled in JSGME), refuses to start when a plugin file still does not match or
  planeint is not set up for multiplayer, and lists OK / FAIL lines from the game's log while IL-2 runs (planeint
  version, plugins loaded, fingerprint, join).
- Makes its desktop shortcut "Pingus 8th AF - Launcher" by itself on the first start (icon: the USAAF officer's cap
  from Pingu's Campaign Manager).
- The Plugins tab is called Game Modifiers; its page lists the GB Mod Loader plugins by name.
- Settings, Check server: a read-only check of a dedicated server folder against your installed The 8th Airforce.
- Install page: a row for Pingu's Jungle Hawks launcher (Get / Start), the way SRS is handled.
- Add-ons: Impact FX (single player only) and the optional HSD squadron skins with their credits.
- Never loads with Jungle Hawks, the standalone Better BoX AI or the standalone Sound Rework: the 8th has its own.
- Play turns the game's menu music setting on (interface_music = 1 in data\startup.cfg) every time The 8th Airforce
  is loaded; the volume is left alone.
- Rotating card bottom right: Support Pingu and the "More from Pingu" mods. It turns over every 5 seconds; the
  arrows flip it by hand (with a page sound, off when muted); it grows under the mouse; a click opens that mod's
  installer, or buymeacoffee.com/pingu565 for Support Pingu.
- Launcher music: every MP3/WAV in art\music plays in turn; NEXT TRACK and MUTE AUDIO buttons.
- Taskbar shows the cap icon instead of Python's.
- Game Settings tab (the binder tab at the bottom): IL-2's graphics settings from data\startup.cfg. Save changes
  only those values and keeps the old ones (Undo last save); refuses while IL-2 runs. Auto optimise fills them in
  from your graphics card for VR or flatscreen, Performance / Balance / Quality.
