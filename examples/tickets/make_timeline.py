"""Regenerate both sample timelines using the included pre-drawn artwork.

The quantities are a fixed, simulated input. Artwork with numbers baked into it
must be regenerated separately if the fixture changes.
"""

import functools
import json
import math
from math import pi, cos, sin
from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parent
out = root / "art"
BATCHES = [
    ("B01", 208),
    ("B02", 175),
    ("B03", 48),
    ("B04", 242),
    ("B05", 130),
    ("B06", 181),
    ("B07", 48),
    ("B08", 216),
]
LEDGER = 1248
assert sum(q for _, q in BATCHES) == LEDGER


def suffix(name):
    return ".jpg" if name.startswith("desk") else ".png"


def S(a, b, x):
    y = min(1, max(0, (x - a) / (b - a)))
    return y * y * (3 - 2 * y)


def e(a, b, x):
    x = min(1, max(0, (x - a) / (b - a)))
    return 1 - (1 - x) ** 3


def hit(t, d=0.28):
    u = min(max(0, t / d), 1)
    return 1 + 2.54 * (u - 1) ** 3 + 1.54 * (u - 1) ** 2


def gate(t, a, b, d=0.13):
    return S(a, a + d, t) * S(b, b - d, t)


@functools.lru_cache(200)
def assetdim(name):
    path = out / (name + suffix(name))
    with Image.open(path) as a:
        return a.size


def layers(frame, portrait=False):
    P = portrait
    t = frame / 30
    W, H = (1080, 1920) if P else (1920, 1080)
    m = W / 2
    y = H / 2
    layers = []

    def add(name, x, y0, s=1, r=0, a=1, v=None):
        if a < 0.004 or s < 0.001:
            return
        filename = name + suffix(name)
        layers.append(
            [
                filename,
                round(x, 3),
                round(y0, 3),
                round(s, 5),
                round(s if v == None else v, 5),
                round(r, 3),
                round(min(1, a), 4),
            ]
        )

    def caption(i, start, end):
        w, h = assetdim("sub" + str(i))
        sz = min((850 if P else 1480) / w, 1.04)
        add("sub" + str(i), m, 1530 if P else 974, sz, 0, gate(t, start, end, 0.105))

    add("deskP" if P else "desk", m, y)
    # Opening. Two unbalanced totals appear on real pieces of paper.
    if t < 3.57:
        for j in [0, 1]:
            sign = j * 2 - 1
            u = e(0.018 + 0.085 * j, 0.59 + 0.085 * j, t)
            enter = 1 - u
            out1 = S(2.98 + 0.064 * j, 3.49 + 0.064 * j, t)
            x = m + sign * (
                (16 if P else 452) + enter * 145 + out1 * (620 if P else 864)
            )
            yy = (
                (797 + sign * 301 if P else 495 + sign * 31)
                + 96 * enter
                - out1 * (262 + sign * 73)
                - 18 * sin(0.84 * t + j * 0.35)
            )
            s = (
                (1.018 if P else 1.004)
                * (0.91 + 0.09 * u + 0.021 * t)
                * (1 + 0.078 * out1)
            )
            r = sign * (
                3.9 + 7 * enter + 16 * out1 - 1.44 * S(0.69, 2.78, t)
            ) + 0.27 * cos(t * 1.52)
            add("total" + str(j), x, yy, s, r)
        if not P:
            add("neq", m, 488, 0.84 * hit(t - 0.47), 0, S(3.28, 3.0, t))
        appear = 1.24
        if t > appear:
            k = hit(t - appear, 0.33)
            xx = S(2.98, 3.4, t)
            add(
                "st0",
                m - 70 * xx,
                807 + 260 * xx if P else 785 + 280 * xx,
                (0.84 if P else 0.94) * (0.98 + 0.43 * (1 - k)),
                -7 + 13 * xx,
                gate(t, appear, 3.38, 0.078),
            )
        caption(0, 0.34 if P else 0.08, 2.94 if P else 3.0)
    if 2.98 < t < 12.22:
        cen = 872 if P else 512

        u = hit(t - 3.23, 0.43)
        hd = "batchHead" if t < 6.35 else "batchHead2"
        hA = gate(t, 3.26, 6.34) if t < 6.35 else gate(t, 6.35, 8.63)
        add(hd, m, (254 if P else 139) + 32 * (1 - u), 1 if P else 0.77, 0, hA)
        # As each ID is exposed the camera follows it. The third ticket is invalidated and removed.
        z = S(5.93, 6.64, t) * S(8.72, 8.13, t)
        invalid = S(10.07, 10.89, t)
        end = S(11.34, 12.06, t)

        for j in [0, 1, 2]:
            k = j - 1
            a = 3.02 + j * 0.12
            arr = hit(t - a, 0.58)
            if t < a:
                continue
            early = 1 - S(3.85, 5.9, t)
            if P:
                stamp = S(7.59 + 0.34 * j, 7.85 + 0.34 * j, t)
                slide = 1 - e(a, a + 0.66, t)
                x = m + (1 if j != 1 else -1) * 1150 * slide
                yy = 835 + 325 * k + 15 * k * early
                if j != 2:
                    yy += invalid * 162
                if j == 2:
                    fly = max(0, (t - 10.14) / 0.73)
                    x += fly * fly * 1230
                    yy += fly * fly * 300
                else:
                    fly = 0
                    x -= (1 if j == 0 else -1) * end * 1180
                if x < -510 or x > W + 510:
                    continue
                angle = k * (2.7 * early + 0.35) + 11 * slide + 12 * fly
                g = 1.02 + 0.025 * sin(t * 2.04 + j) * early + 0.045 * z

                def subasset(name, dx=0, subscale=1.0, r=0, alpha=1):
                    add(
                        name,
                        x + dx * g * cos(angle * pi / 180),
                        yy + dx * g * sin(angle * pi / 180),
                        g * subscale,
                        angle + r,
                        alpha,
                    )

                subasset("wide" + str(j))
                f = S(6.34 + 0.20 * j, 6.76 + 0.20 * j, t)
                if f < 1:
                    subasset("flap", -299 - 347 * f, 1.0, -12 * f, 1 - S(0.08, 0.67, f))
                subasset("cover", 306)
                if stamp:
                    subasset(
                        "seal" + str(int(j == 2)),
                        298,
                        1 + 0.35 * (1 - stamp),
                        -8 + 3 * j,
                        stamp,
                    )
                continue
            x = m + k * (516 + 12 * z)
            yy = cen + 19 * abs(k) * early + 56 * z
            scale0 = 0.876 + 0.07 * z + 0.014 * sin(t * 1.56)
            if j != 2:
                x += invalid * (1.0 if j == 1 else 0.85) * (249 if not P else 142)
            yy += 29 * sin((t - 3.12) * 1.62 + j * 0.8) * early + 710 * (1 - arr)
            x += k * 127 * (arr - 1)
            angle = k * (4.33 * early + 0.59) + k * 13 * (1 - arr)
            if j == 2:
                fly = max(0, (t - 10.14) / 0.75)
                x += fly * fly * 983
                yy += fly * fly * 860 - 339 * fly
                angle += 43 * fly * fly
            else:
                yy -= end * 1210
                x += k * 112 * end
            if yy > H + 510 or x > W + 422:
                continue
            scale0 *= 1 + 0.07 * invalid * (1 if j != 2 else 0)

            # Child layers use the coordinate space of their ticket.
            def local(n, dx, dy, sc=1, r=0, opacity=1, vy=None):
                sa = sin(angle * pi / 180)
                ca = cos(angle * pi / 180)
                add(
                    n,
                    x + (dx * ca - dy * sa) * scale0,
                    yy + (dy * ca + dx * sa) * scale0,
                    scale0 * sc,
                    angle + r,
                    opacity,
                    None if vy is None else vy * scale0,
                )

            local("batch" + str(j), 0, 0)
            flip = S(6.34 + 0.173 * j, 6.76 + 0.173 * j, t)
            if flip < 0.996:
                local("fold", 0, -219 - 72 * flip, 1, 0, 1, 1 - flip)
            if 3.9 < t < 6.05:
                pp = (t - 3.94 - 0.19 * j) / 1.15
                if 0 < pp < 1:
                    local("scan", 0, -125 + 288 * pp, 0.96, 0, gate(pp, 0, 1))
            if j < 2:
                u2 = hit(t - 8.03 - j * 0.27)
                local(
                    "tick", 175, 89, 0.92 * u2, 0, gate(t, 8.03 + j * 0.27, 11.84, 0.14)
                )
            if j == 2 and t > 8.69:
                u3 = hit(t - 8.69, 0.26)
                local("void", -4, 23, 1 + (0.68 * (1 - u3)), -14, S(8.69, 8.76, t))
            if t > 7.64:
                local("ver" + str(j), 0, 361, 1.0, 0, gate(t, 7.64 + 0.28 * j, 11.86))
        if 8.65 < t < 11.68:
            add("once", m, 294 if P else 150, 1 if P else 0.85, 0, gate(t, 8.66, 11.63))
        caption(2, 3.49, 5.98)
        caption(3, 6.16, 7.79)
        caption(4, 7.94, 11.53)
    if 11.46 <= t < 16.14:
        u = e(11.48, 12.17, t)
        exit = S(15.34, 16.08, t)
        add("headC", m, 263 if P else 218, 1, 0, gate(t, 11.71, 15.61, 0.22))
        k = round(8 * S(12.03, 14.07, t))
        summ = []
        for i in [0, 1]:
            h = i * 2 - 1
            xx = m + ((0 if P else 459) + 542 * (1 - u) + 764 * exit) * h
            yy = 813 + 265 * h if P else 515
            sf = 1.08 if P else 1.063
            add("count" + str(i), xx, yy, sf)
            n = LEDGER if i == 0 else sum(q for _, q in BATCHES)
            value = n if i == 0 or k >= 8 else sum(v for a, v in BATCHES[:k])
            summ.append(value)
            st = str(value).rjust(4)
            for j, ch in enumerate(st):
                if ch == " ":
                    continue
                dy = 0 if i == 0 or k == 8 else (sin(t * 30) * 4)
                add(
                    "num" + ch,
                    xx + [-217, -65, 43, 151][j] * sf,
                    yy + (43 + dy) * sf,
                    sf * 0.96,
                )
            if value >= 1000:
                add("comma", xx - 145 * sf, yy + 105 * sf, sf * 0.91)
            if i == 1:
                add("progress" + str(k), xx, yy + 145 * sf, sf * 0.81)
        if k == 8:
            add(
                "isEq" if summ[0] == summ[1] else "neq",
                m,
                813 if P else 515,
                hit(t - 13.91, 0.25),
                0,
                gate(t, 13.93, 15.77),
            )
            if summ[0] == summ[1]:
                add(
                    "st1",
                    m,
                    1391 if P else 831,
                    hit(t - 14.25, 0.32) * 0.85,
                    -6,
                    gate(t, 14.22, 15.71),
                )
        caption(5, 11.89, 15.24)
    if t >= 15.55:
        u = hit(t - 15.55, 0.63)
        x = 540 if P else 1270
        yy = 670 if P else 530
        add(
            "datafile",
            (540 if P else 436) + 100 * (u - 1),
            1194 if P else 524,
            0.852 if P else 1.01,
            0,
            S(15.68, 16.08, t),
        )
        add(
            "final",
            x,
            (yy + 1050 * (1 - u)),
            (0.965 if P else 1.02) + 0.018 * (t - 16),
            -2.6 + (1 - u) * 9,
        )
        add("tick", m - 114, 290 if P else 171, hit(t - 16.02) * 0.79)
        add("match", m + 43, 290 if P else 171, 1.0, 0, S(16.04, 16.28, t))
        caption(6, 15.95, 17.93)
    idx = sum(t >= a for a in [3.11, 6.36, 11.68, 15.62])
    safe = (1 - gate(t, 2.91, 3.76, 0.12)) * (1 - gate(t, 11.35, 12.01, 0.12))
    add("slug" + str(idx), 268 if P else 295, 88 if P else 80, 0.96, 0, safe)
    add("test", W - (214 if P else 232), 88 if P else 80, 0.91 if P else 1, 0, safe)
    return layers


def build(portrait):
    w, h = (1080, 1920) if portrait else (1920, 1080)
    frames = [layers(i, portrait) for i in range(540)]
    assets = {
        name: assetdim(Path(name).stem)
        for name in sorted({layer[0] for row in frames for layer in row})
    }
    return dict(w=w, h=h, fps=30, frames=frames, assets=assets)


if __name__ == "__main__":
    for tag in ("main", "portrait"):
        timeline = build(tag == "portrait")
        (root / f"{tag}.json").write_text(
            json.dumps(timeline, separators=(",", ":")) + chr(10), encoding="utf8"
        )
