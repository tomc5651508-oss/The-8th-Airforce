"""Game Settings tab logic: the IL-2 graphics settings in data\\startup.cfg ([KEY = graphics]).

The same file ships in Pingus 8th AF - Launcher and Pingu's Jungle Hawks launcher. The key list, the checks
and the Auto optimise formula follow Pingu's own 332nd launcher (Profiles.cs / flight.js, 15 Dec 2026).

What it does:
- read(): the listed keys that are in the file (a key that is not in the file gets no control)
- apply(): changes only those values, in [KEY = graphics] only. It refuses while IL-2 runs or when the file
  changed since it was read. It writes a temp file and swaps it in.
- Before every change it saves the [KEY = graphics] section (only that section: [KEY = account] holds the
  game login, so it is never copied) to HOME\\graphics_backups; restore() puts one back. The newest 10 are kept.
- auto(): the 332nd launcher's Auto optimise (GPU and VRAM -> a tier -> values).
"""
import os
import re
import time
from pathlib import Path

# key, label, kind, choices or (min, max[, step])
KEYS = (
    ("preset", "Graphics preset", "choice", (0, 1, 2, 3, 4)),
    ("shadows_quality", "Shadows", "choice", (0, 1, 2, 3, 4)),
    ("max_clouds_quality", "Clouds", "choice", (0, 1, 2, 3)),
    ("mirrors", "Mirrors", "choice", (0, 1, 2, 3)),
    ("land_anisotropy", "Anisotropic", "choice", (0, 2, 4, 8, 16)),
    ("grass_distance", "Grass distance", "int", (0, 50000)),
    ("fps_limit", "FPS cap (0 = off)", "int", (0, 2000)),
    ("rescale_target", "Render scale", "float", (0.1, 4.0, 0.05)),
    ("full_width", "Display width", "int", (0, 32768)),
    ("full_height", "Display height", "int", (0, 32768)),
    ("or_width", "VR width", "int", (0, 32768)),
    ("or_height", "VR height", "int", (0, 32768)),
    ("ssao_enable", "SSAO", "tick", (0, 1)),
    ("bloom_enable", "Bloom", "tick", (0, 1)),
    ("hdr_enable", "HDR", "tick", (0, 1)),
    ("post_sharpen", "Sharpening", "tick", (0, 1)),
    ("vsync", "VSync", "tick", (0, 1)),
    ("fullscreen", "Fullscreen", "tick", (0, 1)),
)
BY_KEY = {k[0]: k for k in KEYS}
SECTION = "graphics"
KEEP_BACKUPS = 10


def cfg_path(game):
    return Path(game) / "data" / "startup.cfg"


def _section(raw):
    m = re.search(r"\[KEY = " + SECTION + r"\](.*?)\[END\]", raw, re.S)
    if not m:
        raise RuntimeError("data\\startup.cfg has no [KEY = graphics] section - start the game once, then try again")
    return m


def _num(s):
    try:
        return float(s)
    except ValueError:
        return None


def read(game):
    """{key: value as float} for the listed keys found in [KEY = graphics], and the file's stamp (mtime, size)"""
    p = cfg_path(game)
    if not p.exists():
        raise RuntimeError("data\\startup.cfg not found - start the game once, then try again")
    raw = p.read_bytes().decode("latin-1")
    body = _section(raw).group(1)
    out = {}
    for k in BY_KEY:
        m = re.search(r"^\s*" + re.escape(k) + r"\s*=\s*(\S+)", body, re.M)
        if m and _num(m.group(1)) is not None:
            out[k] = _num(m.group(1))
    st = p.stat()
    return out, (st.st_mtime_ns, st.st_size)


def check(key, value):
    """value as the game wants it, or raise ValueError with a reason a player can read"""
    _, label, kind, rng = BY_KEY[key]
    v = float(value)
    if kind == "choice":
        if v not in rng:
            raise ValueError(f"{label}: {value:g} is not one of {', '.join(map(str, rng))}")
    elif kind == "tick":
        if v not in (0, 1):
            raise ValueError(f"{label}: must be on or off")
    else:
        lo, hi = rng[0], rng[1]
        if not lo <= v <= hi:
            raise ValueError(f"{label}: {value:g} is outside {lo:g} - {hi:g}")
        if kind == "int" and v != int(v):
            raise ValueError(f"{label}: whole numbers only")
    return v


def _fmt(old_text, v):
    """write in the file's own style: 5 decimals where the game wrote decimals, else a whole number"""
    if "." in old_text or v != int(v):
        return f"{v:.5f}"
    return str(int(v))


def backup_dir(home):
    return Path(home) / "graphics_backups"


def backup(game, home):
    """save the [KEY = graphics] section (only that one) as graphics-<date>.cfg; keep the newest KEEP_BACKUPS"""
    raw = cfg_path(game).read_bytes().decode("latin-1")
    m = _section(raw)
    d = backup_dir(home)
    d.mkdir(parents=True, exist_ok=True)
    name = d / time.strftime("graphics-%Y%m%d-%H%M%S.cfg")
    n = 1
    while name.exists():
        name = d / time.strftime(f"graphics-%Y%m%d-%H%M%S-{n}.cfg")
        n += 1
    name.write_bytes(("[KEY = " + SECTION + "]" + m.group(1) + "[END]").encode("latin-1"))
    for old in backups(home)[KEEP_BACKUPS:]:
        try:
            old.unlink()
        except OSError:
            pass
    return name


def backups(home):
    d = backup_dir(home)
    return sorted(d.glob("graphics-*.cfg"), key=lambda p: p.stat().st_mtime, reverse=True) if d.exists() else []


def _can_write(game, stamp, game_running):
    if game_running():
        raise RuntimeError("IL-2 is running - close it first, the game writes startup.cfg when it closes")
    p = cfg_path(game)
    st = p.stat()
    if stamp is not None and (st.st_mtime_ns, st.st_size) != tuple(stamp):
        raise RuntimeError("startup.cfg changed since this page read it (the game saved settings?) - "
                           "press Read again, then change them again")


def _write_section(game, new_body):
    p = cfg_path(game)
    raw = p.read_bytes().decode("latin-1")
    m = _section(raw)
    tmp = p.with_suffix(".tmp_gs")
    tmp.write_bytes((raw[:m.start(1)] + new_body + raw[m.end(1):]).encode("latin-1"))
    os.replace(tmp, p)


def apply(game, values, home, stamp=None, game_running=lambda: False, log=lambda m: None):
    """set {key: value} in [KEY = graphics]; only keys already in the file and in KEYS; returns the changed keys"""
    vals = {k: check(k, v) for k, v in values.items() if k in BY_KEY}
    raw = cfg_path(game).read_bytes().decode("latin-1")
    body = _section(raw).group(1)
    changed = []
    for k, v in vals.items():
        pat = re.compile(r"^(\s*" + re.escape(k) + r"\s*=\s*)(\S+)", re.M)
        m = pat.search(body)
        if not m or _num(m.group(2)) == v:
            continue
        body = body[:m.start(2)] + _fmt(m.group(2), v) + body[m.end(2):]
        changed.append(k)
    if not changed:
        return []
    _can_write(game, stamp, game_running)
    bk = backup(game, home)
    _write_section(game, body)
    log(f"game settings: {', '.join(f'{k} = {vals[k]:g}' for k in changed)} (backup {bk.name})")
    return changed


def restore(game, backup_file, home, game_running=lambda: False, log=lambda m: None):
    """put a saved [KEY = graphics] section back (the current one is saved first)"""
    saved = Path(backup_file).read_bytes().decode("latin-1")
    body = _section(saved).group(1)
    _can_write(game, None, game_running)
    bk = backup(game, home)
    _write_section(game, body)
    log(f"game settings: restored {Path(backup_file).name} (previous saved as {bk.name})")


# ------------------------------------------------------------------ Auto optimise (Pingu's 332nd launcher)
def gpu_info():
    """(name, VRAM in GB) of the biggest display adapter from the Windows registry; ("", 0) when unknown"""
    if os.name != "nt":
        return "", 0
    import winreg
    best = ("", 0)
    base = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
    try:
        root = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base)
    except OSError:
        return best
    for i in range(64):
        try:
            sub = winreg.EnumKey(root, i)
        except OSError:
            break
        if not sub.isdigit():
            continue
        try:
            k = winreg.OpenKey(root, sub)
        except OSError:
            continue
        name, mem = "", 0
        for vn in ("DriverDesc", "HardwareInformation.AdapterString"):
            try:
                v, _ = winreg.QueryValueEx(k, vn)
                name = v.decode("utf-16-le", "ignore").strip("\x00") if isinstance(v, bytes) else str(v)
                if name:
                    break
            except OSError:
                pass
        for vn in ("HardwareInformation.qwMemorySize", "HardwareInformation.MemorySize"):
            try:
                v, _ = winreg.QueryValueEx(k, vn)
                mem = int.from_bytes(v[:8], "little") if isinstance(v, bytes) else int(v)
                if mem:
                    break
            except (OSError, ValueError, TypeError):
                pass
        gb = round(mem / 1024 ** 3)
        if gb > best[1] or (not best[0] and name):
            best = (name, gb)
    return best


def screen_size(fallback):
    """the main screen in real pixels (Tk reports scaled-down sizes when Windows display scaling is above 100 %)"""
    if os.name == "nt":
        try:
            import ctypes
            u, g = ctypes.windll.user32, ctypes.windll.gdi32
            dc = u.GetDC(0)
            w, h = g.GetDeviceCaps(dc, 118), g.GetDeviceCaps(dc, 117)   # DESKTOPHORZRES, DESKTOPVERTRES
            u.ReleaseDC(0, dc)
            if w > 0 and h > 0:
                return w, h
        except Exception:  # noqa: BLE001
            pass
    return fallback


QUALITY = ("Performance", "Balance", "Quality")


def auto(gpu, vram, vr, quality, screen=(0, 0)):
    """the 332nd launcher's Auto optimise, ported line for line from flight.js; quality 0/1/2 as QUALITY"""
    v = vram or 0
    base = 4 if v >= 16 else 3 if v >= 11 else 2 if v >= 8 else 1 if v >= 6 else 0
    if re.search(r"4080|4090|5080|5090|7900\s?XTX", gpu or "", re.I):
        base = min(4, base + 1)
    if re.search(r"GTX|RTX\s?20\d\d|1050|1060|1650|1660|RX\s?5\d00", gpu or "", re.I):
        base = max(0, base - 1)
    tier = max(0, min(4, base + quality - 1 - int(bool(vr))))
    raw = {
        "preset": tier,
        "shadows_quality": [0, 1, 1, 2, 3][tier],
        "max_clouds_quality": [0, 1, 1, 2, 2][tier],
        "mirrors": min((2 if quality == 2 else 1) if vr else 3, [0, 1, 1, 2, 3][tier]),
        "land_anisotropy": [2, 4, 8, 8, 16][tier],
        "grass_distance": [0, 0, 1500, 3000, 3000][tier],
        "ssao_enable": int(tier >= 2),
        "bloom_enable": int(tier >= 3),
        "hdr_enable": int(tier >= 4),
        "post_sharpen": 1,
        "vsync": 0,
        "fullscreen": 1,
        "rescale_target": round(0.6 + base * 0.1 + [-0.1, 0, 0.15][quality], 2) if vr else 1,
    }
    if not vr and screen[0] and screen[1]:
        raw["full_width"], raw["full_height"] = screen
    return raw
