#!/usr/bin/env python3
"""The fart and the ta-da (WallyOS 1.4.1, original design with the owner's two recordings): he stops, looks left and
right, squeezes hard and shakes, lets one go, blushes and can't look at you, then says ta-daaa as if he meant it and
runs away. Played by exploring.json (WallyFart) once a day at a random time.
Sounds: Play__Wally_Sfx__Fart and Play__Wally_Sfx__Tada_Voice (wallyos/sounds); no others, the squeeze is silent.
The pink cheeks are the Blush face effect (wallyFaceFx.cpp), listed in FX below and merged by gen_fx.py.
Eye sizes stay inside what his other clips use, so the eye size setting applies as usual.
Run: python3 gen_fart.py (writes wallyos/animations/); then python3 -c "import gen_fx; gen_fx.write_header()"."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wally_anim import L, Rr, face_keyframes, head_lift, body, write, _akf
from merge_banks import fnv1

ANIM = "anim_wally_fart_01"
EYES = dict(norm={}, surprise=dict(sx=.96, sy=1.12), look=dict(sx=.97, sy=.9, uLid=.14),
            brace=dict(sx=1.0, sy=.72, uLid=.2, uAng=12, lLid=.14),
            squeeze=dict(sx=.93, sy=.74, uLid=.27, uAng=17, lLid=.22, lAng=-13),
            shy=dict(sx=.7, sy=.62, lLid=.1, lBend=.12),
            happy=dict(cy=6, sx=1.08, sy=1.0, lLid=.34, lBend=.38))
STRAIN, FART, SHAME, TADA = 3000, 5300, 5720, 7320
RUN = TADA + 1650
FX = {ANIM: [("Blush", SHAME + 80, TADA + 650 - (SHAME + 80), 0)]}

def ws(t, short):
    name = "Play__Wally_Sfx__" + short
    return _akf(t, name, fnv1(name.lower()))

def eye(n, side, dx=0):
    p = dict(EYES[n]); p["sx"] = 1.21 * p.get("sx", 1); p["sy"] = .91 * p.get("sy", 1)
    p["cx"] = (9.7 if side is L else -10.8) + dx
    return side(**p)

def build():
    rows = []; pose = [10, 32]; drive = []
    def k(t, e, h=None, lift=None, x=0, y=0, a=0, s=(1, 1), near=0):
        if h is not None: pose[0] = h
        if lift is not None: pose[1] = lift
        rows.append((t, eye(e, L, near), eye(e, Rr, -near), [a, x, y, *s], *pose))
    # stops for a moment, looks left and right: nobody there
    k(0, "norm"); k(300, "norm"); k(420, "norm", 12); k(1050, "norm")
    k(1200, "look", x=-24); k(1800, "look", x=-24); k(2000, "look", x=24); k(2600, "look", x=24); k(2780, "norm", 10)
    # squeezes: a fast shiver left and right (two frames each way) that gets stronger
    k(STRAIN, "brace", 2); k(STRAIN + 350, "squeeze", -2, y=3)
    step, n, deg = 66, 27, 0.0
    for i in range(n):
        t = STRAIN + 450 + i * step; q = i / (n - 1); d = 1 if i % 2 else -1
        to = (3.5 + 3 * q) * d if i < n - 1 else 0
        v = round((to - deg) / (step / 1000)); drive.append(body(t, step, v)); deg += v * step / 1000
        k(t + step, "squeeze", x=d * (2 + 3 * q), y=3 + 5 * q, a=d * (1 + 3 * q), near=2 * q, s=(1 - .06 * q, 1 - .05 * q))
    # out it comes: a quick shock
    k(FART, "squeeze", -4, y=9, near=2); k(FART + 80, "squeeze", y=8, near=2); k(FART + 190, "surprise", 8, y=-4)
    k(SHAME - 60, "surprise", y=-4)
    # blushes: small shy eyes, looks away, peeks at you, looks away again
    k(SHAME + 180, "shy", -3, y=-9); k(SHAME + 330, "shy", y=-9)
    k(SHAME + 450, "shy", -6, x=-22, y=-6, a=-3); k(SHAME + 760, "shy", x=-22, y=-6, a=-3)
    k(SHAME + 850, "shy", -3, x=2, y=-10); k(SHAME + 960, "shy", x=2, y=-10)
    k(SHAME + 1060, "shy", -7, x=20, y=-5, a=3); k(SHAME + 1300, "shy", x=20, y=-5, a=3); k(SHAME + 1400, "shy", -5, y=-8)
    # ta-daaa
    k(TADA - 160, "shy", 3, y=-8); k(TADA + 50, "shy", 2, y=-8); k(TADA + 300, "happy", 30, 80)
    k(TADA + 430, "happy", y=-5); k(TADA + 600, "happy"); k(TADA + 1350, "happy")
    # ...and runs: turns round, drives off about 29 cm (the edge stop applies as to every drive)
    k(TADA + 1600, "surprise", 10, 34); k(RUN + 300, "surprise", x=-14); k(RUN + 850, "surprise")
    k(RUN + 2700, "surprise", 8, 32); k(RUN + 3100, "norm")
    drive += [body(RUN, 850, 210), body(RUN + 900, 1700, 170, "STRAIGHT")]
    return (face_keyframes(rows, rows[-1][0], blink=False) + head_lift(rows) + drive
            + [ws(FART, "Fart"), ws(TADA, "Tada_Voice")])

if __name__ == "__main__":
    write(ANIM, build(), sounds=False)
