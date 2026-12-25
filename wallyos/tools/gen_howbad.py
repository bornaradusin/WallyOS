#!/usr/bin/env python3
""""How bad are you" (WallyOS 1.3.5, original drawings and moves): a scheming squint, then his own eyes turn into
mischievous red devil eyes with little horns, a dark red glow and flickering flames, glance side to side, then turn
back into his own eyes. Timed to Play__Wally_Sfx__How_Bad (wallyos/sounds/how_bad.wav: the owner's clip twice with
a 0.5 s pause, 5.35 s, from 0.30 s).
The devil eyes are a mirror pair about the middle of his two eyes (slant, glint and horns flipped, not copied).
  gen_howbad.py seq <spriteSequences folder>   image sequence wally_devil (184x96 PNG frames, run by overlay)
  gen_howbad.py anim                           anim_wally_howbad_01
Pure Python (no numpy)."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_wildwest import C, ease, EYE, W, H, real_eyes

SEQ, ANIM = "wally_devil", "anim_wally_howbad_01"
CLIP, GAP = 2.424, 0.5                      # one play of the owner's clip, pause between the two plays
T_SOUND = 0.30
T_SECOND = T_SOUND + CLIP + GAP             # second play starts
T_SHOW = 0.40
T_HIDE = round(T_SOUND + 2 * CLIP + GAP + 0.2, 3)
MORPH = 0.35                                # his eyes <-> devil eyes
NFR = int(math.ceil((T_HIDE - T_SHOW) / 0.033))
RED = (236, 40, 28)
HORN = (200, 24, 24)
# his eyes' centres (Vector neutral eyes: nominal 45 / 139 plus the neutral offsets 8.1 / -7.3); the devil
# eyes are mirrored about the middle of the two
EYE_CX = (45 + 8.1, 139 - 7.3)
MID = (EYE_CX[0] + EYE_CX[1]) / 2
EYE_W, EYE_Y = 52, 52
# the squint the clip shows when the picture starts (same values as build_anim's SCH)
SCH = dict(uLid=.4, uAng=14, sy=.9)

def lerp(a, b, u): return a + (b - a) * u
def mixc(a, b, u): return tuple(a[i] + (b[i] - a[i]) * u for i in range(3))

def devil_eye(x0, x1, yc, h, slant, inner_right):
    """outline of one devil eye: the top edge slants down to the inner corner (`slant` px lower)"""
    r = min(h / 2, 7.0)
    top_o, top_i = yc - h / 2, yc - h / 2 + slant
    tl, tr = (top_o, top_i) if inner_right else (top_i, top_o)
    bot = yc + h / 2
    pts = [(x0, tl + 1.5), (x0 + 2, tl), (x1 - 2, tr), (x1, tr + 1.5)]
    for k in range(7):                                           # bottom right corner (0 -> 90 deg)
        t = math.radians(15 * k); pts.append((x1 - r + r * math.cos(t), bot - r + r * math.sin(t)))
    for k in range(7):                                           # bottom left corner (90 -> 180 deg)
        t = math.radians(90 + 15 * k); pts.append((x0 + r + r * math.cos(t), bot - r + r * math.sin(t)))
    return pts

def mirror(pts): return [(2 * MID - x, y) for x, y in pts]

def horn(bx, by, s):
    """left horn (curls outwards, to the left) growing up from (bx, by); s 0..1"""
    pts_l, pts_r = [], []
    for k in range(9):
        u = k / 8; w = 9 * (1 - u) + .4
        x = bx - (11 * u * u) * s; y = by - 23 * u * s
        pts_l.append((x - w, y)); pts_r.append((x + w, y))
    return pts_l + pts_r[::-1]

def flames(c, T, k):
    rnd = random.Random(int(T * 30) // 2)
    for i in range(16):
        x = 6 + i * 11.5 + rnd.uniform(-2, 2); h = (8 + rnd.uniform(0, 9)) * k
        c.poly([(x - 6, H + 1), (x - 1 + rnd.uniform(-2, 2), H - h), (x + 6, H + 1)], (255, 110, 20), .7 * k)
        c.poly([(x - 3, H + 1), (x, H - h * .55), (x + 3, H + 1)], (255, 210, 60), .8 * k)

def frame(T):
    from wally_anim import L, Rr
    c = C()
    t = T - T_SHOW; dur = T_HIDE - T_SHOW
    k = ease(t / MORPH) * (1 - ease((t - (dur - MORPH)) / MORPH))   # 0 = his own eyes, 1 = devil eyes
    red = ease((t - .15) / .4) * (1 - ease((t - (dur - .7)) / .35))
    hs = ease((t - .30) / .4) * (1 - ease((t - (dur - .7)) / .35))
    for y in range(H):                                              # dark red glow, strongest in the middle
        for x in range(W):
            d = math.hypot((x - MID) / 92, (y - 48) / 60)
            a = red * max(0.0, .55 - .45 * d)
            if a > 0.01: c.blend(x, y, (90, 0, 6), a)
    flames(c, T, red)
    # his own eyes fade out at the start (the squint he had) and back in at the end (neutral)
    if k < 1:
        if t < dur / 2: real_eyes(c, alpha=1 - k, left=L(**SCH), right=Rr(**SCH))
        else: real_eyes(c, alpha=1 - k)
    if k > 0:
        glance = 9 * math.sin(max(0.0, t - .9) * 3.2) * ease((t - .9) / .3) * (1 - ease((t - (dur - .8)) / .3))
        col = mixc(EYE, RED, red)
        s = .85 + .15 * k                                            # grows into place while it fades in
        w, h, yc = EYE_W * s, 34 * s, EYE_Y
        lx0 = EYE_CX[0] - w / 2; lx1 = EYE_CX[0] + w / 2
        left = devil_eye(lx0, lx1, yc, h, 13 * s, True)            # left eye: inner corner on its right
        g = lambda P: [(x + glance, y) for x, y in P]
        c.poly(g(left), col, k); c.poly(g(mirror(left)), col, k)
        gx, gy, gr = lx0 + 14, yc - h * .1, 2.6                    # glint near the outer top corner
        c.ellipse(gx + glance, gy, gr, gr, (255, 230, 200), .8 * k)
        c.ellipse(2 * MID - gx + glance, gy, gr, gr, (255, 230, 200), .8 * k)
        if hs > 0:
            hl = horn(EYE_CX[0] - 13.1, 25, hs); gh = glance * .5
            c.poly([(x + gh, y) for x, y in hl], HORN, k)
            c.poly([(x + gh, y) for x, y in mirror(hl)], HORN, k)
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
    HAPPY = dict(sx=1.24, lLid=.3, lBend=.36)
    ms = lambda t: int(round(t * 1000))
    # scheming squint (same lid values on both eyes: the face drawer mirrors the right eye itself); the picture
    # starts on this squint and ends on his neutral eyes, so the face hands over without a jump
    WK = [(0, L(), Rr(), F0, 10, 32),
          (200, L(**SCH), Rr(**SCH), [0, 0, 2, 1, 1], 8, 32),
          (ms(T_SHOW), L(**SCH), Rr(**SCH), [0, 0, 2, 1, 1], 6, 32)]
    for t0 in (T_SOUND, T_SECOND):           # each play: head dips a little, looking up from under the brows; arm up
        WK += [(ms(t0 + 1.0), L(), Rr(), F0, 4, 48), (ms(t0 + 2.0), L(), Rr(), F0, 6, 44)]
    WK += [(ms(T_HIDE) - 100, L(), Rr(), F0, 10, 32),
           (ms(T_HIDE), L(), Rr(), F0, 12, 32),
           (ms(T_HIDE) + 300, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.03, 1.03], 14, 32),   # just kidding!
           (ms(T_HIDE) + 700, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.03, 1.03], 14, 32),
           (ms(T_HIDE) + 1000, L(), Rr(), F0, 10, 32)]
    dur = WK[-1][0]
    ev = "Play__Wally_Sfx__How_Bad"
    kf = face_keyframes(WK, dur, no_blink=[(0, ms(T_HIDE) + 700)]) + head_lift(WK)
    kf += [_akf(ms(T_SOUND), ev, fnv1(ev.lower())), sprite(ms(T_SHOW), SEQ, "Clear"), sprite(ms(T_HIDE), "clear_sprite_box"),
           {"$type": "AnimationTool.BackpackLightsPointData, AnimationTool", "Left": [1, .1, .05, 1], "Front": [1, .1, .05, 1],
            "Middle": [1, .1, .05, 1], "Back": [1, .1, .05, 1], "Right": [1, .1, .05, 1],
            "triggerTime_ms": ms(T_SHOW), "durationTime_ms": ms(T_HIDE - T_SHOW), "Name": "BackpackLightsKeyFrame"},
           body(ms(T_SOUND) + 700, 500, -24), body(ms(T_SOUND) + 1300, 500, 24),       # a slow sideways look, net zero
           body(ms(T_SECOND) + 700, 500, 24), body(ms(T_SECOND) + 1300, 500, -24)]    # (body locked on the charger)
    write(ANIM, kf, sounds=False)

if __name__ == '__main__':
    if sys.argv[1] == 'seq': build_seq(sys.argv[2])
    elif sys.argv[1] == 'anim': build_anim()
    elif sys.argv[1] == 'still': frame(float(sys.argv[2])).png(sys.argv[3])
