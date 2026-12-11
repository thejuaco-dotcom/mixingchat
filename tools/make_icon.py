"""Genera el ícono de MixingChat (assets/icon.png e icon.ico).

Diseño: cuadrado redondeado oscuro con un dial: mitad izquierda morada
(chat), mitad derecha verde (juego) y un cursor blanco al centro.

    python tools/make_icon.py
"""

import io
import struct
from pathlib import Path

from PIL import Image, ImageDraw

BG = (18, 20, 24, 255)
RING_BG = (36, 40, 50, 255)
CHAT = (143, 123, 255, 255)
GAME = (53, 208, 138, 255)
WHITE = (242, 244, 248, 255)

OUT = Path(__file__).resolve().parent.parent / "mixingchat" / "assets"


def draw(size: int = 1024) -> Image.Image:
    s = size
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, s - 1, s - 1), radius=int(s * 0.22), fill=BG,
                        outline=(52, 58, 72, 255), width=int(s * 0.014))

    # Anillo del dial (arco de 270°, abierto abajo como una perilla).
    m = int(s * 0.16)
    box = (m, m, s - m, s - m)
    w = int(s * 0.115)
    d.arc(box, 135, 405, fill=RING_BG, width=w)
    d.arc(box, 135, 270, fill=CHAT, width=w)   # izquierda: chat
    d.arc(box, 270, 405, fill=GAME, width=w)   # derecha: juego

    # Extremos redondeados del arco.
    import math
    r_mid = (s - 2 * m) / 2 - w / 2
    cx = cy = s / 2
    for ang, col in ((135, CHAT), (405, GAME)):
        a = math.radians(ang)
        x, y = cx + r_mid * math.cos(a), cy + r_mid * math.sin(a)
        d.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=col)

    # Marca del centro (arriba) y perilla central con aguja hacia arriba.
    d.rounded_rectangle((cx - s * 0.018, m - s * 0.035, cx + s * 0.018, m + w + s * 0.035),
                        radius=int(s * 0.015), fill=WHITE)
    kr = s * 0.17
    d.ellipse((cx - kr, cy - kr, cx + kr, cy + kr), fill=WHITE)
    d.rounded_rectangle((cx - s * 0.028, cy - kr * 0.85, cx + s * 0.028, cy - kr * 0.25),
                        radius=int(s * 0.024), fill=BG)
    return img


def _bmp_entry(img: Image.Image) -> bytes:
    """Entrada BMP de 32 bits (BGRA + máscara AND), el formato clásico de .ico.

    Windows sólo garantiza PNG dentro de un .ico para 256x256; para los
    tamaños chicos (barra de título, barra de tareas, Explorador) usa BMP.
    """
    w, h = img.size
    px = img.convert("RGBA").load()
    header = struct.pack("<IiiHHIIiiII", 40, w, h * 2, 1, 32, 0, 0, 0, 0, 0, 0)
    rows = []
    for y in range(h - 1, -1, -1):  # de abajo hacia arriba
        rows.append(b"".join(bytes((px[x, y][2], px[x, y][1], px[x, y][0], px[x, y][3]))
                             for x in range(w)))
    mask_stride = ((w + 31) // 32) * 4
    mask = bytearray()
    for y in range(h - 1, -1, -1):
        row = bytearray(mask_stride)
        for x in range(w):
            if px[x, y][3] == 0:
                row[x // 8] |= 0x80 >> (x % 8)
        mask += row
    return header + b"".join(rows) + bytes(mask)


def write_ico(big: Image.Image, path: Path, sizes: list[int]) -> None:
    entries = []
    for size in sizes:
        img = big.resize((size, size), Image.LANCZOS)
        if size >= 256:
            buf = io.BytesIO()
            img.save(buf, "PNG")
            entries.append((size, buf.getvalue()))
        else:
            entries.append((size, _bmp_entry(img)))
    out = struct.pack("<HHH", 0, 1, len(entries))
    offset = 6 + 16 * len(entries)
    data = b""
    for size, blob in entries:
        dim = 0 if size >= 256 else size
        out += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(blob), offset)
        offset += len(blob)
        data += blob
    path.write_bytes(out + data)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    big = draw(1024)
    big.resize((256, 256), Image.LANCZOS).save(OUT / "icon.png")
    big.resize((64, 64), Image.LANCZOS).save(OUT / "icon_64.png")
    write_ico(big, OUT / "icon.ico", [16, 20, 24, 32, 40, 48, 64, 128, 256])
    print("Íconos generados en", OUT)


if __name__ == "__main__":
    main()
