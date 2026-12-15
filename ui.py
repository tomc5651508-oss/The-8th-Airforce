r"""Pingus 8th AF - Launcher - the window. A fork of Pingu's Jungle Hawks launcher (same layout: folder tabs top-left,
controls on the left, picture on the right) with The 8th Airforce's loading-screen photos, logo and Pingu's USAAF
officer's cap from his campaign manager. Standard library only (tkinter)."""
import os
import queue
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog
from tkinter import messagebox

import gamesettings as GS
import jh_installer as J

GREEN, GREEN_HI, INK, DIM, FAINT = "#3fae5a", "#55c871", "#f2f5ef", "#b9c6bc", "#7e8f83"
DARK, PANEL, LINE, WARN = "#0a140f", "#12201a", "#29402f", "#e6b45c"
PEN, PEN_RED, PEN_GREEN, PAPER, CHALK = "#24180c", "#8a1c10", "#2f5a22", "#eadfc4", "#f3ece0"
PEN_ORANGE = "#c0600c"          # "Ready" while an update for the installed 8th is waiting
F_H1 = ("Segoe UI Semibold", 22)
F_H2 = ("Segoe UI Semibold", 13)
F_TXT = ("Segoe UI", 10)
F_SMALL = ("Segoe UI", 9)
F_BIG = ("Segoe UI Light", 34)
F_MONO = ("Consolas", 9)
F_HAND = ("Segoe Print", 10, "bold")      # the hand-written journal lines
F_HAND_S = ("Segoe Print", 8)
F_TYPE = ("Courier New", 10, "bold")      # typewritten list lines
F_TYPE_S = ("Courier New", 8)
F_BTN = ("Georgia", 12, "bold")
SERIF = "Georgia"           # PWCG GUI font = bold Serif


def rrect(c, x1, y1, x2, y2, r, **kw):
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r,
           x1, y1 + r, x1, y1]
    return c.create_polygon(pts, smooth=True, **kw)


class Button:
    """canvas pill button with hover (pop-out windows)"""
    def __init__(self, c, x, y, w, h, text, cmd, primary=True, font=F_H2):
        self.c, self.cmd, self.primary, self.enabled = c, cmd, primary, True
        fill, out = (GREEN, GREEN) if primary else ("", DIM)
        self.bg = rrect(c, x, y, x + w, y + h, h // 2, fill=fill, outline=out, width=1 if not primary else 0)
        self.tx = c.create_text(x + w / 2, y + h / 2, text=text, fill=INK, font=font)
        for item in (self.bg, self.tx):
            c.tag_bind(item, "<Enter>", lambda e: self.hover(True))
            c.tag_bind(item, "<Leave>", lambda e: self.hover(False))
            c.tag_bind(item, "<Button-1>", lambda e: self.enabled and self.cmd())

    def hover(self, on):
        if not self.enabled:
            return
        self.c.config(cursor="hand2" if on else "")
        if self.primary:
            self.c.itemconfig(self.bg, fill=GREEN_HI if on else GREEN)
        else:
            self.c.itemconfig(self.bg, fill="#1c3024" if on else "")

    def enable(self, on):
        self.enabled = on
        self.c.itemconfig(self.bg, fill=(GREEN if on else "#2a3a2f") if self.primary else "")
        self.c.itemconfig(self.tx, fill=INK if on else FAINT)


class PwcgButton:
    """the PWCG campaign-pack button (TranslucentButton.png) with hand-written label"""
    def __init__(self, c, img, x, y, text, cmd, ink=PEN, font=F_BTN):
        self.c, self.cmd, self.ink, self.enabled = c, cmd, ink, True
        self.bg = c.create_image(x, y, image=img, anchor="nw")
        self.tx = c.create_text(x + img.width() / 2, y + img.height() / 2, text=text, fill=ink, font=font)
        for item in (self.bg, self.tx):
            c.tag_bind(item, "<Enter>", lambda e: self.enabled and (c.config(cursor="hand2"),
                                                                     c.itemconfig(self.tx, fill=PEN_RED)))
            c.tag_bind(item, "<Leave>", lambda e: (c.config(cursor=""), c.itemconfig(self.tx, fill=self._ink())))
            c.tag_bind(item, "<Button-1>", lambda e: self.enabled and self.cmd())

    def _ink(self):
        return self.ink if self.enabled else "#8c8070"

    def enable(self, on):
        self.enabled = on
        self.c.itemconfig(self.tx, fill=self._ink())

    def items(self):
        return self.bg, self.tx


class PlateButton:
    """the main actions on the black plate of the JH menu logo (copper rim), chalk-white lettering, glow on hover"""
    def __init__(self, c, img, img_hover, x, y, text, cmd, font):
        self.c, self.cmd, self.enabled, self.x, self.y = c, cmd, True, x, y
        self.img, self.img_h = img, img_hover
        self.bg = c.create_image(x, y, image=img, anchor="nw")
        self.tx = c.create_text(x + img.width() / 2, y + img.height() / 2, text=text, fill=CHALK, font=font)
        for item in (self.bg, self.tx):
            c.tag_bind(item, "<Enter>", lambda e: self.hover(True))
            c.tag_bind(item, "<Leave>", lambda e: self.hover(False))
            c.tag_bind(item, "<Button-1>", lambda e: self.enabled and self.cmd())

    def hover(self, on):
        if not self.enabled:
            return
        self.c.config(cursor="hand2" if on else "")
        self.c.itemconfig(self.bg, image=self.img_h if on else self.img)
        self.c.coords(self.bg, self.x - (8 if on else 0), self.y - (8 if on else 0))
        self.c.itemconfig(self.tx, fill="#ffb060" if on else CHALK)

    def enable(self, on):
        self.enabled = on
        self.c.itemconfig(self.tx, fill=CHALK if on else "#6e655a")

    def items(self):
        return self.bg, self.tx


class Bar:
    """rounded progress bar on a canvas"""
    def __init__(self, c, x, y, w, h=10):
        self.c, self.x, self.y, self.w, self.h = c, x, y, w, h
        rrect(c, x, y, x + w, y + h, h // 2, fill="#25352b", outline="")
        self.fill = rrect(c, x, y, x + h, y + h, h // 2, fill=GREEN, outline="")
        self.set(0)

    def set(self, pct):
        pct = max(0.0, min(100.0, pct))
        x2 = self.x + max(self.h, self.w * pct / 100)
        self.c.delete(self.fill)
        self.fill = rrect(self.c, self.x, self.y, x2, self.y + self.h, self.h // 2, fill=GREEN, outline="")


def art(name):
    p = J.HERE / "art" / name
    return tk.PhotoImage(file=str(p)) if p.exists() else None


def borderless(root):
    """no Windows title bar; keep the taskbar button (WS_EX_APPWINDOW) so the window can be minimised and found"""
    root.overrideredirect(True)
    if os.name != "nt":
        return
    import ctypes
    root.update_idletasks()
    hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
    GWL_EXSTYLE, WS_EX_APPWINDOW, WS_EX_TOOLWINDOW = -20, 0x40000, 0x80
    st = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, (st & ~WS_EX_TOOLWINDOW) | WS_EX_APPWINDOW)
    root.withdraw()
    root.after(10, root.deiconify)


def minimise(root):
    if os.name == "nt":
        import ctypes
        ctypes.windll.user32.ShowWindow(ctypes.windll.user32.GetParent(root.winfo_id()), 6)   # SW_MINIMIZE
    else:
        root.iconify()


class Music:
    """menu music on a loop through Windows MCI (mp3/wav; MCI can't play ogg). Plays every art\\music\\*.mp3 / *.wav
    in name order, one after the other, then starts again; falls back to art\\menu_music.mp3/.wav. Nothing plays when
    there is no file."""
    def __init__(self, folder, schedule=None):
        folder = Path(folder)
        self.tracks = sorted(p for p in (folder / "music").glob("*") if p.suffix.lower() in (".mp3", ".wav")) \
            if (folder / "music").is_dir() else []
        if not self.tracks:
            self.tracks = [p for p in (folder / "menu_music.mp3", folder / "menu_music.wav") if p.exists()][:1]
        self.i, self.open, self.playing, self.schedule, self.gen = 0, False, False, schedule, 0

    @property
    def path(self):                              # kept for callers that test music.path.exists()
        return self.tracks[self.i] if self.tracks else Path("__no_music__")

    def name(self):
        return self.path.stem if self.tracks else ""

    def _mci(self, cmd, want=False):
        if os.name != "nt":
            return (1, "") if want else 1
        import ctypes
        if want:
            buf = ctypes.create_unicode_buffer(64)
            r = ctypes.windll.winmm.mciSendStringW(cmd, buf, 64, 0)
            return r, buf.value
        return ctypes.windll.winmm.mciSendStringW(cmd, None, 0, 0)

    def play(self):
        if self.playing or not self.tracks:
            return
        if not self.open:
            self.open = self._mci(f'open "{self.path}" type mpegvideo alias jhmusic') == 0
        if self.open and self._mci("play jhmusic from 0" if len(self.tracks) > 1 else "play jhmusic from 0 repeat") == 0:
            self.playing = True
            if len(self.tracks) > 1 and self.schedule:
                self.gen += 1                    # one watcher per play(): older ones see a stale gen and stop
                g = self.gen
                self.schedule(1500, lambda: self._watch(g))

    def _watch(self, g):
        """next track when this one has ended"""
        if not self.playing or g != self.gen:
            return
        r, mode = self._mci("status jhmusic mode", want=True)
        if r == 0 and mode.strip().lower() == "stopped":
            self.next()
        elif self.schedule:
            self.schedule(1500, lambda: self._watch(g))

    def next(self):
        if not self.tracks:
            return
        was = self.playing or not self.open
        self.close()
        self.i = (self.i + 1) % len(self.tracks)
        if was:
            self.play()

    def stop(self):
        if self.open:
            self._mci("stop jhmusic")
        self.playing = False

    def close(self):
        if self.open:
            self._mci("close jhmusic")
        self.open = self.playing = False


MOD_CARDS = ("jh", "impactfx", "bbai", "sound")   # "More from Pingu" cards (art\\poster_<key>.png + _big.png);
# a click opens the installer: Impact FX is on this launcher's Install page, the others install from the Jungle Hawks
# launcher (Pingu 15 Dec 2026)
DONATE_ANGLES = (-9, 9, -6, 6, -3, 3)        # rattle frames art\\donate_r<angle>.png


def short(p, n=44):
    p = str(p)
    return p if len(p) <= n else "..." + p[-(n - 3):]


def run():
    cfg = J.load_json(J.HERE / "components.json", {})
    comps = cfg.get("components", [])
    saved = J.load_json(J.STATE, {})
    if os.name == "nt":                          # own taskbar identity: without it Windows groups the window under
        try:                                     # pythonw.exe and shows the Python icon (Pingu 15 Dec 2026)
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Pingu.8thAF.Launcher")
        except Exception as e:  # noqa: BLE001
            J.log(f"taskbar id: {e}")
    root = tk.Tk()
    root.title(J.APP_NAME)
    root.resizable(False, False)
    W, H = 1000, 640
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    if "--shot" in sys.argv and J.il2_running():
        sys.exit("IL-2 is running - screenshots wait until the game is closed (the window would open over it)")
    root.geometry(f"{W}x{H}+{(sw - W) // 2}+{max(0, (sh - H) // 2 - 30)}")
    ico = J.HERE / "art" / "m8_launch.ico"
    if ico.exists():
        try:
            root.iconbitmap(default=str(ico))    # default= also covers the launch window and dialogs
        except tk.TclError:
            pass
    c = tk.Canvas(root, width=W, height=H, highlightthickness=0, bg="#2a1a10")
    c.pack()
    imgs = {k: art(f"desk_{k}.png") for k in ("play", "install", "settings")}
    imgs["gamesettings"] = imgs["settings"]     # Game Settings is written on the plain settings sheet
    imgs["plugins"] = art("desk_plugins.png") or imgs["settings"]
    imgs.update({k: art(f"{k}.png") for k in ("b_big", "b_mid", "b_small", "b_tiny", "b_foot", "plate_big", "plate_big_hover", "poster_support",
                                                "poster_support_hover")})
    for k in MOD_CARDS:                          # mod cards, normal + mouse-over size
        imgs.update({f"poster_{k}": art(f"poster_{k}.png"), f"poster_{k}_big": art(f"poster_{k}_big.png")})
    imgs.update({k: art(f"{k}.png") for k in ("donate", "donate_hover")})
    imgs.update({f"donate_r{a:+d}": art(f"donate_r{a:+d}.png") for a in DONATE_ANGLES})
    music = Music(J.HERE / "art", schedule=lambda ms, f: root.after(ms, f))
    if not saved.get("_muted") and "--shot" not in sys.argv:
        music.play()
    bg = c.create_image(0, 0, image=imgs["play"], anchor="nw")
    if "--framed" not in sys.argv:
        borderless(root)
    game = tk.StringVar(value=str(J.find_game() or saved.get("_game", "")))
    # Tk is only touched from the main thread: worker threads read the game folder from a plain copy and hand UI work
    # to later(), which the main loop runs (a Tk call from a worker thread corrupts Tcl memory: "Tcl_Panic" crash)
    _game_v = {"v": game.get()}
    game.trace_add("write", lambda *a: _game_v.__setitem__("v", game.get()))
    _todo = queue.Queue()

    def gval():
        return _game_v["v"]

    def later(fn):
        _todo.put(fn)
    _tcl_seen = set()

    def pump():
        try:
            while True:
                fn = _todo.get_nowait()
                try:
                    fn()
                except tk.TclError as e:          # its window was closed meanwhile: log each kind once
                    k = str(e)[:120]
                    if k not in _tcl_seen:
                        _tcl_seen.add(k)
                        J.log(f"ui: {k} (further ones not logged)")
        except queue.Empty:
            pass
        root.after(50, pump)
    root.after(50, pump)
    heads, sel = {}, {c_["id"]: True for c_ in comps if c_.get("group") == "base"}   # The 8th Airforce starts selected
    view = {"tab": "play"}
    playing = {"on": False, "quit": False}
    srs = {"on": False}                                # SRS client running (checked every 5 s)

    def srs_watch():
        while True:
            try:
                now = J.srs_running()
            except Exception:  # noqa: BLE001
                now = False
            if now != srs["on"]:
                srs["on"] = now
                later(lambda: view["tab"] == "play" and not playing["on"] and show("play"))
            time.sleep(5)
    threading.Thread(target=srs_watch, daemon=True).start()

    # folder tabs on the top edge of the paper sheet
    TABS = (("play", "Play"), ("install", "Install"), ("settings", "Settings"), ("plugins", "Game Modifiers"))   # Pingu 15 Dec 2026: tab = Game Modifiers, page header = Plugins
    tabx, x_ = {}, 34
    for key, label in TABS:
        imgs[f"t_{key}_on"] = art(f"ftab_{key}_on.png") or art("ftab_settings_on.png")      # Plugins borrows the
        imgs[f"t_{key}_off"] = art(f"ftab_{key}_off.png") or art("ftab_settings_off.png")   # blank Settings tab
        w_ = imgs[f"t_{key}_on"].width()
        c.create_image(x_, 24, image=imgs[f"t_{key}_off"], anchor="nw", tags=(f"tab_{key}", f"tabimg_{key}"))
        c.create_text(x_ + w_ / 2, 44, text=label, font=(SERIF, 14 if len(label) < 10 else 12, "bold"), fill=PEN,
                      tags=(f"tab_{key}", f"tablab_{key}"))
        c.tag_bind(f"tab_{key}", "<Button-1>", lambda e, v=key: show(v))
        c.tag_bind(f"tab_{key}", "<Enter>", lambda e: c.config(cursor="hand2"))
        c.tag_bind(f"tab_{key}", "<Leave>", lambda e: c.config(cursor=""))
        tabx[key] = x_
        x_ += w_ + 4
    # Game Settings: the leather binder's tab hanging from the bottom edge, centred (Pingu 15 Dec 2026: where the
    # Jungle Hawks launcher has Aircraft Info)
    imgs["bt_on"], imgs["bt_off"] = art("btab_on_bottom.png"), art("btab_off_bottom.png")
    BTW, BTH = imgs["bt_off"].width(), imgs["bt_off"].height()
    BTX, BTY = (W - BTW) // 2, H - BTH
    c.create_image(BTX, BTY + 4, image=imgs["bt_off"], anchor="nw", tags=("tab_gs", "tabimg_gs"))
    c.create_text(BTX + BTW / 2, BTY + BTH / 2 + 2, text="Game Settings", font=(SERIF, 13, "bold"), fill=CHALK,
                  tags=("tab_gs", "tablab_gs"))
    c.tag_bind("tab_gs", "<Button-1>", lambda e: show("gamesettings"))
    c.tag_bind("tab_gs", "<Enter>", lambda e: c.config(cursor="hand2"))
    c.tag_bind("tab_gs", "<Leave>", lambda e: c.config(cursor=""))
    # window buttons (no Windows title bar): minimise, close
    for k, (gx, glyph, fn) in enumerate(((W - 58, "\u2013", lambda: minimise(root)), (W - 22, "\u2715", lambda: close()))):
        c.create_rectangle(gx - 16, 0, gx + 16, 28, fill="", outline="", tags=(f"wb{k}",))
        c.create_text(gx, 14, text=glyph, font=("Segoe UI", 13, "bold"), fill=CHALK, tags=(f"wb{k}", f"wbt{k}"))
        c.tag_bind(f"wb{k}", "<Button-1>", lambda e, f=fn: f())
        c.tag_bind(f"wb{k}", "<Enter>", lambda e, k=k: (c.config(cursor="hand2"),
                                                       c.itemconfig(f"wbt{k}", fill="#ff5a3a" if k else "#ffffff")))
        c.tag_bind(f"wb{k}", "<Leave>", lambda e, k=k: (c.config(cursor=""), c.itemconfig(f"wbt{k}", fill=CHALK)))
    # drag the window by the top strip (anything up there that is not a tab or a window button)
    drag = {"x": 0, "y": 0, "on": False}

    def drag_start(e):
        hit = c.find_overlapping(e.x, e.y, e.x, e.y)
        tagged = {tg for i in hit for tg in c.gettags(i)}
        drag["on"] = e.y < 60 and not any(tg.startswith(("tab_", "wb", "ui")) for tg in tagged)
        drag["x"], drag["y"] = e.x_root - root.winfo_x(), e.y_root - root.winfo_y()

    def drag_move(e):
        if drag["on"]:
            root.geometry(f"+{e.x_root - drag['x']}+{e.y_root - drag['y']}")
    c.bind("<ButtonPress-1>", drag_start, add="+")
    c.bind("<B1-Motion>", drag_move, add="+")

    def close():
        if playing["on"]:          # IL-2 is running with launcher-mounted mods: restore first, then quit
            playing["quit"] = True
            minimise(root)
            return
        music.close()
        root.destroy()

    layer = {"items": [], "widgets": []}

    def clear():
        for i in layer["items"]:
            c.delete(i)
        for w_ in layer["widgets"]:
            w_.destroy()
        layer["items"], layer["widgets"] = [], []

    def add(i):
        layer["items"].append(i)
        return i

    def btn(img, x, y, text, cmd, size=13, ink=PEN):
        b = PwcgButton(c, imgs[img], x, y, text, cmd, ink, (SERIF, size, "bold"))
        for i in b.items():
            add(i)
        return b

    def plate_btn(x, y, text, cmd):
        b = PlateButton(c, imgs["plate_big"], imgs["plate_big_hover"], x, y, text, cmd, (SERIF, 17, "bold"))
        for i in b.items():
            add(i)
        return b

    def tick(x, y, on, text, cmd, ink=PEN, font=(SERIF, 12, "bold")):
        box = add(c.create_rectangle(x, y - 8, x + 16, y + 8, outline=ink, width=2))
        mark = add(c.create_text(x + 8, y - 1, text="\u2714" if on else "", font=("Segoe UI Symbol", 13, "bold"),
                                 fill=PEN_RED))
        lab = add(c.create_text(x + 26, y, anchor="w", font=font, fill=ink, text=text))
        for it in (box, mark, lab):
            c.tag_bind(it, "<Button-1>", lambda e: cmd())
            c.tag_bind(it, "<Enter>", lambda e: c.config(cursor="hand2"))
            c.tag_bind(it, "<Leave>", lambda e: c.config(cursor=""))

    def show(v):
        view["tab"] = v
        clear()
        c.itemconfig(bg, image=imgs[v])
        for key, _ in TABS:
            on = key == v
            c.itemconfig(f"tabimg_{key}", image=imgs[f"t_{key}_{'on' if on else 'off'}"])
            c.itemconfig(f"tablab_{key}", fill=PEN if on else "#3a2a18")
            c.coords(f"tabimg_{key}", tabx[key], 22 if on else 26)
        onb = v == "gamesettings"
        c.itemconfig("tabimg_gs", image=imgs["bt_on" if onb else "bt_off"])
        c.coords("tabimg_gs", BTX, BTY if onb else BTY + 4)
        c.tag_raise("tab_gs")
        {"play": draw_play, "install": draw_install, "settings": draw_settings, "plugins": draw_plugins,
         "gamesettings": draw_gamesettings}[v]()
        warbonds()

    def warbonds():
        """bottom right on every tab: the "More from Pingu" mod card (turns over every 5 s, arrows flip it by hand,
        much larger under the mouse, a click opens the installer), the small support card beside it (falls out and
        rattles the first time, then lies still) and, under them, MUTE AUDIO when there is music"""
        pv["gen"] += 1
        gen = pv["gen"]
        cx, by = W - 108, H - 58                 # mod card bottom centre (card 160x220: x 812-972, y 362-582)
        if view.get("poster_small"):             # minimised: just a SUPPORT PINGU button (+ opens the cards again)
            pv["item"] = None
            sp = btn("b_small", W - 208, H - 88, "SUPPORT PINGU", open_support, size=12)
            c.itemconfig(sp.tx, fill=PEN_RED)
            bx = add(c.create_rectangle(W - 230, H - 79, W - 212, H - 61, fill="#1a120a", outline=CHALK))
            pl = add(c.create_text(W - 221, H - 70, text="+", font=("Segoe UI", 11, "bold"), fill=CHALK))
            for it in (bx, pl):
                c.tag_bind(it, "<Button-1>", lambda e: (view.__setitem__("poster_small", False), show(view["tab"])))
                c.tag_bind(it, "<Enter>", lambda e: c.config(cursor="hand2"))
                c.tag_bind(it, "<Leave>", lambda e: c.config(cursor=""))
        else:
            donate_card(gen)
            arrows(cx, by)
            po = add(c.create_image(cx, by, image=imgs[f"poster_{poster_key()}"], anchor="s", tags=("ui_poster",)))
            pv["item"], pv["hover"], pv["flip"] = po, False, False
            top = by - imgs[f"poster_{poster_key()}"].height()   # small minimise box on the card's top-right corner
            mx = cx + 80 - 12
            box = add(c.create_rectangle(mx - 9, top + 3, mx + 9, top + 21, fill="#1a120a", outline=CHALK,
                                         tags=("ui_pmin",)))
            mn = add(c.create_text(mx, top + 11, text="–", font=("Segoe UI", 10, "bold"), fill=CHALK,
                                   tags=("ui_pmin",)))
            for it in (box, mn):
                c.tag_bind(it, "<Button-1>", lambda e: (view.__setitem__("poster_small", True), show(view["tab"])))
                c.tag_bind(it, "<Enter>", lambda e: c.config(cursor="hand2"))
                c.tag_bind(it, "<Leave>", lambda e: c.config(cursor=""))

            def p_enter(e):
                pv["hover"] = True
                c.config(cursor="hand2")
                if not pv["flip"]:
                    card_big(True)

            def p_leave(e):
                pv["hover"] = False
                c.config(cursor="")
                if not pv["flip"]:
                    card_big(False)
            c.tag_bind(po, "<Enter>", p_enter)
            c.tag_bind(po, "<Leave>", p_leave)
            c.tag_bind(po, "<Button-1>", lambda e: open_mod(poster_key()))
            poster_timer()
        if not music.path.exists():
            return
        muted = bool(J.load_json(J.STATE, {}).get("_muted"))
        btn("b_small", W - 208, H - 46, "UNMUTE AUDIO" if muted else "MUTE AUDIO", toggle_mute, size=12)
        if len(music.tracks) > 1 and not muted:  # several tracks: NEXT TRACK beside MUTE AUDIO
            btn("b_small", W - 418, H - 46, "NEXT TRACK", lambda: (music.next(), show(view["tab"])), size=12)

    pv = {"item": None, "after": None, "flip": False, "hover": False, "frames": {}, "gen": 0}
    CARD = (W - 108, H - 58)

    def poster_key():
        return MOD_CARDS[view.get("poster_i", 0) % len(MOD_CARDS)]

    def card_big(on):
        """the mod card at 1.6x under the mouse, growing up and left from its bottom-right corner"""
        po, (cx, by) = pv["item"], CARD
        if po is None:
            return
        if on:
            c.itemconfig(po, image=imgs[f"poster_{poster_key()}_big"], anchor="se")
            c.coords(po, cx + 80, by)
            c.tag_raise(po)
        else:
            c.itemconfig(po, image=imgs[f"poster_{poster_key()}"], anchor="s")
            c.coords(po, cx, by)
            c.tag_raise("ui_pmin")

    def open_mod(key):
        if key == "impactfx":                    # on this launcher's own Install page
            show("install")
            return
        show("install")                          # the rest install from the Jungle Hawks launcher
        if J.other_launcher_found()[0]:
            start_other()
        else:
            get_other()

    def arrows(cx, by):
        """< and > beside the card: flip to the previous / next mod"""
        y = by - 110
        for x, d, ch in ((cx - 94, -1, "◀"), (cx + 94, 1, "▶")):
            o = add(c.create_oval(x - 11, y - 11, x + 11, y + 11, fill="#1a120a", outline=CHALK, tags=("ui_arrow",)))
            t = add(c.create_text(x + (1 if d > 0 else -1), y, text=ch, font=("Segoe UI", 10, "bold"), fill=CHALK,
                                  tags=("ui_arrow",)))
            for it in (o, t):
                c.tag_bind(it, "<Button-1>", lambda e, d=d: poster_flip(d, by_hand=True))
                c.tag_bind(it, "<Enter>", lambda e: c.config(cursor="hand2"))
                c.tag_bind(it, "<Leave>", lambda e: c.config(cursor=""))

    def squash(key, n):
        """the card squeezed sideways to 1/n of its width (a flip frame); cached"""
        k = (key, n)
        if k not in pv["frames"]:
            pv["frames"][k] = imgs[f"poster_{key}"].subsample(n, 1)
        return pv["frames"][k]

    def poster_timer():
        """every 5 s the card turns over to the next mod, with a page sound (Pingu 15 Dec 2026)"""
        if pv["after"]:
            try:
                root.after_cancel(pv["after"])
            except tk.TclError:
                pass
        pv["after"] = root.after(5000, poster_flip)

    def poster_flip(d=1, by_hand=False):
        po, (cx, by) = pv["item"], CARD
        pv["after"] = None
        if po is None or pv["flip"] or not c.find_withtag("ui_poster") or view.get("poster_small"):
            return
        if pv["hover"] and not by_hand:          # don't turn the card under the mouse; try again later
            poster_timer()
            return
        old = poster_key()
        view["poster_i"] = (view.get("poster_i", 0) + d) % len(MOD_CARDS)
        new = poster_key()
        page_sound()
        pv["flip"] = True
        c.itemconfig(po, anchor="s")
        steps = [(old, 2), (old, 4), (old, 10), (new, 10), (new, 4), (new, 2)]

        def frame(i):
            if pv["item"] is not po or not c.find_withtag("ui_poster"):
                pv["flip"] = False
                return
            if i < len(steps):
                c.itemconfig(po, image=squash(*steps[i]))
                c.coords(po, cx, by)
                root.after(45, lambda: frame(i + 1))
            else:
                pv["flip"] = False
                card_big(pv["hover"] and not by_hand)
                poster_timer()
        frame(0)

    def donate_card(gen):
        """the support card, half the size of the mod cards, lying left of them; the first time it falls out from
        the top of the mod card, bounces, rattles and then lies still (Pingu 15 Dec 2026)"""
        rx, ry = W - 108 - 80 - 62, H - 58 - 55          # rest centre: card x 710-790, clear of the < arrow
        it = add(c.create_image(rx, ry, image=imgs["donate"], anchor="center", tags=("ui_donate",)))
        c.tag_bind(it, "<Button-1>", lambda e: open_support())
        c.tag_bind(it, "<Enter>", lambda e: (c.config(cursor="hand2"), not pv.get("drop") and
                                             (c.itemconfig(it, image=imgs["donate_hover"]), c.tag_raise(it))))
        c.tag_bind(it, "<Leave>", lambda e: (c.config(cursor=""), not pv.get("drop") and
                                             c.itemconfig(it, image=imgs["donate"])))
        if view.get("donate_done") or "--shot" in sys.argv:
            return
        pv["drop"] = True
        y0 = H - 58 - 220 + 30                             # out of the top of the mod card
        n = 12
        path = [(W - 108 - (W - 108 - rx) * (i / n), y0 + (ry - y0) * (i / n) ** 2) for i in range(1, n + 1)]
        path += [(rx, ry - 10), (rx, ry - 4), (rx, ry)]   # small bounce
        shake = [f"donate_r{a:+d}" for a in DONATE_ANGLES] + ["donate"]

        def step(i):
            if pv["gen"] != gen or not c.find_withtag("ui_donate"):
                pv["drop"] = False                  # redrawn mid-fall: the next draw starts it again
                return
            if i < len(path):
                c.coords(it, *path[i])
                c.itemconfig(it, image=imgs["donate_r-6" if i % 2 else "donate_r+3"] if i < n else imgs["donate"])
                root.after(30, lambda: step(i + 1))
            elif i < len(path) + len(shake):
                c.itemconfig(it, image=imgs[shake[i - len(path)]])
                root.after(55, lambda: step(i + 1))
            else:
                pv["drop"] = False
                view["donate_done"] = True
        c.coords(it, W - 108, y0)
        c.tag_raise(it)
        page_sound()
        step(0)

    def page_sound():
        """art\\page_flip.wav, asynchronously, not when the launcher audio is muted"""
        wav = J.HERE / "art" / "page_flip.wav"
        if os.name != "nt" or not wav.exists() or J.load_json(J.STATE, {}).get("_muted"):
            return
        try:
            import winsound
            winsound.PlaySound(str(wav), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        except Exception:
            pass

    def toggle_mute():
        s = J.load_json(J.STATE, {})
        s["_muted"] = not s.get("_muted")
        J.save_state(s)
        music.stop() if s["_muted"] else music.play()
        show(view["tab"])

    def open_support():
        __import__("webbrowser").open("https://buymeacoffee.com/pingu565")

    # ---------------- play (landing): the sheet on the left, the collage on the right
    def draw_play():
        g = gval()
        ok = bool(g and (Path(g) / "bin" / "game").exists())
        import jsgme
        mod = J.jh_mod_folder(g) if ok else None
        on = [m for m in jsgme.enabled(g) if J.is_base(m)] if ok else []
        keep = bool(J.load_json(J.STATE, {}).get("_keep_mounted"))
        if not ok:
            head, line, col = "Not set up", "Pick the IL-2 folder on the Settings page.", PEN_RED
        elif not mod:
            head, line, col = "Not installed", "Download it on the Install page.", PEN_RED
        elif on:
            head, line, col = "Mounted", "Enabled in JSGME. Play starts IL-2 and leaves it enabled.", PEN_GREEN
        else:
            head, line, col = "Ready", "Play mounts The 8th Airforce, starts IL-2 and puts the stock files back when " \
                                       "the game closes.", PEN_GREEN
        chosen = J.mod_set(g) if ok else []           # what Play loads (Choose mods)
        bad = J.mod_set_problems(g, chosen) if ok else []
        if ok and bad:
            head, line, col = "Check mods", bad[0][:150], PEN_RED
        elif ok and not chosen:
            head, line, col = "Stock game", "No mods chosen: Play starts IL-2 with Mods OFF. CHOOSE MODS picks " \
                                            "folders from MODS.", PEN
        elif ok and not any(J.is_base(m) for m in chosen):
            head, line, col = "Ready", "Play mounts the chosen mods, starts IL-2 and puts the stock files back when " \
                                       "the game closes.", PEN_GREEN
        inst_ = J.Installer(comps, g) if ok else None
        upd = bool(inst_) and any(inst_.status(x, heads.get(x["id"])) == "Installed - Update avail"
                                  for x in comps if x.get("group") == "base")
        if head == "Ready" and upd:
            col = PEN_ORANGE
        hid = add(c.create_text(54, 116, text=head, anchor="w", font=(SERIF, 28, "bold"), fill=col))
        if head == "Ready" and upd:
            bb = c.bbox(hid)
            ua = add(c.create_text((bb[2] if bb else 170) + 16, 120, text="Update available", anchor="w",
                                   font=("Courier New", 12, "bold underline"), fill=PEN_ORANGE))
            c.tag_bind(ua, "<Button-1>", lambda e: start_install(only_base=True))      # runs the updater
            c.tag_bind(ua, "<Enter>", lambda e: c.config(cursor="hand2"))
            c.tag_bind(ua, "<Leave>", lambda e: c.config(cursor=""))
        jh_in = any(J.is_base(m) for m in chosen) if ok else False
        lab = J.installed_label(on[0] if on else mod) if (on or mod) and jh_in else None
        add(c.create_text(56, 168, text=lab or ((on[0] if on else mod) if jh_in else "") or "", anchor="w", width=420,
                          font=("Courier New", 11, "bold"), fill="#4a3a26"))
        add(c.create_text(56, 192, text=line, anchor="nw", font=(SERIF, 11, "bold"), fill=PEN, width=410,
                          tags=("playmsg",)))
        if ok and not bad:                             # the chosen set, one line, above the Play buttons
            shown = chosen
            loads = ", ".join(shown) if shown else "no mods (stock IL-2, Mods OFF)"
            loads = loads if len(loads) <= 52 else loads[:49] + "..."
            add(c.create_text(56, 238, text=f"Loads: {loads}", anchor="w", font=(SERIF, 9, "bold"),
                              fill="#4a3a26"))
        pb = plate_btn(56, 252, "PLAY SINGLEPLAYER", start_play)
        mpb = plate_btn(56, 314, "PLAY MULTIPLAYER", lambda: start_play(multiplayer=True))
        # the side column on the right of the wide sheet (Pingu 15 Dec): the smaller buttons, top to bottom
        CX = 496
        cb = btn("b_small", CX, 254, "Choose mods", choose_mods, size=12)
        mb = btn("b_small", CX, 296, "Open MODS folder", open_mods, size=12)
        btn("b_small", CX, 338, "Changelog", show_changelog, size=12)
        ub = btn("b_small", CX, 422, "Unload", do_unload, size=12)
        vb = btn("b_small", CX, 464, "Revert to vanilla", do_vanilla, size=12, ink=PEN_RED)
        radio = ok and J.jhradio_on(g)                 # jhradio=1 in gbml.ini
        ring = PEN_GREEN if srs["on"] else PEN_ORANGE if radio else None
        if ring:                                       # orange = plugin on, green = SRS client running
            x0, y0, x1, y1, r = CX - 4, 376, CX + 204, 420, 14
            add(c.create_polygon(x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1, x1 - r, y1,
                                 x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0, smooth=True, fill="",
                                 outline=ring, width=3))
        srs_cur = J.srs_status(g if ok else None)[2]     # riaanjutte's SRS installed: Start it, else Get it
        if srs_cur:
            sb_ = btn("b_small", CX, 380, "SRS on" if srs["on"] else "Start SRS", start_srs, size=12,
                      ink=PEN_GREEN if srs["on"] else PEN)
            sb_.enable(ok)
        else:
            sb_ = btn("b_small", CX, 380, "Get new SRS" if srs["on"] else "Get SRS", get_srs, size=12, ink=PEN_ORANGE)
            sb_.enable(not srs_job["on"])
        cb.enable(ok and not playing["on"])
        pb.enable(ok and not bad and not playing["on"])
        mpb.enable(ok and not bad and not playing["on"])
        ub.enable(bool(on) and not playing["on"])
        vb.enable(ok and not playing["on"])
        mb.enable(ok)
        tick(60, 396, keep, "Keep the mods mounted when IL-2 closes", keep_toggle, font=(SERIF, 11, "bold"))
        vr_on = bool(J.load_json(J.STATE, {}).get("_vr"))
        tick(CX + 4, 528, vr_on, "VR", vr_toggle, font=(SERIF, 16, "bold"))
        rl = add(c.create_text(CX + 70, 528, anchor="w", font=(SERIF, 9, "bold underline"), fill="#4a3a26",
                               text={"openxr": "OpenXR", "steamvr": "SteamVR"}.get(J.vr_runtime(), "Auto")))
        c.tag_bind(rl, "<Button-1>", lambda e: show("settings"))
        c.tag_bind(rl, "<Enter>", lambda e: c.config(cursor="hand2"))
        c.tag_bind(rl, "<Leave>", lambda e: c.config(cursor=""))
        last = J.load_json(J.STATE, {}).get("_last_mp_checks") or []
        fails = [t for ok_, t in last if ok_ is False]
        add(c.create_text(56, 424, anchor="nw", font=(SERIF, 9), fill="#4a3a26", width=410,
                          text="Play Multiplayer sets the 8th's online plugin lines in the mounted gbml.ini, refuses to "
                               "start when the game holds old loader or plugin files, and checks the game's log once "
                               "IL-2 runs. Same MODS folder, logs and backups as JSGME."))
        if last:
            add(c.create_text(56, 490, anchor="nw", font=(SERIF, 9, "bold"), width=410,
                              fill=PEN_RED if fails else PEN_GREEN,
                              text=("Last multiplayer check: FAIL - " + fails[0][:110]) if fails else
                                   f"Last multiplayer check: {sum(1 for o, _ in last if o)} OK, no FAIL"))

    def show_changelog():
        """small window with CHANGELOG.md (kept current by the installer's self-update)"""
        p = J.HERE / "CHANGELOG.md"
        txt = p.read_text(encoding="utf-8", errors="replace") if p.exists() else "No changelog in this installer folder."
        w = tk.Toplevel(root)
        w.title("Pingus 8th AF - changelog")
        w.configure(bg=PAPER)
        w.transient(root)
        w.geometry("560x480")
        sb = tk.Scrollbar(w)
        sb.pack(side="right", fill="y")
        t = tk.Text(w, wrap="word", bg=PAPER, fg=PEN, font=(SERIF, 11), bd=0, padx=16, pady=12,
                    yscrollcommand=sb.set)
        t.insert("1.0", txt)
        t.config(state="disabled")
        t.pack(fill="both", expand=True)
        sb.config(command=t.yview)

    def vr_toggle():
        s = J.load_json(J.STATE, {})
        s["_vr"] = not s.get("_vr")
        J.save_state(s)
        show("play")

    def start_srs():
        def work():
            try:
                msg, bad = J.start_srs(gval()), False
                srs["on"] = True
                later(lambda: view["tab"] == "play" and show("play"))
            except Exception as e:  # noqa: BLE001
                msg, bad = str(e), True
                J.log(f"SRS: {e}")
            later(lambda: view["tab"] == "play" and c.itemconfig("playmsg", text=msg, fill=PEN_RED if bad else PEN))
        threading.Thread(target=work, daemon=True).start()

    def set_vr_runtime(k):
        s = J.load_json(J.STATE, {})
        s["_vr_runtime"] = k
        J.save_state(s)
        show("settings")

    def keep_toggle():
        s = J.load_json(J.STATE, {})
        s["_keep_mounted"] = not s.get("_keep_mounted")
        J.save_state(s)
        show("play")

    def play_msg(m, p=None):
        later(lambda: view["tab"] == "play" and c.itemconfig("playmsg", text=m))

    def start_play(multiplayer=False):
        """PLAY: the launch window first (what will load); its LAUNCH runs run_play"""
        if not game_ok() or playing["on"]:
            return
        launch_window(multiplayer)

    def run_play(multiplayer, names, status=None):
        g = gval()
        playing["on"] = True
        music.stop()
        show("play")
        keep = bool(J.load_json(J.STATE, {}).get("_keep_mounted"))

        def prog(m, p=None):
            play_msg(m, p)
            if status:
                status(m)

        def work():
            try:
                vr = J.vr_runtime() if J.load_json(J.STATE, {}).get("_vr") else None
                J.play(g, unload_after=not keep, progress=prog, multiplayer=multiplayer, vr=vr, mods=names)
                err = None
                if status:
                    status("", done=True)
            except Exception as e:  # noqa: BLE001
                err = str(e)
                J.log(f"play: {e}")
                if status:
                    status(err, True)
            playing["on"] = False

            def back():
                if playing["quit"]:
                    music.close()
                    root.destroy()
                    return
                root.deiconify()
                if not J.load_json(J.STATE, {}).get("_muted"):
                    music.play()
                show("play")
                if err:
                    c.itemconfig("playmsg", text=err, fill=PEN_RED)
            later(back)
        threading.Thread(target=work, daemon=True).start()
        root.after(2500, lambda: playing["on"] and minimise(root))

    # ---------------- Choose mods: which MODS folders Play loads
    def choose_mods():
        if not game_ok() or playing["on"]:
            return
        g = gval()
        names = J.mods_in_folder(g)
        locked = set(J.enabled_outside(g))
        cur = set(J.mod_set(g))
        stock = J.vanilla_folders()
        w = tk.Toplevel(root)
        w.title("Pingus 8th AF - choose mods")
        w.configure(bg=PAPER)
        w.transient(root)
        w.resizable(False, False)
        tk.Label(w, text="Choose the mods Play loads", bg=PAPER, fg=PEN, font=(SERIF, 17, "bold")).pack(
            anchor="w", padx=18, pady=(14, 2))
        tk.Label(w, bg=PAPER, fg="#4a3a26", font=(SERIF, 10), justify="left", wraplength=560,
                 text="Ticked folders from your MODS folder are mounted when you press Play and taken out again when "
                      "IL-2 closes. The 8th Airforce already has its own AI and sound rework, so it never loads with "
                      "the standalone AI / sound packs or with Jungle Hawks: ticking one unticks the other. Only one The "
                      "8th Airforce folder can load at a time.").pack(anchor="w", padx=18)
        box = tk.Frame(w, bg=CHALK, bd=1, relief="solid")
        box.pack(fill="both", padx=18, pady=10)
        cv = tk.Canvas(box, bg=CHALK, highlightthickness=0, width=560, height=320)
        sb = tk.Scrollbar(box, command=cv.yview)
        cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        cv.pack(side="left", fill="both")
        inner = tk.Frame(cv, bg=CHALK)
        cv.create_window(0, 0, window=inner, anchor="nw")
        inner.bind("<Configure>", lambda e: cv.configure(scrollregion=cv.bbox("all")))

        def wheel(e):
            cv.yview_scroll(-1 if (e.delta > 0 or getattr(e, "num", 0) == 4) else 1, "units")
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            w.bind(seq, wheel)
        var, note = {}, tk.StringVar(value="")

        def flip(n):
            if not var[n].get():
                note.set("")
                return
            gone = []
            for m, v in var.items():
                if m == n or m in locked or not v.get():
                    continue
                if (J.is_base(n) and (J.is_base(m) or m in stock or J.is_jh_folder(m))) or \
                        ((n in stock or J.is_jh_folder(n)) and J.is_base(m)):
                    v.set(False)
                    gone.append(m)
            note.set(("Unticked: " + ", ".join(gone)) if gone else "")
        groups = (("The 8th Airforce", [n for n in names if J.is_base(n)]),
                  ("Not with The 8th Airforce (it has its own)", [n for n in names if n in stock or J.is_jh_folder(n)]),
                  ("Other folders in MODS", [n for n in names if not J.is_base(n) and n not in stock
                                             and not J.is_jh_folder(n)]))
        for title, items in groups:
            if not items:
                continue
            tk.Label(inner, text=title, bg=CHALK, fg=PEN_RED, font=(SERIF, 11, "bold")).pack(anchor="w", padx=8,
                                                                                         pady=(8, 0))
            for n in items:
                var[n] = tk.BooleanVar(value=n in cur)
                t = n + ("   (enabled outside the launcher - stays in the game)" if n in locked else "")
                cb_ = tk.Checkbutton(inner, text=t, variable=var[n], command=lambda n=n: flip(n), bg=CHALK, fg=PEN,
                                     activebackground=CHALK, selectcolor=CHALK, font=(SERIF, 10, "bold"),
                                     anchor="w", cursor="hand2")
                if n in locked:
                    cb_.configure(state="disabled", disabledforeground="#6a5a44")
                cb_.pack(anchor="w", padx=18)
        if not names:
            tk.Label(inner, text="Your MODS folder has no mod folders yet.", bg=CHALK, fg=PEN,
                     font=(SERIF, 10, "bold")).pack(anchor="w", padx=8, pady=8)
        tk.Label(w, textvariable=note, bg=PAPER, fg=PEN_RED, font=(SERIF, 9, "bold"), wraplength=560,
                 justify="left").pack(anchor="w", padx=18)
        row = tk.Frame(w, bg=PAPER)
        row.pack(fill="x", padx=18, pady=(4, 14))

        def save():
            J.save_mod_set([n for n in names if var[n].get()])
            J.log(f"mod selector: {', '.join(n for n in names if var[n].get()) or 'no mods'}")
            w.destroy()
            show("play")

        def none():
            for n, v in var.items():
                if n not in locked:
                    v.set(False)
            note.set("Nothing ticked: Play starts the stock game with Mods OFF.")
        tk.Button(row, text="SAVE", command=save, bg=PEN_GREEN, fg=CHALK, activebackground=GREEN,
                  font=(SERIF, 12, "bold"), relief="flat", padx=22, pady=4, cursor="hand2").pack(side="left")
        tk.Button(row, text="No mods", command=none, bg=PAPER, fg=PEN, font=(SERIF, 11, "bold"), relief="groove",
                  padx=12, pady=3, cursor="hand2").pack(side="left", padx=10)
        tk.Button(row, text="Cancel", command=w.destroy, bg=PAPER, fg=PEN, font=(SERIF, 11, "bold"),
                  relief="groove", padx=12, pady=3, cursor="hand2").pack(side="right")
        w.update_idletasks()
        w.geometry(f"+{root.winfo_rootx() + max(0, (root.winfo_width() - w.winfo_width()) // 2)}"
                   f"+{root.winfo_rooty() + 20}")
        w.focus_set()
        return w

    # ---------------- launch window: what this Play run loads, before anything is mounted
    def launch_window(multiplayer):
        g = gval()
        names = J.mod_set(g)
        keep = bool(J.load_json(J.STATE, {}).get("_keep_mounted"))
        w = tk.Toplevel(root)            # not transient: it stays up while the launcher minimises during the mount
        w.title("Pingus 8th AF - " + ("Play Multiplayer" if multiplayer else "Play Singleplayer"))
        w.configure(bg=PAPER)
        w.resizable(False, False)
        ico_ = J.HERE / "art" / "m8_launch.ico"
        if ico_.exists():
            try:
                w.iconbitmap(str(ico_))
            except tk.TclError:
                pass
        wait = tk.Label(w, text="Checking what will load...", bg=PAPER, fg=PEN, font=(SERIF, 12, "bold"))
        wait.pack(padx=40, pady=40)

        def place():
            w.update_idletasks()
            w.geometry(f"+{root.winfo_rootx() + max(0, (root.winfo_width() - w.winfo_width()) // 2)}"
                       f"+{root.winfo_rooty() + 10}")
        place()

        def fill(plan):
            if not w.winfo_exists():
                return
            wait.destroy()
            build_launch(w, plan, names, multiplayer)
            place()

        def work():
            try:
                plan = J.launch_plan(g, names, multiplayer, keep)
            except Exception as e:  # noqa: BLE001
                J.log(f"launch window: {e}")
                later(lambda e=e: w.winfo_exists() and wait.config(text=f"Could not read the MODS folder: {e}",
                                                              fg=PEN_RED, wraplength=480))
                return
            later(lambda: fill(plan))
        threading.Thread(target=work, daemon=True).start()
        return w

    def build_launch(w, plan, names, multiplayer):
        def head(t):
            tk.Label(w, text=t, bg=PAPER, fg=PEN_RED, font=(SERIF, 11, "bold")).pack(anchor="w", padx=18,
                                                                                  pady=(8, 0))

        def para(t, fg=PEN, bold=False, size=10):
            tk.Label(w, text=t, bg=PAPER, fg=fg, font=(SERIF, size, "bold" if bold else "normal"), justify="left",
                     wraplength=600).pack(anchor="w", padx=26)
        tk.Label(w, text="Play Multiplayer" if multiplayer else "Play Singleplayer", bg=PAPER, fg=PEN,
                 font=(SERIF, 18, "bold")).pack(anchor="w", padx=18, pady=(14, 0))
        tk.Label(w, text="This is what IL-2 will load. Check it, then LAUNCH.", bg=PAPER, fg="#4a3a26",
                 font=(SERIF, 10)).pack(anchor="w", padx=18)
        head("Mods")
        if plan["rows"]:
            for r in plan["rows"]:
                para(f"\u2714 {r['name']}", bold=True)
                tk.Label(w, text=f"{r['kind']}, {r['when']}", bg=PAPER, fg="#4a3a26", font=(SERIF, 9)).pack(
                    anchor="w", padx=44)
        else:
            para("None - stock IL-2.", bold=True)
        head("IL-2 mods switch")
        ch = "" if plan["modes_now"] == plan["modes"] else f" (now {plan['modes_now']}, Play changes it)"
        para(("Mods ON" if plan["modes"] else "Mods OFF") + f"  -  data\\startup.cfg modes = {plan['modes']}{ch}",
             fg=PEN_GREEN if plan["modes"] else PEN, bold=True)
        if multiplayer and plan["modes"]:
            para("Online the server must also run Mods ON and the same mods. A server with Mods OFF, or with "
                 "different mods or plugins, is a different match and the join can be refused.", size=9)
        head("GB Mod Loader")
        if not plan["loader"]:
            para("Not loaded: none of these mods has the loader (bin\\game\\winmm.dll)." if not plan["loose_loader"]
                 else "Loose loader files in bin\\game that are not from a mod: " + ", ".join(plan["loose_loader"]) +
                 ". They load plugins even with Mods OFF; Revert to vanilla moves them out.",
                 fg=PEN if not plan["loose_loader"] else PEN_RED, size=9)
        if plan["gbml_src"]:
            para(f"Settings (gbml.ini) from: {plan['gbml_src']}", size=9, bold=True)
            grid = tk.Frame(w, bg=PAPER)
            grid.pack(anchor="w", padx=26, pady=(2, 0))
            for i, p_ in enumerate(plan["plugins"]):
                if p_["mp_off"]:
                    t, fg = f"\u2718 {p_['name']} (off for multiplayer)", "#6a5a44"
                elif p_["on"] and not p_["dll"]:
                    t, fg = f"\u26a0 {p_['name']} (no DLL in these mods)", PEN_RED
                elif p_["on"]:
                    t, fg = f"\u2714 {p_['name']}", PEN_GREEN
                else:
                    t, fg = f"\u2718 {p_['name']} (off)", "#6a5a44"
                tk.Label(grid, text=t, bg=PAPER, fg=fg, font=(SERIF, 10, "bold")).grid(
                    row=i // 3, column=i % 3, sticky="w", padx=(0, 18))
            if plan["unlisted"]:
                para("Plugin DLLs not listed in gbml.ini" + (" (not started, auto_load=0)" if plan["auto_load"] == "0"
                                                             else "") + ": " + ", ".join(plan["unlisted"]),
                     fg=PEN_RED, size=9)
            for m in plan["gbml_covered"]:
                adds = [f"{k}={v}" for m_, sec, k, v in plan["gbml_merged"] if m_ == m]
                para(f"{m}'s gbml.ini is covered by this one; " +
                     (f"the launcher adds its missing lines to the mounted copy: {', '.join(adds)}." if adds
                      else "it lists nothing this one lacks."), size=9)
            mp = plan["mp"]

            def onoff(k):
                v = mp.get(k)
                return "not set" if v is None else ("ON" if v == "1" else "OFF" if v == "0" else v)
            para(f"Multiplayer check: handshake {onoff('handshake')}, strict {onoff('strict')} (refuse a host that "
                 f"does not match), kick {onoff('kick')} (when you host)", size=9)
            fp, blocked = plan["last"]
            if blocked:
                para(f"Last start: MULTIPLAYER BLOCKED - {blocked}", fg=PEN_RED, size=9, bold=True)
            elif fp:
                para(f"Fingerprint of the LAST start ({fp}) was made with whatever was loaded then, not "
                     "necessarily this set. This launch makes its own; the server and every player must match it.",
                     size=9)
        if multiplayer and plan.get("base"):
            head("Online set (checked before LAUNCH)")
            for ok_, t in plan.get("mp_checks", []):
                para(("\u2714 " if ok_ else "\u2718 ") + t, fg=PEN_GREEN if ok_ else PEN_RED, size=9, bold=not ok_)
            para("After LAUNCH the launcher reads gbml_log.txt while IL-2 runs and lists OK / FAIL lines here: "
                 "planeint version, plugins loaded, the fingerprint and the join.", size=9)
        elif multiplayer:
            head("Online set")
            para("The 8th Airforce is not in this set: the launcher's online checks only cover it.", size=9)
        warn = list(plan["problems"])
        for later_, earlier, n in plan["overlaps"]:
            warn.append(f"{later_} replaces {n} file(s) of {earlier}.")
        if warn:
            head("Check")
            for t in warn[:8]:
                para(t, fg=PEN_RED, size=9)
            if len(warn) > 8:
                para(f"... and {len(warn) - 8} more", fg=PEN_RED, size=9)
        row = tk.Frame(w, bg=PAPER)
        row.pack(fill="x", padx=18, pady=(12, 14))
        msg = tk.Label(w, text="", bg=PAPER, fg=PEN, font=(SERIF, 10, "bold"), wraplength=600, justify="left")
        checks = tk.Frame(w, bg=PAPER)
        seen = {"checks": 0}

        def status(t, bad=False, done=False):
            def f():
                if not w.winfo_exists():
                    return
                if done:                                  # IL-2 closed: single player has nothing left to show;
                    if not seen["checks"]:                # multiplayer keeps its OK / FAIL list until closed
                        w.destroy()
                        return
                    msg.config(text="IL-2 closed. The checks above are also kept in the log file.", fg=PEN)
                    tk.Button(row, text="Close", command=w.destroy, bg=PAPER, fg=PEN, font=(SERIF, 11, "bold"),
                              relief="groove", padx=12, pady=3).pack(side="right")
                    return
                if t.startswith("Check: "):
                    if not seen["checks"]:
                        checks.pack(anchor="w", padx=18, pady=(0, 10))
                        tk.Label(checks, text="Multiplayer checks from the game's log", bg=PAPER, fg=PEN_RED,
                                 font=(SERIF, 11, "bold")).pack(anchor="w")
                    seen["checks"] += 1
                    kind, _, body = t[7:].partition(" - ")
                    tk.Label(checks, text=("\u2714 " if kind == "OK" else "\u2718 " if kind == "FAIL" else "\u2022 ") + body,
                             bg=PAPER, fg=PEN_GREEN if kind == "OK" else PEN_RED if kind == "FAIL" else PEN,
                             font=(SERIF, 10, "bold"), wraplength=600, justify="left").pack(anchor="w", padx=8)
                    return
                msg.config(text=t, fg=PEN_RED if bad else PEN)
                if bad:
                    tk.Button(row, text="Close", command=w.destroy, bg=PAPER, fg=PEN, font=(SERIF, 11, "bold"),
                              relief="groove", padx=12, pady=3).pack(side="right")
                elif t.startswith("IL-2 is running") and not multiplayer:
                    w.after(4000, lambda: w.winfo_exists() and w.destroy())
            later(f)

        def go():
            for x in row.winfo_children():
                x.destroy()
            msg.pack(anchor="w", padx=18, pady=(0, 14))
            status("Starting...")
            w.attributes("-topmost", True)
            run_play(multiplayer, names, status)
        lb = tk.Button(row, text="LAUNCH", command=go, bg=PEN_GREEN, fg=CHALK, activebackground=GREEN,
                       font=(SERIF, 13, "bold"), relief="flat", padx=26, pady=5, cursor="hand2")
        lb.pack(side="left")
        if plan["problems"]:
            lb.configure(state="disabled", bg="#9a8a70")
        tk.Button(row, text="Choose mods", command=lambda: (w.destroy(), choose_mods()), bg=PAPER, fg=PEN,
                  font=(SERIF, 11, "bold"), relief="groove", padx=12, pady=3, cursor="hand2").pack(side="left",
                                                                                                padx=10)
        tk.Button(row, text="Cancel", command=w.destroy, bg=PAPER, fg=PEN, font=(SERIF, 11, "bold"),
                  relief="groove", padx=12, pady=3, cursor="hand2").pack(side="right")
        w.focus_set()

    def do_unload():
        if not game_ok():
            return

        def work():
            try:
                J.unload(gval(), progress=play_msg)
                err = None
            except Exception as e:  # noqa: BLE001
                err = str(e)
                J.log(f"unload: {e}")
            later(lambda: (show("play"), err and c.itemconfig("playmsg", text=err, fill=PEN_RED)))
        play_msg("Unloading...")
        threading.Thread(target=work, daemon=True).start()

    def do_vanilla():
        """one press back to stock IL-2: every mod unloaded, JSGME backups restored, loose loader moved out, modes = 0"""
        if not game_ok() or playing["on"]:
            return
        g = gval()
        try:
            r = J.vanilla_report(g)
        except Exception as e:  # noqa: BLE001
            c.itemconfig("playmsg", text=f"Revert to vanilla: {e}", fill=PEN_RED)
            return
        lines = ["This puts IL-2 back to stock:", ""]
        lines.append("- Unload: " + (", ".join(r["mods"]) if r["mods"] else "no mods are mounted"))
        lines.append("- Restore the original game files from MODS\\!BACKUP")
        if r["orphans"]:
            lines.append(f"  (including {r['orphans']} backup(s) whose mod log was lost)")
        if r["loose"]:
            lines.append("- Move loose mod loader files out of the game: " + ", ".join(r["loose"]))
        lines.append("- Set modes = 0 in data\\startup.cfg" + (" (it is on now)" if r["modes"] == 1 else ""))
        lines += ["", "Your The 8th Airforce install in MODS stays, so Play works again later. Anything taken out of the "
                      "game is kept in MODS\\!VANILLA_REVERT_<date>, nothing is deleted.", "", "Close IL-2 first. Go?"]
        if not messagebox.askyesno("Revert to vanilla", "\n".join(lines), parent=root):
            return

        def work():
            try:
                res = J.revert_to_vanilla(g, progress=play_msg)
                err = ("Vanilla, with problems: " + "; ".join(res["problems"][:3])) if res["problems"] else None
                msg = "IL-2 is vanilla again: mods unloaded, originals restored, modes = 0."
            except Exception as e:  # noqa: BLE001
                err, msg = f"Revert to vanilla: {e}", ""
                J.log(f"revert: {e}")
            later(lambda: (show("play"),
                                   c.itemconfig("playmsg", text=err or msg, fill=PEN_RED if err else PEN_GREEN)))
        play_msg("Reverting to vanilla...")
        threading.Thread(target=work, daemon=True).start()

    def open_mods():
        if game_ok():
            mods = Path(gval()) / "MODS"
            mods.mkdir(exist_ok=True)
            os.startfile(str(mods))

    # ---------------- install: the list on the sheet, photos on the right
    inst_msg = {"text": "", "bad": False}             # last Uninstall / SRS result, under the buttons
    srs_job = {"on": False}                            # the SRS AutoUpdater is downloading / running

    def small_btn(x, y, text, cmd, ink=PEN_RED, enabled=True):
        """a small boxed text button, right edge at x, centred on y (Uninstall, Get SRS)"""
        grey = "#9a8a70"
        t = add(c.create_text(x - 8, y, text=text, anchor="e", font=(SERIF, 10, "bold"), fill=ink if enabled else grey))
        bb = c.bbox(t)
        r = add(c.create_rectangle(bb[0] - 7, bb[1] - 2, x, bb[3] + 2, outline=ink if enabled else grey, width=2,
                                   fill="#efe4c8"))
        c.tag_raise(t)
        if enabled:
            for it in (t, r):
                c.tag_bind(it, "<Button-1>", lambda e: cmd())
                c.tag_bind(it, "<Enter>", lambda e: (c.config(cursor="hand2"), c.itemconfig(r, fill="#f8efd8")))
                c.tag_bind(it, "<Leave>", lambda e: (c.config(cursor=""), c.itemconfig(r, fill="#efe4c8")))

    def draw_install():
        inst = J.Installer(comps, gval() or None)
        base_ = [x for x in comps if x.get("group") == "base"][:1]
        groups = (("The 8th Airforce", base_, PEN),
                  ("Add-ons", [x for x in comps if x.get("group") in ("vanilla", "addon")], PEN_RED))
        add(c.create_text(690, 102, anchor="e", font=(SERIF, 10, "bold italic"), fill="#4a3a26",
                          text="✔ = update with UPDATE TICKED"))
        y = 100
        for gi, (title, items, ink) in enumerate(groups):
            add(c.create_text(52, y, text=title, anchor="w", font=(SERIF, 17, "bold"), fill=ink))
            y += 32
            pitch = 44 if len(items) < 5 else 36
            for comp in items:
                st = inst.status(comp, heads.get(comp["id"])) if inst.game else "Pick the IL-2 folder in Settings"
                if comp["id"] not in sel:             # installed in MODS: stays ticked until the player unticks it
                    sel[comp["id"]] = st.startswith("Installed")
                tick(56, y, sel.get(comp["id"]), comp["name"], lambda i=comp["id"]: toggle(i))
                if comp.get("credits"):
                    small_btn(690, y - 5, "Credits", lambda x=comp: show_credits(x), ink=PEN)
                col = PEN_GREEN if st == "Installed" else PEN_ORANGE if "Update" in st else PEN_RED if "Waiting" in st \
                    else "#6a5640"
                add(c.create_text(82, y + 18, anchor="w", font=("Courier New", 10, "bold"), fill=col,
                                  text=st + (f" - {comp['size']}, needs {comp['needs']}"
                                             if comp.get("needs") and st.startswith("Not installed") else "")))
                if inst.game and st.startswith("Installed") and inst.installed_folders(comp):
                    small_btn(690, y + 17, "Uninstall", lambda x=comp: do_uninstall(x),
                              enabled=not playing["on"] and not view.get("busy"))
                y += pitch
            if gi == 0:
                draw_srs_row(y)
                y += 44
                if J.other_launcher():
                    draw_other_row(y)
                    y += 44
            y += 6
        add(c.create_text(52, y - 4, anchor="nw", font=(SERIF, 9), fill="#4a3a26", width=430,
                          text="Ticks only choose what UPDATE TICKED downloads. Uninstall removes only that one mod "
                               "(MODS folder + download), ticked or not."))
        have_jh = bool(inst.game) and any(inst.status(x).startswith("Installed") for x in base_)
        plate_btn(52, 470, "UPDATE TICKED" if have_jh else "INSTALL TICKED", start_install)
        btn("b_small", 52, 540, "Check for updates", lambda: threading.Thread(target=check_updates, daemon=True).start(),
            size=12)
        btn("b_small", 266, 540, "Add desktop shortcut", add_shortcut, size=12)
        add(c.create_text(56, 590, anchor="w", font=(SERIF, 9, "bold"), width=430, tags=("instmsg",),
                          fill=PEN_RED if inst_msg["bad"] else PEN_GREEN, text=inst_msg["text"]))

    def draw_srs_row(y):
        """SRS radio: riaanjutte's IL-2 SimpleRadio Standalone, installed by its own AutoUpdater (no tick: the button
        runs it)"""
        exe, ver, cur = J.srs_status(gval() or None)
        lat = (heads.get("_srs") or "").lstrip("v")

        def vt(v):
            return tuple(int(x) for x in v.split(".") if x.isdigit())
        add(c.create_text(56, y, anchor="w", font=("Segoe UI Emoji", 11), fill=PEN, text="\U0001F4FB"))
        lk = add(c.create_text(82, y, anchor="w", font=(SERIF, 12, "bold underline"), fill=PEN,
                               text="SRS radio (IL-2 SimpleRadio Standalone)"))
        c.tag_bind(lk, "<Button-1>", lambda e: __import__("webbrowser").open(J.SRS_URL))
        c.tag_bind(lk, "<Enter>", lambda e: c.config(cursor="hand2"))
        c.tag_bind(lk, "<Leave>", lambda e: c.config(cursor=""))
        if srs_job["on"]:
            st, col, label = "AutoUpdater running", PEN_ORANGE, "Get SRS"
        elif exe and cur and lat and vt(lat) > vt(ver):
            st, col, label = f"Installed {ver} - Update avail", PEN_ORANGE, "Update SRS"
        elif exe and cur:
            st, col, label = f"Installed {ver}", PEN_GREEN, "Update SRS"
        elif exe:
            st, col, label = f"Old SRS {ver or '?'} - get the new one", PEN_ORANGE, "Get new SRS"
        else:
            st, col, label = "Not installed", "#6a5640", "Get SRS"
        add(c.create_text(82, y + 18, text=st, anchor="w", font=("Courier New", 10, "bold"), fill=col))
        small_btn(690, y + 17, label, get_srs, ink=PEN_GREEN, enabled=not srs_job["on"])

    other_job = {"on": False}                          # the Jungle Hawks launcher is downloading

    def draw_other_row(y):
        """the Jungle Hawks launcher, handled like SRS: link, state, Get / Start"""
        o = J.other_launcher()
        kind, path = J.other_launcher_found(o)
        add(c.create_text(56, y, anchor="w", font=("Segoe UI Emoji", 11), fill=PEN, text="\U0001F334"))
        lk = add(c.create_text(82, y, anchor="w", font=(SERIF, 12, "bold underline"), fill=PEN,
                               text=o.get("name", "Jungle Hawks launcher")))
        c.tag_bind(lk, "<Button-1>", lambda e: __import__("webbrowser").open(o.get("url", "")))
        c.tag_bind(lk, "<Enter>", lambda e: c.config(cursor="hand2"))
        c.tag_bind(lk, "<Leave>", lambda e: c.config(cursor=""))
        if other_job["on"]:
            st, col, label, fn = "Downloading...", PEN_ORANGE, "Get", get_other
        elif kind == "shortcut":
            st, col, label, fn = "On this PC (desktop shortcut)", PEN_GREEN, "Start", start_other
        elif kind == "copy":
            v = J.other_launcher_version(o)
            st, col, label, fn = f"Downloaded {v}".strip() + " - updates itself when it starts", PEN_GREEN, "Start", \
                start_other
        else:
            st, col, label, fn = "Not on this PC", "#6a5640", "Get", get_other
        add(c.create_text(82, y + 18, text=st, anchor="w", font=("Courier New", 10, "bold"), fill=col))
        small_btn(690, y + 17, label, fn, ink=PEN_GREEN, enabled=not other_job["on"])

    def other_say(m, bad=False):
        inst_msg.update(text=m, bad=bad)
        later(lambda: view["tab"] == "install" and c.itemconfig("instmsg", text=m, fill=PEN_RED if bad else PEN_GREEN))

    def get_other():
        if other_job["on"]:
            return
        other_job["on"] = True
        show("install")

        def work():
            try:
                p = J.get_other_launcher(lambda m, p_=None: other_say(m))
                J.start_other_launcher()
                other_say(f"Downloaded and started: {p.parent}")
            except Exception as e:  # noqa: BLE001
                J.log(f"other launcher: {e}")
                other_say(f"Jungle Hawks launcher: {e}", bad=True)
            other_job["on"] = False
            later(lambda: view["tab"] == "install" and not playing["on"] and show("install"))
        threading.Thread(target=work, daemon=True).start()

    def start_other():
        try:
            J.start_other_launcher()
            other_say("Jungle Hawks launcher started.")
        except Exception as e:  # noqa: BLE001
            J.log(f"other launcher: {e}")
            other_say(f"Jungle Hawks launcher: {e}", bad=True)

    def get_srs():
        """download and start riaanjutte's IL2-SRS-AutoUpdater.exe; when SRS is in place, save its path"""
        if srs_job["on"]:
            return
        srs_job["on"] = True

        def say(m, bad=False):
            inst_msg.update(text=m, bad=bad)

            def f():
                if view["tab"] == "install":
                    c.itemconfig("instmsg", text=m, fill=PEN_RED if bad else PEN_GREEN)
                elif view["tab"] == "play":
                    c.itemconfig("playmsg", text=m, fill=PEN_RED if bad else PEN)
            later(f)

        def work():
            try:
                J.get_srs(lambda m, p=None: say(m))
                later(lambda: view["tab"] in ("install", "play") and not playing["on"] and show(view["tab"]))
                say("SRS AutoUpdater started: answer the Windows prompt, then follow the SRS installer.")
                exe = J.srs_after_update(gval() or None)
                say(f"SRS {'.'.join(map(str, J.file_version(exe) or ()))} installed: {exe}" if exe else
                    "The SRS AutoUpdater closed without installing the new SRS.", bad=not exe)
            except Exception as e:  # noqa: BLE001
                J.log(f"SRS: {e}")
                say(f"SRS: {e}", bad=True)
            srs_job["on"] = False
            later(lambda: view["tab"] in ("install", "play") and not playing["on"] and show(view["tab"]))
        threading.Thread(target=work, daemon=True).start()

    def do_uninstall(comp):
        """Uninstall: this one part only, whatever is ticked"""
        if not game_ok() or playing["on"] or view.get("busy"):
            return
        names = J.Installer(comps, gval()).installed_folders(comp)
        cache = [d for d in (J.HOME / "repos" / comp["id"], J.HOME / "assets" / comp["id"]) if d.exists()]
        lines = [f"Uninstall {comp['name']}?", "", "This deletes:"]
        lines += [f"- MODS\\{n}" for n in names]
        if cache:
            lines.append("- its download in the launcher folder (Install downloads it again)")
        lines += ["", "Only this mod. The other mods stay, ticked or not."]
        if not messagebox.askyesno("Uninstall", "\n".join(lines), parent=root):
            return
        view["busy"] = True
        inst_msg.update(text=f"Uninstalling {comp['name']}...", bad=False)
        show("install")

        def work():
            try:
                J.Installer(comps, gval()).uninstall(comp)
                sel[comp["id"]] = False
                heads.pop(comp["id"], None)
                inst_msg.update(text=f"{comp['name']} uninstalled.", bad=False)
            except Exception as e:  # noqa: BLE001
                J.log(f"uninstall {comp['name']}: {e}")
                inst_msg.update(text=f"Uninstall {comp['name']}: {e}", bad=True)
            view.pop("busy", None)
            later(lambda: view["tab"] == "install" and show("install"))
        threading.Thread(target=work, daemon=True).start()

    def add_shortcut():
        def work():
            try:
                J.create_shortcut()
                J.log(f"desktop shortcut made: {J.SHORTCUT_NAME}")
            except Exception as e:  # noqa: BLE001
                J.log(f"desktop shortcut: {e}")
        threading.Thread(target=work, daemon=True).start()

    def show_credits(comp):
        """who made an optional pack: its note, then the credits file that also ships inside the pack"""
        p = J.HERE / comp["credits"]
        txt = p.read_text(encoding="utf-8", errors="replace") if p.exists() else "Credits file missing."
        w = tk.Toplevel(root)
        w.title(f"{comp['name']} - credits")
        w.configure(bg=PAPER)
        w.transient(root)
        w.geometry("620x520")
        tk.Label(w, text=comp["name"], bg=PAPER, fg=PEN, font=(SERIF, 15, "bold")).pack(anchor="w", padx=16, pady=(12, 2))
        tk.Label(w, text=comp.get("note", ""), bg=PAPER, fg="#4a3a26", font=(SERIF, 10), justify="left",
                 wraplength=580).pack(anchor="w", padx=16)
        if comp.get("credits_url"):
            ln = tk.Label(w, text=comp["credits_url"], bg=PAPER, fg=PEN_RED, font=(SERIF, 10, "underline"), cursor="hand2")
            ln.pack(anchor="w", padx=16, pady=4)
            ln.bind("<Button-1>", lambda e: __import__("webbrowser").open(comp["credits_url"]))
        sb = tk.Scrollbar(w)
        sb.pack(side="right", fill="y")
        t = tk.Text(w, wrap="word", bg=CHALK, fg=PEN, font=(SERIF, 10), bd=0, padx=16, pady=10, yscrollcommand=sb.set)
        t.insert("1.0", txt)
        t.config(state="disabled")
        t.pack(fill="both", expand=True)
        sb.config(command=t.yview)
        return w

    root._jh_credits = lambda: show_credits(next(x for x in comps if x.get("credits")))

    def toggle(i):
        sel[i] = not sel.get(i)
        note = next((x.get("tick_note") for x in comps if x["id"] == i), None)
        if note and not view.get("busy"):
            inst_msg.update(text=note if sel[i] else "", bad=False)
        show("install")

    # ---------------- settings: the whole sheet, two columns
    def draw_settings():
        L, R = 52, 520
        g = Path(gval()) if gval() else None
        ok = bool(g and (g / "bin" / "game").exists())
        m = J.modes_state(g) if ok else None
        add(c.create_text(L, 100, text="Paths", anchor="w", font=(SERIF, 17, "bold"), fill=PEN))
        add(c.create_text(L, 134, text="IL-2 folder", anchor="w", font=(SERIF, 12, "bold"), fill=PEN))
        e = tk.Entry(root, textvariable=game, bg=PAPER, fg=PEN, insertbackground=PEN, relief="flat",
                     font=("Courier New", 10, "bold"), highlightthickness=1, highlightbackground="#a89670",
                     highlightcolor=PEN)
        layer["widgets"].append(e)
        add(c.create_window(L, 148, window=e, anchor="nw", width=330, height=26))
        btn("b_tiny", L + 340, 144, "Browse", lambda: (game.set(filedialog.askdirectory() or gval()),
                                                        show("settings")), size=11)
        rows = [("JSGME", g / "JSGME.exe" if ok else "-", "found" if ok and J.jsgme_present(g) else "optional"),
                ("MODS folder", g / "MODS" if ok else "-", "found" if ok and (g / "MODS").exists() else "made on install"),
                ("startup.cfg", g / "data" / "startup.cfg" if ok else "-",
                 "modes = 1" if m == 1 else ("modes off" if m == 0 else "start the game once")),
                ("Download cache", J.HOME / "repos", ""), ("Log file", J.LOG, "")]
        sx = J.srs_exe(g if ok else None)
        add(c.create_text(L, 406, text="SRS client", anchor="w", font=(SERIF, 12, "bold"), fill=PEN))
        sxv = ".".join(map(str, (J.file_version(sx) or ())[:4]))
        sxc = bool(sx) and J.srs_current(sx)
        add(c.create_text(L + 420, 406, text=(f"found {sxv}" if sxc else f"old SRS {sxv} - Get SRS on Install") if sx
                          else "not found - Get SRS on Install", anchor="e", font=(SERIF, 11, "bold"),
                          fill=PEN_GREEN if sxc else PEN_ORANGE if sx else PEN_RED))
        srv = tk.StringVar(value=str(sx or J.load_json(J.STATE, {}).get("_srs_exe", "")))
        se = tk.Entry(root, textvariable=srv, bg=PAPER, fg=PEN, insertbackground=PEN, relief="flat",
                      font=("Courier New", 9, "bold"), highlightthickness=1, highlightbackground="#a89670",
                      highlightcolor=PEN)
        layer["widgets"].append(se)
        add(c.create_window(L, 418, window=se, anchor="nw", width=330, height=22))

        def pick_srs():
            f = filedialog.askopenfilename(title="IL2-SR-ClientRadio.exe", filetypes=[("SRS client", "*.exe")])
            if f:
                J.set_srs_exe(gval() or None, f)
                show("settings")
        btn("b_tiny", L + 340, 414, "Browse", pick_srs, size=11)
        y = 200
        for label, path, state in rows:
            add(c.create_text(L, y, text=label, anchor="w", font=(SERIF, 12, "bold"), fill=PEN))
            if state:
                add(c.create_text(L + 420, y, text=state, anchor="e", font=(SERIF, 11, "bold"),
                                  fill=PEN_GREEN if state in ("found", "modes = 1", "optional") else PEN_RED))
            add(c.create_text(L, y + 19, text=short(path, 58), anchor="w", font=("Courier New", 9, "bold"),
                              fill="#4a3a26"))
            y += 42
        add(c.create_text(R, 100, text="Game setup", anchor="w", font=(SERIF, 17, "bold"), fill=PEN))
        for i, (text, fn) in enumerate((("Enable modes = 1", lambda: act(J.enable_modes)),
                                        ("Install JSGME", lambda: act(J.install_jsgme, cfg.get("jsgme_url", ""),
                                                                      lambda m_, p_=None: None)),
                                        ("Create MODS folder", lambda: act(J.ensure_mods)),
                                        ("Open MODS folder", open_mods),
                                        ("Desktop shortcut", lambda: threading.Thread(
                                            target=lambda: J.create_shortcut(), daemon=True).start()))):
            btn("b_small", R + (i % 2) * 210, 124 + (i // 2) * 44, text, fn, size=11)
        add(c.create_text(R, 258, anchor="nw", font=(SERIF, 9), fill="#4a3a26", width=420,
                          text="modes = 1 goes into data\\startup.cfg ([KEY = system]); the first change keeps "
                               "startup.cfg.bak_jhinstaller. Close the game first."))
        add(c.create_text(R, 306, text="Dedicated server", anchor="w", font=(SERIF, 14, "bold"), fill=PEN))
        btn("b_small", R, 324, "Check server", check_server_dialog, size=11)
        add(c.create_text(R, 372, anchor="nw", font=(SERIF, 9), fill="#4a3a26", width=280,
                          text="Pick the dedicated server's main folder (with bin\\game\\DServer.exe). It compares "
                               "modes, the loader and plugin files, gbml.ini and the plane scripts with your installed "
                               "The 8th Airforce and reads the server's last start log. Read only: it changes nothing."))
        add(c.create_text(L, 462, text="VR runtime", anchor="w", font=(SERIF, 14, "bold"), fill=PEN))
        vrk = J.vr_runtime()
        for i_, (key, label) in enumerate((("auto", "Auto"), ("steamvr", "SteamVR"), ("openxr", "OpenXR"))):
            tick(L + i_ * 120, 490, vrk == key, label, lambda k=key: set_vr_runtime(k))
        det = J.detect_vr()
        route, why = J.vr_route(vrk, det)
        found = "OpenXR: " + (det["openxr"] or "none") + "   OpenVR: " + \
                ("OpenComposite" if det["oc_system"] else "SteamVR" if det["steamvr"] else (det["openvr"] and "other")
                 or "none")
        add(c.create_text(L, 506, anchor="nw", font=("Courier New", 9, "bold"), fill="#4a3a26", width=430,
                          text=f"Found  {found}\nVR goes via {'OpenXR' if route == 'openxr' else 'SteamVR'}: {why}"))
        add(c.create_text(L, 546, anchor="nw", font=(SERIF, 9), fill="#4a3a26", width=430,
                          text="Auto picks from what this PC has. Steam copies always start through Steam. OpenXR "
                               "uses OpenComposite: its system-wide switch if on, else its dll in bin\\game for that "
                               "run only."))

    # ---------------- plugins: GB Mod Loader switches in The 8th Airforce folder's gbml.ini
    def draw_plugins():
        L, R = 52, 560
        g = Path(gval()) if gval() else None
        ok = bool(g and (g / "bin" / "game").exists())
        ini = J.gbml_ini(g) if ok else None
        add(c.create_text(L, 100, text="Plugins", anchor="w", font=(SERIF, 17, "bold"), fill=PEN))
        if not ini or not ini.exists():
            add(c.create_text(L, 136, anchor="nw", font=(SERIF, 11, "bold"), fill=PEN_RED, width=440,
                              text="No The 8th Airforce folder with a gbml.ini in MODS. Install The 8th Airforce first."))
            return
        text = ini.read_bytes().decode("utf-8-sig")
        pend = view.setdefault("gbml", {})          # unsaved ticks: {(section, key): "0"/"1"}

        def cur(section, key):
            return pend.get((section, key), J.gbml_value(text, section, key)) == "1"

        def flip(section, key):
            new = "0" if cur(section, key) else "1"
            if new == J.gbml_value(text, section, key):
                pend.pop((section, key), None)
            else:
                pend[(section, key)] = new
            show("plugins")
        plugins = J.gbml_plugins(text)
        rows = (len(plugins) + 1) // 2
        for i, (name, _, note) in enumerate(plugins):
            x, y = (L, R - 120)[i >= rows], 134 + (i % rows) * 40
            tick(x, y, cur("plugins", name), name, lambda n=name: flip("plugins", n), font=(SERIF, 12, "bold"))
            if note:
                add(c.create_text(x + 26, y + 16, anchor="w", font=(SERIF, 8, "italic"), fill="#4a3a26",
                                  text=(lambda t: t if len(t) <= 54 else t[:51] + "...")(note.split(" = ", 1)[-1])))
        y0 = 134 + rows * 40 + 6
        add(c.create_text(L, y0, text="Multiplayer", anchor="w", font=(SERIF, 14, "bold"), fill=PEN))
        for i, (section, key, label) in enumerate(J.GBML_SWITCHES):
            tick(L + (0, 170, 420)[i], y0 + 28, cur(section, key), label, lambda s=section, k=key: flip(s, k),
                 font=(SERIF, 11, "bold"))
        fp, blocked = J.gbml_last_launch(g)
        status = (f"Last launch: MULTIPLAYER BLOCKED - {blocked}" if blocked else
                  f"Last launch fingerprint {fp}: every player and the server must show the same." if fp else
                  "Online, every player and the server must run the same plugin set: the loader compares them on join.")
        add(c.create_text(L, y0 + 50, anchor="nw", font=(SERIF, 9, "bold"), fill=PEN_RED if blocked else "#4a3a26",
                          width=680, text=status))
        btn("b_small", L, H - 82, f"SAVE PLUGINS ({len(pend)})" if pend else "SAVE PLUGINS", save_plugins, size=12)
        btn("b_small", L + 210, H - 82, "UNDO CHANGES", lambda: (pend.clear(), show("plugins")), size=12)
        btn("b_small", L + 420, H - 82, "PLUGIN FOLDER", lambda: os.startfile(str(ini.parent / "gbml")), size=12)
        add(c.create_text(L, H - 112, anchor="nw", font=(SERIF, 9), fill="#4a3a26", width=680,
                          text=view.get("gbml_msg") or f"Saves {short(ini, 60)}. Close the game first. Play "
                                                      "Multiplayer always uses the 8th's own plugin lines."))

    def save_plugins():
        if not game_ok():
            return
        try:
            view["gbml_msg"] = J.gbml_save(gval(), view.get("gbml", {}))
            view["gbml"] = {}
        except Exception as e:  # noqa: BLE001
            view["gbml_msg"] = f"Not saved: {e}"
            J.log(f"plugins: {e}")
        show("plugins")

    # ---------------- Game Settings: IL-2's graphics settings in data\\startup.cfg (gamesettings.py)
    gs = {"vars": {}, "stamp": None, "msg": "", "bad": False, "vr": 0, "q": 1, "gpu": None, "for": None}

    def gs_say(m, bad=False):
        gs["msg"], gs["bad"] = m, bad
        if view["tab"] == "gamesettings":
            c.itemconfig("gsmsg", text=m, fill=PEN_RED if bad else PEN_GREEN)

    def gs_read():
        """(re)read the file into the page's fields"""
        g = gval()
        gs["vars"], gs["stamp"], gs["for"] = {}, None, g
        if not (g and (Path(g) / "bin" / "game").exists()):
            gs_say("Pick the IL-2 folder on the Settings page first.", True)
            return
        try:
            vals, gs["stamp"] = GS.read(g)
        except Exception as e:  # noqa: BLE001
            gs_say(str(e), True)
            return
        for k, v in vals.items():
            kind = GS.BY_KEY[k][2]
            gs["vars"][k] = tk.StringVar(value=f"{v:g}" if kind != "tick" else str(int(v)))
        gs_say(f"Read {len(vals)} settings from data\\startup.cfg.")

    def gs_values():
        out = {}
        for k, var in gs["vars"].items():
            t = var.get().strip().replace(",", ".")
            try:
                out[k] = GS.check(k, float(t))
            except ValueError as e:
                raise ValueError(str(e) if "could not convert" not in str(e) else
                                 f"{GS.BY_KEY[k][1]}: '{t}' is not a number")
        return out

    def gs_apply():
        try:
            vals = gs_values()
            ch = GS.apply(gval(), vals, J.HOME, gs["stamp"], J.il2_running, J.log)
        except Exception as e:  # noqa: BLE001
            gs_say(str(e), True)
            return
        gs_read()
        names = [GS.BY_KEY[k][1] for k in ch]
        what = ", ".join(names[:4]) + (f" and {len(names) - 4} more" if len(names) > 4 else "")
        gs_say(f"Saved {what}. Undo last save puts the old values back." if ch
               else "Nothing changed: the file already has these values.")
        show("gamesettings")

    def gs_undo():
        b = GS.backups(J.HOME)
        if not b:
            gs_say("No saved settings yet: the launcher saves them before every change.", True)
            return
        when = time.strftime("%d %b %H:%M", time.localtime(b[0].stat().st_mtime))
        try:
            GS.restore(gval(), b[0], J.HOME, J.il2_running, J.log)
        except Exception as e:  # noqa: BLE001
            gs_say(str(e), True)
            return
        b[0].unlink(missing_ok=True)             # used up; the restore saved the replaced values as a new one
        gs_read()
        gs_say(f"Put back the settings saved {when}.")
        show("gamesettings")

    def gs_auto():
        """fill the fields with the Auto optimise values (nothing is saved until Save)"""
        if gs["gpu"] is None:
            gs["gpu"] = GS.gpu_info()
        name, vram = gs["gpu"]
        vals = GS.auto(name, vram, gs["vr"], gs["q"], GS.screen_size((root.winfo_screenwidth(), root.winfo_screenheight())))
        n = 0
        for k, v in vals.items():
            if k in gs["vars"]:
                gs["vars"][k].set(f"{v:g}")
                n += 1
        gs_say(f"Auto optimise filled in {n} settings for {'VR' if gs['vr'] else 'flatscreen'}, "
               f"{GS.QUALITY[gs['q']]}. Check them, then press Save.")
        show("gamesettings")

    def draw_gamesettings():
        if gs["for"] != gval():
            gs_read()
        L, R = 52, 372
        add(c.create_text(L, 100, text="Game Settings", anchor="w", font=(SERIF, 17, "bold"), fill=PEN))
        add(c.create_text(L, 124, anchor="w", font=(SERIF, 9), fill="#4a3a26",
                          text="IL-2's own graphics settings (data\\startup.cfg). Close the game before you save."))
        vars_ = gs["vars"]

        def field(x, y, k, w=8):
            _, label, kind, rng = GS.BY_KEY[k]
            add(c.create_text(x, y, text=label, anchor="w", font=(SERIF, 11, "bold"), fill=PEN))
            if kind == "choice":
                om = tk.OptionMenu(root, vars_[k], *[str(v) for v in rng])
                om.config(bg=PAPER, fg=PEN, activebackground="#f8efd8", relief="flat", highlightthickness=1,
                          highlightbackground="#a89670", font=("Courier New", 10, "bold"), width=4, bd=0)
                om["menu"].config(bg=PAPER, fg=PEN, font=("Courier New", 10, "bold"))
                layer["widgets"].append(om)
                add(c.create_window(x + 200, y, window=om, anchor="w", width=78, height=24))
            else:
                e = tk.Entry(root, textvariable=vars_[k], bg=PAPER, fg=PEN, insertbackground=PEN, relief="flat",
                             font=("Courier New", 10, "bold"), highlightthickness=1, highlightbackground="#a89670",
                             highlightcolor=PEN, justify="right")
                layer["widgets"].append(e)
                add(c.create_window(x + 200, y, window=e, anchor="w", width=78, height=22))

        left = [k for k in ("preset", "shadows_quality", "max_clouds_quality", "mirrors", "land_anisotropy",
                            "grass_distance", "fps_limit", "rescale_target") if k in vars_]
        right = [k for k in ("full_width", "full_height", "or_width", "or_height") if k in vars_]
        for i, k in enumerate(left):
            field(L, 152 + i * 28, k)
        for i, k in enumerate(right):
            field(R, 152 + i * 28, k)
        ticks = [k for k in ("ssao_enable", "bloom_enable", "hdr_enable", "post_sharpen", "vsync", "fullscreen")
                 if k in vars_]
        for i, k in enumerate(ticks):
            on = vars_[k].get() == "1"
            tick(R + (i % 2) * 150, 278 + (i // 2) * 26, on, GS.BY_KEY[k][1],
                 lambda k=k: (vars_[k].set("0" if vars_[k].get() == "1" else "1"), show("gamesettings")))
        if not vars_:
            add(c.create_text(L, 150, anchor="nw", font=(SERIF, 11), fill=PEN_RED, width=600,
                              text="No settings to show. Start the game once (it makes data\\startup.cfg), then "
                                   "press Read again."))
        # Auto optimise (Pingu's 332nd launcher)
        y = 384
        add(c.create_line(L, y - 14, 690, y - 14, fill="#a89670"))
        add(c.create_text(L, y + 4, text="Auto optimise", anchor="w", font=(SERIF, 14, "bold"), fill=PEN))
        gpu = gs["gpu"]
        add(c.create_text(L + 175, y + 5, anchor="w", font=("Courier New", 9, "bold"), fill="#4a3a26",
                          text=(f"{gpu[0] or 'graphics card not found'}  {gpu[1]} GB" if gpu else
                                "reads your graphics card when you press Fill in")))
        for i, (vr, lab) in enumerate(((0, "Flatscreen"), (1, "VR"))):
            tick(L + i * 140, y + 34, gs["vr"] == vr, lab,
                 lambda vr=vr: (gs.__setitem__("vr", vr), show("gamesettings")), font=(SERIF, 11, "bold"))
        for i, lab in enumerate(GS.QUALITY):
            tick(L + 230 + i * 145, y + 34, gs["q"] == i, lab,
                 lambda i=i: (gs.__setitem__("q", i), show("gamesettings")), font=(SERIF, 11, "bold"))
        btn("b_small", L, y + 56, "Fill in", gs_auto, size=11)
        add(c.create_text(L + 214, y + 74, anchor="w", font=(SERIF, 9), fill="#4a3a26", width=420,
                          text="Fills the fields from your graphics card's memory and the choices above. Nothing is "
                               "saved until you press Save."))
        # save / read / undo
        y = 502
        add(c.create_line(L, y - 10, 690, y - 10, fill="#a89670"))
        btn("b_small", L, y, "Save", gs_apply, size=12)
        btn("b_small", L + 210, y, "Read again", lambda: (gs_read(), show("gamesettings")), size=11)
        nb = len(GS.backups(J.HOME))
        btn("b_small", L + 420, y, f"Undo last save ({nb})" if nb else "Undo last save", gs_undo, size=11)
        add(c.create_text(L, y + 62, text=gs["msg"], anchor="w", font=(SERIF, 10, "bold"), width=640,
                          fill=PEN_RED if gs["bad"] else PEN_GREEN, tags=("gsmsg",)))

    def act(fn, *a):
        if not game_ok():
            return

        def work():
            try:
                fn(gval(), *a)
            except Exception as e:  # noqa: BLE001
                J.log(f"setup: {e}")
            later(lambda: show("settings"))
        threading.Thread(target=work, daemon=True).start()

    def check_server_dialog():
        if not game_ok():
            return
        st_ = J.load_json(J.STATE, {})
        d_ = filedialog.askdirectory(title="Dedicated server main folder (has bin\\game\\DServer.exe)",
                                     initialdir=st_.get("_server_dir") or gval())
        if not d_:
            return
        st_ = J.load_json(J.STATE, {})
        st_["_server_dir"] = d_
        J.save_state(st_)
        try:
            res = J.server_check(gval(), d_)
        except Exception as e:  # noqa: BLE001
            J.log(f"server check: {e}")
            res = [(False, f"Could not check: {e}")]
        return server_report(d_, res)

    def server_report(folder, res):
        w = tk.Toplevel(root)
        w.title("Pingus 8th AF - server check")
        w.configure(bg=PAPER)
        w.transient(root)
        w.geometry("700x560")
        bad = sum(1 for o, _ in res if o is False)
        tk.Label(w, text="Server check: " + (f"{bad} problem(s)" if bad else "no problems found"), bg=PAPER,
                 fg=PEN_RED if bad else PEN_GREEN, font=(SERIF, 16, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(w, text=folder, bg=PAPER, fg="#4a3a26", font=("Courier New", 9, "bold")).pack(anchor="w", padx=16)
        sb = tk.Scrollbar(w)
        sb.pack(side="right", fill="y")
        t = tk.Text(w, wrap="word", bg=CHALK, fg=PEN, font=(SERIF, 10), bd=0, padx=14, pady=10, yscrollcommand=sb.set)
        t.tag_configure("ok", foreground=PEN_GREEN)
        t.tag_configure("bad", foreground=PEN_RED, font=(SERIF, 10, "bold"))
        for o, line in sorted(res, key=lambda r: {False: 0, None: 1, True: 2}[r[0]]):
            t.insert("end", ("OK    " if o else "FAIL  " if o is False else "info  ") + line + "\n",
                     "ok" if o else "bad" if o is False else "")
        t.config(state="disabled")
        t.pack(fill="both", expand=True)
        sb.config(command=t.yview)
        return w

    def game_ok():
        g = gval()
        if not g or not (Path(g) / "bin" / "game").exists():
            show("settings")
            return False
        return True

    prompt_open = {"w": None}

    def check_updates():
        g_ = gval()
        inst_ = J.Installer(comps, g_) if g_ and (Path(g_) / "MODS").is_dir() else None
        for comp in comps:
            if not comp.get("waiting") and (comp["id"] in J.load_json(J.STATE, {})
                                            or (inst_ and inst_.unrecorded(comp))):
                heads[comp["id"]] = J.remote_head(comp)
        heads["_srs"] = J.srs_latest()
        later(lambda: view["tab"] in ("install", "play") and not playing["on"] and show(view["tab"]))
        g_ = gval()
        if not g_ or playing["on"]:
            return
        inst_ = J.Installer(comps, g_)
        base = [x for x in comps if x.get("group") == "base"
                and inst_.status(x, heads.get(x["id"])) == "Installed - Update avail"][:1]
        if not base:
            return
        try:
            man = J.assets_manifest(base[0])[0]
        except Exception as e:  # noqa: BLE001
            J.log(f"update popup: {str(e)[:160]}")
            man = {"version": heads.get(base[0]["id"])}
        skipped = J.load_json(J.STATE, {}).get("_skip_update")
        if not man.get("required") and skipped in (heads.get(base[0]["id"]), man.get("version")):
            return                                  # a "required" manifest ignores SKIP (game-build plugin fixes)
        notes = J.mod_changelog(J.latest_changelog())
        later(lambda: update_prompt(man, notes))

    def update_prompt(man, notes):
        """"Update to The 8th Airforce x.y.z": the changelog, UPDATE and SKIP. It stays until closed; SKIP hides this version for good,
        closing the window only until the next start."""
        if playing["on"] or prompt_open["w"] is not None:
            return
        name = J.jh_version_name(man) or "the latest version"
        w = tk.Toplevel(root)
        prompt_open["w"] = w
        w.title("Pingus 8th AF - update available")
        w.configure(bg=PAPER)
        w.transient(root)
        w.resizable(False, False)

        def close():
            prompt_open["w"] = None
            try:
                w.grab_release()
            except tk.TclError:
                pass
            w.destroy()
        w.protocol("WM_DELETE_WINDOW", close)
        tk.Label(w, text=f"Update to {name}", bg=PAPER, fg=PEN, font=(SERIF, 18, "bold")).pack(anchor="w", padx=18,
                                                                                            pady=(16, 2))
        sub = (man.get("label") or "").replace(name, "", 1).strip(" -:\"") if man.get("label") else ""
        if sub:
            tk.Label(w, text=sub, bg=PAPER, fg=PEN_GREEN, font=(SERIF, 11, "bold"), wraplength=520,
                     justify="left").pack(anchor="w", padx=18)
        fr = tk.Frame(w, bg=PAPER)
        fr.pack(fill="both", padx=18, pady=10)
        sb = tk.Scrollbar(fr)
        sb.pack(side="right", fill="y")
        t = tk.Text(fr, wrap="word", bg=CHALK, fg=PEN, font=(SERIF, 10), bd=0, padx=12, pady=10, width=64, height=16,
                    yscrollcommand=sb.set)
        t.insert("1.0", notes or "No changelog available.")
        t.config(state="disabled")
        t.pack(side="left", fill="both")
        sb.config(command=t.yview)
        row = tk.Frame(w, bg=PAPER)
        row.pack(fill="x", padx=18, pady=(0, 16))

        required = bool(man.get("required"))

        def do_update():
            close()
            start_install(only_base=True)
        if required:                                # no SKIP: closing the window starts the update too
            w.protocol("WM_DELETE_WINDOW", do_update)

        def skip():
            s = J.load_json(J.STATE, {})
            s["_skip_update"] = man.get("version")
            J.save_state(s)
            J.log(f"update {man.get('version')}: skipped")
            close()
        tk.Button(row, text="UPDATE", command=do_update, bg=PEN_GREEN, fg=CHALK, activebackground=GREEN,
                  font=(SERIF, 12, "bold"), relief="flat", padx=22, pady=6, cursor="hand2").pack(side="left")
        if required:
            tk.Label(row, text="Required: the game was updated and this version is needed to play.", bg=PAPER,
                     fg=PEN, font=(SERIF, 10), wraplength=300, justify="right").pack(side="right")
        else:
            tk.Button(row, text="SKIP", command=skip, bg=PAPER, fg=PEN, font=(SERIF, 12, "bold"), relief="groove",
                      padx=22, pady=6, cursor="hand2").pack(side="right")
        w.update_idletasks()
        w.geometry(f"+{root.winfo_rootx() + max(0, (root.winfo_width() - w.winfo_width()) // 2)}"
                   f"+{root.winfo_rooty() + max(0, (root.winfo_height() - w.winfo_height()) // 3)}")
        try:
            w.grab_set()
        except tk.TclError:
            pass
        w.focus_set()

    # ---------------- downloader (pops out)
    def popout(title, bg_name, parts, on_done=None):
        w = tk.Toplevel(root)
        w.title(title)
        w.resizable(False, False)
        w.transient(root)
        PW, PH = 760, 440
        d = tk.Canvas(w, width=PW, height=PH, highlightthickness=0, bg=DARK)
        d.pack()
        # old-photo background; progress sweeps the colour picture in from the left (the bar is the colour)
        imgs[bg_name] = art(bg_name)
        old = art(bg_name.replace(".png", "_old.png"))
        if imgs[bg_name]:
            d.create_image(0, 0, image=imgs[bg_name], anchor="nw")
        sweep = {"img": None, "item": None, "x": -1, "old": old}
        edge = d.create_line(0, 0, 0, PH, fill="#fff3d6", width=2, state="hidden")

        def sweep_to(pct_):
            x = int(PW * max(0.0, min(100.0, pct_)) / 100)
            if not old or x == sweep["x"]:
                return
            sweep["x"] = x
            if sweep["item"]:
                d.delete(sweep["item"])
                sweep["item"] = None
            if x < PW:
                piece = tk.PhotoImage(width=PW - x, height=PH)
                piece.tk.call(piece, "copy", old, "-from", x, 0, PW, PH, "-to", 0, 0)
                sweep["img"] = piece
                sweep["item"] = d.create_image(x, 0, image=piece, anchor="nw")
                d.tag_lower(sweep["item"])
                d.tag_lower(sweep["item"])
                d.tag_raise(sweep["item"], "bgimg") if d.find_withtag("bgimg") else None
            d.coords(edge, x, 0, x, PH)
            d.itemconfig(edge, state="normal" if 0 < x < PW else "hidden")
        if imgs[bg_name]:
            d.itemconfig(d.find_all()[0], tags=("bgimg",))
        sweep_to(0)
        d.create_text(40, 168, text=title, anchor="w", font=F_H1, fill=INK, width=PW - 80)
        part = d.create_text(40, 250, text="", anchor="w", font=F_H2, fill=INK)
        pct = d.create_text(PW - 40, 262, text="0%", anchor="e", font=F_BIG, fill=INK)
        rrect(d, 40, 296, PW - 40, 306, 5, fill="", outline="#fff3d6", width=1)

        class _Bar:
            def set(self, v):
                sweep_to(v)
        bar = _Bar()
        msg = d.create_text(40, 322, text="Starting...", anchor="w", font=F_SMALL, fill=DIM, width=PW - 80)
        logl = d.create_text(40, 346, text="", anchor="nw", font=F_MONO, fill=FAINT, width=PW - 80)
        lines = []
        close = Button(d, PW - 170, PH - 58, 130, 38, "Close", w.destroy, primary=False, font=F_TXT)
        close.enable(False)
        state = {"done": 0, "n": len(parts)}

        def ui(fn):                               # nothing for a closed popout (its canvas is gone)
            later(lambda: w.winfo_exists() and fn())

        def on_log(line):
            lines.append(line[9:] if len(line) > 9 else line)
            ui(lambda: d.itemconfig(logl, text="\n".join(lines[-5:])))

        def prog(m, p=None):
            def f():
                d.itemconfig(msg, text=m)
                if p is not None:
                    tot = (state["done"] * 100 + p) / max(1, state["n"])
                    bar.set(tot)
                    d.itemconfig(pct, text=f"{tot:.0f}%")
            ui(f)
        J._log_sink.append(on_log)

        def finish(text):
            J._log_sink.remove(on_log)
            ui(lambda: (d.itemconfig(msg, text=text), close.enable(True)))
            if on_done:
                later(on_done)
        return w, d, part, prog, state, finish

    def start_install(only_base=False):
        if not game_ok():
            return
        inst = J.Installer(comps, gval())
        if only_base:                                 # "Update available" on the Play page: the installed 8th
            chosen = [x for x in comps if x.get("group") == "base" and (x["id"] in J.load_json(J.STATE, {})
                                                                        or inst.unrecorded(x))][:1]
        else:
            chosen = [x for x in comps if sel.get(x["id"])]
            # a ticked standalone mod that is installed and current is left alone (ticked only to show it is there)
            chosen = [x for x in chosen if x.get("group") == "base" or not heads.get(x["id"])
                      or inst.status(x, heads[x["id"]]) != "Installed"]
        todo = [x for x in chosen if not x.get("waiting")]
        for x in chosen:
            if x.get("waiting"):
                J.log(f"{x['name']}: not released yet - skipped")
        if not todo:
            J.log("nothing to install: select a released part")
            show("install")
            return
        s = J.load_json(J.STATE, {})
        s["_game"] = gval()
        J.save_state(s)
        w, d, part, prog, state, finish = popout("Downloading", "bg_download.png", todo, lambda: show("install"))

        def work():
            errs = []
            g = gval()
            J.ensure_mods(g)
            if not J.jsgme_present(g):
                try:
                    J.install_jsgme(g, cfg.get("jsgme_url", ""), prog)
                except Exception as e:  # noqa: BLE001
                    J.log(f"JSGME: {e}")
            for comp in todo:
                later(lambda n=comp["name"]: d.itemconfig(part, text=n))
                try:
                    J.Installer(comps, g).install(comp, prog)
                    heads[comp["id"]] = J.load_json(J.STATE, {})[comp["id"]]["commit"]
                except Exception as e:  # noqa: BLE001
                    errs.append(comp["name"])
                    J.log(f"FAILED {comp['name']}: {e}")
                state["done"] += 1
            finish(J.install_done_text(g) if not errs
                   else "Problems with: " + ", ".join(errs) + " - see the log file in Settings.")
        threading.Thread(target=work, daemon=True).start()

    def startup_recover():
        try:
            m_ = J.recover()
        except Exception as e:  # noqa: BLE001
            J.log(f"recover: {e}")
            m_ = None
        if m_:
            later(lambda: view["tab"] == "play" and show("play"))
    root._jh_view = view
    root._jh_choose, root._jh_launch = choose_mods, launch_window
    root._jh_show, root._jh_server_report = show, server_report
    root._jh_cards = (card_big, poster_flip, open_mod)          # for the screenshot harness
    root._jh_gs = (gs_auto, gs_apply, gs_undo)
    show("play")
    threading.Thread(target=startup_recover, daemon=True).start()
    threading.Thread(target=J.ensure_shortcut, daemon=True).start()
    threading.Thread(target=check_updates, daemon=True).start()
    J.log(f"Pingus 8th AF - Launcher {J.VERSION} started")
    if "--shot" in sys.argv:
        shots(root, c, show, popout, Path(sys.argv[sys.argv.index("--shot") + 1]))
    root.mainloop()


def shots(root, c, show, popout, out):
    """docs: render the views to PNG (main, install, settings, downloader mid-run, plugins, launch windows) and close. Windows are read with
    PrintWindow (no topmost, no focus grab); run only while IL-2 is closed."""
    import ctypes
    from PIL import Image

    def grab(win, name):
        win.update()
        import time
        time.sleep(0.3)
        u, g = ctypes.windll.user32, ctypes.windll.gdi32
        hwnd = u.GetParent(win.winfo_id()) or win.winfo_id()
        rc = (ctypes.c_long * 4)()                        # whole window incl. title bar: PrintWindow draws all of it
        if u.GetWindowRect(hwnd, rc):
            w, h = rc[2] - rc[0], rc[3] - rc[1]
        else:
            w, h = win.winfo_width(), win.winfo_height()
        hdc = u.GetDC(hwnd)
        mdc = g.CreateCompatibleDC(hdc)
        bmp = g.CreateCompatibleBitmap(hdc, w, h)
        g.SelectObject(mdc, bmp)
        u.PrintWindow(hwnd, mdc, 2)                       # PW_RENDERFULLCONTENT
        buf = ctypes.create_string_buffer(w * h * 4)
        hdr = (ctypes.c_uint32 * 10)(40, w, (-h) & 0xFFFFFFFF, 1 | (32 << 16), 0, 0, 0, 0, 0, 0)
        g.GetDIBits(mdc, bmp, 0, h, buf, hdr, 0)
        Image.frombuffer("RGB", (w, h), buf, "raw", "BGRX", 0, 1).save(out / name)
        g.DeleteObject(bmp)
        g.DeleteDC(mdc)
        u.ReleaseDC(hwnd, hdc)

    def demo_dl():
        w, d, part, prog, state, finish = popout("Downloading", "bg_download.png", [1])
        d.itemconfig(part, text="The 8th Airforce")
        for ln in ("The 8th Airforce: downloading (release)", "The 8th Airforce: receiving", "The 8th Airforce: unpacking"):
            J.log(ln)
        prog("The 8th Airforce: 380 MB of 598 MB | 18.4 MiB/s", 62)
        root.after(900, lambda: grab(w, "ui_downloader.png"))
        root.after(1300, lambda: (finish("demo"), w.destroy()))
    root.after(1500, lambda: grab(root, "ui_play.png"))
    root.after(2000, lambda: show("install"))
    root.after(2500, lambda: grab(root, "ui_install.png"))
    root.after(2700, lambda: (lambda w: root.after(200, lambda: (grab(w, "ui_credits.png"), w.destroy())))(root._jh_credits()))
    root.after(3300, lambda: show("settings"))
    root.after(3600, lambda: grab(root, "ui_settings.png"))
    root.after(6400, lambda: (root._jh_view.__setitem__("poster_small", True), show("play")))
    root.after(6800, lambda: grab(root, "ui_play_poster_small.png"))
    root.after(7200, lambda: (root._jh_view.__setitem__("poster_small", False), show("install")))
    root.after(7400, demo_dl)
    root.after(10500, lambda: show("plugins"))
    root.after(10800, lambda: grab(root, "ui_plugins.png"))

    def when_ready(w, name, then, tries=100):
        """grab a launch window once its plan is filled in (the 'Checking...' label replaced), then go on"""
        if len(w.winfo_children()) > 1 or tries <= 0:
            grab(w, name)
            w.destroy()
            root.after(300, then)
        else:
            root.after(300, lambda: when_ready(w, name, then, tries - 1))

    def choose_shot():
        w = root._jh_choose()
        if w:
            root.after(700, lambda: (grab(w, "ui_choose_mods.png"), w.destroy()))
        root.after(1200, lambda: when_ready(root._jh_launch(False), "ui_launch_sp.png", mp_shot))

    def mp_shot():
        when_ready(root._jh_launch(True), "ui_launch_mp.png", root.destroy)
    root.after(11300, lambda: (show("play"), choose_shot()))
