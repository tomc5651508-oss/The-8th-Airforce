r"""Rotating cards from pictures Pingu picks (Pingu 15 Dec 2026: his recent Steam screenshots).

    python tools\make_cards.py support=<picture> jh=<picture> jh2=<picture> impactfx=<picture> bbai=<picture> ...

Writes art\poster_<key>.png (160x220) and art\poster_<key>_big.png (mouse-over size) for every key given. Keys:
support, jh, impactfx, bbai, sound, plus a digit for a second card of the same mod (jh2, bbai2). Needs Pillow; on
Windows it uses Georgia when the Liberation fonts are not there.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_art_8th as M  # noqa: E402

HERE = Path(__file__).resolve().parent.parent
TEXT = {k: (t, a, b) for k, _p, t, a, b in M.MORE}


def fonts():
    if Path(M.FONT_B).exists():
        return
    win = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    M.FONT_B, M.FONT_BI = str(win / "georgiab.ttf"), str(win / "georgiaz.ttf")


def main(args):
    fonts()
    out = HERE / "art"
    for a in args:
        key, _, pic = a.partition("=")
        base = key.rstrip("0123456789")
        if not pic or not Path(pic).is_file() or (base != "support" and base not in TEXT):
            sys.exit(f"bad card {a!r}: use key=<picture file>, key one of support, {', '.join(TEXT)} (+ a digit)")
        if base == "support":
            M.poster(None, 1.0, pic).save(out / f"poster_{key}.png", optimize=True)
            M.poster(None, 1.6, pic).save(out / f"poster_{key}_big.png", optimize=True)
        else:
            t, l1, l2 = TEXT[base]
            act = "CLICK TO GET IT" if base == "jh" else "CLICK TO INSTALL"
            M.more_poster(pic, t, l1, l2, 1.0, act).save(out / f"poster_{key}.png", optimize=True)
            M.more_poster(pic, t, l1, l2, 1.6, act).save(out / f"poster_{key}_big.png", optimize=True)
        print(f"card {key}: {pic}")


if __name__ == "__main__":
    main(sys.argv[1:])
