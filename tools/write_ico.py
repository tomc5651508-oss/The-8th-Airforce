r"""Write a Windows .ico the way Explorer reads it everywhere: 32-bit BMP (DIB) entries for every size under 256 and a
PNG only for 256x256. (Pillow writes every size as PNG; Explorer showed that as a blank white page on the desktop
shortcut, Pingu 15 Dec 2026.)

    python tools\write_ico.py <square RGBA png> <out.ico>
"""
import io
import struct
import sys

from PIL import Image, ImageFilter

SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)


def dib(im):
    w, h = im.size
    px = im.convert("RGBA").tobytes("raw", "BGRA")
    rows = [px[y * w * 4:(y + 1) * w * 4] for y in range(h)]
    xor = b"".join(reversed(rows))                              # bottom-up
    mask_row = ((w + 31) // 32) * 4
    andmask = b"\x00" * mask_row * h                            # alpha does the work; AND mask all opaque
    head = struct.pack("<IiiHHIIiiII", 40, w, h * 2, 1, 32, 0, len(xor) + len(andmask), 0, 0, 0, 0)
    return head + xor + andmask


def write(src, out):
    im = Image.open(src).convert("RGBA")
    blobs = []
    for n in SIZES:
        s = im.resize((n, n), Image.LANCZOS)
        if n <= 32:
            s = s.filter(ImageFilter.UnsharpMask(radius=1, percent=60, threshold=2))
        if n == 256:
            b = io.BytesIO()
            s.save(b, "PNG", optimize=True)
            blobs.append((n, b.getvalue()))
        else:
            blobs.append((n, dib(s)))
    head = struct.pack("<HHH", 0, 1, len(blobs))
    off = 6 + 16 * len(blobs)
    entries, data = b"", b""
    for n, b in blobs:
        entries += struct.pack("<BBBBHHII", n % 256, n % 256, 0, 0, 1, 32, len(b), off + len(data))
        data += b
    with open(out, "wb") as f:
        f.write(head + entries + data)


if __name__ == "__main__":
    write(sys.argv[1], sys.argv[2])
