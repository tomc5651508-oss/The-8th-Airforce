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
import math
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


def desk(jh, eighth, cap_png, which):
    base = Image.open(jh / "desk_install.png").convert("RGB")
    clean_right = wood_fill(base, 614)
    img = clean_right.copy()
    img = binder_fix(img, 112, 334)
    img = binder_fix(img, 424, 600, clean=(330, 400))
    img = img.convert("RGBA")
    # the sheet stays exactly as in the Jungle Hawks desk (x < 494); only the binder edge and the right side change
    left = Image.open(jh / "desk_install.png").convert("RGBA").crop((0, 0, 494, H))
    img.alpha_composite(left, (0, 0))
    ld = eighth / "loading"
    if which == "play":
        place(img, map_card(eighth, (330, 280), 4), 600, 120)
        place(img, photo(ld / "01.png", (760, 260, 1920, 1000), (300, 194), -4), 660, 196)
        place(img, photo(ld / "15.png", (680, 300, 1920, 1035), (250, 148), 5), 520, 318)
        place(img, photo(ld / "05.png", (760, 280, 1920, 1000), (250, 156), -6), 742, 352)
        place(img, shadow(cap(cap_png, 150), (4, 6), 5, 110), 604, 500)
        lg = logo(eighth, 300)
        place(img, shadow(lg, (3, 4), 4, 140), 682, 14)
    elif which == "install":
        place(img, photo(ld / "10.png", (680, 350, 1920, 1080), (260, 156), 4), 560, 110)
        place(img, photo(ld / "14.png", (0, 330, 1300, 1052), (252, 140), -5), 712, 288)
        place(img, shadow(cap(cap_png, 136), (4, 6), 5, 110), 820, 150)
        place(img, photo(ld / "12.png", (640, 350, 1920, 1080), (220, 126), 3), 548, 402)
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
    icon(cap_png, out / "m8_launch.ico")
    cap(cap_png, 160).save(out / "cap_logo.png", optimize=True)
    print("art written to", out)


if __name__ == "__main__":
    main()
