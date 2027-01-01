#!/usr/bin/env python3
"""The plant sign (WallyOS 1.5.0, the owner's own design): while exploring he looks around, spots something, and his face
fades into a glowing green sign with three leaves that pulses a few times, then fades back to his happy eyes.
Played now and then while exploring (WallyPlantSign in exploring.json, WallyExploreExtras). No driving.
The sign is drawn by vic-anim (effect Plant in wallyFaceFx.cpp) from the pictures this script writes to
wallyPlantSign.h: one for Vector 1.0's 184x96 screen and one for 2.0's 160x80, the sign and its glow apart so the glow
can pulse. Sounds: only Cozmo's own voice from the banks he already has.
Run: python3 gen_plant.py (clip and pictures); then python3 -c "import gen_fx; gen_fx.write_header()"."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wally_anim import L, Rr, face_keyframes, head_lift, write
from merge_banks import fnv1

ANIM = "anim_wally_plant_sign_01"
PIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../animProcess/src/cozmoAnim/animation/wallyPlantSign.h")
IN, DUR_FX, END = 1100, 5200, 7600        # the sign: fades in from IN for 600 ms, pulses, fades out over the last 700 ms
FX = {ANIM: [("Plant", IN, DUR_FX, 0)]}
VO = "Play__Robot_Vo__"

def snd(t, event, vol):
    e = VO + event
    return {"Name": "RobotAudioKeyFrame", "triggerTime_ms": int(t),
            "eventGroups": [{"audioName": [e], "eventIds": [fnv1(e.lower())], "volumes": [vol], "probabilities": [1.0]}]}

EYES = dict(norm={}, look=dict(sx=.96, sy=.94, uLid=.1), wow=dict(sx=1.0, sy=1.12),
            happy=dict(sx=1.05, sy=.98, lLid=.34, lBend=.38), soft=dict(sx=.98, sy=.92, lLid=.14, lBend=.2))

def eye(n, side):
    p = dict(EYES[n]); p["sx"] = 1.21 * p.get("sx", 1); p["sy"] = .91 * p.get("sy", 1)
    p["cx"] = 9.7 if side is L else -10.8
    return side(**p)

def build():
    rows = []; pose = [4, 32]
    def k(t, e, h=None, lift=None, x=0, y=0, s=1):
        if h is not None: pose[0] = h
        if lift is not None: pose[1] = lift
        rows.append((t, eye(e, L), eye(e, Rr), [0, x, y, s, s], *pose))
    # searching: a look down to the left, then to the right
    k(0, "norm"); k(350, "look", -6, x=-16, y=6); k(700, "look", -8, x=16, y=7)
    # spots it: eyes wide, head up
    k(950, "wow", 14, x=0, y=-4)
    # the sign takes over the screen; his eyes stay their normal size behind it (vic-anim tells Vector-size clips
    # from Cozmo-size ones by the typical eye width, so small eyes here would make the eye size setting scale him wrong)
    k(IN + 500, "norm", 16, y=-4); k(IN + DUR_FX - 900, "norm", 16, y=-4)
    # it fades back: happy eyes, a little bounce of the arm
    k(IN + DUR_FX - 400, "happy", 18, 40, y=-6); k(IN + DUR_FX + 100, "happy", 20, 50, y=-7)
    k(IN + DUR_FX + 450, "happy", 16, 32, y=-5); k(END - 500, "soft", 8); k(END, "norm", 4)
    return face_keyframes(rows, rows[-1][0], blink=False) + head_lift(rows) + [
        snd(500, "Shared_Curious_Mutter", .6), snd(950, "Shared_Surprised_Short", .8),
        snd(IN + DUR_FX - 350, "Shared_Happy", .9)]

# ---- the pictures ------------------------------------------------------------------------------------------------
def render(W, H):
    """the sign (RGBA) and its glow (alpha) at one screen size, drawn 8x larger and shrunk for smooth edges"""
    from PIL import Image, ImageDraw, ImageFilter
    S = 8; k = min(W / 184, H / 96)
    cx, cy, R = W / 2, H / 2, 34 * k
    sc = lambda pts: [(x * S, y * S) for x, y in pts]
    def teardrop(d, tip, ctr, r, fill):
        tx, ty = tip; ox, oy = ctr; Ln = math.hypot(tx - ox, ty - oy); a = math.atan2(ty - oy, tx - ox)
        pts = [(ox + r * math.cos(a + math.pi / 2 + i / 40 * math.pi), oy + r * math.sin(a + math.pi / 2 + i / 40 * math.pi)) for i in range(41)]
        def side(sg):
            p0 = (ox + r * math.cos(a - sg * math.pi / 2), oy + r * math.sin(a - sg * math.pi / 2))
            c = (ox + .55 * Ln * math.cos(a) + r * 1.05 * math.cos(a - sg * math.pi / 2), oy + .55 * Ln * math.sin(a) + r * 1.05 * math.sin(a - sg * math.pi / 2))
            return [((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * c[0] + u * u * tx, (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * c[1] + u * u * ty) for u in (q / 20 for q in range(21))]
        d.polygon(sc(pts + side(1) + side(-1)[::-1]), fill=fill)
    def rline(d, a, b, w, fill):
        d.line(sc([a, b]), fill=fill, width=max(1, int(w * S)))
        for x, y in (a, b): d.ellipse(sc([(x - w / 2, y - w / 2), (x + w / 2, y + w / 2)]), fill=fill)
    P = lambda x, y: (cx + x * k, cy + y * k)
    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i in range(40, -1, -1):
        r = R * (.5 + .5 * i / 40); f = 1 - i / 40
        d.ellipse(sc([(cx - r, cy - r), (cx + r, cy + r)]), fill=(int(105 + 55 * f), int(232 + 18 * f), int(90 + 60 * f), 255))
    DG, VE = (78, 152, 66, 255), (150, 228, 132, 255)
    teardrop(d, P(0, -24), P(0, -3.5), 8.2 * k, DG)
    teardrop(d, P(-19, 2.5), P(-9, 12), 6.3 * k, DG)
    teardrop(d, P(19, 2.5), P(9, 12), 6.3 * k, DG)
    rline(d, P(0, -19.5), P(0, 2), 1.4 * k, VE)
    rline(d, P(-13, 5.5), P(-5.5, 13), 1.3 * k, VE)
    rline(d, P(13, 5.5), P(5.5, 13), 1.3 * k, VE)
    rline(d, P(0, 7), P(0, 26), 1.8 * k, DG)
    glow = Image.new("L", (W * S, H * S), 0)
    ImageDraw.Draw(glow).ellipse(sc([(cx - R - 3 * k, cy - R - 3 * k), (cx + R + 3 * k, cy + R + 3 * k)]), fill=255)
    glow = glow.filter(ImageFilter.GaussianBlur(7 * k * S))
    return im.resize((W, H), Image.LANCZOS), glow.resize((W, H), Image.LANCZOS)

def write_pictures():
    txt = ["// Generated by wallyos/tools/gen_plant.py - do not edit by hand.",
           "// The plant sign (the owner's design): the sign as 0xAARRGGBB and its glow as alpha, one pair per screen size.",
           "#pragma once", "#include <cstdint>", "", "// clang-format off"]
    for name, (W, H) in (("V1", (184, 96)), ("V2", (160, 80))):
        sign, glow = render(W, H)
        s = ["0x%08x" % (a << 24 | r << 16 | g << 8 | b) for r, g, b, a in sign.getdata()]
        g = ["%d" % v for v in glow.getdata()]
        txt += ["constexpr int kPlant%sW = %d, kPlant%sH = %d;" % (name, W, name, H),
                "static const uint32_t kPlantSign%s[%d] = {" % (name, W * H)]
        txt += ["  " + ",".join(s[i:i + 16]) + "," for i in range(0, len(s), 16)] + ["};"]
        txt += ["static const uint8_t kPlantGlow%s[%d] = {" % (name, W * H)]
        txt += ["  " + ",".join(g[i:i + 32]) + "," for i in range(0, len(g), 32)] + ["};"]
    txt += ["// clang-format on"]
    open(PIC, "w").write("\n".join(txt) + "\n"); print("wrote", os.path.normpath(PIC))

if __name__ == "__main__":
    write(ANIM, build(), sounds=False)
    write_pictures()
