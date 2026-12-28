#!/usr/bin/env python3
"""The butterfly (WallyOS 1.4.1, original design, approved by the owner): one flutters across his screen and he follows
it, it lands on his nose, he goes cross-eyed and holds his breath, it tickles, he giggles, and waves it goodbye.
Played now and then while exploring (WallyButterfly in exploring.json, WallyExploreExtras). No driving.
The butterfly is drawn by vic-anim over his real face: effect Butterfly, wallyButterfly.h (its path and wings) with the
wing picture in wallyButterflyWing.h, which this script draws. fly() here and Fly() there are the same path.
Sounds: only Cozmo's own voice from the banks he already has, one take picked at random by the sound engine.
Run: python3 gen_butterfly.py (clip and wing picture); then python3 -c "import gen_fx; gen_fx.write_header()"."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wally_anim import L, Rr, face_keyframes, head_lift, write
from merge_banks import fnv1

ANIM = "anim_wally_butterfly_01"
WING = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../animProcess/src/cozmoAnim/animation/wallyButterflyWing.h")
IN, LAND, TICKLE, OFF, GONE = 700, 4100, 6300, 7000, 9000          # the same times are in wallyButterfly.h
FX = {ANIM: [("Butterfly", IN, GONE - IN, 0)]}
VO = "Play__Robot_Vo__"
EYES = dict(norm={}, wow=dict(sx=.95, sy=1.08), down=dict(sx=.86, sy=.8, uLid=.16), hold=dict(sx=.84, sy=.86, uLid=.1),
            shut=dict(sx=.95, sy=.62, lLid=.4, lBend=.42), happy=dict(sx=1.05, sy=.98, lLid=.34, lBend=.38),
            soft=dict(sx=.98, sy=.92, lLid=.14, lBend=.2))

def snd(t, event, vol):
    e = VO + event
    return {"Name": "RobotAudioKeyFrame", "triggerTime_ms": int(t),
            "eventGroups": [{"audioName": [e], "eventIds": [fnv1(e.lower())], "volumes": [vol], "probabilities": [1.0]}]}

def eye(n, side, dx=0):
    p = dict(EYES[n]); p["sx"] = 1.21 * p.get("sx", 1); p["sy"] = .91 * p.get("sy", 1)
    p["cx"] = (9.7 if side is L else -10.8) + dx
    return side(**p)

PATH = [(205, 8), (140, 70), (20, -6), (16, 62), (88, 10), (92, 79)]   # the last one is his nose

def fly(t):
    """where the butterfly is (screen px) and how open its wings are; None: not there"""
    if t < IN or t > GONE: return None
    nose = PATH[-1]
    if t < LAND:
        u = (t - IN) / (LAND - IN); s = u * u * (3 - 2 * u) * 5; i = min(4, int(s)); f = s - i
        q = lambda k: PATH[max(0, min(5, k))]
        c = lambda a: .5 * (2 * q(i)[a] + (q(i + 1)[a] - q(i - 1)[a]) * f
                            + (2 * q(i - 1)[a] - 5 * q(i)[a] + 4 * q(i + 1)[a] - q(i + 2)[a]) * f * f
                            + (3 * q(i)[a] - q(i - 1)[a] - 3 * q(i + 1)[a] + q(i + 2)[a]) * f ** 3)
        w = (1 - u) ** .3
        return c(0) + 3 * math.sin(t / 90) * w, c(1) + 4 * math.sin(t / 70) * w, abs(math.sin(t / 52))
    if t < OFF: return nose[0], nose[1], .35 + .65 * (.5 + .5 * math.cos((t - LAND) / 210))
    u = (t - OFF) / (GONE - OFF)
    return nose[0] + 95 * u ** 1.6 + 10 * math.sin(u * 9) * (1 - u), nose[1] - 105 * u ** 1.2 + 3 * math.sin(t / 70), abs(math.sin(t / 52))

def build():
    rows = []; pose = [10, 32]
    def k(t, e, h=None, lift=None, x=0, y=0, near=0):
        if h is not None: pose[0] = h
        if lift is not None: pose[1] = lift
        rows.append((t, eye(e, L, near), eye(e, Rr, -near), [0, x, y, 1, 1], *pose))
    def follow(t0, t1, e, lag=130):
        for t in range(t0, t1, 165):
            b = fly(max(IN, t - lag)) or (92, 48, 0)
            k(t, e, round(12 - (b[1] - 48) * .22, 1), x=max(-22, min(22, (b[0] - 92) * .24)), y=max(-9, min(9, (b[1] - 48) * .18)))
    k(0, "norm"); k(650, "norm"); k(850, "wow", 16, x=18, y=-6); follow(1010, LAND - 250, "wow")
    # it's on his nose: cross-eyed, dead still, one careful blink
    k(LAND, "down", 2, y=-7, near=5); k(LAND + 250, "hold", 0, y=-9, near=9); k(LAND + 1150, "hold", y=-9, near=9)
    k(LAND + 1230, "shut", y=-9, near=7); k(LAND + 1330, "shut", y=-9, near=7); k(LAND + 1420, "hold", y=-9, near=9)
    # it tickles, he giggles
    for i in range(5): k(TICKLE - 520 + i * 100, "hold", x=1.3 if i % 2 else -1.3, y=-9, near=9)
    k(TICKLE, "happy", 3, y=-11, near=5); k(TICKLE + 250, "happy", 5, y=-13, near=5); k(TICKLE + 500, "happy", 3, y=-11, near=5)
    follow(OFF + 80, OFF + 1300, "soft", 60)
    # waves goodbye with his arm
    k(OFF + 1400, "soft", 24, 34, x=18, y=-8); k(OFF + 1600, "soft", 24, 62, x=18, y=-8)
    for i, l in enumerate((46, 62, 46, 62)): k(OFF + 1800 + i * 200, "happy" if i > 1 else "soft", 24, l, x=16 - 5 * i, y=-7)
    k(OFF + 2800, "happy", 16, 32); k(OFF + 3300, "norm", 10); k(OFF + 3500, "norm")
    return face_keyframes(rows, rows[-1][0], blink=False) + head_lift(rows) + [
        snd(880, "Shared_Surprised_Short", .8), snd(1900, "Shared_Curious_Mutter", .6),
        snd(LAND + 150, "Shared_Inhale_Breath_Medium", .8), snd(TICKLE, "Fist_Bump_Giggle", .9),
        snd(OFF + 350, "Shared_Curious_Short", .7), snd(OFF + 1600, "Shared_Happy", .9)]

# ---- the wing picture (right wing, body at x = 0): 2 texels per screen pixel, x 0..18, y -18..14
TW, TH, TS, TY = 36, 64, 2, -18
def bez(p0, p1, p2, p3, n=24):
    return [tuple((1 - u) ** 3 * p0[a] + 3 * u * (1 - u) ** 2 * p1[a] + 3 * u * u * (1 - u) * p2[a] + u ** 3 * p3[a] for a in (0, 1))
            for u in (i / n for i in range(n + 1))]
def grad(x, y, a, b, stops):
    """canvas-style radial gradient between circles a and b (x, y, r)"""
    lo, hi = 0.0, 1.0                                   # b contains a: the circle through (x, y) by bisection
    for _ in range(24):
        m = (lo + hi) / 2
        cx, cy, r = (a[i] + (b[i] - a[i]) * m for i in range(3))
        if math.hypot(x - cx, y - cy) > r: lo = m
        else: hi = m
    for (p, c), (q, d) in zip(stops, stops[1:]):
        if hi <= q: return tuple(c[i] + (d[i] - c[i]) * max(0, hi - p) / (q - p) for i in range(3))
    return stops[-1][1]
def inside(poly, x, y):
    r = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0: r = not r
    return r
def write_wing():
    rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    up = bez((1, 0), (3, -13), (15, -17), (17, -9)) + bez((17, -9), (18, -3), (8, 1), (1, 1))
    lo = bez((1, 0), (10, 0), (15, 5), (11, 10)) + bez((11, 10), (7, 14), (2, 8), (1, 2))
    gu = ((5, -4, 1), (8, -6, 14), [(0, rgb("d8f2ff")), (.45, rgb("55b8ff")), (1, rgb("3a5cff"))])
    gl = ((5, 5, 1), (6, 6, 10), [(0, rgb("ffd9f1")), (.5, rgb("ff8ad0")), (1, rgb("b455ff"))])
    out = []
    for j in range(TH):
        for i in range(TW):
            acc = [0, 0, 0]; n = 0
            for sy in range(4):
                for sx in range(4):
                    x, y = (i + (sx + .5) / 4) / TS, (j + (sy + .5) / 4) / TS + TY
                    if math.hypot(x - 12, y + 9) < 1.5: c = (255, 255, 255)
                    elif inside(lo, x, y): c = grad(x, y, *gl)
                    elif inside(up, x, y): c = grad(x, y, *gu)
                    else: continue
                    n += 1; acc = [p + q for p, q in zip(acc, c)]
            r, g, b = (int(round(v / n)) for v in acc) if n else (0, 0, 0)
            out.append("0x%08x" % (int(n * 255 / 16) << 24 | r << 16 | g << 8 | b))
    txt = ["// Generated by wallyos/tools/gen_butterfly.py - do not edit by hand.",
           "// The butterfly's right wing, 0xAARRGGBB, %d texels per screen pixel" % TS, "#pragma once", "#include <cstdint>", "",
           "// clang-format off", "constexpr int kWingW = %d, kWingH = %d, kWingScale = %d, kWingTop = %d;" % (TW, TH, TS, TY),
           "static const uint32_t kWing[kWingW * kWingH] = {"]
    txt += ["  " + ", ".join(out[k:k + 12]) + "," for k in range(0, len(out), 12)] + ["};", "// clang-format on"]
    open(WING, "w").write("\n".join(txt) + "\n"); print("wrote", os.path.normpath(WING))

if __name__ == "__main__":
    write(ANIM, build(), sounds=False)
    write_wing()
