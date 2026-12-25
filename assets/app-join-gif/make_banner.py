"""Natural tap: finger hovers, comes down, button sinks, then both lift. No sparks."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent
W, H = 1200, 400
RED = (194, 22, 50)
FRAME_MS = 40


def jp(size: int) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(r"C:\Windows\Fonts\NotoSansJP-VF.ttf", size)
    try:
        f.set_variation_by_axes([900])
    except Exception:
        pass
    return f


def ease_in_cubic(t):
    return t * t * t


def ease_out_cubic(t):
    return 1 - (1 - t) ** 3


def mul_alpha(layer: Image.Image, mask: Image.Image) -> Image.Image:
    a = np.array(layer.split()[-1]).astype(np.uint16)
    m = np.array(mask).astype(np.uint16)
    out = layer.copy()
    out.putalpha(Image.fromarray(((a * m) // 255).astype(np.uint8), "L"))
    return out


def make_finger() -> Image.Image:
    raw = Image.new("RGBA", (180, 200), (0, 0, 0, 0))
    ImageDraw.Draw(raw).text(
        (2, -8),
        "👆",
        font=ImageFont.truetype(r"C:\Windows\Fonts\seguiemj.ttf", 132),
        embedded_color=True,
    )
    arr = np.array(raw)
    alpha = arr[..., 3]
    white = np.zeros_like(arr)
    white[..., 0:3] = 255
    white[..., 3] = alpha
    hand = Image.fromarray(white, "RGBA")
    sh = np.zeros_like(arr)
    sh[..., 3] = (alpha.astype(np.float32) * 0.26).astype(np.uint8)
    shadow = Image.fromarray(sh, "RGBA").filter(ImageFilter.GaussianBlur(2))
    out = Image.new("RGBA", (hand.size[0] + 10, hand.size[1] + 10), (0, 0, 0, 0))
    out.alpha_composite(shadow, (5, 6))
    out.alpha_composite(hand, (0, 0))
    return out


FINGER = make_finger()


def draw_button(press: float) -> tuple[Image.Image, int, int, int, int]:
    im = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    sink = int(10 * press)
    bw, bh = 1100, 224
    x0 = (W - bw) // 2
    y0 = (H - bh) // 2 + sink
    x1, y1 = x0 + bw, y0 + bh
    rad = bh // 2

    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(
        (x0 + 2, y0 + int(12 - 8 * press), x1 + 2, y1 + int(14 - 8 * press)),
        radius=rad,
        fill=(120, 10, 30, int(52 - 22 * press)),
    )
    im = Image.alpha_composite(im, shadow.filter(ImageFilter.GaussianBlur(10)))

    btn = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(btn).rounded_rectangle((x0, y0, x1, y1), radius=rad, fill=RED + (255,))
    im = Image.alpha_composite(im, btn)

    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle((x0, y0, x1, y1), radius=rad, fill=255)

    gloss = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(gloss).ellipse(
        (x0 + 30, y0 - int(bh * 0.42), x1 - 120, y0 + int(bh * 0.55)),
        fill=(255, 255, 255, 36),
    )
    im = Image.alpha_composite(im, mul_alpha(gloss.filter(ImageFilter.GaussianBlur(8)), mask))

    if press > 0.02:
        dim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(dim).rounded_rectangle(
            (x0, y0, x1, y1), radius=rad, fill=(0, 0, 0, int(40 * press))
        )
        im = Image.alpha_composite(im, dim)
        inset = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(inset).rounded_rectangle(
            (x0, y0, x1, y0 + 26), radius=rad, fill=(0, 0, 0, int(48 * press))
        )
        im = Image.alpha_composite(im, mul_alpha(inset.filter(ImageFilter.GaussianBlur(6)), mask))

    draw = ImageDraw.Draw(im)
    text = "APP入会はこちらをタップ"
    font = jp(66)
    bb = draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = x0 + int(bw * 0.07) - bb[0]
    ty = y0 + (bh - th) // 2 - bb[1] - 6
    draw.text((tx + 2, ty + 3), text, font=font, fill=(110, 12, 32, 140))
    draw.text((tx, ty), text, font=font, fill=(255, 255, 255, 255))
    return im, x0, y0, x1, y1


def pose_finger(finger: float) -> Image.Image:
    # lean into the tap: more upright on contact
    return FINGER.rotate(-24 + 10 * finger, resample=Image.BICUBIC, expand=True)


def draw_frame(press: float, finger: float) -> Image.Image:
    im, x0, y0, x1, y1 = draw_button(press)
    hand = pose_finger(finger)
    travel = 36
    fx = x1 - hand.size[0] + 16
    fy = y0 + (y1 - y0 - hand.size[1]) // 2 - 22 + int(travel * finger)
    im.alpha_composite(hand, (fx, fy))
    return im.convert("RGB")


def push(frames, durs, im, ms):
    n = max(1, round(ms / FRAME_MS))
    for _ in range(n):
        frames.append(im.copy())
        durs.append(FRAME_MS)


def main():
    frames: list[Image.Image] = []
    durs: list[int] = []

    # hover
    push(frames, durs, draw_frame(0.0, 0.0), 880)

    # down: accelerate into the button; button waits for contact
    down_n = 7
    for i in range(down_n):
        t = ease_in_cubic((i + 1) / down_n)
        press = 0.0 if t < 0.58 else ease_out_cubic((t - 0.58) / 0.42)
        push(frames, durs, draw_frame(press, t), FRAME_MS)

    push(frames, durs, draw_frame(1.0, 1.0), 80)

    # up: finger lifts first, button springs
    up_n = 10
    for i in range(up_n):
        t = (i + 1) / up_n
        finger = 1 - ease_out_cubic(t)
        press = float(max(0.0, np.exp(-3.8 * t) * np.cos(t * 7.5)))
        push(frames, durs, draw_frame(press, finger), FRAME_MS)

    push(frames, durs, draw_frame(0.0, 0.0), 1000)

    out = ROOT / "kyodo-app-tap.gif"
    frames[0].save(
        out,
        save_all=True,
        append_images=frames[1:],
        duration=durs,
        loop=0,
        optimize=False,
        disposal=2,
    )
    print(f"wrote {out} {out.stat().st_size:,}B {len(frames)}f {sum(durs)/1000:.2f}s")


if __name__ == "__main__":
    main()
