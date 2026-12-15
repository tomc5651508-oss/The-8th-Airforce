import re
r"""offline tests for the Mighty 8th launcher's mod selector and Play Multiplayer (jh_installer.pyw: mod_set,
mod_set_problems, launch_plan, play(mods=...), mp_prepare, log_checks, server_check, recover) on a temp game folder.
IL-2 and Steam are not started: il2_running / start_il2 / prepare_vr are stubbed. The log lines are copied from a
player's real gbml_log.txt / gbml_server_log.txt (14 Dec 2026)."""
import importlib.machinery
import importlib.util
import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
tmp = Path(tempfile.mkdtemp(prefix="m8_modset_t_"))
os.environ["M8_LAUNCHER_HOME"] = str(tmp / "home")
_l = importlib.machinery.SourceFileLoader("jh_installer", str(HERE / "jh_installer.pyw"))
J = importlib.util.module_from_spec(importlib.util.spec_from_loader("jh_installer", _l))
sys.modules["jh_installer"] = J
sys.path.insert(0, str(HERE))
_l.exec_module(J)
import jsgme  # noqa: E402

checks = 0


def check(ok, what):
    global checks
    if not ok:
        raise SystemExit("FAILED: " + what)
    checks += 1
    print("PASS", what)


EAF, JH, BBAI, SOUND, FX, HSD = ("The 8th Airforce", "Pingu's Jungle Hawks v2.7", "Pingus Better BoX AI 2 - vanilla",
                                 "Pingu's Sound Rework 2 - vanilla", "Pingu's Impact FX 2.5 - vanilla",
                                 "The 8th Airforce - HSD Skins")
EAF_INI = ("[loader]\r\nauto_load=0\r\n[multiplayer]\r\nhandshake=1\r\nstrict=1\r\nkick=1\r\nhost_mods_on=1\r\n"
           "[server]\r\nenabled=1\r\n[server_plugins]\r\nserverfiles=1\r\njhfm=1\r\nbbai=1\r\n"
           "[plugins]\r\nplaneint=1\r\njhfm=1\r\nbbai=1\r\neighthhud=1\r\n")
PLANEINT_NEW = b"MZ...[planeint] scriptcrc 1.5.2 (multiplayer: plane scripts by fingerprint)..."
PLANEINT_OLD = b"MZ...[planeint] scriptcrc 1.5.1 (modified plane scripts by mode=)..."


def put(root, rel, data=b"x"):
    f = Path(root) / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(data if isinstance(data, bytes) else data.encode())


def make_game():
    game = tmp / f"game{checks}"
    (game / "bin" / "game").mkdir(parents=True)
    (game / "data").mkdir()
    (game / "data" / "startup.cfg").write_text("[KEY = sound]\n\tinterface_music = 0\n[END]\n[KEY = system]\n\tmodes = 0\n[END]\n")
    m = game / "MODS"
    m.mkdir()
    e = m / EAF
    put(e, "bin/game/gbml.ini", EAF_INI)
    put(e, "bin/game/winmm.dll", b"loader")
    put(e, "bin/game/GBML.dll", b"gbml")
    for d in ("bbai", "jhfm", "eighthhud", "serverfiles"):
        put(e, f"bin/game/gbml/{d}.dll", d.encode())
    put(e, "bin/game/gbml/planeint.dll", PLANEINT_NEW)
    put(e, "bin/game/gbml/planeint.ini", "[planeint]\r\nmode=uniform\r\nmultiplayer=1\r\n")
    put(e, "data/LuaScripts/WorldObjects/Planes/pe2s35.txt", "b17")
    put(e, "data/a.txt", "8th")
    put(m / JH, "bin/game/gbml.ini", "[plugins]\r\njhhud=1\r\n")
    put(m / BBAI, "bin/game/gbml.ini", "[plugins]\r\nbbai=1\r\n")
    put(m / BBAI, "bin/game/gbml/bbai.dll", b"other bbai")
    put(m / SOUND, "data/Audio/MasterBank.bank", b"bank")
    put(m / FX, "bin/game/gbml.ini", "[plugins]\r\nimpactfx=1\r\n")
    put(m / FX, "bin/game/gbml/impactfx.dll", b"fx")
    put(m / FX, "bin/game/winmm.dll", b"loader")
    put(m / HSD, "data/graphics/Skins/pe2s35/x.dds", b"skin")
    (game / "data" / "a.txt").write_text("stock")
    return game


CLIENT_LOG = """2026-12-14 22:20:04.000 [gbml] ---- GB Mod Loader 1.6.0 starting ----
2026-12-14 22:20:04.710 [planeint] scriptcrc 1.5.2 (multiplayer: plane scripts by fingerprint) for build 20261204
2026-12-14 22:20:06.289 [gbml] done: 4 plugin(s) loaded, 0 failed, 0 off
2026-12-14 22:20:06.301 [gbml-mp] fingerprint GBML1:dea8d1fcf698ab68... (2 plugin(s), 2 local only, 0 host-only, 1 loose plane script(s), Mods ON) - players must match it exactly
2026-12-14 22:21:59.273 [gbml-mp] joining: the host runs the same GB Mod Loader and mod set - verified
"""
KW_LOG = """2026-12-14 22:20:04.000 [gbml] ---- GB Mod Loader 1.6.0 starting ----
2026-12-14 22:20:04.710 [planeint] scriptcrc 1.5.1 (modified plane scripts by mode=, new planes; ownership checks kept) for build 20261204
2026-12-14 22:20:06.289 [gbml] done: 4 plugin(s) loaded, 0 failed, 0 off
"""
SERVER_LOG_KW = """2026-12-14 22:13:23.000 [gbml] ---- GB Mod Loader 1.6.0 starting (server) ----
2026-12-14 22:13:23.946 [gbml] server plugin serverfiles: gbml\\serverfiles.dll not found - skipped
2026-12-14 22:13:23.946 [gbml] server: 0 plugin(s) running, 1 refused or failed, 0 off
2026-12-14 22:13:37.869 [gbml-mp] fingerprint GBML1:dea8d1fcf698ab68... (2 plugin(s), 2 local only, 0 host-only, 1 loose plane script(s), Mods ON) - players must match it exactly
"""


def make_server(game, good):
    s = tmp / f"server{checks}"
    put(s, "bin/game/DServer.exe", b"ds")
    put(s, "data/startup.cfg", "[KEY = system]\n\tmodes = 1\n[END]\n")
    e = game / "MODS" / EAF
    for f in (e / "bin" / "game").rglob("*"):
        if f.is_file():
            put(s, f.relative_to(e), f.read_bytes())
    put(s, "data/LuaScripts/WorldObjects/Planes/pe2s35.txt", "b17")
    if not good:                                      # kw_1979's server on 14 Dec: 1.6.17 plugins, no serverfiles.dll
        (s / "bin" / "game" / "gbml" / "serverfiles.dll").unlink()
        put(s, "bin/game/gbml/planeint.dll", PLANEINT_OLD)
        put(s, "bin/game/gbml.ini", EAF_INI.replace("jhfm=1\r\nbbai=1\r\n[plugins]", "[plugins]"))
        put(s, "bin/game/gbml_server_log.txt", SERVER_LOG_KW)
    else:
        put(s, "bin/game/gbml_server_log.txt", SERVER_LOG_KW.replace(
            "2026-12-14 22:13:23.946 [gbml] server plugin serverfiles: gbml\\serverfiles.dll not found - skipped\n", "")
            .replace("0 plugin(s) running, 1 refused", "3 plugin(s) running, 0 refused"))
    return s


def main():
    J.prepare_vr = lambda game, vr, progress=None: None
    started = []
    J.start_il2 = lambda game, route=None: started.append(route)
    J.time.sleep = lambda s: None
    comps = json.loads((HERE / "components.json").read_text(encoding="utf-8"))
    check({c["folder"] for c in comps["clash_folders"]} == {BBAI, SOUND, "Pingu's vanilla AI + FX - loader list"},
          "components.json: Better BoX AI, loader list and Sound Rework never load with the 8th")
    check(comps["other_launcher"]["repo"] == ["tomc5651508-oss", "Jungle-Hawks-v2.5"]
          and comps["other_launcher"]["branch"] == "release", "components.json: the Jungle Hawks launcher row")
    check([c["id"] for c in comps["components"] if c["group"] == "base"] == ["eighth"]
          and comps["components"][0]["folders"] == [EAF], "components.json: The 8th Airforce is the base part")

    g = make_game()
    check(J.mod_set(g) == [EAF], "never chosen: Play loads The 8th Airforce alone")
    J.save_mod_set([EAF, HSD])
    check(J.mod_set(g) == [EAF, HSD], "saved choice is used")
    J.save_mod_set([EAF, "Gone Mod"])
    check(J.mod_set(g) == [EAF], "a saved folder no longer in MODS is dropped")
    for other, why in ((JH, "Jungle Hawks"), (BBAI, "Better BoX AI"), (SOUND, "Sound Rework"),
                       (EAF + " 1.6.9 Test", "a second 8th folder")):
        check(J.mod_set_problems(g, [EAF, other]) != [], f"refused with The 8th Airforce: {why}")
    check(J.mod_set_problems(g, [EAF, HSD]) == [] and J.mod_set_problems(g, [EAF, FX]) == [],
          "single player: HSD skins and Impact FX load with the 8th")
    check(J.mod_set_problems(g, [EAF, HSD], multiplayer=True) == []
          and J.mod_set_problems(g, [EAF, FX], multiplayer=True) != [],
          "multiplayer: skins OK, any other folder with loader / plugin files refused")

    p = J.launch_plan(g, [FX, EAF], multiplayer=False)
    check(p["order"] == [FX, EAF] and p["gbml_src"] == EAF and p["gbml_covered"] == [FX],
          "plan: the 8th mounts last, its gbml.ini wins, Impact FX's is covered")
    check("impactfx" in [x["name"] for x in p["plugins"]] and p["unlisted"] == [],
          "plan: Impact FX's plugin line merged in; serverfiles (a server plugin) not reported as unlisted")
    p = J.launch_plan(g, [EAF], multiplayer=True)
    check(p["base"] == EAF and p["mp"] == {"handshake": "1", "strict": "1", "kick": "1", "host_mods_on": "1"},
          "plan MP: the 8th's [multiplayer] lines")
    check(all(ok for ok, _ in p["mp_checks"]) and any("scriptcrc 1.5.2" in t for _, t in p["mp_checks"]),
          "plan MP: planeint.ini multiplayer=1 and planeint 1.5.2 found before LAUNCH")

    # Play Multiplayer, clean: mounted, gbml.ini lines forced, log checked while IL-2 runs
    glog = g / "bin" / "game" / "gbml_log.txt"
    seq = iter([False, True, True, False])            # pre-check, started, running (log read), closed
    J.il2_running = lambda: next(seq, False)
    real_start = J.start_il2

    def start_and_log(game, route=None):
        real_start(game, route)
        with open(glog, "a", encoding="latin-1") as f:
            f.write(CLIENT_LOG)
    J.start_il2 = start_and_log
    # the player had switched planeint off on the Plugins page: Play Multiplayer puts the shipped line back
    ini = g / "MODS" / EAF / "bin" / "game" / "gbml.ini"
    ini.write_bytes(EAF_INI.replace("planeint=1", "planeint=0").encode())
    st = J.load_json(J.STATE, {})
    st["eighth"] = {"folders": [EAF], "path": str(tmp / "dl")}
    J.save_state(st)
    put(tmp / "dl", f"mod/{EAF}/bin/game/gbml.ini", EAF_INI)
    lines = []
    seen = {}
    J.prepare_vr = lambda game, vr, progress=None: seen.setdefault("ini", (g / "bin" / "game" / "gbml.ini").read_text())
    J.play(g, mods=[EAF], multiplayer=True, progress=lambda m, p=None: lines.append(m))
    J.prepare_vr = lambda game, vr, progress=None: None
    check(re.search(r"interface_music = 1", (g / "data" / "startup.cfg").read_text()) is not None,
          "play: menu music switched on (interface_music = 1)")
    check("planeint=1" in seen["ini"] and "planeint=0" in ini.read_text(),
          "MP: mounted gbml.ini gets the shipped planeint=1; the MODS copy is not changed")
    chk = [m for m in lines if m.startswith("Check: ")]
    check(any(m.startswith("Check: OK - planeint 1.5.2") for m in chk)
          and any(m.startswith("Check: OK - 4 plugin(s) loaded, 0 failed") for m in chk)
          and any("GBML1:dea8d1fcf698ab68" in m for m in chk) and any("joined" in m for m in chk),
          "MP: log checks OK for planeint 1.5.2, 4 plugins, fingerprint, join")
    check(jsgme.all_enabled(g) == [] and (g / "data" / "a.txt").read_text() == "stock",
          "MP: the 8th taken out after IL-2 closed")
    last = J.load_json(J.STATE, {}).get("_last_mp_checks")
    check(len(last) == 4 and not [t for ok, t in last if ok is False], "MP: 4 results kept for the Play page, no FAIL")
    ini.write_bytes(EAF_INI.encode())

    # kw_1979's case: the 8th enabled in JSGME, then the folder replaced by a newer version -> old DLLs in the game
    J.il2_running = lambda: False
    jsgme.activate(g, EAF, log=lambda m: None)
    (g / "bin" / "game" / "gbml" / "planeint.dll").unlink()
    put(g, "bin/game/gbml/planeint.dll", PLANEINT_OLD)
    (g / "bin" / "game" / "gbml" / "serverfiles.dll").unlink()
    check(len(J.base_differs(g, EAF)) == 2, "stale game files found (planeint different, serverfiles missing)")
    seq = iter([False, True, False])
    J.il2_running = lambda: next(seq, False)
    glog.write_text("")
    J.play(g, mods=[EAF], multiplayer=True)
    check(J.base_differs(g, EAF) == [] and jsgme.is_enabled(g, EAF),
          "stale 8th mounted again before the start; it stays enabled as the player had it")
    J.il2_running = lambda: False
    jsgme.deactivate(g, EAF, log=lambda m: None)

    # mp_prepare refuses when a file still differs after mounting (nothing starts)
    jsgme.activate(g, EAF, log=lambda m: None)
    (g / "bin" / "game" / "gbml" / "jhfm.dll").unlink()          # a hard link into MODS: never write through it
    put(g, "bin/game/gbml/jhfm.dll", b"not the 8th's")
    try:
        J.mp_prepare(g, EAF)
        check(False, "mp_prepare refuses")
    except RuntimeError as e:
        check("jhfm.dll" in str(e), "mp_prepare refuses a plugin file that is not the installed one")
    jsgme.deactivate(g, EAF, log=lambda m: None)

    # log_checks on kw_1979's real client log: planeint 1.5.1 is a FAIL
    res = J.log_checks(KW_LOG.splitlines(), {"planeint": "1.5.2", "plugins": 4})
    check(res[0][0] is False and "1.5.1" in res[0][1] and res[1][0] is True,
          "log check: planeint 1.5.1 (kw_1979's log) FAILS, 4 plugins loaded OK")

    # dedicated server check
    bad = J.server_check(g, make_server(g, good=False))
    fails = [t for ok, t in bad if ok is False]
    check(any("serverfiles.dll" in t and "missing" in t for t in fails)
          and any("planeint.dll" in t for t in fails)
          and any("[server_plugins] jhfm=1" in t for t in fails)
          and any("0 plugin(s) running, 1 refused" in t for t in fails)
          and any("not found - skipped" in t for t in fails),
          "server check on kw_1979's server: serverfiles missing, old planeint, server_plugins lines, log FAIL")
    good = J.server_check(g, make_server(g, good=True))
    check(not [t for ok, t in good if ok is False], "server check on a matching server: no FAIL")
    check(J.server_check(g, tmp)[0][0] is False, "server check: a folder without DServer.exe is refused")

    # crash mid-game: recover takes the 8th, then the add-ons out
    J.il2_running = lambda: False
    jsgme.activate(g, HSD, log=lambda m: None)
    jsgme.activate(g, EAF, log=lambda m: None)
    st = J.load_json(J.STATE, {})
    st["_mounted_by_launcher"] = {"game": str(g), "mod": EAF, "extra": [HSD]}
    J.save_state(st)
    J.recover()
    check(jsgme.all_enabled(g) == [] and (g / "data" / "a.txt").read_text() == "stock",
          "recover: the 8th then the skins taken out after a crash")

    ad = next(x for x in comps["components"] if x["id"] == "addon_8th_hsd_skins")
    cred = (HERE / ad["credits"]).read_text(encoding="utf-8")
    check("54 skins, 19 authors" in cred and ad["credits_url"] in cred and cred.count("[HSD id ") == 54,
          "HSD skins: credits file lists 54 skins, 19 authors and the HSD site")
    st_ = J.Installer(comps["components"], g).status(ad)
    check(st_.startswith("Installed"), f"HSD skins folder already in MODS with no record counts as installed ({st_})")
    import shutil
    shutil.rmtree(g / "MODS" / HSD)
    check(J.Installer(comps["components"], g).status(ad) == "Not installed" and ad["tag"] != "latest",
          "HSD skins: not installed by default, own release tag")
    print(f"{checks} checks passed")


if __name__ == "__main__":
    main()
