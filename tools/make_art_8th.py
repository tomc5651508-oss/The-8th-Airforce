r"""Builds the Mighty 8th launcher art (art\desk_play.png, desk_install.png, desk_settings.png, bg_download(_old).png,
poster_support(_hover).png, m8_launch.ico, cap_logo.png) from:
  --jh    the Jungle Hawks launcher art folder (desk / sheet / binder / wood, no Pacific content is kept: the right-hand
          collage area is rebuilt from the desk wood)
  --eighth  The 8th Airforce mod folder data\swf\il2\eighthaf (logo_big.png, startup.png, loading\NN.png)
  --cap   Pingu's Campaign Manager ui\station\us-officer-cap.png (the USAAF officer cap = the launcher logo)
  --out   the launcher art folder to write
Developer tool (Pillow). usage: python -I make_art_8th.py --jh .. --eighth .. --cap .. --out ..
"""
import argparse
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

W, H = 1000, 640
FONT_B = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
FONT_BI = "/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf"


def wood_fill(src, x0):
    """the desk wood for everything right of x0: the clean top-left strip (x 0-560, rows 0-58, no props on it) laid
    side by side and stacked down the page; alternate bands mirrored and rolled so the planks do not repeat in a
    visible grid"""
    strip = src.crop((0, 0, 560, 58))
    row = Image.new("RGB", (560 * 3, 58))
    for i in range(3):
        row.paste(strip if i % 2 == 0 else ImageOps.mirror(strip), (560 * i, 0))
    out = src.copy()
    y, k = 0, 0
    while y < H:
        off = (k * 191) % 560
        band = row.crop((off, 0, off + (W - x0), 58))
        if k % 2:
            band = ImageOps.flip(band)
        band = ImageEnhance.Brightness(band).enhance(0.93 + 0.04 * (k % 3))
        out.paste(band, (x0, y))
        y += 56
        k += 1
    return out


def binder_fix(img, top, bottom, clean=(330, 420)):
    """rebuild the binder cover strip (x 494-614) between top and bottom from a clean slice of the same cover"""
    sl = img.crop((494, clean[0], 614, clean[1]))
    y = top
    while y < bottom:
        h = min(sl.height, bottom - y)
        img.paste(sl.crop((0, 0, 120, h)), (494, y))
        y += h
    return img


def shadow(layer, off=(6, 8), blur=7, alpha=120):
    a = layer.split()[3]
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    sh.putalpha(a.point(lambda v: v * alpha // 255))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    can = Image.new("RGBA", (layer.width + off[0] + blur * 2, layer.height + off[1] + blur * 2), (0, 0, 0, 0))
    can.alpha_composite(sh, (off[0] + blur, off[1] + blur))
    can.alpha_composite(layer, (blur, blur))
    return can


def photo(src, box, size, angle, border=12, bottom=34):
    """an old print: crop of a screenshot, cream border, wider bottom edge, slight warm tone, rotated"""
    im = Image.open(src).convert("RGB").crop(box).resize(size, Image.LANCZOS)
    im = ImageEnhance.Color(im).enhance(0.88)
    pw, ph = size[0] + border * 2, size[1] + border + bottom
    card = Image.new("RGBA", (pw, ph), (240, 234, 218, 255))
    card.paste(im, (border, border))
    d = ImageDraw.Draw(card)
    d.rectangle((0, 0, pw - 1, ph - 1), outline=(205, 196, 172, 255))
    return shadow(card.rotate(angle, expand=True, resample=Image.BICUBIC))


def place(base, layer, x, y):
    base.alpha_composite(layer, (int(x), int(y)))


def logo(eighth, width):
    lg = Image.open(eighth / "logo_big.png").convert("RGBA")
    return lg.resize((width, round(lg.height * width / lg.width)), Image.LANCZOS)


def cap(cap_png, width):
    c = Image.open(cap_png).convert("RGBA")
    c = c.crop(c.split()[3].getbbox())
    return c.resize((width, round(c.height * width / c.width)), Image.LANCZOS)


def map_card(eighth, size, angle):
    """a briefing-sheet card: a loading-screen sky at low colour under a typed heading"""
    card = Image.new("RGBA", size, (232, 224, 200, 255))
    d = ImageDraw.Draw(card)
    f = ImageFont.truetype(FONT_B, 22)
    fs = ImageFont.truetype(FONT_B, 14)
    d.text((22, 18), "VIII BOMBER COMMAND", font=f, fill=(40, 30, 20, 255))
    d.text((22, 48), "FIELD ORDER  -  MISSION BRIEFING", font=fs, fill=(90, 30, 20, 255))
    d.line((22, 70, size[0] - 22, 70), fill=(120, 100, 70, 255), width=2)
    for i in range(9):
        d.line((22, 92 + i * 22, size[0] - 22 - (i * 37) % 90, 92 + i * 22), fill=(150, 135, 105, 255), width=1)
    d.rectangle((0, 0, size[0] - 1, size[1] - 1), outline=(190, 178, 150, 255))
    return shadow(card.rotate(angle, expand=True, resample=Image.BICUBIC), alpha=100)


PAPER_R = 716          # right edge of the paper on the Play / Install desks (Pingu 15 Dec: reach past the last tab and
                       # leave room for a column of buttons down the right side of the sheet)


def wide_sheet(jh, right):
    """the paper sheet with its binder underlay, cut from the Jungle Hawks Settings desk (one full-width sheet: paper
    x 22-977, y 62-603, binder underlay to x ~991, y ~620) and narrowed so the paper ends at x = right: the left part
    is kept and the sheet's own right edge (last 60 px of paper + binder edge) moved in. -> RGBA layer for (12, 60)"""
    blk = Image.open(jh / "desk_settings.png").convert("RGBA").crop((12, 60, 996, 624))
    cut = 977 - 12 - 60                      # where the kept right edge starts in the block
    left_w = right - 12 - 60
    out = Image.new("RGBA", (left_w + blk.width - cut, blk.height), (0, 0, 0, 0))
    out.paste(blk.crop((0, 0, left_w, blk.height)), (0, 0))
    out.paste(blk.crop((cut, 0, blk.width, blk.height)), (left_w, 0))
    m = Image.new("L", out.size, 0)          # the binder's rounded outline; the wood around it comes from the desk
    ImageDraw.Draw(m).rounded_rectangle((0, 0, out.width - 1 - (blk.width - (991 - 12)), out.height - 5), 8, fill=255)
    out.putalpha(m)
    return out


def desk(jh, eighth, cap_png, which):
    """Play / Install desk: one wood surface across the whole window (no seam), the wide paper sheet on the left, the
    8th's photos, logo and Pingu's cap on the right"""
    base = Image.open(jh / "desk_install.png").convert("RGB")
    img = wood_fill(base, 0).convert("RGBA")
    img.alpha_composite(wide_sheet(jh, PAPER_R), (12, 60))
    ld = eighth / "loading"
    if which == "play":
        lg = logo(eighth, 262)
        place(img, shadow(lg, (3, 4), 4, 140), 728, 8)
        place(img, map_card(eighth, (230, 250), 4), 724, 104)
        place(img, photo(ld / "01.png", (760, 260, 1920, 1000), (206, 134), -4), 752, 196)
        place(img, photo(ld / "15.png", (680, 300, 1920, 1035), (190, 112), 5), 712, 352)
        place(img, shadow(cap(cap_png, 120), (4, 6), 5, 110), 690, 520)
    elif which == "install":
        lg = logo(eighth, 262)
        place(img, shadow(lg, (3, 4), 4, 140), 728, 8)
        place(img, photo(ld / "10.png", (680, 350, 1920, 1080), (220, 132), 4), 722, 112)
        place(img, photo(ld / "14.png", (0, 330, 1300, 1052), (206, 116), -5), 728, 262)
        place(img, shadow(cap(cap_png, 120), (4, 6), 5, 110), 690, 520)
    return img.convert("RGB")


def download_bg(eighth):
    im = Image.open(eighth / "startup.png").convert("RGB")
    im = ImageOps.fit(im, (760, 440), Image.LANCZOS, centering=(0.5, 0.45))
    old = ImageOps.grayscale(im).convert("RGB")
    old = Image.blend(old, Image.new("RGB", old.size, (112, 86, 52)), 0.28)
    old = ImageEnhance.Contrast(old).enhance(0.85)
    return im, old


def poster(eighth):
    """support poster in the wartime 'Keep 'em flying' style: a B-17 photo, red headline, the coffee line"""
    pw, ph = 160, 220
    src = Image.open(eighth / "loading" / "07.png").convert("RGB")
    pic = ImageOps.fit(src.crop((700, 240, 1920, 1000)), (pw, 150), Image.LANCZOS, centering=(0.45, 0.5))
    pic = ImageEnhance.Color(pic).enhance(0.75)
    p = Image.new("RGB", (pw, ph), (236, 226, 200))
    p.paste(pic, (0, 0))
    d = ImageDraw.Draw(p)
    d.rectangle((0, 150, pw, ph), fill=(236, 226, 200))
    f1 = ImageFont.truetype(FONT_BI, 17)
    f2 = ImageFont.truetype(FONT_B, 15)
    f3 = ImageFont.truetype(FONT_B, 10)
    d.text((pw // 2, 132), "Keep 'em flying!", font=f1, fill=(255, 250, 235), anchor="mm", stroke_width=2,
           stroke_fill=(120, 20, 16))
    d.rectangle((0, 152, pw, 156), fill=(178, 34, 34))
    d.rectangle((0, 157, pw, 160), fill=(30, 50, 110))
    d.text((pw // 2, 178), "SUPPORT PINGU!", font=f2, fill=(30, 30, 30), anchor="mm")
    d.text((pw // 2, 200), "BUY HIM A COFFEE TODAY!", font=f3, fill=(170, 28, 20), anchor="mm")
    d.rectangle((0, 0, pw - 1, ph - 1), outline=(120, 100, 70))
    hov = p.resize((172, 236), Image.LANCZOS)
    return p, hov


MORE = (  # "More from Pingu" posters (Pingu 15 Dec 2026): key, JH README picture, title, line 1, line 2
    ("jh", "zero-beach.jpg", "JUNGLE HAWKS", "The Pacific war", "built into IL-2"),
    ("impactfx", "fx-fireball.jpg", "IMPACT FX", "Fire, smoke and hits", "for the stock game"),
    ("bbai", "ai-formation.jpg", "BETTER BOX AI", "AI that flies", "as a flight"),
    ("sound", "guns-tracer.jpg", "SOUND REWORK", "Guns and engines", "you can feel"),
)


def more_poster(pic_path, title, l1, l2, s=1.0, action="CLICK TO INSTALL"):
    """a "More from Pingu" mod card, 160x220 (s=1) or drawn again at scale s (the mouse-over size)"""
    def k(v):
        return int(round(v * s))
    pw, ph = k(160), k(220)
    p = Image.new("RGB", (pw, ph), (236, 226, 200))
    d = ImageDraw.Draw(p)
    d.rectangle((0, 0, pw, k(22)), fill=(30, 50, 110))
    d.text((pw // 2 - k(12), k(11)), "MORE FROM PINGU", font=ImageFont.truetype(FONT_B, k(12)), fill=(245, 238, 220),
           anchor="mm")
    pic = ImageOps.fit(Image.open(pic_path).convert("RGB"), (pw, k(112)), Image.LANCZOS)
    p.paste(ImageEnhance.Color(pic).enhance(0.8), (0, k(22)))
    d.rectangle((0, k(134), pw, k(138)), fill=(178, 34, 34))
    d.text((pw // 2, k(156)), title, font=ImageFont.truetype(FONT_B, k(16)), fill=(30, 30, 30), anchor="mm")
    f = ImageFont.truetype(FONT_BI, k(12))
    d.text((pw // 2, k(178)), l1, font=f, fill=(60, 45, 30), anchor="mm")
    d.text((pw // 2, k(193)), l2, font=f, fill=(60, 45, 30), anchor="mm")
    d.text((pw // 2, k(210)), action, font=ImageFont.truetype(FONT_B, k(9)), fill=(170, 28, 20), anchor="mm")
    d.rectangle((0, 0, pw - 1, ph - 1), outline=(120, 100, 70), width=max(1, k(1)))
    return p


DONATE_ANGLES = (-9, -6, -3, 3, 6, 9)


def donate_card(eighth, s=1.0):
    """the small support card (half the mod cards: 80x110), its own layout so the words stay readable"""
    def k(v):
        return int(round(v * s))
    pw, ph = k(80), k(110)
    src = Image.open(eighth / "loading" / "07.png").convert("RGB")
    pic = ImageOps.fit(src.crop((700, 240, 1920, 1000)), (pw, k(58)), Image.LANCZOS, centering=(0.45, 0.5))
    p = Image.new("RGBA", (pw, ph), (236, 226, 200, 255))
    p.paste(ImageEnhance.Color(pic).enhance(0.75), (0, 0))
    d = ImageDraw.Draw(p)
    d.rectangle((0, k(58), pw, k(60)), fill=(178, 34, 34))
    d.rectangle((0, k(61), pw, k(62)), fill=(30, 50, 110))
    d.text((pw // 2, k(74)), "SUPPORT", font=ImageFont.truetype(FONT_B, k(12)), fill=(30, 30, 30), anchor="mm")
    d.text((pw // 2, k(88)), "PINGU!", font=ImageFont.truetype(FONT_B, k(12)), fill=(30, 30, 30), anchor="mm")
    d.text((pw // 2, k(102)), "BUY A COFFEE", font=ImageFont.truetype(FONT_B, k(8)), fill=(170, 28, 20), anchor="mm")
    d.rectangle((0, 0, pw - 1, ph - 1), outline=(120, 100, 70))
    return p


def page_sound(path, rate=22050):
    """a short paper page-turn: filtered noise with a quick swell and a soft slap at the end; made here (no recording,
    nothing to license)"""
    import struct
    import wave
    rnd = random.Random(15)
    n = int(rate * 0.42)
    out, lp, lp2 = [], 0.0, 0.0
    for i in range(n):
        t = i / n
        env = (t / 0.55) ** 1.6 if t < 0.55 else max(0.0, 1 - (t - 0.55) / 0.45) ** 2.2
        x = rnd.uniform(-1, 1)
        lp += 0.35 * (x - lp)                      # rustle: low-passed noise
        lp2 += 0.08 * (lp - lp2)
        v = (lp - lp2) * env * 0.9
        if 0.78 < t < 0.84:                        # the page settling
            v += rnd.uniform(-1, 1) * 0.5 * (1 - abs(t - 0.81) / 0.03)
        out.append(max(-1.0, min(1.0, v)))
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"".join(struct.pack("<h", int(v * 30000)) for v in out))


def icon(cap_png, out):
    c = Image.open(cap_png).convert("RGBA")
    c = c.crop(c.split()[3].getbbox())
    s = max(c.size)
    sq = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    sq.alpha_composite(c, ((s - c.width) // 2, (s - c.height) // 2))
    sq = sq.resize((256, 256), Image.LANCZOS)
    sq.save(out, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    return sq


def main():
    ap = argparse.ArgumentParser()
    for a in ("jh", "eighth", "cap", "out"):
        ap.add_argument("--" + a, required=True)
    a = ap.parse_args()
    jh, eighth, cap_png, out = Path(a.jh), Path(a.eighth), Path(a.cap), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    random.seed(8)
    desk(jh, eighth, cap_png, "play").save(out / "desk_play.png", optimize=True)
    desk(jh, eighth, cap_png, "install").save(out / "desk_install.png", optimize=True)
    Image.open(jh / "desk_settings.png").save(out / "desk_settings.png", optimize=True)   # plain sheet, no JH content
    im, old = download_bg(eighth)
    im.save(out / "bg_download.png", optimize=True)
    old.save(out / "bg_download_old.png", optimize=True)
    p, hov = poster(eighth)
    p.save(out / "poster_support.png", optimize=True)
    hov.save(out / "poster_support_hover.png", optimize=True)
    for key, pic, title, l1, l2 in MORE:
        act = "CLICK TO GET IT" if key == "jh" else "CLICK TO INSTALL"
        more_poster(jh.parent / "docs" / "images" / pic, title, l1, l2, 1.0, act).save(out / f"poster_{key}.png",
                                                                                      optimize=True)
        more_poster(jh.parent / "docs" / "images" / pic, title, l1, l2, 1.6, act).save(out / f"poster_{key}_big.png",
                                                                                      optimize=True)
        (out / f"poster_{key}_hover.png").unlink(missing_ok=True)   # old 172x236 hover, replaced by _big
    dc = donate_card(eighth, 2.0).resize((80, 110), Image.LANCZOS)
    dc.save(out / "donate.png", optimize=True)
    donate_card(eighth, 1.25).save(out / "donate_hover.png", optimize=True)
    for a in DONATE_ANGLES:                         # rattle frames (transparent corners)
        dc.rotate(a, resample=Image.BICUBIC, expand=True).save(out / f"donate_r{a:+d}.png", optimize=True)
    page_sound(out / "page_flip.wav")
    # art\m8_launch.ico is not made here any more: Pingu's own cap picture + the red 8th (tools\mkicon.py)
    cap(cap_png, 160).save(out / "cap_logo.png", optimize=True)
    print("art written to", out)


if __name__ == "__main__":
    main()
