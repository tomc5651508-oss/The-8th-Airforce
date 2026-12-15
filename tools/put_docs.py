"""Put the real USAAF documents on the Play desk (Pingu 15 Dec 2026: no made-up papers on the table).

    python tools\\put_docs.py <folder with the documents>

Needs only Pillow. Reads tools\\desk_layers\\desk_play_under.png (wood, sheet, logo) and desk_play_over.png
(the photo and the cap, transparent elsewhere), lays the documents in DOCS between them as old prints, writes
art\\desk_play.png, and copies small copies of the documents into art\\docs (with art\\docs\\SOURCES.txt from the
folder, if it has one). All documents are public domain; their sources are in SOURCES.txt.
"""
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent.parent
# file name start, centre crop box as fractions (l, t, r, b) or None, width on the desk, angle, x, y (top-left)
DOCS = (
    ("05_group_assembly_areas", (0.05, 0.08, 0.95, 0.92), 230, -4, 722, 84),    # East Anglia map, under the chart
    ("01_track_chart_schweinfurt", None, 196, 3, 778, 112),                      # 1943 track chart, on top
)


def shadow(layer, off=(6, 8), blur=7, alpha=110):
    a = layer.split()[3]
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    sh.putalpha(a.point(lambda v: v * alpha // 255))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    can = Image.new("RGBA", (layer.width + off[0] + blur * 2, layer.height + off[1] + blur * 2), (0, 0, 0, 0))
    can.alpha_composite(sh, (off[0] + blur, off[1] + blur))
    can.alpha_composite(layer, (blur, blur))
    return can


def doc_card(path, crop, width, angle):
    im = Image.open(path).convert("RGB")
    if crop:
        w, h = im.size
        im = im.crop((int(crop[0] * w), int(crop[1] * h), int(crop[2] * w), int(crop[3] * h)))
    h = round(im.height * width / im.width)
    im = im.resize((width, h), Image.LANCZOS)
    card = Image.new("RGBA", (width + 8, h + 8), (236, 228, 206, 255))   # thin paper edge
    card.paste(im, (4, 4))
    ImageDraw.Draw(card).rectangle((0, 0, card.width - 1, card.height - 1), outline=(190, 178, 150, 255))
    return shadow(card.rotate(angle, expand=True, resample=Image.BICUBIC))


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if not src or not src.is_dir():
        sys.exit("usage: python tools\\put_docs.py <folder with the documents>")
    lay = HERE / "tools" / "desk_layers"
    img = Image.open(lay / "desk_play_under.png").convert("RGBA")
    docs = HERE / "art" / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    for start, crop, width, angle, x, y in DOCS:
        f = next((p for p in sorted(src.iterdir()) if p.name.startswith(start)), None)
        if not f:
            sys.exit(f"missing document {start}* in {src}")
        img.alpha_composite(doc_card(f, crop, width, angle), (x, y))
        small = Image.open(f).convert("RGB")
        small.thumbnail((1200, 1200), Image.LANCZOS)
        small.save(docs / (f.stem + ".jpg"), quality=88)
        print("placed", f.name)
    img.alpha_composite(Image.open(lay / "desk_play_over.png").convert("RGBA"))
    img.convert("RGB").save(HERE / "art" / "desk_play.png", optimize=True)
    if (src / "SOURCES.txt").exists():
        shutil.copyfile(src / "SOURCES.txt", docs / "SOURCES.txt")
    print("written", HERE / "art" / "desk_play.png")


if __name__ == "__main__":
    main()
