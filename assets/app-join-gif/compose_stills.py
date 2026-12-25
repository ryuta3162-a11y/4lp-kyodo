"""Compose app-join GIF stills, then reuse FV animation."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
FV = ROOT.parent / "fv-gif"
OUT = ROOT
RED = (194, 22, 50)
BLACK = (17, 17, 17)


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def centered_text(draw, text, y, fnt, fill, canvas_w=1080):
    bb = draw.textbbox((0, 0), text, font=fnt)
    w = bb[2] - bb[0]
    x = (canvas_w - w) // 2 - bb[0]
    draw.text((x, y), text, font=fnt, fill=fill)
    return draw.textbbox((x, y), text, font=fnt)


def main():
    stage = Image.open(FV / "3.png").convert("RGB")
    draw = ImageDraw.Draw(stage)

    # cover old CTA copy on the black bar, keep the red >> mark
    draw.rectangle((300, 978, 860, 1066), fill=(0, 0, 0))
    cta_font = font(r"C:\Windows\Fonts\NotoSansJP-VF.ttf", 42)
    try:
        cta_font.set_variation_by_axes([800])
    except Exception:
        pass
    cta = "APP入会はこちらをタップ"
    bb = draw.textbbox((0, 0), cta, font=cta_font)
    tw = bb[2] - bb[0]
    th = bb[3] - bb[1]
    tx = 318 + (540 - tw) // 2
    ty = 978 + (88 - th) // 2 - bb[1] - 2
    draw.text((tx, ty), cta, font=cta_font, fill=(255, 255, 255))

    stage.save(OUT / "3.png")

    head_font = font(r"C:\Windows\Fonts\NotoSansJP-VF.ttf", 72)
    try:
        head_font.set_variation_by_axes([900])
    except Exception:
        pass
    with_text = stage.copy()
    d2 = ImageDraw.Draw(with_text)
    centered_text(d2, "アプリを入れて", 360, head_font, BLACK)
    with_text.save(OUT / "2.png")

    full = with_text.copy()
    d3 = ImageDraw.Draw(full)
    big = font(r"C:\Windows\Fonts\NotoSansJP-VF.ttf", 120)
    try:
        big.set_variation_by_axes([900])
    except Exception:
        pass
    centered_text(d3, "今すぐ入会", 520, big, RED)
    sub = font(r"C:\Windows\Fonts\NotoSansJP-VF.ttf", 40)
    try:
        sub.set_variation_by_axes([700])
    except Exception:
        pass
    centered_text(d3, "App Store  /  Google Play", 690, sub, (80, 80, 80))
    full.save(OUT / "1.png")
    print("wrote stills", OUT)


if __name__ == "__main__":
    main()
