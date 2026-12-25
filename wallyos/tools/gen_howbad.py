#!/usr/bin/env python3
""""How bad are you" (WallyOS 1.3.5, original drawings and moves): his eyes narrow and shut to slits, open again as
mischievous red devil eyes with little horns, a dark red glow and flickering flames, glance side to side, then turn
back into his own eyes. Timed to Play__Wally_Sfx__How_Bad (wallyos/sounds/how_bad.wav, 2.4 s, from 0.30 s).
  gen_howbad.py seq <spriteSequences folder>   image sequence wally_devil (184x96 PNG frames, run by overlay)
  gen_howbad.py anim                           anim_wally_howbad_01
Pure Python (no numpy)."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_wildwest import C, ease, SLITS, EYE, W, H

SEQ, ANIM = "wally_devil", "anim_wally_howbad_01"
T_SHOW, T_HIDE = 0.40, 3.10
T_SOUND = 0.30
NFR = int(math.ceil((T_HIDE - T_SHOW) / 0.033))
RED = (236, 40, 28)
HORN = (200, 24, 24)

def lerp(a, b, u): return a + (b - a) * u
def mixc(a, b, u): return tuple(a[i] + (b[i] - a[i]) * u for i in range(3))

def eye(c, x0, x1, yc, h, slant, inner_right, col):
    """eye with a slanted top edge: the inner corner is `slant` px lower (a mischievous look)"""
    r = min(h / 2, 7.0)
    top_o, top_i = yc - h / 2, yc - h / 2 + slant
    if inner_right: tl, tr = top_o, top_i
    else: tl, tr = top_i, top_o
    bot = yc + h / 2
    pts = [(x0, tl + 1.5), (x0 + 2, tl), (x1 - 2, tr), (x1, tr + 1.5)]
    for k in range(7):                                           # bottom right corner (0 -> 90 deg)
        t = math.radians(15 * k); pts.append((x1 - r + r * math.cos(t), bot - r + r * math.sin(t)))
    for k in range(7):                                           # bottom left corner (90 -> 180 deg)
        t = math.radians(90 + 15 * k); pts.append((x0 + r + r * math.cos(t), bot - r + r * math.sin(t)))
    c.poly(pts, col)

def horn(c, bx, by, s, side, col):
    """curved horn growing up from (bx, by); s 0..1"""
    if s <= 0: return
    pts_l, pts_r = [], []
    for k in range(9):
        u = k / 8; w = 9 * (1 - u) + .4
        x = bx + side * (11 * u * u) * s; y = by - 23 * u * s
        pts_l.append((x - w, y)); pts_r.append((x + w, y))
    c.poly(pts_l + pts_r[::-1], col)

def flames(c, T, k):
    rnd = random.Random(int(T * 30) // 2)
    for i in range(16):
        x = 6 + i * 11.5 + rnd.uniform(-2, 2); h = (8 + rnd.uniform(0, 9)) * k
        c.poly([(x - 6, H + 1), (x - 1 + rnd.uniform(-2, 2), H - h), (x + 6, H + 1)], (255, 110, 20), .7 * k)
        c.poly([(x - 3, H + 1), (x, H - h * .55), (x + 3, H + 1)], (255, 210, 60), .8 * k)

def frame(T):
    c = C()
    t = T - T_SHOW; dur = T_HIDE - T_SHOW
    op = ease(t / .35)                              # slits open
    cl = ease((t - (dur - .35)) / .35)              # close back to slits
    red = ease((t - .15) / .4) * (1 - ease((t - (dur - .7)) / .35))
    hs = ease((t - .30) / .4) * (1 - ease((t - (dur - .7)) / .35))
    glow = red
    for y in range(H):                                              # dark red glow, strongest in the middle
        for x in range(0, W, 1):
            d = math.hypot((x - 92) / 92, (y - 48) / 60)
            a = glow * max(0.0, .55 - .45 * d)
            if a > 0.01: c.blend(x, y, (90, 0, 6), a)
    flames(c, T, red)
    k = op * (1 - cl)                               # 0 = slit, 1 = devil eye
    glance = 9 * math.sin(max(0.0, t - .9) * 3.2) * ease((t - .9) / .3) * (1 - ease((t - (dur - .8)) / .3))
    col = mixc(EYE, RED, red)
    for (a, b), right in zip(SLITS, (True, False)):
        cx = (a + b) / 2; w = lerp(b - a, 52, k)
        x0 = cx - w / 2 + glance; x1 = cx + w / 2 + glance
        h = lerp(4.4, 34, k)
        eye(c, x0, x1, 50 + 2 * k, h, 13 * k * k, right, col)
        if k > .5:                                                   # little glint
            gx = x0 + (14 if right else w - 14)
            c.ellipse(gx, 50 + 2 * k - h * .1, 2.6 * k, 2.6 * k, (255, 230, 200), .8 * (k - .5) * 2)
    horn(c, 40 + glance * .5, 25, hs, -1, HORN)
    horn(c, 144 + glance * .5, 25, hs, 1, HORN)
    return c

def build_seq(outdir):
    d = os.path.join(outdir, SEQ); os.makedirs(d, exist_ok=True)
    for i in range(NFR):
        frame(T_SHOW + i * 0.033).png(os.path.join(d, '%s_%03d.png' % (SEQ, i)))
    print('devil pictures:', NFR, 'frames')

def build_anim():
    from wally_anim import L, Rr, face_keyframes, head_lift, body, sprite, write, _akf
    from merge_banks import fnv1
    F0 = [0, 0, 0, 1, 1]
    SCH, SCHR = dict(uLid=.4, uAng=-14, sy=.9), dict(uLid=.4, uAng=14, sy=.9)      # scheming squint
    SHUT = dict(sy=.06); HAPPY = dict(sx=1.24, lLid=.3, lBend=.36)
    ms = lambda t: int(round(t * 1000))
    WK = [(0, L(), Rr(), F0, 10, 32),
          (200, L(**SCH), Rr(**SCHR), [0, 0, 2, 1, 1], 2, 32),
          (ms(T_SHOW), L(**SHUT), Rr(**SHUT), F0, -2, 32),
          (1300, L(**SHUT), Rr(**SHUT), F0, -6, 48),        # head down, looking up from under the brows; arm up: scheming
          (2300, L(**SHUT), Rr(**SHUT), F0, -4, 44),
          (ms(T_HIDE) - 100, L(**SHUT), Rr(**SHUT), F0, 6, 32),
          (ms(T_HIDE), L(**SHUT), Rr(**SHUT), F0, 8, 32),
          (ms(T_HIDE) + 300, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.03, 1.03], 12, 32),   # just kidding!
          (ms(T_HIDE) + 700, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.03, 1.03], 12, 32),
          (ms(T_HIDE) + 1000, L(), Rr(), F0, 10, 32)]
    dur = WK[-1][0]
    ev = "Play__Wally_Sfx__How_Bad"
    kf = face_keyframes(WK, dur, no_blink=[(0, ms(T_HIDE) + 700)]) + head_lift(WK)
    kf += [_akf(ms(T_SOUND), ev, fnv1(ev.lower())), sprite(ms(T_SHOW), SEQ, "Clear"), sprite(ms(T_HIDE), "clear_sprite_box"),
           {"$type": "AnimationTool.BackpackLightsPointData, AnimationTool", "Left": [1, .1, .05, 1], "Front": [1, .1, .05, 1],
            "Middle": [1, .1, .05, 1], "Back": [1, .1, .05, 1], "Right": [1, .1, .05, 1],
            "triggerTime_ms": ms(T_SHOW), "durationTime_ms": ms(T_HIDE - T_SHOW), "Name": "BackpackLightsKeyFrame"},
           body(1000, 500, -24), body(1600, 500, 24)]          # a slow sideways look, net zero (locked on the charger)
    write(ANIM, kf, sounds=False)

if __name__ == '__main__':
    if sys.argv[1] == 'seq': build_seq(sys.argv[2])
    elif sys.argv[1] == 'anim': build_anim()
    elif sys.argv[1] == 'still': frame(float(sys.argv[2])).png(sys.argv[3])
