"""FV GIF: headline + price only, short 4–5s loop, no CTA motion."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent
FRAME_MS = 50
PRICE_BOX = (180, 500, 920, 760)


def load_rgb(name: str) -> Image.Image:
    return Image.open(ROOT / name).convert("RGB")


def extract_layer(full: Image.Image, base: Image.Image, y_min: int, y_max: int, pad: int = 24, thresh: int = 12):
    a = np.array(full.convert("RGB"))
    b = np.array(base.convert("RGB"))
    diff = np.abs(a.astype(np.int16) - b.astype(np.int16)).sum(axis=2)
    mask = diff > thresh
    mask[:y_min, :] = False
    mask[y_max:, :] = False
    alpha = np.clip((diff - (thresh - 4)) * 18, 0, 255).astype(np.uint8)
    alpha[~mask] = 0
    alpha = np.array(Image.fromarray(alpha, "L").filter(ImageFilter.MaxFilter(5)))
    alpha[diff <= 3] = 0
    layer = Image.fromarray(np.dstack([a, alpha]), "RGBA")
    ys, xs = np.where(alpha > 0)
    bbox = (
        max(0, int(xs.min()) - pad),
        max(0, int(ys.min()) - pad),
        min(a.shape[1], int(xs.max()) + 1 + pad),
        min(a.shape[0], int(ys.max()) + 1 + pad),
    )
    return layer.crop(bbox), bbox


def ease_out_quart(t: float) -> float:
    return 1 - (1 - t) ** 4


def ease_in_out_cubic(t: float) -> float:
    if t < 0.5:
        return 4 * t * t * t
    return 1 - (-2 * t + 2) ** 3 / 2


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def paste_rgb(canvas: Image.Image, plate: Image.Image, xy, opacity: float = 1.0) -> Image.Image:
    out = canvas.copy()
    x, y = int(round(xy[0])), int(round(xy[1]))
    if opacity >= 0.999:
        out.paste(plate, (x, y))
        return out
    base = out.crop((x, y, x + plate.size[0], y + plate.size[1])).convert("RGB")
    blended = Image.blend(base, plate, max(0.0, min(1.0, opacity)))
    out.paste(blended, (x, y))
    return out


def paste_layer(canvas_rgb: Image.Image, layer: Image.Image, xy, opacity: float = 1.0) -> Image.Image:
    out = canvas_rgb.convert("RGBA")
    if opacity <= 0.001:
        return out.convert("RGB")
    overlay = layer
    if opacity < 0.999:
        arr = np.array(overlay).astype(np.float32)
        arr[..., 3] *= max(0.0, min(1.0, opacity))
        overlay = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    out.paste(overlay, (int(round(xy[0])), int(round(xy[1]))), overlay)
    return out.convert("RGB")


def add_soft_glow(frame: Image.Image, box, strength: float) -> Image.Image:
    if strength <= 0.01:
        return frame
    out = frame.convert("RGBA")
    x0, y0, x1, y1 = box
    glow = Image.new("RGBA", out.size, (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    pad = int(20 + 12 * strength)
    g.ellipse((x0 - pad, y0 - pad // 2, x1 + pad, y1 + pad // 2), fill=(255, 214, 110, int(22 * strength)))
    glow = glow.filter(ImageFilter.GaussianBlur(24))
    return Image.alpha_composite(out, glow).convert("RGB")


def apply_shimmer_rgb(plate: Image.Image, progress: float, intensity: float = 0.55) -> Image.Image:
    """Single thin gold sweep."""
    arr = np.array(plate).astype(np.float32)
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    cx = lerp(-0.25 * w, 1.25 * w, progress)
    dist = ((xx - cx) + (yy - h * 0.45) * 0.35) / max(w * 0.11, 1)
    band = np.exp(-(dist ** 2))
    boost = band * (70 * intensity)
    arr[..., 0] = np.clip(arr[..., 0] + boost * 1.05, 0, 255)
    arr[..., 1] = np.clip(arr[..., 1] + boost * 0.85, 0, 255)
    arr[..., 2] = np.clip(arr[..., 2] + boost * 0.18, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGB")


def draw_sparkles(frame: Image.Image, progress: float, box) -> Image.Image:
    """A few plus sparkles on the price only."""
    out = frame.convert("RGBA")
    draw = ImageDraw.Draw(out)
    x0, y0, x1, y1 = box
    pts = [
        (x0 + 90, y0 + 40),
        ((x0 + x1) // 2, y0 + 18),
        (x1 - 160, y0 + 48),
        (x0 + 220, y1 - 40),
        (x1 - 240, y1 - 36),
        ((x0 + x1) // 2 + 80, y0 + 70),
    ]
    for i, (x, y) in enumerate(pts):
        phase = (progress * 0.9 + i * 0.18) % 1.0
        bright = abs(np.sin(phase * np.pi)) ** 1.2
        if bright < 0.45:
            continue
        s = 2 + int(3 * bright)
        c = (255, 236, 150, int(150 * bright))
        draw.line((x - s, y, x + s, y), fill=c, width=2)
        draw.line((x, y - s, x, y + s), fill=c, width=2)
    return out.convert("RGB")


def push(seq: list, durations: list, im: Image.Image, ms: int):
    n = max(1, int(round(ms / FRAME_MS)))
    for _ in range(n):
        seq.append(im.copy())
        durations.append(FRAME_MS)


def compose_offer(stage, headline_plate, headline_xy, headline_op, price_plate, price_box, price_op, shimmer_t, sparkle_t, glow):
    hx, hy = headline_xy
    px0, py0, _, _ = price_box
    head = apply_shimmer_rgb(headline_plate, shimmer_t, 0.45) if shimmer_t is not None else headline_plate
    price = apply_shimmer_rgb(price_plate, shimmer_t, 0.6) if shimmer_t is not None else price_plate
    frame = paste_rgb(stage, head, (hx, hy), headline_op)
    frame = paste_rgb(frame, price, (px0, py0), price_op)
    if glow > 0 and price_op > 0.4:
        frame = add_soft_glow(frame, price_box, glow * price_op)
    if sparkle_t is not None and price_op > 0.7:
        frame = draw_sparkles(frame, sparkle_t, price_box)
    return frame


def main():
    stage = load_rgb("3.png")
    with_text = load_rgb("2.png")
    full = load_rgb("1.png")

    text_layer, text_bbox = extract_layer(with_text, stage, 300, 510, pad=20)
    headline_plate = with_text.crop(text_bbox)
    price_plate = full.crop(PRICE_BOX)
    tx0, ty0, _, _ = text_bbox
    price_box = PRICE_BOX

    frames: list[Image.Image] = []
    durations: list[int] = []

    # 1st frame = completed art (WP preview)
    push(frames, durations, full, 300)

    # wipe headline + price quickly
    for i in range(3):
        t = ease_in_out_cubic((i + 1) / 3)
        frame = compose_offer(stage, headline_plate, (tx0, ty0), 1.0 - t, price_plate, price_box, 1.0 - t, None, None, 0)
        push(frames, durations, frame, FRAME_MS)

    push(frames, durations, stage, 50)

    # headline in
    for i in range(5):
        t = ease_out_quart((i + 1) / 5)
        y = lerp(ty0 + 10, ty0, t)
        push(frames, durations, paste_layer(stage, text_layer, (tx0, y), t), FRAME_MS)

    push(frames, durations, with_text, 50)

    # price in + one light sweep
    for i in range(7):
        t = ease_out_quart((i + 1) / 7)
        shimmer = t if t > 0.35 else None
        sparkle = t if t > 0.6 else None
        frame = compose_offer(with_text, headline_plate, (tx0, ty0), 1.0, price_plate, price_box, t, shimmer, sparkle, 0.35 * t)
        push(frames, durations, frame, FRAME_MS)

    # one simple pass over headline + price only
    for i in range(12):
        t = i / 11
        frame = compose_offer(with_text, headline_plate, (tx0, ty0), 1.0, price_plate, price_box, 1.0, t, t, 0.25 + 0.2 * abs(np.sin(t * np.pi)))
        push(frames, durations, frame, FRAME_MS)

    # hold complete, then loop (~4.5s total)
    hold_ms = 4500 - sum(durations)
    push(frames, durations, full, max(800, hold_ms))

    out = ROOT / "kyodo-app-join.gif"
    frames[0].save(
        out,
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        optimize=False,
        disposal=2,
    )
    price_plate.save(ROOT / "_debug-price-layer.png")
    total_ms = sum(durations)
    print(f"wrote {out} ({out.stat().st_size:,} bytes, {len(frames)} frames, {total_ms / 1000:.2f}s)")


if __name__ == "__main__":
    main()
