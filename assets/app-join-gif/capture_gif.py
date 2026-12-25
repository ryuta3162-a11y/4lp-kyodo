"""Capture banner.html CSS animation frames → GIF."""
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
HTML = ROOT / "banner.html"
OUT = ROOT / "kyodo-app-tap.gif"
DURATION = 2.5
FPS = 20
VIEW_W, VIEW_H = 760, 240
SCALE = 2
CROP_PAD = 28


def seek_js(t: float) -> str:
    return f"""
    (() => {{
      const t = {t:.4f};
      const els = [
        document.querySelector('.join-banner'),
        document.querySelector('.tap-hand'),
        ...document.querySelectorAll('.tap-particles i'),
      ];
      for (const el of els) {{
        if (!el) continue;
        el.style.animationDelay = '-' + t + 's';
        el.style.animationPlayState = 'paused';
      }}
    }})();
    """


def crop_frames(frames: list[Image.Image]) -> list[Image.Image]:
    arrs = [np.array(f) for f in frames]
    union = None
    for rgb in arrs:
        mask = np.any(rgb < 250, axis=2)
        union = mask if union is None else union | mask
    ys, xs = np.where(union)
    h, w = arrs[0].shape[:2]
    y0 = max(0, int(ys.min()) - CROP_PAD)
    y1 = min(h, int(ys.max()) + CROP_PAD + 1)
    x0 = max(0, int(xs.min()) - CROP_PAD)
    x1 = min(w, int(xs.max()) + CROP_PAD + 1)
    return [Image.fromarray(a[y0:y1, x0:x1]) for a in arrs]


def main():
    n = round(DURATION * FPS)
    frames: list[Image.Image] = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(
            viewport={"width": VIEW_W, "height": VIEW_H},
            device_scale_factor=SCALE,
        )
        page.goto(HTML.as_uri(), wait_until="networkidle")
        page.evaluate("() => document.fonts.ready")
        page.wait_for_timeout(200)
        for i in range(n):
            t = (i / n) * DURATION
            page.evaluate(seek_js(t))
            page.wait_for_timeout(16)
            png = page.screenshot(type="png", omit_background=False)
            frames.append(Image.open(BytesIO(png)).convert("RGB"))
            print(f"frame {i+1}/{n} t={t:.3f}", flush=True)
        browser.close()

    frames = crop_frames(frames)
    delay = int(1000 / FPS)
    frames[0].save(
        OUT,
        save_all=True,
        append_images=frames[1:],
        duration=delay,
        loop=0,
        optimize=False,
        disposal=2,
    )
    print(f"wrote {OUT} {OUT.stat().st_size:,}B {len(frames)}f {frames[0].size} {DURATION:.2f}s")


if __name__ == "__main__":
    main()
