import math
import os
import random
import struct
import zlib

W = 1024
H = 1024
CANVAS = bytearray(W * H * 3)


def clamp01(value):
    if value < 0.0:
        return 0.0
    if value > 1.0:
        return 1.0
    return value


def blend_px(x, y, color, alpha):
    if alpha <= 0.0 or x < 0 or x >= W or y < 0 or y >= H:
        return
    if alpha > 1.0:
        alpha = 1.0
    i = (y * W + x) * 3
    inv = 1.0 - alpha
    CANVAS[i] = int(CANVAS[i] * inv + color[0] * alpha + 0.5)
    CANVAS[i + 1] = int(CANVAS[i + 1] * inv + color[1] * alpha + 0.5)
    CANVAS[i + 2] = int(CANVAS[i + 2] * inv + color[2] * alpha + 0.5)


def mix(a, b, t):
    return (
        int(a[0] * (1.0 - t) + b[0] * t + 0.5),
        int(a[1] * (1.0 - t) + b[1] * t + 0.5),
        int(a[2] * (1.0 - t) + b[2] * t + 0.5),
    )


def fill_background():
    top = (247, 232, 203)
    mid = (238, 222, 190)
    bottom = (169, 205, 190)
    for y in range(H):
        t = y / (H - 1)
        if t < 0.55:
            color = mix(top, mid, t / 0.55)
        else:
            color = mix(mid, bottom, (t - 0.55) / 0.45)
        row = bytes(color) * W
        start = y * W * 3
        CANVAS[start:start + W * 3] = row
    ellipse(505, 405, 430, 360, (255, 244, 205), 0.34, 90.0)
    ellipse(150, 170, 120, 120, (255, 255, 240), 0.16, 35.0)
    ellipse(890, 190, 150, 150, (255, 238, 190), 0.15, 45.0)
    ellipse(850, 760, 180, 180, (190, 224, 205), 0.16, 50.0)
    ellipse(120, 720, 130, 130, (255, 224, 180), 0.12, 40.0)


def ellipse(cx, cy, rx, ry, color, alpha=1.0, feather=2.0):
    x0 = max(0, int(math.floor(cx - rx - feather - 1)))
    x1 = min(W - 1, int(math.ceil(cx + rx + feather + 1)))
    y0 = max(0, int(math.floor(cy - ry - feather - 1)))
    y1 = min(H - 1, int(math.ceil(cy + ry + feather + 1)))
    scale = min(rx, ry) / max(feather, 0.001)
    for y in range(y0, y1 + 1):
        dy = (y + 0.5 - cy) / ry
        dy2 = dy * dy
        if dy2 > 1.2:
            continue
        for x in range(x0, x1 + 1):
            dx = (x + 0.5 - cx) / rx
            d = math.sqrt(dx * dx + dy2)
            cover = clamp01((1.0 - d) * scale + 0.5)
            if cover > 0.0:
                blend_px(x, y, color, alpha * cover)


def dist_to_segment(px, py, ax, ay, bx, by):
    vx = bx - ax
    vy = by - ay
    wx = px - ax
    wy = py - ay
    denom = vx * vx + vy * vy
    if denom == 0.0:
        t = 0.0
    else:
        t = (wx * vx + wy * vy) / denom
        if t < 0.0:
            t = 0.0
        elif t > 1.0:
            t = 1.0
    qx = ax + t * vx
    qy = ay + t * vy
    return math.hypot(px - qx, py - qy)


def point_in_polygon(px, py, points):
    inside = False
    j = len(points) - 1
    for i in range(len(points)):
        xi, yi = points[i]
        xj, yj = points[j]
        crosses = (yi > py) != (yj > py)
        if crosses:
            x_at = (xj - xi) * (py - yi) / (yj - yi) + xi
            if px < x_at:
                inside = not inside
        j = i
    return inside


def polygon(points, color, alpha=1.0, feather=2.0):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    x0 = max(0, int(math.floor(min(xs) - feather - 1)))
    x1 = min(W - 1, int(math.ceil(max(xs) + feather + 1)))
    y0 = max(0, int(math.floor(min(ys) - feather - 1)))
    y1 = min(H - 1, int(math.ceil(max(ys) + feather + 1)))
    edges = []
    for i in range(len(points)):
        edges.append((points[i], points[(i + 1) % len(points)]))
    for y in range(y0, y1 + 1):
        py = y + 0.5
        for x in range(x0, x1 + 1):
            px = x + 0.5
            dist = min(dist_to_segment(px, py, a[0], a[1], b[0], b[1]) for a, b in edges)
            inside = point_in_polygon(px, py, points)
            signed = dist if inside else -dist
            cover = clamp01(signed / max(feather, 0.001) + 0.5)
            if cover > 0.0:
                blend_px(x, y, color, alpha * cover)


def line(x1, y1, x2, y2, width, color, alpha=1.0):
    pad = width * 0.5 + 2.0
    x0 = max(0, int(math.floor(min(x1, x2) - pad)))
    x1b = min(W - 1, int(math.ceil(max(x1, x2) + pad)))
    y0 = max(0, int(math.floor(min(y1, y2) - pad)))
    y1b = min(H - 1, int(math.ceil(max(y1, y2) + pad)))
    half = width * 0.5
    for y in range(y0, y1b + 1):
        py = y + 0.5
        for x in range(x0, x1b + 1):
            dist = dist_to_segment(x + 0.5, py, x1, y1, x2, y2)
            cover = clamp01((half - dist) / 1.6 + 0.5)
            if cover > 0.0:
                blend_px(x, y, color, alpha * cover)


def curve(p0, p1, p2, width, color, alpha=1.0, steps=42):
    prev = p0
    for i in range(1, steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = mt * mt * p0[0] + 2.0 * mt * t * p1[0] + t * t * p2[0]
        y = mt * mt * p0[1] + 2.0 * mt * t * p1[1] + t * t * p2[1]
        line(prev[0], prev[1], x, y, width, color, alpha)
        prev = (x, y)


def arc(cx, cy, rx, ry, start_deg, end_deg, width, color, alpha=1.0, steps=48):
    prev = None
    for i in range(steps + 1):
        t = i / steps
        ang = math.radians(start_deg + (end_deg - start_deg) * t)
        point = (cx + math.cos(ang) * rx, cy + math.sin(ang) * ry)
        if prev is not None:
            line(prev[0], prev[1], point[0], point[1], width, color, alpha)
        prev = point


def draw_eye(cx, cy, tilt):
    ellipse(cx, cy + 5, 86, 104, (74, 39, 24), 1.0, 2.0)
    ellipse(cx, cy, 78, 97, (217, 138, 43), 1.0, 2.0)
    ellipse(cx - 12, cy - 18, 58, 72, (246, 184, 74), 0.85, 5.0)
    ellipse(cx + 5, cy + 8, 34, 63, (24, 16, 14), 1.0, 2.0)
    ellipse(cx - 20, cy - 35, 17, 24, (255, 255, 255), 0.96, 2.0)
    ellipse(cx + 24, cy + 30, 9, 13, (255, 248, 220), 0.85, 2.0)
    arc(cx, cy - 8, 86, 104, 198 + tilt, 342 + tilt, 9, (66, 34, 22), 0.92, 42)
    arc(cx, cy + 8, 78, 98, 24 + tilt, 132 + tilt, 4, (122, 67, 35), 0.55, 36)


def draw_cat():
    ginger = (232, 158, 88)
    ginger_dark = (190, 105, 48)
    ginger_deep = (151, 76, 35)
    cream = (255, 238, 205)
    cream_shadow = (239, 205, 155)
    pink = (239, 138, 151)
    pink_dark = (204, 92, 110)
    teal = (54, 142, 139)

    # Soft shadow and blanket.
    ellipse(520, 900, 410, 145, (112, 91, 70), 0.18, 35.0)
    ellipse(512, 1018, 650, 300, (211, 151, 143), 1.0, 3.0)
    ellipse(512, 980, 610, 255, (224, 169, 155), 0.75, 8.0)
    for i, y in enumerate((880, 940, 1000)):
        curve((90, y), (512, y - 24), (934, y), 4, (196, 128, 122), 0.22, 36)

    # Body and chest.
    ellipse(512, 800, 365, 315, ginger_dark, 1.0, 3.0)
    ellipse(500, 782, 340, 292, ginger, 1.0, 3.0)
    ellipse(512, 835, 205, 205, cream, 0.92, 8.0)
    ellipse(392, 760, 150, 180, (246, 181, 105), 0.55, 18.0)

    # Ears, drawn behind the head and kept tall enough to read at a glance.
    polygon([(226, 410), (268, 104), (486, 246), (438, 440)], ginger_dark, 1.0, 2.0)
    polygon([(806, 420), (766, 112), (548, 254), (598, 448)], ginger_dark, 1.0, 2.0)
    polygon([(278, 372), (306, 176), (430, 276), (402, 398)], pink, 0.94, 2.0)
    polygon([(752, 384), (728, 182), (608, 284), (634, 406)], pink, 0.94, 2.0)
    curve((306, 196), (350, 292), (342, 372), 5, pink_dark, 0.42, 28)
    curve((726, 202), (688, 296), (692, 380), 5, pink_dark, 0.42, 28)

    # Head: large and centered, with a slight feature offset for a head tilt.
    ellipse(518, 486, 344, 300, ginger_dark, 1.0, 3.0)
    ellipse(508, 474, 334, 292, ginger, 1.0, 3.0)
    ellipse(455, 410, 245, 190, (246, 181, 105), 0.58, 24.0)
    ellipse(660, 560, 190, 190, (214, 126, 58), 0.38, 28.0)
    ellipse(522, 642, 188, 112, cream, 0.96, 16.0)
    ellipse(508, 626, 138, 82, (255, 246, 220), 0.62, 18.0)

    # Cheek tufts.
    polygon([(190, 560), (112, 620), (205, 640), (150, 700), (250, 690)], ginger, 0.95, 2.0)
    polygon([(838, 570), (918, 626), (826, 650), (884, 706), (784, 696)], ginger, 0.95, 2.0)
    polygon([(215, 610), (150, 650), (225, 665)], cream_shadow, 0.75, 2.0)
    polygon([(815, 620), (882, 656), (806, 674)], cream_shadow, 0.75, 2.0)

    # Tabby markings: short forehead marks only, so the whisker area stays clean.
    curve((428, 262), (434, 308), (428, 348), 11, ginger_deep, 0.50, 26)
    curve((508, 248), (512, 300), (508, 346), 12, ginger_deep, 0.54, 26)
    curve((588, 262), (586, 308), (594, 348), 11, ginger_deep, 0.48, 26)

    # Eyes and expression.
    draw_eye(392, 474, -4)
    draw_eye(642, 488, 4)
    curve((320, 380), (392, 352), (462, 382), 7, ginger_deep, 0.50, 30)
    curve((574, 392), (642, 366), (710, 396), 7, ginger_deep, 0.48, 30)
    ellipse(318, 598, 62, 34, pink, 0.20, 12.0)
    ellipse(716, 610, 62, 34, pink, 0.18, 12.0)

    # Nose, mouth, and a tiny tongue blep.
    polygon([(492, 580), (552, 580), (522, 620)], pink_dark, 1.0, 2.0)
    ellipse(522, 586, 34, 22, pink, 1.0, 2.0)
    ellipse(510, 578, 10, 6, (255, 205, 210), 0.85, 2.0)
    line(522, 614, 522, 640, 5, (112, 55, 43), 0.85)
    curve((522, 640), (492, 666), (458, 650), 6, (112, 55, 43), 0.88, 30)
    curve((522, 640), (552, 668), (588, 650), 6, (112, 55, 43), 0.88, 30)
    ellipse(540, 663, 25, 17, pink, 0.96, 2.0)
    curve((526, 656), (540, 672), (556, 657), 3, pink_dark, 0.55, 20)

    # Whiskers.
    for dy, bend in ((-18, -18), (2, 0), (22, 18)):
        curve((468, 610 + dy), (350, 596 + dy + bend), (205, 612 + dy + bend), 4, (255, 252, 240), 0.88, 36)
        curve((576, 612 + dy), (694, 600 + dy + bend), (838, 618 + dy + bend), 4, (255, 252, 240), 0.88, 36)

    # Raised paw beside the right cheek.
    ellipse(806, 680, 104, 132, ginger_dark, 1.0, 3.0)
    ellipse(798, 668, 96, 122, (246, 181, 105), 1.0, 3.0)
    ellipse(798, 704, 56, 62, cream, 0.90, 6.0)
    for x, y, rx, ry in ((744, 600, 23, 31), (784, 580, 25, 34), (828, 582, 25, 34), (864, 604, 22, 30)):
        ellipse(x, y, rx, ry, (246, 181, 105), 1.0, 2.0)
        ellipse(x, y + 7, rx * 0.46, ry * 0.46, pink, 0.90, 2.0)
    ellipse(800, 700, 32, 26, pink, 0.94, 2.0)

    # Resting paw on the blanket, with toe separations instead of a row of dots.
    ellipse(330, 876, 116, 76, ginger_dark, 1.0, 3.0)
    ellipse(330, 864, 106, 66, (246, 181, 105), 1.0, 3.0)
    for x in (278, 318, 358, 396):
        ellipse(x, 832, 23, 29, (246, 181, 105), 1.0, 2.0)
    curve((292, 824), (292, 856), (300, 884), 4, ginger_deep, 0.38, 22)
    curve((336, 820), (336, 854), (344, 884), 4, ginger_deep, 0.38, 22)
    curve((378, 826), (378, 856), (386, 884), 4, ginger_deep, 0.36, 22)
    ellipse(338, 884, 30, 20, pink, 0.72, 3.0)

    # Small yarn loop and ball: a character detail, kept subordinate.
    curve((744, 724), (814, 778), (884, 730), 7, teal, 0.92, 42)
    curve((884, 730), (928, 792), (888, 848), 6, teal, 0.88, 36)
    ellipse(880, 864, 58, 58, teal, 1.0, 2.0)
    ellipse(862, 844, 34, 26, (93, 176, 168), 0.72, 5.0)
    curve((834, 830), (878, 850), (922, 824), 4, (32, 104, 105), 0.62, 28)
    curve((830, 858), (880, 878), (926, 852), 4, (32, 104, 105), 0.58, 28)
    curve((838, 890), (882, 904), (920, 884), 4, (32, 104, 105), 0.54, 28)
    curve((850, 818), (872, 864), (856, 910), 4, (32, 104, 105), 0.50, 28)
    curve((886, 812), (898, 862), (884, 914), 4, (32, 104, 105), 0.46, 28)

    # Deterministic fine fur strokes.
    rng = random.Random(20261206)
    for _ in range(190):
        ang = rng.uniform(0.0, math.tau)
        rad = rng.uniform(0.80, 0.99)
        x = 512 + math.cos(ang) * 318 * rad
        y = 482 + math.sin(ang) * 276 * rad
        if y > 760:
            continue
        muzzle_d = ((x - 522) / 205.0) ** 2 + ((y - 642) / 128.0) ** 2
        eye_d = min(((x - 392) / 112.0) ** 2 + ((y - 474) / 132.0) ** 2,
                    ((x - 642) / 112.0) ** 2 + ((y - 488) / 132.0) ** 2)
        if muzzle_d < 1.0 or eye_d < 1.0:
            continue
        length = rng.uniform(10.0, 24.0)
        dx = math.cos(ang) * length
        dy = math.sin(ang) * length * 0.55 + rng.uniform(3.0, 8.0)
        color = cream if rng.random() < 0.45 else ginger_deep
        alpha = rng.uniform(0.07, 0.16)
        line(x, y, x + dx, y + dy, rng.uniform(1.2, 2.2), color, alpha)
    for _ in range(90):
        x = rng.uniform(250, 775)
        y = rng.uniform(700, 940)
        length = rng.uniform(9.0, 22.0)
        line(x, y, x + length, y + rng.uniform(3.0, 8.0), 1.5, cream, rng.uniform(0.06, 0.14))


def png_chunk(kind, data):
    return (
        struct.pack(">I", len(data))
        + kind
        + data
        + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    )


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(CANVAS[y * stride:(y + 1) * stride])
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    data = (
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", ihdr)
        + png_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + png_chunk(b"IEND", b"")
    )
    with open(path, "wb") as fh:
        fh.write(data)


def main():
    fill_background()
    draw_cat()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
