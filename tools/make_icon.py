# tools/make_icon.py - Regenerates assets/icon.png and assets/icon.ico (needs Pillow).
# A jewelled golden grail on a deep-blue rounded tile.
import os
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
S = 512


GOLD = (226, 178, 62)
GOLD_DARK = (168, 120, 34)
GOLD_LIGHT = (250, 222, 140)


def draw():
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((16, 16, S - 16, S - 16), radius=96, fill=(24, 33, 64), outline=(58, 134, 255), width=14)

    # Glow behind the cup
    for r, a in ((190, 40), (150, 60), (110, 80)):
        glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        ImageDraw.Draw(glow).ellipse((256 - r, 200 - r, 256 + r, 200 + r), fill=(250, 222, 140, a))
        img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(40)))
    d = ImageDraw.Draw(img)

    # Bowl (half-disc with a rim)
    d.pieslice((132, 40, 380, 300), 0, 180, fill=GOLD)
    d.rounded_rectangle((122, 160, 390, 184), radius=10, fill=GOLD_LIGHT)
    d.pieslice((160, 110, 352, 270), 20, 160, fill=GOLD_DARK)
    # Jewels on the bowl
    d.ellipse((238, 214, 274, 250), fill=(200, 40, 56))
    d.ellipse((182, 200, 206, 224), fill=(58, 134, 255))
    d.ellipse((306, 200, 330, 224), fill=(58, 134, 255))
    # Stem with a knot
    d.rectangle((242, 296, 270, 372), fill=GOLD_DARK)
    d.ellipse((226, 318, 286, 350), fill=GOLD)
    # Foot
    d.polygon([(256, 364), (338, 418), (174, 418)], fill=GOLD)
    d.rounded_rectangle((164, 410, 348, 434), radius=10, fill=GOLD_LIGHT)
    return img


def main():
    os.makedirs(ASSETS, exist_ok=True)
    img = draw()
    img.resize((256, 256), Image.LANCZOS).save(os.path.join(ASSETS, "icon.png"))
    img.save(os.path.join(ASSETS, "icon.ico"), sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("wrote assets/icon.png and assets/icon.ico")


if __name__ == "__main__":
    main()
