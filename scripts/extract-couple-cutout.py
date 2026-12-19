#!/usr/bin/env python3
"""Extract the couple cartoon from hero.jpeg with edge-connected flood fill.

Crop y: 34%–82%. Background is flooded only from the outer border. Cartoon
outlines act as barriers so hair, faces, bouquet, and dress stay fully opaque.
"""

from collections import deque
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "public" / "hero.jpeg"
OUT = ROOT / "public" / "couple-cutout.png"
PREVIEW = Path("/tmp/golden-ribbon-cutout-preview.png")
COMPOSITE = Path("/tmp/golden-ribbon-hero-composite.png")


def border_background_lab(crop: np.ndarray) -> np.ndarray:
    border = np.concatenate(
        [crop[0], crop[-1], crop[:, 0], crop[:, -1]], axis=0
    ).astype(np.float32)
    bg_med = np.median(border, axis=0)
    return cv2.cvtColor(np.uint8([[bg_med]]), cv2.COLOR_BGR2LAB)[0, 0].astype(
        np.float32
    )


def outline_barriers(bgr: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (3, 3), 0)
    edges = cv2.Canny(blur, 20, 70)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    barriers = cv2.dilate(edges, kernel, iterations=2)
    barriers = cv2.morphologyEx(barriers, cv2.MORPH_CLOSE, kernel, iterations=2)
    num, labels, stats, _ = cv2.connectedComponentsWithStats(
        (barriers > 0).astype(np.uint8), connectivity=8
    )
    cleaned = np.zeros_like(barriers)
    for i in range(1, num):
        if stats[i, cv2.CC_STAT_AREA] >= 40:
            cleaned[labels == i] = 255
    return cleaned


def flood_from_border(similar: np.ndarray, barriers: np.ndarray) -> np.ndarray:
    h, w = similar.shape
    vis = np.zeros((h, w), np.uint8)
    queue: deque[tuple[int, int]] = deque()

    def seed(x: int, y: int) -> None:
        if (
            0 <= x < w
            and 0 <= y < h
            and vis[y, x] == 0
            and barriers[y, x] == 0
            and similar[y, x]
        ):
            vis[y, x] = 1
            queue.append((x, y))

    for x in range(w):
        seed(x, 0)
        seed(x, h - 1)
    for y in range(h):
        seed(0, y)
        seed(w - 1, y)

    while queue:
        x, y = queue.popleft()
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if (
                0 <= nx < w
                and 0 <= ny < h
                and vis[ny, nx] == 0
                and barriers[ny, nx] == 0
                and similar[ny, nx]
            ):
                vis[ny, nx] = 1
                queue.append((nx, ny))
    return vis


def keep_largest_component(fg: np.ndarray) -> np.ndarray:
    num, labels, stats, _ = cv2.connectedComponentsWithStats(
        (fg > 0).astype(np.uint8), connectivity=8
    )
    if num <= 1:
        return fg
    keep = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    out = np.zeros_like(fg)
    out[labels == keep] = 255
    return out


def fill_interior_holes(fg: np.ndarray) -> np.ndarray:
    inv = np.where(fg > 0, 0, 255).astype(np.uint8)
    num, labels, stats, _ = cv2.connectedComponentsWithStats(inv, connectivity=8)
    border = set(
        np.unique(
            np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]])
        )
    )
    out = fg.copy()
    for i in range(1, num):
        if i not in border:
            out[labels == i] = 255
    return out


def isolate_couple(crop: np.ndarray, fg: np.ndarray) -> np.ndarray:
    h, w = crop.shape[:2]
    gc = np.full((h, w), cv2.GC_BGD, np.uint8)
    gc[fg > 0] = cv2.GC_PR_BGD

    band = fg[0 : int(h * 0.90), int(w * 0.16) : int(w * 0.84)]
    gc[0 : int(h * 0.90), int(w * 0.16) : int(w * 0.84)] = np.where(
        band > 0, cv2.GC_PR_FGD, cv2.GC_BGD
    )

    def mark_fgd(y0: int, y1: int, x0: int, x1: int) -> None:
        region = fg[y0:y1, x0:x1]
        current = gc[y0:y1, x0:x1]
        gc[y0:y1, x0:x1] = np.where(region > 0, cv2.GC_FGD, current)

    mark_fgd(int(h * 0.02), int(h * 0.32), int(w * 0.28), int(w * 0.72))
    mark_fgd(int(h * 0.28), int(h * 0.62), int(w * 0.22), int(w * 0.78))
    mark_fgd(int(h * 0.55), int(h * 0.86), int(w * 0.26), int(w * 0.76))

    gc[:, : int(w * 0.14)] = cv2.GC_BGD
    gc[:, int(w * 0.86) :] = cv2.GC_BGD
    gc[int(h * 0.93) :, :] = cv2.GC_BGD
    gc[int(h * 0.20) : int(h * 0.70), : int(w * 0.18)] = cv2.GC_BGD
    gc[int(h * 0.18) : int(h * 0.72), int(w * 0.82) :] = cv2.GC_BGD

    bgd = np.zeros((1, 65), np.float64)
    fgd = np.zeros((1, 65), np.float64)
    cv2.grabCut(crop, gc, None, bgd, fgd, 6, cv2.GC_INIT_WITH_MASK)
    couple = np.where(
        (gc == cv2.GC_FGD) | (gc == cv2.GC_PR_FGD), 255, 0
    ).astype(np.uint8)
    couple = cv2.bitwise_and(couple, fg)
    couple = keep_largest_component(couple)
    couple = fill_interior_holes(couple)
    return couple


def main() -> None:
    bgr = cv2.imread(str(SRC), cv2.IMREAD_COLOR)
    if bgr is None:
        raise SystemExit(f"missing {SRC}")
    ih, iw = bgr.shape[:2]
    y0 = int(ih * 0.34)
    y1 = int(ih * 0.82)
    x0 = int(iw * 0.06)
    x1 = int(iw * 0.94)
    crop = bgr[y0:y1, x0:x1].copy()
    h, w = crop.shape[:2]
    print("crop", w, h, "y", y0, y1, "x", x0, x1)

    lab = cv2.cvtColor(crop, cv2.COLOR_BGR2LAB).astype(np.float32)
    dist = np.linalg.norm(lab - border_background_lab(crop), axis=2)
    barriers = outline_barriers(crop)
    bg = flood_from_border(dist < 18, barriers)
    fg = np.where(bg > 0, 0, 255).astype(np.uint8)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    dilated = cv2.dilate(fg, kernel, iterations=1)
    fg[(barriers > 0) & (dilated > 0)] = 255
    fg = fill_interior_holes(fg)

    couple = isolate_couple(crop, fg)

    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    gold = (
        (hsv[:, :, 0] >= 10)
        & (hsv[:, :, 0] <= 36)
        & (hsv[:, :, 1] >= 70)
        & (hsv[:, :, 2] >= 80)
    )
    couple[int(h * 0.88) :, :] = np.where(
        gold[int(h * 0.88) :, :], 0, couple[int(h * 0.88) :, :]
    )
    couple = keep_largest_component(couple)
    couple = fill_interior_holes(couple)

    # Eat leftover cream fringe without touching hair or dress interiors.
    cream = dist < 20
    fringe_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    exterior = cv2.dilate(np.where(couple == 0, 255, 0).astype(np.uint8), fringe_kernel, 1)
    couple[(cream) & (exterior > 0) & (couple > 0)] = 0
    couple = keep_largest_component(couple)
    couple = fill_interior_holes(couple)

    interior = cv2.erode(couple, np.ones((3, 3), np.uint8), iterations=2)
    edge = cv2.Canny(couple, 40, 120)
    edge = cv2.dilate(edge, np.ones((3, 3), np.uint8), iterations=1)
    alpha = couple.copy()
    blurred = cv2.GaussianBlur(couple, (3, 3), 0)
    alpha[edge > 0] = blurred[edge > 0]
    alpha[interior > 0] = 255

    rgba = cv2.cvtColor(crop, cv2.COLOR_BGR2BGRA)
    rgba[:, :, 3] = alpha
    ys, xs = np.where(alpha > 8)
    pad = 8
    xa = max(0, int(xs.min()) - pad)
    xb = min(w, int(xs.max()) + pad + 1)
    ya = max(0, int(ys.min()) - pad)
    yb = min(h, int(ys.max()) + pad + 1)
    trimmed = rgba[ya:yb, xa:xb]

    cv2.imwrite(str(OUT), trimmed)
    cv2.imwrite(str(PREVIEW), trimmed)

    frame = cv2.imread(str(ROOT / "public" / "Annimation.jpeg"), cv2.IMREAD_COLOR)
    canvas = cv2.cvtColor(frame, cv2.COLOR_BGR2BGRA)
    fh, fw = canvas.shape[:2]
    target_w = int(fw * 0.68)
    scale = target_w / trimmed.shape[1]
    target_h = int(trimmed.shape[0] * scale)
    cut = cv2.resize(trimmed, (target_w, target_h), interpolation=cv2.INTER_AREA)
    x = (fw - target_w) // 2
    y = int(fh * 0.365)
    y2 = min(fh, y + target_h)
    roi = canvas[y:y2, x : x + target_w]
    src = cut[: y2 - y, :]
    a = src[:, :, 3:4].astype(np.float32) / 255.0
    roi[:, :, :3] = (src[:, :, :3] * a + roi[:, :, :3] * (1.0 - a)).astype(np.uint8)
    cv2.imwrite(str(COMPOSITE), canvas)
    print("wrote", OUT, trimmed.shape[1], "x", trimmed.shape[0])


if __name__ == "__main__":
    main()
