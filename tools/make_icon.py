"""Genera el ícono de MixingChat (assets/icon.png e icon.ico).

Diseño: cuadrado redondeado oscuro con un dial: mitad izquierda morada
(chat), mitad derecha verde (juego) y un cursor blanco al centro.

    python tools/make_icon.py
"""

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


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    big = draw(1024)
    big.resize((256, 256), Image.LANCZOS).save(OUT / "icon.png")
    big.resize((64, 64), Image.LANCZOS).save(OUT / "icon_64.png")
    big.save(OUT / "icon.ico", sizes=[(16, 16), (20, 20), (24, 24), (32, 32), (40, 40),
                                      (48, 48), (64, 64), (128, 128), (256, 256)])
    print("Íconos generados en", OUT)


if __name__ == "__main__":
    main()
