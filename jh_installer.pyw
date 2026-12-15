r"""Pingus 8th AF - Launcher - downloads The 8th Airforce and its add-ons and puts them into <IL-2>\MODS as JSGME
folders, then mounts them for Play (a fork of Pingu's Jungle Hawks launcher 1.0.29: same install, mount, Play, VR,
SRS and plugin code; Jungle Hawks' aircraft swaps, cockpit overlay and build tracks are not in this fork).

Player's path: GitHub README -> this launcher -> tick the parts -> Install / Update (progress bar + log) -> MODS
created, folders copied -> Play Singleplayer / Play Multiplayer.

* Each part = one git repo (components.json). Download: git (shallow clone / fetch of the release branch) into
  %LOCALAPPDATA%\JH_Installer\repos\<id>; without git, the branch zip from GitHub. Only the repo's mod\ folders are
  copied into MODS, never .git.
* Update check (like the Plotting Table, but on the git branch): at start the installed commit is compared with the
  head of the branch. Nothing updates by itself; the line shows "Installed - Update avail".
* A MODS folder JSGME has enabled (MODS\!INSTLOGS\<name> install.log) is never written.
Python 3.10+ standard library only. Start: Start JH Installer.bat (or double-click this file).
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
VERSION = (HERE / "VERSION").read_text().strip() if (HERE / "VERSION").exists() else "0.2.0"
HOME = Path(os.environ.get("M8_LAUNCHER_HOME") or Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Mighty8th_Launcher")
STATE = HOME / "state.json"
LOG = HOME / "installer.log"
GAME_DIR_NAME = "IL-2 Sturmovik Battle of Stalingrad"
NO_WINDOW = 0x08000000 if os.name == "nt" else 0
_log_sink = []          # GUI adds a callback here; every log line also goes to installer.log


def lp(p):
    """Windows extended-length path (\\\\?\\) so files deeper than 260 characters can be written and read (the career
    templates under data\\scg are 176 characters inside the mod folder alone). Other systems: unchanged."""
    p = Path(p)
    if os.name != "nt":
        return p
    s = str(p)
    if s.startswith("\\\\?\\"):
        return p
    s = os.path.abspath(s)
    return Path("\\\\?\\UNC\\" + s[2:]) if s.startswith("\\\\") else Path("\\\\?\\" + s)


def log(msg):
    HOME.mkdir(parents=True, exist_ok=True)
    line = time.strftime("%H:%M:%S ") + msg
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d ") + line + "\n")
    for cb in _log_sink:
        cb(line)


def load_json(p, default):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def save_state(state):
    HOME.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=1), encoding="utf-8")
    os.replace(tmp, STATE)


# ------------------------------------------------------------------ game folder, JSGME, startup.cfg
def steam_libraries():
    libs = []
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
            steam = Path(winreg.QueryValueEx(k, "SteamPath")[0])
        libs.append(steam)
        vdf = steam / "steamapps" / "libraryfolders.vdf"
        if vdf.exists():
            libs += [Path(m.replace("\\\\", "\\")) for m in re.findall(r'"path"\s+"([^"]+)"', vdf.read_text(errors="replace"))]
    except OSError:
        pass
    return list(dict.fromkeys(libs))


def standalone_installs():
    """IL-2 Great Battles installed without Steam (1C / il2sturmovik.com installer): uninstall entries + usual folders"""
    found = []
    try:
        import winreg
        for hive, root in ((winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
                           (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
                           (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall")):
            try:
                k = winreg.OpenKey(hive, root)
            except OSError:
                continue
            with k:
                for i in range(winreg.QueryInfoKey(k)[0]):
                    try:
                        with winreg.OpenKey(k, winreg.EnumKey(k, i)) as sk:
                            name = str(winreg.QueryValueEx(sk, "DisplayName")[0])
                            if "il-2" in name.lower() or "il2" in name.lower():
                                found.append(Path(winreg.QueryValueEx(sk, "InstallLocation")[0]))
                    except OSError:
                        pass
    except ImportError:
        pass
    for drive in "CDEFGH":
        for base in ("Program Files", "Program Files (x86)", "Games", ""):
            found.append(Path(f"{drive}:\\") / base / GAME_DIR_NAME)
    return [p for p in dict.fromkeys(found) if (p / "bin" / "game").exists() and not is_steam_install(p)]


def is_steam_install(game):
    """a Steam copy lives under steamapps/common (or has Steam's app id file)"""
    g = Path(game)
    return "steamapps" in [x.lower() for x in g.parts] or (g / "steam_appid.txt").exists()


def find_game():
    for lib in steam_libraries():
        p = lib / "steamapps" / "common" / GAME_DIR_NAME
        if (p / "bin" / "game").exists():
            return p
    st = standalone_installs()
    return st[0] if st else None


def jsgme_enabled(mods, folder):
    return (Path(mods) / "!INSTLOGS" / f"{folder} install.log").exists()


def jsgme_present(game):
    return (Path(game) / "JSGME.exe").exists()


def ensure_mods(game):
    m = Path(game) / "MODS"
    if not m.exists():
        m.mkdir()
        log(f"created {m}")
    return m


def install_jsgme(game, url, progress):
    """download JSGME (zip holding JSGME.exe, or JSGME.exe itself) into the IL-2 folder."""
    if jsgme_present(game):
        log("JSGME already in the IL-2 folder")
        return True
    if not url:
        log("JSGME not in the IL-2 folder - not needed: the launcher mounts The 8th Airforce itself with JSGME's own "
            "files (MODS\\!INSTLOGS, !BACKUP). Install JSGME yourself if you also want to use it.")
        return False
    tmp = Path(tempfile.mkdtemp(prefix="jhinst_jsgme_"))
    dst = tmp / Path(url.split("?")[0]).name
    http_get(url, dst, progress, "JSGME")
    if dst.suffix.lower() == ".zip":
        with zipfile.ZipFile(dst) as z:
            exe = next((n for n in z.namelist() if n.lower().endswith("jsgme.exe")), None)
            if not exe:
                raise RuntimeError("the JSGME download has no JSGME.exe")
            (Path(game) / "JSGME.exe").write_bytes(z.read(exe))
    elif dst.name.lower() == "jsgme.exe":
        shutil.copyfile(dst, Path(game) / "JSGME.exe")
    else:                               # an installer (jsgme_setup.exe): run it, the player picks the IL-2 folder
        log("starting the JSGME setup - install it into the IL-2 folder")
        subprocess.run([str(dst)], cwd=tmp)
    shutil.rmtree(tmp, ignore_errors=True)
    ok = jsgme_present(game)
    log("JSGME installed" if ok else "JSGME.exe still not in the IL-2 folder")
    return ok


def modes_state(game):
    cfg = Path(game) / "data" / "startup.cfg"
    if not cfg.exists():
        return None
    m = re.search(r"\[KEY = system\](.*?)\[END\]", cfg.read_text(encoding="latin-1"), re.S)
    v = re.search(r"^\s*modes\s*=\s*(\d+)", m.group(1), re.M) if m else None
    return int(v.group(1)) if v else 0


def set_modes(game, value):
    """set modes = <value> in [KEY = system] of data\\startup.cfg (the game's switch for loose mod files); the first
    change keeps a backup as startup.cfg.bak_jhinstaller"""
    cfg = Path(game) / "data" / "startup.cfg"
    if not cfg.exists():
        if value == 0:
            log("modes: no startup.cfg, nothing to turn off")
            return
        raise RuntimeError("data\\startup.cfg not found - start the game once, then try again")
    raw = cfg.read_bytes().decode("latin-1")
    nl = "\r\n" if "\r\n" in raw else "\n"
    m = re.search(r"\[KEY = system\](.*?)\[END\]", raw, re.S)
    if not m:
        if value == 0:
            log("modes: no [KEY = system] section, modes already off")
            return
        raise RuntimeError("data\\startup.cfg has no [KEY = system] section - start the game once, then try again")
    body = m.group(1)
    if re.search(r"^\s*modes\s*=", body, re.M):
        body2 = re.sub(r"^(\s*modes\s*=\s*)\d+", r"\g<1>" + str(value), body, flags=re.M)
    elif value:
        body2 = body.rstrip("\r\n") + nl + f"\tmodes = {value}" + nl
    else:
        body2 = body
    if body2 == body:
        log(f"modes = {value} already set")
        return
    bak = cfg.with_name("startup.cfg.bak_jhinstaller")
    if not bak.exists():
        shutil.copyfile(cfg, bak)
    tmp = cfg.with_suffix(".tmp_jh")
    tmp.write_bytes((raw[:m.start(1)] + body2 + raw[m.end(1):]).encode("latin-1"))
    os.replace(tmp, cfg)
    log(f"modes = {value} set in {cfg} (backup: {bak.name})")


def enable_modes(game):
    set_modes(game, 1)


GBML_NAME = re.compile(r"^[A-Za-z0-9_-]{1,32}$")
GBML_SWITCHES = (("multiplayer", "handshake", "MP handshake"), ("multiplayer", "strict", "Refuse mismatched hosts"),
                 ("multiplayer", "kick", "Kick mismatched players"))


def gbml_ini(game):
    """the gbml.ini the launcher mounts: The 8th Airforce folder's own copy in MODS (the live bin\\game one is
    overwritten on mount)"""
    mod = jh_mod_folder(game)
    return Path(game) / "MODS" / mod / "bin" / "game" / "gbml.ini" if mod else None


def gbml_plugins(text):
    """[plugins] lines in order -> [(name, on, note)]; note = the ; lines just above. First line wins, like the loader."""
    out, notes, inside = [], [], False
    for line in re.split(r"\r\n|\n|\r", text):
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            inside, notes = s[1:-1].strip().lower() == "plugins", []
            continue
        if not inside:
            continue
        if s.startswith((";", "#")):
            notes.append(s.lstrip(";#").strip())
            continue
        k, eq, v = s.partition("=")
        k = k.strip()
        if eq and GBML_NAME.match(k) and not any(n.lower() == k.lower() for n, _, _ in out):
            out.append((k, v.strip() == "1", " ".join(notes)))
        notes = []
    return out


def gbml_value(text, section, key, default="1"):
    inside = False
    for line in re.split(r"\r\n|\n|\r", text):
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            inside = s[1:-1].strip().lower() == section.lower()
        elif inside and not s.startswith((";", "#")):
            k, eq, v = s.partition("=")
            if eq and k.strip().lower() == key.lower():
                return v.strip()
    return default


def gbml_set(text, section, key, value):
    """change one value in gbml.ini; notes, order, spacing and newlines stay. Missing key/section is appended."""
    if not GBML_NAME.match(key) or any(ch in value for ch in "\r\n[];="):
        raise ValueError("invalid gbml.ini setting")
    nl = "\r\n" if "\r\n" in text else "\n"
    lines, inside, last = re.split(r"\r\n|\n|\r", text), False, -1
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            inside = s[1:-1].strip().lower() == section.lower()
            if inside:
                last = i
            continue
        if not inside:
            continue
        if s:
            last = i
        if s.startswith((";", "#")):
            continue
        m = re.match(r"^(\s*" + re.escape(key) + r"\s*=\s*)(.*?)(\s*)$", line, re.I)
        if m:
            lines[i] = m.group(1) + value + m.group(3)
            return nl.join(lines)
    if last >= 0:
        lines.insert(last + 1, f"{key}={value}")
        return nl.join(lines)
    end = len(lines)
    while end and not lines[end - 1].strip():
        end -= 1
    lines[end:end] = [f"[{section}]", f"{key}={value}"]
    return nl.join(lines)


def gbml_save(game, changes):
    """changes = {(section, key): "0"/"1"}. Writes The 8th Airforce folder's gbml.ini (first save keeps gbml.ini.bak_jhlauncher);
    a mounted copy in bin\\game that matches it is updated too, so the change counts without remounting."""
    if il2_running():
        raise RuntimeError("Close IL-2 before changing plugins.")
    src = gbml_ini(game)
    if not src or not src.exists():
        raise RuntimeError("No gbml.ini in The 8th Airforce folder in MODS - install The 8th Airforce first.")
    raw = src.read_bytes()
    text = raw.decode("utf-8-sig")
    new = text
    for (section, key), value in changes.items():
        if gbml_value(new, section, key, None) != value:
            new = gbml_set(new, section, key, value)
    if new == text:
        return "No plugin changes to save."
    bom = b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b""
    live = Path(game) / "bin" / "game" / "gbml.ini"
    targets = [src] + ([live] if live.exists() and live.read_bytes() == raw else [])
    bak = src.with_name("gbml.ini.bak_jhlauncher")
    if not bak.exists():
        shutil.copyfile(src, bak)
    for t in targets:
        tmp = t.with_suffix(".tmp_jh")
        tmp.write_bytes(bom + new.encode("utf-8"))
        os.replace(tmp, t)
    log(f"gbml.ini plugins saved: {', '.join(f'{k}={v}' for (_, k), v in changes.items())} -> "
        f"{', '.join(str(t) for t in targets)}")
    return "Plugins saved" + (" (also in the mounted copy)" if len(targets) > 1 else "") + f". Backup: {bak.name}"


def gbml_last_launch(game):
    """(fingerprint, blocked reason) of the last loader start in bin\\game\\gbml_log.txt"""
    p = Path(game) / "bin" / "game" / "gbml_log.txt"
    fp, blocked = "", ""
    if p.exists():
        for line in p.read_text(encoding="latin-1", errors="replace").splitlines():
            if "[gbml] ---- GB Mod Loader" in line and "starting" in line:
                fp, blocked = "", ""
            m = re.search(r"\[gbml-mp\] fingerprint (GBML1:[0-9a-f]+)", line)
            if m:
                fp = m.group(1)
            if "MULTIPLAYER BLOCKED: " in line:
                blocked = line.split("MULTIPLAYER BLOCKED: ", 1)[1]
    return fp, blocked


SHORTCUT_NAME = "Pingus 8th AF - Launcher"   # Pingu 15 Dec 2026; the launcher makes it on its first start
APP_NAME = SHORTCUT_NAME


def create_shortcut(desktop=None):
    """Desktop shortcut that opens the launcher window (jh_installer.pyw, Play page) with pythonw, icon = the USAAF
    officer cap (art/m8_launch.ico, from Pingu's Campaign Manager)"""
    desktop = Path(desktop or Path(os.environ.get("USERPROFILE", Path.home())) / "Desktop")
    pyw = Path(sys.executable).with_name("pythonw.exe")
    if not pyw.exists():
        pyw = Path(sys.executable)
    lnk = desktop / f"{SHORTCUT_NAME}.lnk"
    ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:JH_LNK);"
          "$s.TargetPath=$env:JH_PYW;$s.Arguments=[char]34+$env:JH_LAUNCH+[char]34;$s.WorkingDirectory=$env:JH_DIR;"
          "$s.IconLocation=$env:JH_ICO+',0';$s.Description='Pingus 8th AF - Launcher';$s.Save()")
    tmp = desktop / "m8_shortcut_tmp.lnk"           # PowerShell 5 mangles non-ASCII names: save ASCII, then rename
    env = dict(os.environ, JH_LNK=str(tmp), JH_PYW=str(pyw), JH_LAUNCH=str(HERE / "jh_installer.pyw"), JH_DIR=str(HERE),
               JH_ICO=str(HERE / "art" / "m8_launch.ico"))
    r = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps], env=env,
                       capture_output=True, text=True, creationflags=NO_WINDOW)
    if r.returncode or not tmp.exists():
        raise RuntimeError("shortcut not created: " + (r.stderr or r.stdout).strip()[:200])
    os.replace(tmp, lnk)
    log(f"Desktop shortcut created: {lnk}")
    return lnk



def ensure_shortcut():
    """on every start (Windows only): make the desktop shortcut when it is not there, so the player never has to press
    Desktop shortcut (Pingu 15 Dec 2026). A shortcut that is there is left alone. -> path made, or None"""
    if os.name != "nt":
        return None
    desktop = Path(os.environ.get("USERPROFILE", Path.home())) / "Desktop"
    if (desktop / f"{SHORTCUT_NAME}.lnk").exists() or not desktop.is_dir():
        return None
    try:
        return create_shortcut(desktop)
    except Exception as e:  # noqa: BLE001
        log(f"desktop shortcut not made automatically: {e}")
        return None

# ------------------------------------------------------------------ play: mount through JSGME, start IL-2, restore
STEAM_RUN = "steam://rungameid/307960"
STEAM_RUN_VR = "steam://launch/307960/vr"           # Steam's own "Launch in VR" entry for IL-2

# VR: IL-2 talks OpenVR (input.dll -> openvr_api.dll in bin\game, VR_InitInternal as a Scene app). Steam's own
# "Launch in VR" entry is bin\game\Il-2.exe "or_enable=1;exclusive=1" in Steam VR mode (Steam starts SteamVR too).
# Headsets on another OpenXR runtime (Virtual Desktop VDXR, Meta/Oculus, WMR, Pimax, Varjo) need OpenComposite
# (OpenVR -> OpenXR): either switched on system-wide with its own app (openvrpaths.vrpath) or its openvr_api.dll in
# bin\game for that run (stock kept as openvr_api.dll.jh_stock, back on the next non-OpenXR start / when IL-2 closes).
# A Steam copy always starts through Steam (Pingu: "u gotta go by steam if its steam"); a non-Steam copy starts
# Il-2.exe with the VR arguments.
VR_RUNTIMES = ("auto", "steamvr", "openxr")
VR_ARGS = "or_enable=1;exclusive=1"
OPENCOMPOSITE_URL = "https://znix.xyz/OpenComposite/download.php?arch=x64&branch=openxr"
OPENCOMPOSITE_DLL = HOME / "vr" / "opencomposite" / "openvr_api.dll"
STOCK_SUFFIX = ".jh_stock"
OPENXR_NAMES = (("steamxr", "SteamVR"), ("steamvr", "SteamVR"), ("virtualdesktop", "Virtual Desktop"),
                ("vdxr", "Virtual Desktop"), ("oculus", "Meta / Oculus"), ("meta", "Meta / Oculus"),
                ("mixedreality", "Windows Mixed Reality"), ("pimax", "Pimax"), ("varjo", "Varjo"),
                ("vive", "Vive"), ("pico", "Pico"), ("monado", "Monado"))


def openxr_runtime():
    """the active OpenXR runtime's manifest path (HKLM\\SOFTWARE\\Khronos\\OpenXR\\1 ActiveRuntime), or None"""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Khronos\OpenXR\1",
                            0, winreg.KEY_READ | getattr(winreg, "KEY_WOW64_64KEY", 0)) as k:
            return str(winreg.QueryValueEx(k, "ActiveRuntime")[0]) or None
    except Exception:  # noqa: BLE001 - no OpenXR runtime, not Windows
        return None


def openxr_name(path):
    if not path:
        return None
    low = str(path).lower().replace("-", "").replace("_", "").replace(" ", "")
    for key, name in OPENXR_NAMES:
        if key in low:
            return name
    return Path(str(path)).stem


def openvr_runtime():
    """the OpenVR runtime games load: first "runtime" entry of %LOCALAPPDATA%\\openvr\\openvrpaths.vrpath, or None"""
    p = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "openvr" / "openvrpaths.vrpath"
    try:
        rt = json.loads(p.read_text(encoding="utf-8-sig")).get("runtime") or []
        return str(rt[0]) if rt else None
    except Exception:  # noqa: BLE001
        return None


def is_opencomposite(path):
    return bool(path) and "opencomposite" in str(path).lower().replace(" ", "")


def detect_vr():
    oxr, ovr = openxr_runtime(), openvr_runtime()
    return {"openxr": openxr_name(oxr), "openxr_path": oxr, "openvr": ovr,
            "oc_system": is_opencomposite(ovr), "steamvr": bool(ovr) and "steamvr" in ovr.lower()}


def vr_route(choice=None, det=None):
    """("steamvr" | "openxr", why). auto: SteamVR only when SteamVR is the OpenXR runtime (or none is set) and
    OpenComposite is not switched on system-wide; anything else goes the OpenXR way."""
    det = det or detect_vr()
    choice = choice or vr_runtime()
    if det["oc_system"]:
        return "openxr", "OpenComposite is on for all games"
    if choice == "steamvr":
        return "steamvr", "SteamVR picked in Settings"
    if choice == "openxr":
        return "openxr", "OpenXR picked in Settings"
    if det["openxr"] and det["openxr"] != "SteamVR":
        return "openxr", f"OpenXR runtime is {det['openxr']}"
    return "steamvr", "SteamVR is the OpenXR runtime" if det["openxr"] else "no other runtime set"


def vr_runtime():
    v = load_json(STATE, {}).get("_vr_runtime", "auto")
    return v if v in VR_RUNTIMES else "auto"


def set_startup_key(game, section, key, value):
    """key = value in [KEY = <section>] of data\\startup.cfg, every other line untouched; first change keeps
    startup.cfg.bak_jhinstaller"""
    cfg = Path(game) / "data" / "startup.cfg"
    if not cfg.exists():
        raise RuntimeError("data\\startup.cfg not found - start the game once, then try again")
    raw = cfg.read_bytes().decode("latin-1")
    nl = "\r\n" if "\r\n" in raw else "\n"
    m = re.search(r"\[KEY = " + re.escape(section) + r"\](.*?)\[END\]", raw, re.S)
    if not m:
        raise RuntimeError(f"data\\startup.cfg has no [KEY = {section}] section - start the game once, then try again")
    body = m.group(1)
    pat = r"^(\s*" + re.escape(key) + r"\s*=\s*)\S+"
    if re.search(pat, body, re.M):
        body2 = re.sub(pat, lambda mm: mm.group(1) + str(value), body, count=1, flags=re.M)
    else:
        body2 = body.rstrip("\r\n") + nl + f"\t{key} = {value}" + nl
    if body2 == body:
        return False
    bak = cfg.with_name("startup.cfg.bak_jhinstaller")
    if not bak.exists():
        shutil.copyfile(cfg, bak)
    tmp = cfg.with_suffix(".tmp_jh")
    tmp.write_bytes((raw[:m.start(1)] + body2 + raw[m.end(1):]).encode("latin-1"))
    os.replace(tmp, cfg)
    log(f"startup.cfg: {key} = {value} in [KEY = {section}]")
    return True


def _is_dll(p):
    try:
        return p.stat().st_size > 50_000 and p.read_bytes()[:2] == b"MZ"
    except OSError:
        return False


def opencomposite_dll(progress=lambda m, p=None: None):
    """OpenComposite's openvr_api.dll (x64, OpenXR branch): a copy already in the launcher's vr folder, else download"""
    dst = OPENCOMPOSITE_DLL
    if _is_dll(dst):
        return dst
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(".part")
    try:
        http_get(OPENCOMPOSITE_URL, tmp, progress, "OpenComposite (OpenXR)")
    except Exception as e:  # noqa: BLE001
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"OpenXR: could not download OpenComposite ({str(e).splitlines()[0][:120]}). Put its "
                           f"openvr_api.dll (x64, OpenXR) in {dst.parent} or pick SteamVR in Settings.") from None
    if not _is_dll(tmp):
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"OpenXR: the OpenComposite download was not a DLL. Put its openvr_api.dll (x64, OpenXR) "
                           f"in {dst.parent} or pick SteamVR in Settings.")
    os.replace(tmp, dst)
    return dst


def restore_stock_openvr(game):
    """put the game's own openvr_api.dll back if an OpenXR run swapped it out"""
    live = Path(game) / "bin" / "game" / "openvr_api.dll"
    stock = live.with_name(live.name + STOCK_SUFFIX)
    if not stock.exists():
        return False
    os.replace(stock, live)
    log("VR: stock openvr_api.dll restored")
    return True


def use_opencomposite(game, progress=lambda m, p=None: None):
    live = Path(game) / "bin" / "game" / "openvr_api.dll"
    oc = opencomposite_dll(progress)
    stock = live.with_name(live.name + STOCK_SUFFIX)
    if not stock.exists():
        if not live.exists():
            raise RuntimeError("OpenXR: no openvr_api.dll in bin\\game - verify the game files in Steam")
        if same_file(live, oc):                     # OpenComposite already put there by hand: leave it
            log("VR: bin\\game\\openvr_api.dll is already OpenComposite")
            return
        os.replace(live, stock)
    shutil.copyfile(oc, live)
    log("VR: OpenComposite openvr_api.dll in place for this run (stock kept as openvr_api.dll.jh_stock)")


def prepare_vr(game, vr, progress=lambda m, p=None: None):
    """vr: None/False = flat screen, else "auto" / "steamvr" / "openxr" (resolved by vr_route). Returns the route
    ("steamvr" / "openxr") or None. Sets or_enable in [KEY = graphics] and the openvr dll for that route."""
    route = None
    if vr:
        route, why = vr_route(vr if vr in VR_RUNTIMES else None)
        log(f"VR: {route} ({why})")
    if route == "openxr" and not detect_vr()["oc_system"]:
        use_opencomposite(game, progress)
    else:
        restore_stock_openvr(game)           # SteamVR, flat, or system-wide OpenComposite: the game's own dll
    try:
        set_startup_key(game, "graphics", "or_enable", 1 if vr else 0)
    except RuntimeError as e:
        if vr:
            raise
        log(f"VR off: {e}")                      # no startup.cfg yet = the game starts flat anyway
    return route


def start_il2(game, vr=None):
    """vr = route from prepare_vr. A Steam copy ALWAYS starts through Steam (Launch, or Launch in VR for either
    route). Non-Steam copy: the game exe (VR arguments for OpenXR), else its launcher; VR also comes from or_enable
    in startup.cfg."""
    g = Path(game)
    exe = g / "bin" / "game" / "Il-2.exe"
    if is_steam_install(g):
        log("starting IL-2 through Steam" + (f" in VR ({vr})" if vr else ""))
        os.startfile(STEAM_RUN_VR if vr else STEAM_RUN)
        return
    if vr == "openxr" and exe.exists():
        log(f"starting IL-2 (non-Steam) in VR (OpenXR): {exe} {VR_ARGS}")
        subprocess.Popen([str(exe), VR_ARGS], cwd=str(exe.parent))
        return
    # the game exe first: the 1C launcher (bin\\launcher) checks and patches game files from 1C's update server,
    # and with a mod mounted those files are not stock - its download fails (HTTP 416) and the game then
    # dies with "alloc: invalid block". Update the game with the 1C launcher while the mods are unloaded.
    for x in (exe, g / "bin" / "launcher" / "launcher.exe", g / "launcher.exe"):
        if x.exists():
            log(f"starting IL-2 (non-Steam){' in VR (' + vr + ')' if vr else ''}: {x}")
            subprocess.Popen([str(x)], cwd=str(x.parent))
            return
    raise RuntimeError(f"no IL-2 launcher found in {g} (looked for bin\\launcher\\launcher.exe and bin\\game\\Il-2.exe)")


BASE_IDS = ("eighth",)                    # components.json ids of the base pack (install records)
BASE_FOLDER = "The 8th Airforce"
JH_FOLDER = BASE_FOLDER                   # the window title and old callers (name kept from the Jungle Hawks launcher)
FOLDER_RENAMES = {}


def installed_label(mod=None):
    """the installed base pack's name from its release manifest ("label"), or None (branch installs have none)"""
    st = load_json(STATE, {})
    for cid in BASE_IDS:
        e = st.get(cid) or {}
        if e.get("label") and (mod is None or mod in e.get("folders", [])):
            return e["label"]
    return None


def fix_renamed_records(mods):
    return []


def migrate_folder_names(game):
    """no folder renames in this fork (the Jungle Hawks v2.5 -> v2.7 rename is Jungle Hawks only)"""
    return []


def is_base(name):
    """a The 8th Airforce base folder: "The 8th Airforce", or a copy such as "The 8th Airforce 1.6.9 Test"; not a skin
    or delta pack ("The 8th Airforce - HSD Skins", "... DELTA"), not a half-unpacked download"""
    n = name.lower()
    return (n.startswith("the 8th airforce") and "skins" not in n and "delta" not in n
            and not n.endswith(".jhinst_tmp"))


def is_jh_folder(name):
    """a Jungle Hawks folder: it replaces the same Pe-2 ser.35 slot, so it never loads with The 8th Airforce"""
    return "jungle hawks" in name.lower() and not name.endswith(".jhinst_tmp")


def jh_mod_folder(game):
    """The 8th Airforce folder in MODS to mount: an enabled one first, else the launcher's install, else
    "The 8th Airforce", else any other base folder (newest name last in sort order)"""
    import jsgme
    mods = Path(game) / "MODS"
    names = [d.name for d in mods.iterdir() if d.is_dir() and not d.name.startswith("!")] if mods.is_dir() else []
    base = [n for n in names if is_base(n)]
    for n in base:
        if jsgme.is_enabled(game, n):
            return n
    st = load_json(STATE, {})
    for cid in BASE_IDS:
        for f in st.get(cid, {}).get("folders", []):
            if f in base:
                return f
    if BASE_FOLDER in base:
        return BASE_FOLDER
    return sorted(base, key=str.lower)[-1] if base else None


base_mod_folder = jh_mod_folder


def install_done_text(game):
    """after Install / Update: Play is the route; JSGME / OvGME only where every path fits in 259 characters"""
    import jsgme
    try:
        mod = jh_mod_folder(game)
        n = jsgme.tool_path_limit(game, mod)[0] if mod else 0
    except OSError:
        n = 0
    if n > jsgme.TOOL_MAX_PATH:
        return (f"Done. Press PLAY to start IL-2 with The 8th Airforce. JSGME and OvGME cannot enable it in this game "
                f"folder (deepest file {n} characters, limit {jsgme.TOOL_MAX_PATH}).")
    return "Done. Press PLAY to start IL-2 with The 8th Airforce (JSGME also works in this game folder)."


def il2_running():
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq Il-2.exe", "/NH"], capture_output=True, text=True,
                       creationflags=NO_WINDOW)
    return "Il-2.exe" in (r.stdout or "")


# SRS voice: IL-2 SimpleRadio Standalone, riaanjutte's maintained line (Pingu 28 Nov). The launcher downloads that
# project's own IL2-SRS-AutoUpdater.exe and runs it: the updater fetches the latest release and its installer puts SRS
# where the old one was (HKCU\SOFTWARE\IL2-SRS SRSPath), else Program Files\IL2-SimpleRadio-Standalone.
SRS_REPO = ("riaanjutte", "IL2-SimpleRadioStandalone")
SRS_URL = f"https://github.com/{SRS_REPO[0]}/{SRS_REPO[1]}/releases/latest"
SRS_UPDATER_URL = f"https://github.com/{SRS_REPO[0]}/{SRS_REPO[1]}/releases/latest/download/IL2-SRS-AutoUpdater.exe"
SRS_UPDATER = HOME / "srs" / "IL2-SRS-AutoUpdater.exe"
SRS_EXE = "IL2-SR-ClientRadio.exe"
SRS_MIN = (1, 0, 3)       # ciribob's last IL2-SRS release is 1.0.2.0; riaanjutte's line starts above it
SRS_REG = r"SOFTWARE\IL2-SRS"
SRS_GUESSES = (r"C:\Program Files\IL2-SimpleRadio-Standalone", r"C:\Program Files\IL2-SRS",
               r"C:\Program Files (x86)\IL2-SimpleRadio-Standalone", r"M:\SFS\IL2-SRS")


def jhradio_ini(game):
    mod = jh_mod_folder(game) if game else None
    return Path(game) / "MODS" / mod / "bin" / "game" / "gbml" / "jhradio.ini" if mod else None


def file_version(p):
    """Windows file version of an .exe as a tuple (1, 0, 5, 1), or None"""
    if os.name != "nt" or not p or not Path(p).is_file():
        return None
    import ctypes
    from ctypes import wintypes
    ver = ctypes.WinDLL("version")
    ver.VerQueryValueW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR, ctypes.POINTER(ctypes.c_void_p),
                                   ctypes.POINTER(wintypes.UINT)]
    n = ver.GetFileVersionInfoSizeW(str(p), None)
    if not n:
        return None
    buf = ctypes.create_string_buffer(n)
    if not ver.GetFileVersionInfoW(str(p), 0, n, buf):
        return None
    ptr, ln = ctypes.c_void_p(), wintypes.UINT()
    if not ver.VerQueryValueW(buf, "\\", ctypes.byref(ptr), ctypes.byref(ln)) or ln.value < 52:
        return None
    ms, ls = ctypes.cast(ptr.value + 8, ctypes.POINTER(wintypes.DWORD * 2)).contents
    return ms >> 16, ms & 0xFFFF, ls >> 16, ls & 0xFFFF


def srs_registered():
    """the SRS client where the SRS installer recorded it (HKCU\\SOFTWARE\\IL2-SRS SRSPath), or None"""
    if os.name != "nt":
        return None
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, SRS_REG) as k:
            d = winreg.QueryValueEx(k, "SRSPath")[0]
    except OSError:
        return None
    p = Path(d) / SRS_EXE if d else None
    return p if p and p.is_file() else None


def srs_candidates(game=None):
    out = [srs_registered(), load_json(STATE, {}).get("_srs_exe")]
    ini = jhradio_ini(game) if game else None
    if ini and ini.exists():
        out.append(gbml_value(ini.read_text(encoding="utf-8-sig", errors="replace"), "jhradio", "srs_exe", ""))
    out += [Path(d) / SRS_EXE for d in SRS_GUESSES]
    seen, res = set(), []
    for p in out:
        if p and Path(p).is_file() and str(Path(p)).lower() not in seen:
            seen.add(str(Path(p)).lower())
            res.append(Path(p))
    return res


def srs_current(exe):
    v = file_version(exe)
    return bool(v) and v[:3] >= SRS_MIN


def srs_exe(game=None):
    """the SRS client the Play page starts: riaanjutte's SRS first (registry record, Settings path, jhradio.ini srs_exe,
    usual folders), else an older SRS that is still installed, else None"""
    c = srs_candidates(game)
    return next((p for p in c if srs_current(p)), c[0] if c else None)


def srs_status(game=None):
    """(client path or None, version text or '', True when it is riaanjutte's SRS)"""
    exe = srs_exe(game)
    v = file_version(exe)
    return exe, ".".join(map(str, v)) if v else "", bool(v) and v[:3] >= SRS_MIN


def srs_latest():
    """tag of riaanjutte's latest SRS release (e.g. v1.0.5.1), or None offline"""
    try:
        with gh_open(f"https://api.github.com/repos/{SRS_REPO[0]}/{SRS_REPO[1]}/releases/latest",
                     {"Accept": "application/vnd.github+json"}, 20) as r:
            return json.loads(r.read().decode("utf-8")).get("tag_name")
    except Exception as e:  # noqa: BLE001
        log(f"SRS: latest version check: {str(e)[:120]}")
        return None


def download_srs_updater(progress=lambda m, p=None: None):
    """download riaanjutte's IL2-SRS-AutoUpdater.exe into the launcher folder; returns its path"""
    SRS_UPDATER.parent.mkdir(parents=True, exist_ok=True)
    tmp = SRS_UPDATER.with_suffix(".part")
    progress("SRS: downloading the SRS AutoUpdater", 0)
    http_get(SRS_UPDATER_URL, tmp, progress, "SRS AutoUpdater")
    with open(tmp, "rb") as f:
        head = f.read(2)
    if head != b"MZ" or tmp.stat().st_size < 100_000:
        tmp.unlink()
        raise RuntimeError("SRS AutoUpdater download is not a Windows program - try again later")
    os.replace(tmp, SRS_UPDATER)
    log(f"SRS: AutoUpdater {'.'.join(map(str, file_version(SRS_UPDATER) or ()))} downloaded to {SRS_UPDATER}")
    return SRS_UPDATER


def get_srs(progress=lambda m, p=None: None):
    """download riaanjutte's IL2-SRS-AutoUpdater.exe and start it. It asks for administrator rights (its own manifest),
    downloads the latest SRS and runs the SRS installer, which updates the SRS already installed or installs a new one.
    """
    exe = download_srs_updater(progress)
    progress("SRS: AutoUpdater started - answer its Windows prompt, then follow the SRS installer", 90)
    _shell_run(exe)


def _shell_run(exe, args=""):
    """start a program the way Explorer does (ShellExecuteEx), so an exe that asks for administrator rights shows the
    Windows prompt instead of failing"""
    if os.name != "nt":
        subprocess.Popen([str(exe)] + ([args] if args else []), cwd=str(Path(exe).parent))
        return None
    import ctypes
    from ctypes import wintypes

    class SEI(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("fMask", ctypes.c_ulong), ("hwnd", wintypes.HWND),
                    ("lpVerb", wintypes.LPCWSTR), ("lpFile", wintypes.LPCWSTR), ("lpParameters", wintypes.LPCWSTR),
                    ("lpDirectory", wintypes.LPCWSTR), ("nShow", ctypes.c_int), ("hInstApp", wintypes.HINSTANCE),
                    ("lpIDList", ctypes.c_void_p), ("lpClass", wintypes.LPCWSTR), ("hkeyClass", wintypes.HKEY),
                    ("dwHotKey", wintypes.DWORD), ("hIcon", wintypes.HANDLE), ("hProcess", wintypes.HANDLE)]
    sei = SEI(cbSize=ctypes.sizeof(SEI), fMask=0x400, lpVerb="open", lpFile=str(exe), lpParameters=args or None,
              lpDirectory=str(Path(exe).parent), nShow=1)
    shell = ctypes.WinDLL("shell32", use_last_error=True)
    if not shell.ShellExecuteExW(ctypes.byref(sei)):
        err = ctypes.get_last_error()
        raise RuntimeError("cancelled at the Windows prompt" if err == 1223 else f"could not start {Path(exe).name} "
                           f"(Windows error {err})")


def srs_after_update(game=None, wait_s=1800):
    """after the AutoUpdater: wait (up to wait_s) until riaanjutte's SRS client is in place and the updater / SRS
    installer have closed, then save its path for the Play page and the in-game START SRS button (jhradio.ini srs_exe).
    Returns the client path or None."""
    end = time.time() + wait_s
    time.sleep(5)
    while time.time() < end:
        reg = srs_registered()
        if reg and srs_current(reg) and not srs_installing():
            set_srs_exe(game, reg)
            return reg
        time.sleep(3)
    return None


def srs_installing():
    """the SRS AutoUpdater or the SRS installer it starts is still running"""
    if os.name != "nt":
        return False
    r = subprocess.run(["tasklist", "/NH", "/FO", "CSV"], capture_output=True, text=True, creationflags=NO_WINDOW)
    names = (r.stdout or "").lower()
    return "il2-srs-autoupdater.exe" in names or '"installer.exe"' in names


def set_srs_exe(game, path):
    """Settings: save the SRS client path; also into jhradio.ini srs_exe (the in-game START SRS button)"""
    st = load_json(STATE, {})
    st["_srs_exe"] = str(path or "")
    save_state(st)
    ini = jhradio_ini(game) if game else None
    if path and ini and ini.exists():
        raw = ini.read_bytes()
        text = raw.decode("utf-8-sig")
        new = gbml_set(text, "jhradio", "srs_exe", str(path))
        if new != text:
            tmp = ini.with_suffix(".tmp_jh")
            tmp.write_bytes((b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b"") + new.encode("utf-8"))
            os.replace(tmp, ini)
    log(f"SRS: client path set to {path or '(none)'}")


def srs_running():
    if os.name != "nt":
        return False
    r = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {SRS_EXE}", "/NH"], capture_output=True, text=True,
                       creationflags=NO_WINDOW)
    return SRS_EXE.lower() in (r.stdout or "").lower()


def start_srs(game=None):
    """Start SRS now: the SRS client in its own process (its normal window for now), detached from the launcher"""
    exe = srs_exe(game)
    if not exe:
        raise RuntimeError("SRS is not installed - press Get SRS on the Install page")
    if srs_running():
        return "SRS is already running"
    flags = (0x00000008 | 0x00000200) if os.name == "nt" else 0       # DETACHED_PROCESS | NEW_PROCESS_GROUP
    try:
        subprocess.Popen([str(exe)], cwd=str(exe.parent), creationflags=flags, close_fds=True)
    except OSError as e:
        if getattr(e, "winerror", None) != 740:                       # 740 = needs administrator rights
            raise
        _shell_run(exe)
    log(f"SRS: started {exe} ({'.'.join(map(str, file_version(exe) or ())) or 'version unknown'})")
    return "SRS started" if srs_current(exe) else "SRS started (old SRS - press Get SRS on the Install page to update)"


def jhradio_on(game):
    """a jhradio plugin (Jungle Hawks' in-game SRS panel) is switched on in the mounted folder's gbml.ini (The 8th
    Airforce has none, so this is normally False)"""
    ini = gbml_ini(game) if game else None
    if not ini or not ini.exists():
        return False
    text = ini.read_text(encoding="utf-8-sig", errors="replace")
    return any(n.lower() == "jhradio" and on for n, on, _ in gbml_plugins(text))


ACES_PREFIX = "JH_PR_2.5 WT - Aces Cockpits and Optics"     # Jungle Hawks' cockpit overlay folder: never offered here


def gbml_new_lines(glog, pos):
    """lines the GB Mod Loader added to gbml_log.txt after byte pos -> (lines, new pos)"""
    try:
        with open(glog, "rb") as f:
            end = f.seek(0, 2)
            if end < pos:
                pos = 0                               # log was restarted
            f.seek(pos)
            data = f.read()
    except OSError:
        return [], pos
    cut = data.rfind(b"\n") + 1                       # only whole lines
    return data[:cut].decode("latin-1", "replace").splitlines(), pos + cut


def join_event(line):
    """'verified' when a join to a server passed the loader's check, 'ended' when that session ended"""
    if "joining:" in line and "verified" in line:
        return "verified"
    if "session ended" in line:
        return "ended"
    return None


# ------------------------------------------------------------------ mod selector (Play page "Choose mods")
# The player picks which MODS folders Play loads. The choice is kept in state.json "_mod_set"; the launch window shows
# what will load before anything is mounted (launch_plan). The 8th Airforce mounts LAST, so its own gbml.ini and GB Mod
# Loader files are the ones in the game; an add-on's [plugins] lines are merged into the mounted copy.
MOD_SET = "_mod_set"


def mods_in_folder(game):
    """MODS folders a player can pick: not JSGME's own (!...), not a half-unpacked download, not Jungle Hawks' Aces
    overlay"""
    mods = Path(game) / "MODS"
    if not mods.is_dir():
        return []
    return sorted((d.name for d in mods.iterdir() if d.is_dir() and not d.name.startswith("!")
                   and not d.name.endswith(".jhinst_tmp") and not d.name.startswith(ACES_PREFIX)), key=str.lower)


def enabled_outside(game):
    """folders already enabled (JSGME, OvGME-style logs, or a kept launcher mount): they are in the game whatever is
    picked, so the selector shows them ticked and locked"""
    import jsgme
    return [m for m in jsgme.all_enabled(game) if not m.startswith(ACES_PREFIX)]


def mod_set(game):
    """the folders Play loads: the saved choice that still exists, plus anything already enabled. Never chosen =
    The 8th Airforce alone"""
    have = set(mods_in_folder(game))
    st = load_json(STATE, {})
    if isinstance(st.get(MOD_SET), list):
        chosen = [m for m in st[MOD_SET] if m in have]
    else:
        b = jh_mod_folder(game) if have else None
        chosen = [b] if b else []
    for m in enabled_outside(game):
        if m not in chosen and m in have:
            chosen.append(m)
    return chosen


def save_mod_set(names):
    st = load_json(STATE, {})
    st[MOD_SET] = list(names)
    save_state(st)


def clash_folders():
    """{MODS folder: reason} of mods that never load with The 8th Airforce (components.json "clash_folders")"""
    cfg = load_json(HERE / "components.json", {})
    return {c["folder"]: c.get("reason", "") for c in cfg.get("clash_folders", []) if c.get("folder")}


def has_game_bin(game, m):
    """the folder brings files for bin\\game (GB Mod Loader, plugins, gbml.ini)"""
    d = Path(game) / "MODS" / m / "bin" / "game"
    return d.is_dir() and any(f.is_file() for f in d.rglob("*"))


def mod_set_problems(game, names, multiplayer=False):
    """reasons this set cannot load together (Play refuses it), [] when it can"""
    names = list(names)
    base = [m for m in names if is_base(m)]
    out = []
    if len(base) > 1:
        out.append(f"Only one The 8th Airforce folder can load at a time: untick all but one ({', '.join(base)}).")
    jh = [m for m in names if is_jh_folder(m)]
    if base and jh:
        out.append(f"{jh[0]} is Jungle Hawks: it uses the same Pe-2 ser.35 slot as The 8th Airforce, so they cannot "
                   "load together. Start Jungle Hawks from the Jungle Hawks launcher.")
    cl = clash_folders()
    for m in names:
        if base and m in cl:
            out.append(f"{m} cannot load with The 8th Airforce: {cl[m]}")
    if multiplayer and base:
        other = [m for m in names if m not in base and has_game_bin(game, m)]
        if other:
            out.append(f"Play Multiplayer loads only The 8th Airforce's own plugins: untick {other[0]} in Choose mods "
                       "(it brings GB Mod Loader files, and the server and every player must run the same plugins).")
    return out


def gbml_source(game, order):
    """the folder whose bin\\game\\gbml.ini ends up in the game: the last one in mount order that has one"""
    mods = Path(game) / "MODS"
    for m in reversed(list(order)):
        if (mods / m / "bin" / "game" / "gbml.ini").is_file():
            return m
    return None


GBML_MERGE = ("multiplayer", "plugins")         # sections the launcher fills in from covered gbml.ini files


def merged_gbml(game, order):
    """(text, added) - the gbml.ini that ends up in the game for this mount order. The last folder's gbml.ini covers
    the others (a file copy), so the launcher adds what the covered ones list and it does not: their [plugins] lines
    (e.g. The 8th Airforce's planeint + jhfm under Better BoX AI's list) and missing [multiplayer] keys. The winner's
    own values always stay. added = [(folder, section, key, value)]"""
    mods = Path(game) / "MODS"
    src = gbml_source(game, order)
    if not src:
        return "", []
    text = (mods / src / "bin" / "game" / "gbml.ini").read_bytes().decode("utf-8-sig", "replace")
    added = []
    for m in order:
        f = mods / m / "bin" / "game" / "gbml.ini"
        if m == src or not f.is_file():
            continue
        other = f.read_bytes().decode("utf-8-sig", "replace")
        keys = [(n, "1" if on else "0") for n, on, _ in gbml_plugins(other)]
        mp = []
        inside = False
        for line in re.split(r"\r\n|\n|\r", other):
            s_ = line.strip()
            if s_.startswith("[") and s_.endswith("]"):
                inside = s_[1:-1].strip().lower() == "multiplayer"
            elif inside and s_ and not s_.startswith((";", "#")):
                k, eq, v = s_.partition("=")
                if eq and GBML_NAME.match(k.strip()) and v.strip() and not any(ch in v for ch in "\r\n[];="):
                    mp.append((k.strip(), v.strip()))
        for section, pairs in (("plugins", keys), ("multiplayer", mp)):
            for k, v in pairs:
                if gbml_value(text, section, k, None) is None:
                    text = gbml_set(text, section, k, v)
                    added.append((m, section, k, v))
    return text, added


def write_merged_gbml(game, order):
    """put merged_gbml into the MOUNTED bin\\game\\gbml.ini (a real copy, never through a link into MODS); the
    folders in MODS are never changed. Unmounting deletes the mounted copy as JSGME does."""
    text, added = merged_gbml(game, order)
    if not added:
        return []
    live = Path(game) / "bin" / "game" / "gbml.ini"
    src = Path(game) / "MODS" / gbml_source(game, order) / "bin" / "game" / "gbml.ini"
    raw = live.read_bytes()
    try:
        if os.path.samefile(live, src):
            live.unlink()
    except OSError:
        pass
    bom = b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b""
    tmp = live.with_suffix(".tmp_jh")
    tmp.write_bytes(bom + text.encode("utf-8"))
    os.replace(tmp, live)
    log("gbml.ini merged for this launch: " + ", ".join(f"{k}={v} ({sec}, from {m})" for m, sec, k, v in added))
    return added


def _mod_files(root):
    """relative paths (lower case, \\ separators) of every file a mount would place, JSGME's rule: a top-level
    documentation folder stays in MODS"""
    out = set()
    root = str(root)
    for dp, dn, fn in os.walk(root):
        if os.path.normcase(dp) == os.path.normcase(root):
            dn[:] = [x for x in dn if x.lower() != "documentation"]
        rel = os.path.relpath(dp, root)
        for f in fn:
            out.add((f if rel == "." else os.path.join(rel, f)).replace("/", "\\").lower())
    return out


def _mod_path(root, rel):
    """the real file for a lower-cased relative path from _mod_files (Windows paths are case-insensitive)"""
    p = Path(root) / _rel(rel)
    if os.name == "nt" or p.exists():
        return p
    cur = Path(root)
    for part in rel.split("\\"):
        cur = next((c for c in cur.iterdir() if c.name.lower() == part), cur / part)
    return cur


def launch_plan(game, names, multiplayer=False, keep=False):
    """everything the launch window shows, read from the MODS folders before anything is mounted:
    mods (mount order, already enabled or not), the IL-2 mods switch, the gbml.ini that ends up in the game and its
    plugin and multiplayer lines, plugin DLLs, clashes, and for Play Multiplayer the 8th's online checks"""
    import jsgme
    g = Path(game)
    mods_dir = g / "MODS"
    names = list(names)
    on = jsgme.all_enabled(g) if mods_dir.is_dir() else []
    base = next((m for m in names if is_base(m)), None)
    new = [m for m in names if m != base] + ([base] if base else [])
    order = list(on) + [m for m in new if m not in on]
    rows = []
    for m in order:
        kind = ("The 8th Airforce" if is_base(m) else "Jungle Hawks" if is_jh_folder(m) else "add-on")
        if m in on:
            when = "already enabled - stays in the game"
        elif keep:
            when = "mounted when you press LAUNCH - stays after IL-2 closes (Keep mounted)"
        else:
            when = "mounted when you press LAUNCH - taken out when IL-2 closes"
        rows.append({"name": m, "kind": kind, "when": when, "enabled": m in on})
    src = gbml_source(g, order)
    text, merged = merged_gbml(g, order)
    covered = [m for m in order if m != src and (mods_dir / m / "bin" / "game" / "gbml.ini").is_file()]
    dlls = {}
    for m in order:
        d = mods_dir / m / "bin" / "game" / "gbml"
        for f in (d.glob("*.dll") if d.is_dir() else []):
            dlls.setdefault(f.stem.lower(), m)
    loader = next((m for m in reversed(order) if (mods_dir / m / "bin" / "game" / "winmm.dll").is_file()), None)
    loose = [r for r in LOADER_FILES if (g / _rel(r)).exists()] if not loader else []
    mp_fix = {}
    if multiplayer and base:
        ref = pristine_gbml(g, base)[0]
        mp_fix = {(sec, k): v for sec in GBML_MP_SECTIONS for k, v in gbml_section(ref, sec)}
    plugins = []
    for name, on_, note in gbml_plugins(text):
        want = mp_fix.get(("plugins", name))
        if want is not None:
            on_ = want == "1"
        plugins.append({"name": name, "on": on_, "mp_off": False, "note": note, "dll": name.lower() in dlls})
    listed = {p["name"].lower() for p in plugins} | {k.lower() for k, _ in gbml_section(text, "server_plugins")}
    unlisted = sorted(n for n in dlls if n not in listed)
    mp = {k: mp_fix.get(("multiplayer", k), gbml_value(text, "multiplayer", k, None))
          for k in ("handshake", "strict", "kick", "host_mods_on")}
    over = []
    files = {}
    for m in order:
        files[m] = _mod_files(mods_dir / m)
    for i, later_ in enumerate(order):
        for earlier in order[:i]:
            n = 0
            for rel in files[later_] & files[earlier]:     # identical files (same loader dll) are not a change;
                if rel.endswith("\\gbml.ini"):           # gbml.ini is merged (merged_gbml)
                    continue
                try:
                    if not same_file(_mod_path(mods_dir / later_, rel), _mod_path(mods_dir / earlier, rel)):
                        n += 1
                except OSError:
                    n += 1
            if n:
                over.append((later_, earlier, n))
    checks = mp_preflight(g, base) if (multiplayer and base) else []
    return {"order": order, "rows": rows, "modes_now": modes_state(g), "modes": 1 if names else 0,
            "gbml_src": src, "gbml_covered": covered, "gbml_merged": merged, "loader": loader, "loose_loader": loose,
            "plugins": plugins, "unlisted": unlisted, "auto_load": gbml_value(text, "loader", "auto_load", None),
            "mp": mp, "overlaps": over, "problems": mod_set_problems(g, names, multiplayer), "multiplayer": multiplayer,
            "last": gbml_last_launch(g), "mp_checks": checks, "base": base}


# ------------------------------------------------------------------ Play Multiplayer: the 8th's online set
# A player on 2026-12-15 joined with a half-updated install: gbml.ini from the new version, planeint.dll still the old
# single-player one, serverfiles.dll missing on his server. Play Multiplayer therefore (1) remounts The 8th Airforce when
# the game's loader / plugin files differ from the installed folder, (2) puts the shipped [multiplayer] and [plugins]
# lines into the MOUNTED gbml.ini, (3) refuses to start when a plugin file is still not the installed one or planeint is
# not set up for multiplayer, and (4) reads gbml_log.txt after the start and shows OK / FAIL lines.
GBML_MP_SECTIONS = ("multiplayer", "plugins")
LOG_DONE = re.compile(r"\[gbml\] done: (\d+) plugin\(s\) loaded, (\d+) failed")
LOG_PLANEINT = re.compile(r"\[planeint\] scriptcrc (\d+(?:\.\d+)+)")
LOG_FP = re.compile(r"\[gbml-mp\] fingerprint (GBML1:[0-9a-f]+)")
LOG_SERVER = re.compile(r"\[gbml\] server: (\d+) plugin\(s\) running, (\d+) refused or failed")


def gbml_section(text, section):
    """[(key, value)] of one gbml.ini section, notes left out"""
    out, inside = [], False
    for line in re.split(r"\r\n|\n|\r", text or ""):
        s_ = line.strip()
        if s_.startswith("[") and s_.endswith("]"):
            inside = s_[1:-1].strip().lower() == section.lower()
        elif inside and s_ and not s_.startswith((";", "#")):
            k, eq, v = s_.partition("=")
            if eq and GBML_NAME.match(k.strip()):
                out.append((k.strip(), v.strip()))
    return out


def pristine_gbml(game, base):
    """(text, where) of the gbml.ini as The 8th Airforce shipped it: the launcher's download of the installed version,
    else the backup the Plugins page kept before its first change, else the folder's own copy"""
    st = load_json(STATE, {})
    for cid in BASE_IDS:
        e = st.get(cid) or {}
        if base in e.get("folders", []) and e.get("path"):
            p = Path(e["path"]) / "mod" / base / "bin" / "game" / "gbml.ini"
            if p.is_file():
                return p.read_bytes().decode("utf-8-sig", "replace"), "the installed download"
    mine = Path(game) / "MODS" / base / "bin" / "game"
    for p, where in ((mine / "gbml.ini.bak_jhlauncher", "the backup before Plugins changes"), (mine / "gbml.ini", "MODS")):
        if p.is_file():
            return p.read_bytes().decode("utf-8-sig", "replace"), where
    return "", "nowhere"


def base_game_files(game, base):
    """relative paths of The 8th Airforce's bin\\game files (loader, plugins and their .ini), gbml.ini left out (the
    mounted copy is merged on purpose)"""
    root = Path(game) / "MODS" / base
    d = root / "bin" / "game"
    if not d.is_dir():
        return []
    return sorted(f.relative_to(root) for f in d.rglob("*") if f.is_file() and f.name.lower() != "gbml.ini"
                  and not f.name.lower().endswith((".bak_jhlauncher", ".txt", ".csv", ".log")))


def base_differs(game, base, root=None):
    """bin\\game files whose copy in the game folder (root: another IL-2 / DServer folder) is missing or not the
    installed folder's -> [(rel, "missing" | "different")]"""
    g = Path(game)
    root = Path(root) if root else g
    out = []
    for rel in base_game_files(g, base):
        live, mine = root / rel, g / "MODS" / base / rel
        try:
            if not live.is_file():
                out.append((rel, "missing"))
            elif not same_file(live, mine):
                out.append((rel, "different"))
        except OSError:
            out.append((rel, "different"))
    return out


def dll_version(p, tag=b"scriptcrc"):
    """the version a plugin DLL names in its own log line, e.g. planeint.dll -> '1.5.2', or None"""
    try:
        m = re.search(re.escape(tag) + rb" (\d+(?:\.\d+)+)", Path(p).read_bytes())
    except OSError:
        return None
    return m.group(1).decode() if m else None


def mp_preflight(game, base):
    """read-only checks for the launch window: [(ok, text)]"""
    g = Path(game)
    out = []
    mine = g / "MODS" / base / "bin" / "game"
    ref, where = pristine_gbml(g, base)
    plug = dict(gbml_section(ref, "plugins"))
    if plug.get("planeint") == "1":
        pini = (mine / "gbml" / "planeint.ini")
        txt = pini.read_text(encoding="utf-8-sig", errors="replace") if pini.is_file() else ""
        ok = gbml_value(txt, "planeint", "multiplayer", "0") == "1"
        out.append((ok, "planeint.ini multiplayer=1 (the B-17 online)" if ok else
                    "planeint.ini has no multiplayer=1: this The 8th Airforce version cannot fly the B-17 online - "
                    "update it on the Install page"))
        v = dll_version(mine / "gbml" / "planeint.dll")
        out.append((bool(v), f"planeint.dll in MODS is scriptcrc {v}" if v else "planeint.dll missing in MODS"))
    import jsgme
    if jsgme.is_enabled(g, base):
        diff = base_differs(g, base)
        out.append((True, "The 8th Airforce is enabled and its loader and plugin files in the game match the "
                          "installed folder") if not diff else
                   (True, f"{len(diff)} loader / plugin file(s) in the game are not the installed ones "
                          f"({', '.join(r.name for r, _ in diff[:4])}): LAUNCH mounts The 8th Airforce again first"))
    want = [f"{k}={v}" for k, v in gbml_section(ref, "multiplayer") if k in ("handshake", "strict", "kick", "host_mods_on")]
    out.append((True, f"gbml.ini for this launch: {', '.join(want) or 'no [multiplayer] lines'}; plugins "
                      f"{', '.join(k for k, v in plug.items() if v == '1') or 'none'} (from {where})"))
    return out


def mp_prepare(game, base, progress=lambda m, p=None: None):
    """after mounting, before IL-2 starts: the shipped [multiplayer] / [plugins] lines into the MOUNTED gbml.ini, then
    every loader / plugin file and planeint's multiplayer switch checked. Raises on a problem (nothing starts).
    -> {"planeint": version expected in the log, "plugins": number expected loaded, "set": [changed lines]}"""
    g = Path(game)
    diff = base_differs(g, base)
    if diff:
        raise RuntimeError("Not started: these The 8th Airforce files in the game are not the installed ones: " +
                           ", ".join(f"{r.as_posix()} ({why})" for r, why in diff[:6]) +
                           ". Press Unload, then Play Multiplayer again; if it stays, Install / Update The 8th Airforce.")
    live = g / "bin" / "game" / "gbml.ini"
    if not live.is_file():
        raise RuntimeError("Not started: no gbml.ini in bin\\game after mounting The 8th Airforce.")
    ref, where = pristine_gbml(g, base)
    raw = live.read_bytes()
    text = raw.decode("utf-8-sig", "replace")
    new, changed = text, []
    for sec in GBML_MP_SECTIONS:
        for k, v in gbml_section(ref, sec):
            if gbml_value(new, sec, k, None) != v:
                new = gbml_set(new, sec, k, v)
                changed.append(f"{k}={v}")
    if new != text:
        import jsgme
        src = gbml_source(g, jsgme.all_enabled(g))
        try:
            if src and os.path.samefile(live, g / "MODS" / src / "bin" / "game" / "gbml.ini"):
                live.unlink()                    # never write through a hard link into MODS
        except OSError:
            pass
        bom = b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b""
        tmp = live.with_suffix(".tmp_jh")
        tmp.write_bytes(bom + new.encode("utf-8"))
        os.replace(tmp, live)
        log(f"multiplayer: gbml.ini lines set from {where}: {', '.join(changed)}")
    plug = dict(gbml_section(new, "plugins"))
    ver = None
    if plug.get("planeint") == "1":
        pini = g / "bin" / "game" / "gbml" / "planeint.ini"
        txt = pini.read_text(encoding="utf-8-sig", errors="replace") if pini.is_file() else ""
        if gbml_value(txt, "planeint", "multiplayer", "0") != "1":
            raise RuntimeError("Not started: planeint.ini has no multiplayer=1, so the B-17 cannot be flown online with "
                               "this The 8th Airforce version. Update it on the Install page.")
        ver = dll_version(g / "bin" / "game" / "gbml" / "planeint.dll")
    n = sum(1 for v in plug.values() if v == "1")
    progress(f"Multiplayer set checked: {len(base_game_files(g, base))} loader / plugin files match, "
             f"{n} plugins on" + (f", {len(changed)} gbml.ini line(s) set" if changed else ""), None)
    return {"planeint": ver, "plugins": n, "set": changed}


def log_checks(lines, expect):
    """OK / FAIL lines from new gbml_log.txt lines after a Play Multiplayer start -> [(ok or None, text)]"""
    out = []
    for line in lines:
        m = LOG_PLANEINT.search(line)
        if m and expect.get("planeint"):
            ok = m.group(1) == expect["planeint"]
            out.append((ok, f"planeint {m.group(1)}" + ("" if ok else f" - expected {expect['planeint']}: the game "
                                                                     "did not load the installed planeint")))
        m = LOG_DONE.search(line)
        if m:
            n, bad = int(m.group(1)), int(m.group(2))
            ok = bad == 0 and n == expect.get("plugins", n)
            out.append((ok, f"{n} plugin(s) loaded, {bad} failed" + ("" if ok else
                                                                     f" - expected {expect.get('plugins')} and 0")))
        m = LOG_FP.search(line)
        if m and "players must match" in line:
            out.append((None, f"fingerprint {m.group(1)} - the server and every player must show the same"))
        if "MULTIPLAYER BLOCKED: " in line:
            out.append((False, "MULTIPLAYER BLOCKED: " + line.split("MULTIPLAYER BLOCKED: ", 1)[1].strip()))
        ev = join_event(line)
        if ev == "verified":
            out.append((True, "joined: the server runs the same loader and mod set"))
        if "kicked" in line.lower() and "[gbml-mp]" in line:
            out.append((False, line.split("[gbml-mp]", 1)[1].strip()))
    return out


def server_check(game, server):
    """read-only check of a dedicated server folder (DServer) against the installed The 8th Airforce -> [(ok, text)]
    ok: True / False / None (information)"""
    g, s_ = Path(game), Path(server)
    base = jh_mod_folder(g)
    out = []
    if not (s_ / "bin" / "game" / "DServer.exe").is_file():
        return [(False, f"No bin\\game\\DServer.exe in {s_} - pick the dedicated server's main folder.")]
    if not base:
        return [(False, "The 8th Airforce is not in your own MODS folder - install it first (the check compares "
                        "the server with it).")]
    m = modes_state(s_)
    out.append((m == 1, "startup.cfg modes = 1 (Mods ON)" if m == 1 else
                f"startup.cfg modes = {m if m is not None else 'missing'}: set modes = 1 in [KEY = system]"))
    diff = dict(base_differs(g, base, s_))
    for rel in base_game_files(g, base):
        why = diff.get(rel)
        out.append((why is None, f"{rel.as_posix()}" + (f" {why} - not the {base} files" if why else " matches")))
    ref, where = pristine_gbml(g, base)
    ini = s_ / "bin" / "game" / "gbml.ini"
    txt = ini.read_bytes().decode("utf-8-sig", "replace") if ini.is_file() else ""
    if not txt:
        out.append((False, "bin\\game\\gbml.ini missing"))
    else:
        out.append((gbml_value(txt, "server", "enabled", "0") == "1", "gbml.ini [server] enabled=1"))
        for sec in ("server_plugins", "multiplayer", "plugins"):
            for k, v in gbml_section(ref, sec):
                if sec == "multiplayer" and k not in ("handshake", "strict", "kick", "host_mods_on"):
                    continue
                have = gbml_value(txt, sec, k, None)
                out.append((have == v, f"gbml.ini [{sec}] {k}={v}" + ("" if have == v else
                                                                       f" - server has {have if have else 'no line'}")))
    planes = g / "MODS" / base / "data" / "LuaScripts" / "WorldObjects" / "Planes"
    for f in (sorted(planes.glob("*.txt")) if planes.is_dir() else []):
        rel = f.relative_to(g / "MODS" / base)
        live = s_ / rel
        ok = live.is_file() and same_file(live, f)
        out.append((ok, f"{rel.as_posix()}" + (" matches" if ok else " missing or different")))
    slog = s_ / "bin" / "game" / "gbml_server_log.txt"
    want = sum(1 for _, v in gbml_section(ref, "server_plugins") if v == "1")
    if slog.is_file():
        last, fp, skipped = None, "", []
        for line in slog.read_text(encoding="latin-1", errors="replace").splitlines():
            if "[gbml] ---- GB Mod Loader" in line and "starting" in line:
                last, fp, skipped = None, "", []
            mm = LOG_SERVER.search(line)
            if mm:
                last = (int(mm.group(1)), int(mm.group(2)))
            mm = LOG_FP.search(line)
            if mm:
                fp = mm.group(1)
            if "not found - skipped" in line:
                skipped.append(line.split("[gbml]", 1)[-1].strip())
        if last:
            ok = last == (want, 0)
            out.append((ok, f"last server start: {last[0]} plugin(s) running, {last[1]} refused or failed" +
                        ("" if ok else f" - expected {want} running, 0 refused")))
        else:
            out.append((False, "gbml_server_log.txt has no server plugin line in its last start"))
        for sk in skipped:
            out.append((False, sk))
        mine_fp = gbml_last_launch(g)[0]
        if fp:
            out.append((None if not mine_fp else fp == mine_fp,
                        f"server fingerprint {fp}" + (f", your last start {mine_fp}" if mine_fp else "")))
    else:
        out.append((None, "no gbml_server_log.txt yet - start the server once, then check again"))
    log(f"server check {s_}: {sum(1 for o, _ in out if o is False)} problem(s)")
    return out


def play(game, unload_after=True, progress=lambda m, p=None: None, wait=True, multiplayer=False, vr=None,
         mods=None):
    """mount the chosen MODS folders through the JSGME routine (each one unless already enabled), start IL-2, wait for
    the game to close, then disable again what this run enabled (a JSGME-enabled folder stays as the player left it).
    mods: the MODS folders to load (Choose mods). None = The 8th Airforce only. An empty list = stock game: nothing
    mounted, modes = 0. Add-ons go first, The 8th Airforce last (its gbml.ini and loader files are the ones used).
    multiplayer=True: the 8th's online set (mp_prepare) and the log check after the start.
    vr: None = flat screen, "steamvr" / "openxr" = VR through that runtime (see prepare_vr)."""
    import jsgme
    if mods is None:
        b0 = jh_mod_folder(game)
        if not b0:
            raise RuntimeError("no The 8th Airforce folder in MODS - install it first")
        mods = [b0]
    mods = list(mods)
    bad = mod_set_problems(game, mods, multiplayer)
    if bad:
        raise RuntimeError(bad[0])
    mod = next((m for m in mods if is_base(m)), None)
    extra = [m for m in mods if m != mod]
    if il2_running():
        raise RuntimeError("IL-2 is already running - close it first")
    want_modes = 1 if mods else 0                    # mods need modes = 1; no mods chosen = stock game, Mods OFF
    if modes_state(game) != want_modes:
        set_modes(game, want_modes)
    if mod:                                          # the mod's menu music on for everyone (Pingu 15 Dec 2026):
        try:                                         # [KEY = sound] interface_music = 1 in data\startup.cfg
            set_startup_key(game, "sound", "interface_music", 1)
        except Exception as e:  # noqa: BLE001 - never stop a launch over the music switch
            log(f"menu music not switched on: {e}")
    rec = {"game": str(game)}               # this run's own record (a stale one from a crash is not merged in)

    def remember(**kw):
        rec.update(kw)
        st = load_json(STATE, {})
        st["_mounted_by_launcher"] = dict(rec)
        save_state(st)
    mounted_here, extra_here = False, []

    def take_off():
        if unload_after:
            if mounted_here:
                jsgme.deactivate(game, mod, log=log, progress=progress)     # mounted last: comes off first
            for m in reversed(extra_here):
                jsgme.deactivate(game, m, log=log, progress=progress)
        if (mounted_here or extra_here) and unload_after:
            _forget_mount()
    expect = {}
    try:
        for m in extra:
            if not jsgme.is_enabled(game, m):
                jsgme.activate(game, m, log=log, progress=progress)
                extra_here.append(m)
                if unload_after:
                    remember(extra=list(extra_here))
        if mod and jsgme.is_enabled(game, mod) and base_differs(game, mod):
            # enabled outside the launcher but the game holds other loader / plugin files (a folder replaced while it
            # was enabled): mount it again from MODS, it stays enabled afterwards as the player had it
            log(f"multiplayer: {mod} is enabled but its files in the game are not the installed ones - mounting again")
            progress("The 8th Airforce's files in the game are old - mounting it again", None)
            jsgme.deactivate(game, mod, log=log, progress=progress)
            jsgme.activate(game, mod, log=log, progress=progress)
        elif mod and not jsgme.is_enabled(game, mod):
            others = [m for m in jsgme.all_enabled(game) if is_base(m)]
            if others:
                raise RuntimeError(f"another The 8th Airforce folder is enabled in JSGME: {others[0]} - unload it first")
            jsgme.activate(game, mod, log=log, progress=progress)
            mounted_here = True
            if unload_after:                  # remembered, so a closed / crashed launcher restores on its next start
                remember(mod=mod)
        if mod:
            check_base_files(game, mod)
        src = gbml_source(game, jsgme.all_enabled(game))
        if src:
            write_merged_gbml(game, jsgme.all_enabled(game))
        if multiplayer and mod:
            expect = mp_prepare(game, mod, progress)
        route = prepare_vr(game, vr, progress)
    except Exception:
        take_off()                                   # leave the game as it was found
        raise
    log(f"play: starting IL-2 with {', '.join(mods) if mods else 'no mods (modes = 0)'}"
        f"{' - multiplayer' if multiplayer else ''}")
    glog = Path(game) / "bin" / "game" / "gbml_log.txt"
    try:
        glog_from = glog.stat().st_size
    except OSError:
        glog_from = 0
    start_il2(game, route)
    if not wait:
        return mod, mounted_here
    for _ in range(90):                       # up to 3 minutes for Steam to start the game
        if il2_running():
            break
        time.sleep(2)
    else:
        log("play: IL-2 did not start within 3 minutes")
    gone = (mounted_here or extra_here) and unload_after
    progress(("IL-2 is running - the mods will be unloaded when the game closes") if gone else "IL-2 is running", None)
    results = []
    while il2_running():
        if multiplayer and mod:
            lines, glog_from = gbml_new_lines(glog, glog_from)
            for ok, text in log_checks(lines, expect):
                results.append((ok, text))
                log(f"multiplayer check: {'OK' if ok else 'FAIL' if ok is False else '--'} {text}")
                progress(f"Check: {'OK' if ok else 'FAIL' if ok is False else 'info'} - {text}", None)
        time.sleep(5)
    log("play: IL-2 closed")
    if route == "openxr":
        try:
            restore_stock_openvr(game)
        except OSError as e:
            log(f"VR: stock openvr_api.dll not restored yet ({e}) - it goes back on the next start")
    take_off()
    if multiplayer and mod:
        st = load_json(STATE, {})
        st["_last_mp_checks"] = [[ok, t] for ok, t in results]
        save_state(st)
    return mod, mounted_here


def check_base_files(game, mod):
    """refuse to start when a mod that never loads with The 8th Airforce is enabled, or when the game's sound bank is
    not the 8th's own (its B-17 engines and guns play events that exist only in its MasterBank.bank)"""
    import jsgme
    g = Path(game)
    cl = clash_folders()
    on = jsgme.all_enabled(g)
    clash = [m for m in on if m in cl or is_jh_folder(m)]
    if clash:
        raise RuntimeError(f"{clash[0]} is enabled - it cannot load with The 8th Airforce. Disable it in JSGME or "
                           "press Revert to vanilla, then Play.")
    rel = Path("data") / "Audio" / "MasterBank.bank"
    mine, live = lp(g / "MODS" / mod / rel), lp(g / rel)
    if mine.exists() and not (live.exists() and same_file(live, mine)):
        owner = jsgme._owner(g, "data\\Audio\\MasterBank.bank", mod) or "a file outside JSGME"
        raise RuntimeError(f"data\\Audio\\MasterBank.bank is not The 8th Airforce's sound bank (it comes from {owner}). "
                           "Press Revert to vanilla, then Play.")


check_jh_files = check_base_files


def vanilla_folders():
    """kept for old callers: the folders that never load with The 8th Airforce"""
    return set(clash_folders())


def _forget_mount():
    st = load_json(STATE, {})
    if st.pop("_mounted_by_launcher", None) is not None:
        save_state(st)


def recover(progress=lambda m, p=None: None):
    """a launcher-mounted set still enabled while IL-2 is closed (launcher closed or crashed mid-game): restore it"""
    import jsgme
    m = load_json(STATE, {}).get("_mounted_by_launcher")
    if not m or il2_running():
        return None
    extra = m.get("extra") if isinstance(m.get("extra"), list) else []
    todo = [m.get("mod")] + list(reversed(extra))      # The 8th Airforce was mounted last: it comes off first
    for name in todo:
        if name and jsgme.is_enabled(m["game"], name):
            log(f"recover: {name} was mounted by the launcher and IL-2 is closed - restoring the game files")
            jsgme.deactivate(m["game"], name, log=log, progress=progress)
    _forget_mount()
    return m.get("mod") or (extra[0] if extra else None)


def unload(game, progress=lambda m, p=None: None):
    """disable The 8th Airforce and this launcher's add-ons where enabled (originals come back from !BACKUP)"""
    import jsgme
    if il2_running():
        raise RuntimeError("close IL-2 first")
    cfg = load_json(HERE / "components.json", {})
    ours = {f for c in cfg.get("components", []) for f in c.get("folders", [])}
    done = []
    for m in reversed(jsgme.all_enabled(game)):
        if is_base(m) or m in ours:
            jsgme.deactivate(game, m, log=log, progress=progress)
            done.append(m)
    _forget_mount()
    if not done:
        log("unload: The 8th Airforce is not enabled")
    return done


# GBML loader files: not part of stock IL-2, and they load mods even with modes = 0
LOADER_FILES = [r"bin\game\winmm.dll", r"bin\game\GBML.dll", r"bin\game\gbml"]


def _rel(r):
    return Path(*r.split("\\"))


def vanilla_report(game):
    """what Revert to vanilla would do, for the confirm box"""
    import jsgme
    g = Path(game)
    return {"mods": jsgme.all_enabled(g),
            "orphans": len(jsgme.orphan_backups(g)),
            "loose": [r for r in LOADER_FILES if (g / _rel(r)).exists()],
            "modes": modes_state(g)}


def revert_to_vanilla(game, progress=lambda m, p=None: None):
    """put the game back to stock: disable every enabled mod (JSGME or launcher) so JSGME's backups go back,
    restore backups left behind by a lost log, move loose loader files out of bin\\game into MODS, set modes = 0.
    Nothing is deleted outright: whatever is taken out of the game goes to MODS\\!VANILLA_REVERT_<time>."""
    import jsgme
    g = Path(game)
    if il2_running():
        raise RuntimeError("close IL-2 first")
    log(f"revert to vanilla: {g}")
    done, problems = [], []
    for m in reversed(jsgme.all_enabled(g)):
        try:
            jsgme.deactivate(g, m, log=log, progress=progress)
            done.append(m)
        except Exception as e:  # noqa: BLE001
            problems.append(f"{m}: {e}")
            log(f"revert: {m}: {e}")
    _forget_mount()
    stamp = time.strftime("%Y%m%d_%H%M%S")
    park = g / "MODS" / f"!VANILLA_REVERT_{stamp}"
    restored = 0
    for bak, rel, mod in jsgme.orphan_backups(g):     # backup whose log is gone: game copy is the mod's file
        dst = lp(g / rel)
        modf = lp(g / "MODS" / mod / rel)
        try:
            if dst.exists():
                if not (modf.exists() and same_file(dst, modf)):
                    problems.append(f"left {rel}: game file differs from {mod}'s, backup kept in MODS\\!BACKUP")
                    continue
                q = lp(park / "replaced" / rel)
                q.parent.mkdir(parents=True, exist_ok=True)
                jsgme._move(dst, q)                 # cross-drive safe (linked game subfolder)
            dst.parent.mkdir(parents=True, exist_ok=True)
            jsgme._move(lp(bak), dst)
            restored += 1
        except OSError as e:
            problems.append(f"{rel}: {e}")
    if restored:
        log(f"revert: {restored} original file(s) restored from MODS\\!BACKUP without a log")
    moved = []
    for r in LOADER_FILES:
        src = lp(g / _rel(r))
        if src.exists():
            q = lp(park / "loose" / _rel(r))
            q.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.replace(src, q)
                moved.append(r)
            except OSError as e:
                problems.append(f"{r}: {e}")
    if moved:
        log(f"revert: loose loader files moved to {park.name}: {', '.join(moved)}")
    try:
        set_modes(g, 0)
    except Exception as e:  # noqa: BLE001
        problems.append(f"startup.cfg: {e}")
    progress("Vanilla: " + ("done" if not problems else f"done with {len(problems)} problem(s), see the log"), 100)
    log(f"revert to vanilla finished: {len(done)} mod(s) disabled, {restored} backup(s) restored, "
        f"{len(moved)} loose file(s) moved, {len(problems)} problem(s)")
    for p_ in problems:
        log(f"revert problem: {p_}")
    return {"mods": done, "restored": restored, "moved": moved, "problems": problems, "park": str(park)}


def same_file(a, b):
    a, b = Path(a), Path(b)
    if a.stat().st_size != b.stat().st_size:
        return False
    try:
        if os.path.samefile(a, b):
            return True
    except OSError:
        pass
    import hashlib
    h = []
    for f in (a, b):
        d = hashlib.sha256()
        with open(f, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                d.update(chunk)
        h.append(d.digest())
    return h[0] == h[1]


# ------------------------------------------------------------------ git / http with progress
def have_git():
    return shutil.which("git") is not None


def run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, creationflags=NO_WINDOW)
    if r.returncode:
        raise RuntimeError(f"{' '.join(cmd)}\n{r.stderr.strip()}")
    return r.stdout


GIT_PCT = re.compile(r"(Counting|Compressing|Receiving|Resolving|Updating files|Filtering content)[^:]*:\s+(\d+)%")
GIT_W = {"Counting": (0, 5), "Compressing": (5, 10), "Receiving": (10, 80), "Resolving": (80, 90),
         "Updating files": (90, 97), "Filtering content": (90, 97)}


def run_git_progress(cmd, cwd, progress, what):
    """git with --progress: stderr lines -> progress(msg, pct)."""
    p = subprocess.Popen(cmd, cwd=cwd, stderr=subprocess.PIPE, stdout=subprocess.DEVNULL, text=True,
                         creationflags=NO_WINDOW, bufsize=1)
    buf, last, err = "", None, []
    while True:
        ch = p.stderr.read(1)
        if not ch:
            break
        if ch in "\r\n":
            line, buf = buf.strip(), ""
            if not line:
                continue
            m = GIT_PCT.search(line)
            if m:
                a, b = GIT_W[m.group(1)]
                pct = a + (b - a) * int(m.group(2)) / 100
                progress(f"{what}: {line}", pct)
                if m.group(1) != last:
                    log(f"{what}: {m.group(1).lower()}")
                    last = m.group(1)
            else:
                err.append(line)
                log(f"{what}: {line}")
        else:
            buf += ch
    if p.wait():
        raise RuntimeError(f"{' '.join(cmd[:3])} failed: " + " | ".join(err[-3:]))


def http_get(url, dst, progress, what):
    req = urllib.request.Request(url, headers={"User-Agent": "JH-Installer"})
    with _OPENER.open(req, timeout=60) as r, open(dst, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        got = 0
        while True:
            b = r.read(1 << 16)
            if not b:
                break
            f.write(b)
            got += len(b)
            progress(f"{what}: {got / 1e6:.1f} MB" + (f" of {total / 1e6:.1f} MB" if total else ""),
                     80 * got / total if total else None)
    log(f"{what}: downloaded {got / 1e6:.1f} MB")


def gh_parts(url):
    m = re.match(r"https://github\.com/([^/]+)/([^/.]+)", url)
    return (m.group(1), m.group(2)) if m else None


def remote_head(comp):
    if comp.get("source") == "release_assets":
        return remote_version(comp)
    """commit at the head of the part's branch, or None when it cannot be read (offline, repo not published yet)."""
    url, br = comp["repo"], comp.get("branch", "release")
    try:
        if have_git():
            out = run(["git", "ls-remote", url, f"refs/heads/{br}"])
            return out.split()[0] if out.strip() else None
        gp = gh_parts(url)
        if not gp:
            return None
        req = urllib.request.Request(f"https://api.github.com/repos/{gp[0]}/{gp[1]}/commits/{br}",
                                     headers={"Accept": "application/vnd.github.sha", "User-Agent": "JH-Installer"})
        with _OPENER.open(req, timeout=15) as r:
            return r.read().decode().strip()
    except Exception as e:  # noqa: BLE001 - any failure = unknown; the line keeps its state
        log(f"update check {comp['id']}: {str(e).splitlines()[0][:160]}")
        return None


def fetch(comp, progress=lambda m, p=None: None):
    """bring the part's repo to the branch head in the cache; return (checkout dir, commit)."""
    url, br, name = comp["repo"], comp.get("branch", "release"), comp["name"]
    dst = HOME / "repos" / comp["id"]
    if have_git():
        if (dst / ".git").exists():
            log(f"{name}: fetching {br}")
            run_git_progress(["git", "fetch", "--progress", "--depth", "1", "origin", br], dst, progress, name)
            run(["git", "reset", "--hard", "FETCH_HEAD"], cwd=dst)
        else:
            if dst.exists():
                shutil.rmtree(dst)
            dst.parent.mkdir(parents=True, exist_ok=True)
            log(f"{name}: cloning {url} ({br})")
            run_git_progress(["git", "clone", "--progress", "--depth", "1", "--branch", br, url, str(dst)], None,
                             progress, name)
        commit = run(["git", "rev-parse", "HEAD"], cwd=dst).strip()
        fix_lfs(dst, url, commit, progress, name)
        return dst, commit
    gp = gh_parts(url)
    if not gp:
        raise RuntimeError("git is not installed and the repo is not on GitHub - install Git for Windows")
    head = remote_head(comp)
    tmp = Path(tempfile.mkdtemp(prefix="jhinst_"))
    zp = tmp / "src.zip"
    http_get(f"https://github.com/{gp[0]}/{gp[1]}/archive/refs/heads/{br}.zip", zp, progress, name)
    progress(f"{name}: unpacking", 85)
    with zipfile.ZipFile(zp) as z:
        z.extractall(tmp / "x")
    inner = next((tmp / "x").iterdir())
    if dst.exists():
        shutil.rmtree(dst)
    shutil.move(str(inner), dst)
    shutil.rmtree(tmp, ignore_errors=True)
    fix_lfs(dst, url, head or br, progress, name)
    return dst, head or "zip"


LFS_HEAD = b"version https://git-lfs.github.com/spec/v1"


def fix_lfs(dst, url, ref, progress, name):
    """Git LFS files arrive as small pointer files when git-lfs is not installed (or from the branch zip). Download the
    real file from GitHub's media host and check its sha256; nothing to do when there are no pointers."""
    ptrs = []
    for f in (dst / "mod").rglob("*") if (dst / "mod").is_dir() else []:
        if f.is_file() and f.stat().st_size < 1024:
            with open(f, "rb") as fh:
                b = fh.read(1024)
            if b.startswith(LFS_HEAD):
                m = re.search(rb"oid sha256:([0-9a-f]{64})\s+size (\d+)", b)
                if m:
                    ptrs.append((f, m.group(1).decode(), int(m.group(2))))
    if not ptrs:
        return
    if have_git() and shutil.which("git-lfs") and (dst / ".git").exists():
        try:
            log(f"{name}: large files (Git LFS)")
            run(["git", "lfs", "pull"], cwd=dst)
            ptrs = [p for p in ptrs if p[0].stat().st_size != p[2]]
        except Exception as e:  # noqa: BLE001 - fall back to the media host
            log(f"{name}: git lfs pull failed ({str(e).splitlines()[-1][:120]}) - downloading directly")
    gp = gh_parts(url)
    for f, oid, size in ptrs:
        rel = f.relative_to(dst).as_posix()
        src = f"https://media.githubusercontent.com/media/{gp[0]}/{gp[1]}/{ref}/{urllib.parse.quote(rel)}"
        tmp = f.with_name(f.name + ".lfs_tmp")
        http_get(src, tmp, progress, f"{name}: {f.name}")
        if tmp.stat().st_size != size or sha_file(tmp) != oid:
            tmp.unlink()
            raise RuntimeError(f"{rel}: large file download did not match (GitHub LFS) - press Install / Update again")
        os.replace(tmp, f)


def copy_mod(src_root, mods, progress=lambda m, p=None: None):
    """copy every folder under <repo>\\mod into MODS (folder by folder, temp + rename), with progress by file."""
    names = []
    src_root, mods = lp(src_root), lp(mods)
    dirs = [d for d in sorted((src_root / "mod").iterdir()) if d.is_dir()]
    files = [f for d in dirs for f in d.rglob("*") if f.is_file()]
    done = 0
    for d in dirs:
        if jsgme_enabled(mods, d.name):
            raise RuntimeError(f'"{d.name}" is enabled in JSGME - disable it there, then press Install / Update again')
        target, tmp = Path(mods) / d.name, Path(mods) / (d.name + ".jhinst_tmp")
        if tmp.exists():
            shutil.rmtree(tmp)
        log(f"copying {d.name} into MODS")
        try:
            for f in d.rglob("*"):
                if f.is_file():
                    out = tmp / f.relative_to(d)
                    out.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(f, out)
                    done += 1
                    if done % 25 == 0 or done == len(files):
                        progress(f"copying {d.name}: {done} of {len(files)} files", 97 + 3 * done / max(1, len(files)))
        except BaseException:
            shutil.rmtree(tmp, ignore_errors=True)    # never leave a half-copied folder in MODS
            raise
        if target.exists():
            shutil.rmtree(target)
        os.replace(tmp, target)
        names.append(d.name)
    return names


# ------------------------------------------------------------------ install logic (no GUI; the selftest uses it)
# ------------------------------------------------------------------ release-asset parts (the big main pack)
PARALLEL = 3          # parts downloaded at once
RETRIES = 4


class NoAccess(RuntimeError):
    """the release cannot be read with the current GitHub sign-in (private repo, no token, no invite)"""


def github_token():
    """installer setting, else GITHUB_TOKEN / GH_TOKEN, else the GitHub CLI's sign-in (testers with gh)"""
    tok = load_json(STATE, {}).get("_gh_token") or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if tok:
        return tok.strip()
    if shutil.which("gh"):
        try:
            r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=10, creationflags=NO_WINDOW)
            if r.returncode == 0 and r.stdout.strip():
                return r.stdout.strip()
        except Exception:  # noqa: BLE001
            pass
    return None


class _DropAuthOnRedirect(urllib.request.HTTPRedirectHandler):
    """GitHub asset downloads redirect to object storage, which refuses a second Authorization header"""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None and urllib.parse.urlparse(newurl).netloc != urllib.parse.urlparse(req.full_url).netloc:
            new.headers.pop("Authorization", None)
            new.unredirected_hdrs.pop("Authorization", None)
        return new


def _ssl_context():
    """certificate check that works on PCs where Python can't find the root certificate by itself (CERTIFICATE_VERIFY_FAILED
    "unable to get local issuer certificate"): the Windows certificate store (also holds an antivirus' own HTTPS-scanning
    root) PLUS the Mozilla roots shipped in certs\\cacert.pem (from certifi). Verification always stays on."""
    import ssl
    ctx = ssl.create_default_context()               # Windows: loads the system ROOT/CA stores
    bundle = HERE / "certs" / "cacert.pem"
    if bundle.exists():
        try:
            ctx.load_verify_locations(cafile=str(bundle))
        except (OSError, ssl.SSLError) as e:
            log(f"certificate bundle not loaded: {e}")
    return ctx


SSL_CTX = _ssl_context()
_OPENER = urllib.request.build_opener(_DropAuthOnRedirect, urllib.request.HTTPSHandler(context=SSL_CTX))


def gh_open(url, headers=None, timeout=60, private=False):
    h = {"User-Agent": "JH-Installer", **(headers or {})}
    tok = github_token() if private else None
    if tok:
        h["Authorization"] = f"Bearer {tok}"
    try:
        return _OPENER.open(urllib.request.Request(url, headers=h), timeout=timeout)
    except urllib.error.HTTPError as e:
        if e.code in (403, 429) and e.headers.get("X-RateLimit-Remaining") == "0":
            reset = int(e.headers.get("X-RateLimit-Reset") or 0)
            mins = max(1, round((reset - time.time()) / 60)) if reset else 60
            raise RuntimeError(f"GitHub's hourly download-check limit for your internet address is used up - "
                               f"try again in about {mins} minutes") from None
        if e.code in (401, 403, 404) and private:
            raise NoAccess(f"no access to {url.split('/repos/')[-1].split('/releases')[0]} (HTTP {e.code})") from None
        raise


def assets_manifest(comp):
    """manifest.json of the part's release: local folder (comp['assets_dir'], tests) or the GitHub release
    comp.get('tag', 'latest'). -> (manifest dict, {part name: url or local path})"""
    if comp.get("assets_dir"):
        d = Path(comp["assets_dir"])
        man = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
        return man, {pp["name"]: str(d / pp["name"]) for pp in man["parts"]}
    gp = gh_parts(comp["repo"])
    tag = comp.get("tag", "latest")
    priv = bool(comp.get("private"))
    # 1) plain release download links: work for any public repo without the GitHub API (no 60-an-hour limit)
    base = (f"https://github.com/{gp[0]}/{gp[1]}/releases/latest/download/" if tag == "latest"
            else f"https://github.com/{gp[0]}/{gp[1]}/releases/download/{tag}/")
    try:
        with gh_open(base + "manifest.json", {}, 30, False) as r:
            man = json.loads(r.read().decode())
        return man, {pp["name"]: base + urllib.parse.quote(pp["name"]) for pp in man["parts"]}
    except urllib.error.HTTPError as e:
        if e.code != 404 or not priv:
            raise
    # 2) private release: only through the API with a GitHub sign-in
    if not github_token():
        raise NoAccess(f"no access to {gp[0]}/{gp[1]} (not public, no GitHub sign-in)")
    api = (f"https://api.github.com/repos/{gp[0]}/{gp[1]}/releases/latest" if tag == "latest"
           else f"https://api.github.com/repos/{gp[0]}/{gp[1]}/releases/tags/{tag}")
    with gh_open(api, {"Accept": "application/vnd.github+json"}, 30, priv) as r:
        rel = json.loads(r.read().decode())
    # private repos: download through the API asset URL (works with the token); public: the browser URL
    urls = {a["name"]: (("api:" + a["url"]) if priv else a["browser_download_url"]) for a in rel.get("assets", [])}
    if "manifest.json" not in urls:
        raise RuntimeError(f"release {rel.get('tag_name')} has no manifest.json")
    with _open_asset(urls["manifest.json"]) as r:
        man = json.loads(r.read().decode())
    missing = [pp["name"] for pp in man["parts"] if pp["name"] not in urls]
    if missing:
        raise RuntimeError("release is missing parts: " + ", ".join(missing))
    return man, urls


def _open_asset(url, extra=None):
    if url.startswith("api:"):
        return gh_open(url[4:], {"Accept": "application/octet-stream", **(extra or {})}, 60, True)
    return gh_open(url, extra or {}, 60, False)


def _get_part(src, dst, size, got_cb):
    """one part with resume (HTTP Range on a .partial file) and retries; local paths are copied (tests)."""
    tmp = dst.with_suffix(dst.suffix + ".partial")
    for attempt in range(1, RETRIES + 1):
        try:
            if not str(src).startswith(("http", "api:")):
                shutil.copyfile(src, tmp)
                got_cb(dst.name, tmp.stat().st_size)
            else:
                have = tmp.stat().st_size if tmp.exists() else 0
                if size and have > size:              # left over from another build: start again
                    tmp.unlink()
                    have = 0
                if size and have == size:             # already complete (an earlier try stopped after the last byte)
                    got_cb(dst.name, have)
                else:
                    hdr = {"Range": f"bytes={have}-"} if have else {}
                    try:
                        r = _open_asset(src, hdr)
                    except urllib.error.HTTPError as e:
                        if e.code == 416:             # nothing left to send from that byte
                            m = re.search(r"/(\d+)", e.headers.get("Content-Range") or "")
                            if m and int(m.group(1)) == have and (not size or have == size):
                                got_cb(dst.name, have)    # the .partial already holds the whole file
                                os.replace(tmp, dst)
                                return
                            try:
                                tmp.unlink(missing_ok=True)
                            except OSError:
                                raise RuntimeError(f"{tmp.name} is in use (another installer window, or a virus "
                                                   f"scanner) - close the other window and try again") from None
                            raise RuntimeError("could not resume - the part starts again") from None
                        raise
                    with r:
                        mode = "ab" if have and r.status == 206 else "wb"
                        have = have if mode == "ab" else 0
                        with open(tmp, mode) as f:
                            while True:
                                b = r.read(1 << 20)
                                if not b:
                                    break
                                f.write(b)
                                have += len(b)
                                got_cb(dst.name, have)
            if size and tmp.stat().st_size != size:
                if tmp.stat().st_size > size:
                    tmp.unlink()
                raise RuntimeError(f"size {tmp.stat().st_size if tmp.exists() else 0} != {size}")
            os.replace(tmp, dst)
            return
        except Exception as e:  # noqa: BLE001
            log(f"{dst.name}: attempt {attempt} failed ({str(e)[:120]})" + (", retrying" if attempt < RETRIES else ""))
            if attempt == RETRIES:
                raise
            time.sleep(2 * attempt)


def fetch_assets(comp, progress=lambda m, p=None: None):
    """download every part of the release (PARALLEL at once, resume + retry), verify sha256, unpack all parts into
    one folder -> (folder holding mod/<name>, version tag). One progress bar: download 0-85 %, unpack 85-97 %."""
    from concurrent.futures import ThreadPoolExecutor
    man, urls = assets_manifest(comp)
    cache = HOME / "assets" / comp["id"]
    cache.mkdir(parents=True, exist_ok=True)
    total = sum(pp["bytes"] for pp in man["parts"]) or 1
    got, lock = {}, threading.Lock()
    todo = []
    for pp in man["parts"]:
        f = cache / pp["name"]
        if f.exists() and f.stat().st_size == pp["bytes"] and sha_file(f) == pp["sha256"]:
            got[pp["name"]] = pp["bytes"]            # already here from an earlier run
        else:
            todo.append(pp)
    log(f"{comp['name']} {man['version']}: {len(man['parts'])} parts, {total / 1e9:.2f} GB"
        + (f", {len(man['parts']) - len(todo)} already downloaded" if len(todo) < len(man['parts']) else ""))

    def got_cb(name, n):
        with lock:
            got[name] = n
            done = sum(got.values())
        progress(f"{comp['name']}: downloading {done / 1e9:.2f} of {total / 1e9:.2f} GB "
                 f"({len(man['parts'])} parts, {PARALLEL} at a time)", 85 * done / total)

    with ThreadPoolExecutor(max_workers=PARALLEL) as ex:
        futs = [ex.submit(_get_part, urls[pp["name"]], cache / pp["name"], pp["bytes"], got_cb) for pp in todo]
        for fu in futs:
            fu.result()
    for pp in man["parts"]:
        if sha_file(cache / pp["name"]) != pp["sha256"]:
            (cache / pp["name"]).unlink()
            raise RuntimeError(f"{pp['name']}: checksum mismatch - deleted, press Install / Update again")
    log(f"{comp['name']}: all parts verified")
    out = lp(HOME / "repos" / comp["id"])
    if out.exists():
        shutil.rmtree(out)
    (out / "mod").mkdir(parents=True)
    for i, pp in enumerate(man["parts"], 1):
        progress(f"{comp['name']}: unpacking part {i} of {len(man['parts'])}", 85 + 12 * (i - 1) / len(man["parts"]))
        with zipfile.ZipFile(cache / pp["name"]) as z:     # in manifest order: a delta part overwrites
            z.extractall(out / "mod")
    for r in man.get("remove", []):                   # delta release: files deleted since the earlier parts
        f = out / "mod" / man["folder"] / r
        if f.is_file():
            f.unlink()
    if man.get("install_as") and man["install_as"] != man["folder"]:   # delta release: earlier parts + changed files
        os.replace(out / "mod" / man["folder"], out / "mod" / man["install_as"])
    for o, n in FOLDER_RENAMES.items():               # a release built before the folder rename
        if (out / "mod" / o).is_dir() and not (out / "mod" / n).exists():
            os.replace(out / "mod" / o, out / "mod" / n)
    (out / ".jh_label").write_text(man.get("label", ""), encoding="utf-8")   # the update's name for the launcher
    return out, man["version"]


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def remote_version(comp):
    """release tag for asset parts (update check)"""
    try:
        return assets_manifest(comp)[0]["version"]
    except Exception as e:  # noqa: BLE001
        log(f"update check {comp['id']}: {str(e)[:160]}")
        return None


class Installer:
    def __init__(self, components, game):
        self.components = components
        self.game = Path(game) if game else None
        if self.game and (self.game / "MODS").is_dir():
            migrate_folder_names(self.game)
        self.state = load_json(STATE, {})

    @property
    def mods(self):
        return self.game / "MODS"

    def status(self, comp, head=None):
        st = self.state.get(comp["id"])
        if comp.get("waiting"):
            return "Waiting - not released yet"
        if not st:
            if self.unrecorded(comp):         # in MODS but put there outside this launcher: version unknown
                return "Installed - Update avail" if head else "Installed"
            return "Not installed"
        if [n for n in st.get("folders", []) if not (self.mods / n).exists()]:
            return "Not installed (folder removed)"
        if head and st.get("commit") not in (head, "zip"):
            return "Installed - Update avail"
        return "Installed"

    def unrecorded(self, comp):
        """a part with no install record whose folders are in MODS (unzipped by hand, the 8th's own installer, or the
        Jungle Hawks launcher): it counts as installed at an unknown version, so the update check offers the update."""
        if not self.game or self.state.get(comp["id"]):
            return False
        return bool(comp.get("folders")) and all((self.mods / n).is_dir() for n in comp["folders"])

    def install(self, comp, progress=lambda m, p=None: None):
        if comp.get("waiting"):
            raise RuntimeError("this part is not released yet")
        ensure_mods(self.game)
        src, commit = (fetch_assets if comp.get("source") == "release_assets" else fetch)(comp, progress)
        migrate_folder_names(self.game)
        folders = copy_mod(src, self.mods, progress) if (src / "mod").exists() else []
        for o, n in FOLDER_RENAMES.items():          # old-name copy left beside the new one (renamed while IL-2 ran)
            if n in folders and (self.mods / o).is_dir() and not jsgme_enabled(self.mods, o):
                log(f"{comp['name']}: removing the old-name copy MODS\\{o} (now {n})")
                shutil.rmtree(lp(self.mods / o), ignore_errors=True)
        self.state[comp["id"]] = {"commit": commit, "folders": folders, "installed": time.strftime("%Y-%m-%d %H:%M"),
                                  "repo": comp["repo"], "branch": comp.get("branch", "release"), "path": str(src)}
        lab = Path(src) / ".jh_label"
        if lab.is_file() and lab.read_text(encoding="utf-8").strip():
            self.state[comp["id"]]["label"] = lab.read_text(encoding="utf-8").strip()
        save_state(self.state)
        log(f"{comp['name']}: installed {commit[:10]} -> {', '.join(folders) or 'tool folder'}")
        progress(f"{comp['name']}: done", 100)
        return folders

    def installed_folders(self, comp):
        """the MODS folders of this one part: its install record, else (put in MODS by hand) the folders it ships"""
        st = self.state.get(comp["id"]) or {}
        names = st.get("folders") or comp.get("folders", [])
        return [n for n in names if n and (self.mods / n).is_dir()]

    def uninstall(self, comp, progress=lambda m, p=None: None):
        """remove this one part: its folders in MODS, its download cache and its install record. Other parts stay,
        ticked or not. Refused while IL-2 runs or while one of its folders is enabled in JSGME (the game files would
        stay modded with no mod folder to restore them from)."""
        import jsgme
        if il2_running():
            raise RuntimeError("close IL-2 first")
        names = self.installed_folders(comp)
        on = [n for n in names if jsgme.is_enabled(self.game, n)]
        if on:
            raise RuntimeError(f'"{on[0]}" is mounted (enabled in JSGME) - press Unload on the Play page '
                               "or disable it in JSGME, then Uninstall again")
        for n in names:
            progress(f"{comp['name']}: removing {n}", None)
            log(f"uninstall {comp['name']}: deleting MODS\\{n}")
            shutil.rmtree(lp(self.mods / n))
            tmp = self.mods / (n + ".jhinst_tmp")
            if tmp.exists():
                shutil.rmtree(lp(tmp), ignore_errors=True)
        for d in (HOME / "repos" / comp["id"], HOME / "assets" / comp["id"]):
            if d.exists():
                log(f"uninstall {comp['name']}: deleting download cache {d}")
                shutil.rmtree(lp(d), ignore_errors=True)
        self.state = load_json(STATE, {})
        self.state.pop(comp["id"], None)
        save_state(self.state)
        log(f"{comp['name']}: uninstalled ({', '.join(names) or 'no folder in MODS'})")
        return names


# ------------------------------------------------------------------ launcher self-update (on every start)
# the files players run come from the "launcher" branch of The 8th Airforce repo (VERSION, CHANGELOG.md, the .py files)
SELF_REPO = ("tomc5651508-oss", "The-8th-Airforce")
SELF_BRANCH = "launcher"


def _vtuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", v or "0"))


def remote_installer_version():
    """VERSION on the release branch when it is newer than this installer, else None (offline = None)"""
    if os.environ.get("JH_NO_SELF_UPDATE") or (HERE / ".git").exists():
        return None
    o, r = SELF_REPO
    try:
        with gh_open(f"https://github.com/{o}/{r}/raw/{SELF_BRANCH}/VERSION", timeout=15) as f:
            remote = f.read().decode().strip()
    except Exception as e:  # noqa: BLE001
        log(f"installer update check: {str(e)[:160]}")
        return None
    return remote if _vtuple(remote) > _vtuple(VERSION) else None


def jh_version_name(man):
    """the player-facing name of an update: "The 8th Airforce 1.6.19" from a label, else "The 8th Airforce" (a branch
    update is named by its commit, which means nothing to a player)"""
    lab = (man or {}).get("label", "")
    m = re.search(r"The 8th Airforce v?\d+(?:\.\d+)+", lab)
    if m:
        return m.group(0)
    v = (man or {}).get("version", "") or ""
    return "The 8th Airforce" + (f" {v}" if v and not re.fullmatch(r"[0-9a-f]{7,40}", v) else "")


def mod_changelog(text):
    """the MOD part of CHANGELOG.md (The 8th Airforce releases, newest first), without the launcher's own entries"""
    lines = re.split(r"\r\n|\n|\r", text or "")
    try:
        start = next(i for i, l in enumerate(lines) if l.strip() == "MOD") + 1
    except StopIteration:
        return (text or "").strip()
    end = next((i for i in range(start, len(lines)) if lines[i].strip() == "INSTALLER / LAUNCHER"), len(lines))
    out = []
    for l in lines[start:end]:                    # wrapped entry lines ("  more text") join their bullet
        if l.startswith("  ") and l.strip() and out and out[-1].strip():
            out[-1] = out[-1].rstrip() + " " + l.strip()
        else:
            out.append(l.rstrip())
    return "\n".join(out).strip()


def latest_changelog():
    """CHANGELOG.md from the release branch (mod patches can go live without a new installer), else this folder's copy"""
    o, r = SELF_REPO
    try:
        with gh_open(f"https://github.com/{o}/{r}/raw/{SELF_BRANCH}/CHANGELOG.md", timeout=15) as f:
            return f.read().decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        log(f"changelog: {str(e)[:160]}")
    p = HERE / "CHANGELOG.md"
    return p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""


def self_update(remote=None, progress=lambda done, total: None):
    """download the release branch, copy its files over this folder -> True. Any problem = log it, keep this version.
    Skipped in a git checkout (developer copy) or with JH_NO_SELF_UPDATE set."""
    remote = remote or remote_installer_version()
    if not remote:
        return False
    o, r = SELF_REPO
    log(f"installer update: {VERSION} -> {remote}, downloading")
    tmp = Path(tempfile.mkdtemp(prefix="jhinst_self_"))
    try:
        zp = tmp / "self.zip"
        with gh_open(f"https://github.com/{o}/{r}/archive/refs/heads/{SELF_BRANCH}.zip", timeout=60) as f, \
                open(zp, "wb") as out:
            total, done = int(f.headers.get("Content-Length") or 0), 0
            while True:
                b = f.read(1 << 18)
                if not b:
                    break
                out.write(b)
                done += len(b)
                progress(done, total)
        with zipfile.ZipFile(zp) as z:
            z.extractall(tmp / "x")
        inner = next((tmp / "x").iterdir())
        if not (inner / "jh_installer.pyw").exists() or (inner / "VERSION").read_text().strip() != remote:
            raise RuntimeError("download does not look like the installer")
        for src in inner.rglob("*"):
            if src.is_file():
                dst = HERE / src.relative_to(inner)
                dst.parent.mkdir(parents=True, exist_ok=True)
                part = dst.with_name(dst.name + ".jhnew")
                shutil.copyfile(src, part)
                os.replace(part, dst)
        log(f"installer updated to {remote} - restarting")
        return True
    except Exception as e:  # noqa: BLE001
        log(f"installer update failed, keeping {VERSION}: {str(e)[:160]}")
        return False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------ the other launcher (Jungle Hawks)
# Pingu 15 Dec 2026: each launcher links the other one, the way SRS is handled - a row with a link, its state and a
# button that downloads that launcher and starts it. The Jungle Hawks launcher updates itself when it starts.
def other_launcher():
    cfg = load_json(HERE / "components.json", {})
    return cfg.get("other_launcher") or {}


def desktop_dir():
    return Path(os.environ.get("USERPROFILE", Path.home())) / "Desktop"


def other_launcher_found(o=None):
    """("shortcut" | "copy", path) of the other launcher on this PC, or (None, None): its desktop shortcut (made by
    that launcher's Desktop shortcut button), else the copy this launcher downloaded"""
    o = o or other_launcher()
    if not o:
        return None, None
    lnk = desktop_dir() / f"{o.get('shortcut', '')}.lnk"
    if o.get("shortcut") and lnk.is_file():
        return "shortcut", lnk
    entry = HOME / "other" / o.get("folder", "launcher") / o.get("entry", "jh_installer.pyw")
    if entry.is_file():
        return "copy", entry
    return None, None


def other_launcher_version(o=None):
    o = o or other_launcher()
    v = HOME / "other" / o.get("folder", "launcher") / "VERSION"
    return v.read_text(encoding="utf-8").strip() if v.is_file() else ""


def get_other_launcher(progress=lambda m, p=None: None, o=None):
    """download the other launcher's branch zip (the same files its own self-update uses) into
    <launcher home>\\other\\<folder>, replacing an older copy -> path of its entry .pyw"""
    o = o or other_launcher()
    owner, repo = o["repo"]
    br = o.get("branch", "release")
    tmp = Path(tempfile.mkdtemp(prefix="m8_other_"))
    try:
        zp = tmp / "launcher.zip"
        http_get(f"https://github.com/{owner}/{repo}/archive/refs/heads/{br}.zip", zp, progress, o.get("name", repo))
        with zipfile.ZipFile(zp) as z:
            z.extractall(tmp / "x")
        inner = next((tmp / "x").iterdir())
        if not (inner / o.get("entry", "jh_installer.pyw")).is_file() or not (inner / "VERSION").is_file():
            raise RuntimeError("the download does not look like the launcher - try again later")
        dst = HOME / "other" / o.get("folder", "launcher")
        if dst.exists():
            shutil.rmtree(dst)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(inner), dst)
        log(f"{o.get('name', repo)} {(dst / 'VERSION').read_text().strip()} downloaded to {dst}")
        return dst / o.get("entry", "jh_installer.pyw")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def start_other_launcher(o=None):
    kind, p = other_launcher_found(o)
    if not kind:
        raise RuntimeError("not on this PC yet - press Get")
    if kind == "shortcut":
        os.startfile(str(p))
    else:
        subprocess.Popen([_gui_python(), str(p)], cwd=str(p.parent))
    log(f"started {p}")
    return p


def _console_python():
    """python.exe beside the pythonw.exe that started us (a console window needs the console Python)"""
    p = Path(sys.executable)
    c_ = p.with_name("python.exe")
    return str(c_ if c_.exists() else p)


def _gui_python():
    p = Path(sys.executable)
    w = p.with_name("pythonw.exe")
    return str(w if w.exists() else p)


def update_console(remote):
    """the small update window (like the Plotting Table's setup): banner, one bar line, then the launcher starts again"""
    if os.name == "nt":
        os.system("")                                # ANSI colours in the Windows console
        os.system(f"title Pingus 8th AF - Launcher update {remote}")
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    blue, beige, grey, green, red, reset = ("\x1b[38;5;28m", "\x1b[38;5;223m", "\x1b[38;5;250m", "\x1b[38;5;71m",
                                            "\x1b[38;5;167m", "\x1b[0m")
    print()
    print(f"  {blue}+{'-' * 58}+{reset}")
    print(f"  {blue}|{reset}{beige}{'P i n g u s   8 t h   A F':^58}{reset}{blue}|{reset}")
    print(f"  {blue}|{reset}{grey}{'Launcher update  ' + VERSION + '  ->  ' + remote:^58}{reset}{blue}|{reset}")
    print(f"  {blue}+{'-' * 58}+{reset}")
    print()
    cells, last = 28, [""]

    def bar(done, total):
        share = min(1.0, done / total) if total else min(0.95, done / 50e6)   # GitHub sends no size for branch zips
        full = int(round(cells * share))
        line = (f"  {blue}[{beige}{chr(9608) * full}{blue}{chr(9617) * (cells - full)}]{reset} {int(share * 100):3d}%  "
                f"{grey}downloading {done / 1e6:.1f} MB" + (f" of {total / 1e6:.1f} MB" if total else "") + reset)
        if line != last[0]:
            sys.stdout.write("\r" + line + "   ")
            sys.stdout.flush()
            last[0] = line
    bar(0, 0)
    ok = self_update(remote, bar)
    if ok:
        bar(1, 1)
        print(f"\n\n  {green}{chr(10003)}{reset} Launcher updated to {remote}. Starting Pingus 8th AF - Launcher...")
    else:
        print(f"\n\n  {red}x{reset} The update didn't go through (see installer.log). Starting {VERSION} as it is...")
    subprocess.Popen([_gui_python(), str(HERE / "jh_installer.pyw"), "--no-self-update"], cwd=str(HERE))
    time.sleep(2.5 if ok else 6)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        import selftest
        sys.exit(selftest.main())
    if "--update-console" in sys.argv:
        update_console(sys.argv[sys.argv.index("--update-console") + 1])
        sys.exit(0)
    if "--no-self-update" not in sys.argv:
        new_ver = remote_installer_version()
        if new_ver:                                  # show the update in its own small console window, then restart
            subprocess.Popen([_console_python(), str(HERE / "jh_installer.pyw"), "--update-console", new_ver],
                             cwd=str(HERE), creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
            sys.exit(0)
    import ui
    ui.run()
