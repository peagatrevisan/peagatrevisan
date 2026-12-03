"""Converte uma foto de rosto em arte ASCII (salva em ascii.txt).
Uso: python ascii.py foto.png [colunas]
Funciona melhor com PNG de fundo transparente (ex.: remove.bg)."""
import sys
from PIL import Image, ImageOps, ImageFilter

RAMP = " .,:;i1tfLCG08@"

def to_ascii(path, cols=64):
    im = Image.open(path).convert("RGBA")
    im = im.crop(im.getbbox())
    w, h = im.size
    im = im.crop((0, 0, w, min(h, int(w * 1.05))))  # cabeça e ombros
    alpha = im.split()[3]
    bg = Image.new("RGBA", im.size, (0, 0, 0, 255)); bg.alpha_composite(im)
    g = bg.convert("L")
    m = alpha.point(lambda v: 255 if v > 100 else 0)
    g = ImageOps.equalize(g, mask=m)  # espalha os tons do rosto
    g = g.filter(ImageFilter.UnsharpMask(radius=4, percent=180))
    rows = int(cols * im.size[1] / im.size[0] * 0.5)
    s = g.resize((cols, rows), Image.LANCZOS)
    a = alpha.resize((cols, rows), Image.LANCZOS)
    out = []
    for y in range(rows):
        line = ""
        for x in range(cols):
            if a.getpixel((x, y)) < 110:
                line += " "; continue
            line += RAMP[int(s.getpixel((x, y)) / 255 * (len(RAMP) - 1))]
        out.append(line.rstrip())
    return "\n".join(out)

if __name__ == "__main__":
    cols = int(sys.argv[2]) if len(sys.argv) > 2 else 64
    art = to_ascii(sys.argv[1], cols)
    open("ascii.txt", "w", encoding="utf-8").write(art)
    print(art)
