"""checks for gamesettings.py (Game Settings tab): python tests_gamesettings.py"""
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gamesettings as G  # noqa: E402

CFG = ("[KEY = account]\r\n\tlogin = someone\r\n\tpassword = secret\r\n[END]\r\n\r\n"
       "[KEY = graphics]\r\n\tbloom_enable = 0\r\n\tfps_limit = 60\r\n\tgrass_distance = 100.00000\r\n"
       "\tland_anisotropy = 2\r\n\tmirrors = 1\r\n\tpreset = 3\r\n\trescale_target = 0.90000\r\n"
       "\tssao_enable = 1\r\n\tvsync = 1\r\n[END]\r\n\r\n[KEY = system]\r\n\tmodes = 1\r\n[END]\r\n")
fails = 0


def check(ok, what):
    global fails
    print(("PASS " if ok else "FAIL ") + what)
    fails += 0 if ok else 1


tmp = Path(tempfile.mkdtemp(prefix="gs_t_"))
try:
    game, home = tmp / "game", tmp / "home"
    (game / "data").mkdir(parents=True)
    p = game / "data" / "startup.cfg"
    p.write_bytes(CFG.encode("latin-1"))
    vals, stamp = G.read(game)
    check(vals == {"bloom_enable": 0, "fps_limit": 60, "grass_distance": 100, "land_anisotropy": 2, "mirrors": 1,
                   "preset": 3, "rescale_target": 0.9, "ssao_enable": 1, "vsync": 1},
          "read: only the listed keys that are in the file")
    ch = G.apply(game, {"fps_limit": 90, "grass_distance": 3000, "rescale_target": 1.2, "hdr_enable": 1,
                        "vsync": 1}, home, stamp)
    out = p.read_bytes().decode("latin-1")
    check(sorted(ch) == ["fps_limit", "grass_distance", "rescale_target"],
          "apply: changed keys only; a key not in the file (hdr_enable) is not added; same value not counted")
    check("\tfps_limit = 90\r\n" in out and "\tgrass_distance = 3000.00000\r\n" in out
          and "\trescale_target = 1.20000\r\n" in out, "apply: the file's own number style and CRLF kept")
    check(out.replace("90", "60").replace("3000.00000", "100.00000").replace("1.20000", "0.90000") == CFG,
          "apply: every other byte of the file unchanged (account, system sections)")
    bks = G.backups(home)
    check(len(G.backups(home)) == 1, "refused applies wrote no backup")
    check(len(bks) == 1 and "password" not in bks[0].read_text() and "fps_limit = 60" in bks[0].read_text(),
          "backup: graphics section only (no login/password), holds the old values")
    try:
        G.apply(game, {"fps_limit": 120}, home, stamp)
        check(False, "apply refuses a stale read")
    except RuntimeError:
        check(True, "apply refuses when the file changed since it was read")
    try:
        G.apply(game, {"fps_limit": 120}, home, None, game_running=lambda: True)
        check(False, "apply refuses while IL-2 runs")
    except RuntimeError:
        check(True, "apply refuses while IL-2 runs")
    for k, v in (("land_anisotropy", 3), ("fps_limit", 2.5), ("rescale_target", 9), ("vsync", 2)):
        try:
            G.check(k, v)
            check(False, f"check refuses {k} = {v}")
        except ValueError:
            check(True, f"check refuses {k} = {v}")
    G.restore(game, bks[0], home)
    check(p.read_bytes().decode("latin-1") == CFG, "restore: the old graphics section back, file identical")
    check(len(G.backups(home)) == 2, "restore saved the current section first")
    for _ in range(12):
        G.backup(game, home)
    check(len(G.backups(home)) == G.KEEP_BACKUPS, f"backups: newest {G.KEEP_BACKUPS} kept")
    a = G.auto("NVIDIA GeForce RTX 4090", 24, False, 1, (2560, 1440))
    check(a["preset"] == 4 and a["shadows_quality"] == 3 and a["full_width"] == 2560 and a["rescale_target"] == 1,
          "auto: 4090 24 GB flatscreen Balance = top tier, screen size")
    a = G.auto("NVIDIA GeForce GTX 1060", 6, True, 0)
    check(a["preset"] == 0 and a["rescale_target"] == 0.5 and "full_width" not in a and a["mirrors"] == 0,
          "auto: GTX 1060 6 GB VR Performance = lowest tier, render scale 0.5")
    a = G.auto("AMD Radeon RX 6800", 16, True, 2)
    check(a["preset"] == 4 and a["mirrors"] == 2 and a["rescale_target"] == 1.15,
          "auto: 16 GB VR Quality: tier 4, VR mirrors capped at 2, scale 1.15")
    for k, v in G.auto("x", 12, False, 2, (1920, 1080)).items():
        G.check(k, v)
    check(True, "auto: every value passes check()")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print(f"{'ALL' if not fails else fails} {'CHECKS PASSED' if not fails else 'FAILED'}")
sys.exit(1 if fails else 0)
