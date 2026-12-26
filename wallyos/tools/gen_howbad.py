#!/usr/bin/env python3
""""How bad are you" (WallyOS 1.3.5, original drawings and moves): a scheming squint that narrows, then his eyes
open into mischievous red devil eyes with little horns, a dark red glow and flickering flames, bopping to the
owner's clip, then they narrow back into his own eyes. Timed to Play__Wally_Sfx__How_Bad
(wallyos/sounds/how_bad.wav: the owner's clip twice with a 0.5 s pause, 5.35 s, from 0.30 s).
The squint and the narrowed eyes before and after the picture are his real procedural eyes. The robot draws his
procedural eyes on top of every picture layer (Procedural_Eyes sits above Layer_1 and only black is see-through),
so while the picture is on his eyes are moved off the screen: nothing of them is drawn, no line, no dot. The
picture takes over on the same narrowed eyes (his colour, his size) and hands back on them. No scanlines in the
frames: the robot adds his own to every picture.
The devil eyes are a mirror pair about the middle of his two eyes (slant and horns flipped, not copied).
  gen_howbad.py seq <spriteSequences folder>   image sequence wally_devil (184x96 PNG frames, run by overlay)
  gen_howbad.py anim                           anim_wally_howbad_01
  gen_howbad.py preview <dir>                  what his screen shows, every 33 ms (frames + face, as composited)
Pure Python (no numpy)."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_wildwest import C, ease, W, H, HUE, SAT, EYE_SIZE, his_colour

SEQ, ANIM = "wally_devil", "anim_wally_howbad_01"
STEP = 0.033                                # one robot frame
CLIP, GAP = 2.424, 0.5                      # one play of the owner's clip, pause between the two plays
T_SOUND = 0.30
T_SECOND = T_SOUND + CLIP + GAP             # second play starts
# picture on / off on exact frame times (the face keyframes are every 33 ms from 0), so his eyes leave and come
# back on the very frame the picture starts and ends
T_SHOW = 14 * STEP                          # 0.462
T_HIDE = 178 * STEP                         # 5.874 (the clip's tail has faded out)
NFR = int(round((T_HIDE - T_SHOW) / STEP))
# the clip's knock: onset then every 0.26 s, the same in both plays (sound time)
HITS1 = (0.06, 0.32, 0.58, 0.84, 1.10, 1.36)
HITS = [T_SOUND + h for h in HITS1] + [T_SECOND + h for h in HITS1]
T_OPEN = HITS[1]                            # the devil eyes open on the second knock
RED = (236, 40, 28)
HORN = (200, 24, 24)
HIS = his_colour()                          # his eye colour at his eye size (EYE_SIZE), from gen_wildwest
# his eyes' centres (Vector neutral eyes: nominal 45 / 139 plus the neutral offsets 8.1 / -7.3); the devil
# eyes are mirrored about the middle of the two
EYE_CX = (45 + 8.1, 139 - 7.3)
MID = (EYE_CX[0] + EYE_CX[1]) / 2
EYE_W, EYE_Y = 52, 50
SCH = dict(uLid=.4, uAng=14, sy=.9)                         # scheming squint
NAR = dict(uLid=.45, uAng=17, lLid=.15, lAng=-4, sy=.9)      # narrowed (never a line): before and after the picture
HIDDEN = [0, 0, 200, 1, 1]                                  # face moved down off the screen: nothing drawn

def lerp(a, b, u): return a + (b - a) * u
def mixc(a, b, u): return tuple(a[i] + (b[i] - a[i]) * u for i in range(3))
def win(t, a, b, fade):
    """1 inside [a, b], easing in/out over `fade` s"""
    return ease((t - a) / fade) * (1 - ease((t - (b - fade)) / fade))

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

# ---------------- moves to the knock ----------------
def pulse(T):
    """kick on every knock: quick rise, ~0.1 s fall"""
    p = 0.0
    for b in HITS:
        d = T - b
        if -0.03 <= d < 0.4: p = max(p, ease((d + .03) / .05) * math.exp(-max(0.0, d) / .10))
    return p

def sway(T):
    """side to side on the knocks (one step per knock, alternating), a slow sly sway in the clip's tails"""
    side = 0.0
    for n, b in enumerate(HITS):
        if T >= b - .02:
            tgt = 1.0 if n % 2 else -1.0
            side = lerp(side, tgt, ease((T - b + .02) / .14))
    loud = max(win(T, HITS[1], HITS[5] + .3, .12), win(T, HITS[6], HITS[11] + .3, .12))
    tail = math.sin((T - (HITS[5] + .3)) * 2 * math.pi / 1.6) if T > HITS[5] + .3 else 0.0
    return side * loud + tail * (1 - loud) * win(T, HITS[5] + .3, T_HIDE - .55, .25)

def real_eyes_mask(m, alpha, nar=NAR):
    """his procedural narrowed eyes exactly as the robot draws them at his size (face_render geometry)"""
    from face_render import draw_eyes, SX, SY
    from wally_anim import L, Rr
    l, r = L(**nar), Rr(**nar)
    for e in (l, r): e[SX] *= EYE_SIZE; e[SY] *= EYE_SIZE
    draw_eyes(m, l, r, (0, 0, 0, 1, 1), (255, 255, 255), alpha, canvas=C)

def frame(T):
    c = C()                                                         # glow, flames, horns
    m = C()                                                         # eyes (coverage, drawn in the eye colour)
    t_close = T_HIDE - .55                                          # devil eyes narrow back from here
    devil = ease((T - T_OPEN + .02) / .16) * (1 - ease((T - t_close) / .4))   # 0 = his narrowed eyes, 1 = devil
    red = ease((T - T_OPEN) / .3) * (1 - ease((T - (t_close - .15)) / .35))
    hs = ease((T - T_OPEN - .06) / .4) * (1 - ease((T - (t_close - .2)) / .35))
    p = pulse(T) * devil
    sw = sway(T) * devil
    # second play: a burst on its onset after the quiet scheming gap
    burst = math.exp(-max(0.0, T - HITS[6]) / .25) if T >= HITS[6] - .02 else 0.0
    burst *= ease((T - HITS[6] + .03) / .05)
    gap = win(T, HITS[5] + .5, HITS[6], .35)                         # eyes narrow a little in the quiet gap
    glow = red * (.8 + .35 * p + .4 * burst - .25 * gap)
    if glow > 0.01:
        for y in range(H):                                          # dark red glow, strongest in the middle
            for x in range(W):
                d = math.hypot((x - MID - 3 * sw) / 92, (y - 48) / 60)
                a = glow * max(0.0, .55 - .45 * d)
                if a > 0.01: c.blend(x, y, (90, 0, 6), a)
    flames(c, T, red * (.85 + .4 * p + .5 * burst - .3 * gap))
    if devil < 1:
        real_eyes_mask(m, 1 - devil)
    ang = math.radians(4.0 * sw)                                    # the pair tilts with the sway
    dx = 6.0 * sw
    def place(P, lift=0.0):
        out = []
        for x, y in P:
            x -= MID; y -= EYE_Y
            out.append((MID + dx + x * math.cos(ang) - y * math.sin(ang), EYE_Y + lift + x * math.sin(ang) + y * math.cos(ang)))
        return out
    if devil > 0:
        open_ = devil
        h = lerp(18, 34, open_) * (1 - .14 * p) * (1 - .22 * gap) * (1 + .12 * burst)
        w = lerp(46, EYE_W, open_) * (1 + .04 * p)
        slant = (13 + 4 * p + 3 * gap) * open_
        yc = EYE_Y + 2 * p
        left = devil_eye(EYE_CX[0] - w / 2, EYE_CX[0] + w / 2, yc, h, slant, True)   # inner corner on its right
        m.poly(place(left), (255, 255, 255), devil)
        m.poly(place(mirror(left)), (255, 255, 255), devil)
    if hs > 0:
        hl = horn(EYE_CX[0] - 13.1, 25, hs * (1 + .15 * burst))
        lift = -3 * p
        c.poly(place(hl, lift), HORN, 1.0); c.poly(place(mirror(hl), lift), HORN, 1.0)
    col = mixc(HIS, RED, red)
    # eyes over the glow; no scanlines in the frames: the robot puts his own on every picture (0.4 on rows with
    # bit 1 set), like on Anki's own pictures
    out = C()
    for i in range(0, W * H * 3, 3):
        a = m.p[i] / 255.0
        for k in range(3):
            out.p[i + k] = c.p[i + k] * (1 - a) + col[k] * a
    return out

def build_seq(outdir):
    d = os.path.join(outdir, SEQ); os.makedirs(d, exist_ok=True)
    for i in range(NFR):
        frame(T_SHOW + i * STEP).png(os.path.join(d, '%s_%03d.png' % (SEQ, i)))
    print('devil pictures:', NFR, 'frames')

def design():
    """face/head/lift rows (t_ms, left, right, face, head, lift)"""
    from wally_anim import L, Rr
    F0 = [0, 0, 0, 1, 1]
    HAPPY = dict(sx=1.24, lLid=.3, lBend=.36)
    ms = lambda t: int(round(t * 1000))
    show, hide = ms(T_SHOW), ms(T_HIDE)
    # scheming squint, narrowing on the clip's onset (same lid values on both eyes: the face drawer mirrors the
    # right eye itself); the picture takes over on the narrowed eyes and hands them back
    WK = [(0, L(), Rr(), F0, 10, 32),
          (200, L(**SCH), Rr(**SCH), [0, 0, 2, 1, 1], 8, 32),
          (ms(HITS[0]) - 10, L(**SCH), Rr(**SCH), [0, 0, 2, 1, 1], 7, 32),
          (ms(HITS[0]) + 60, L(**NAR), Rr(**NAR), [0, 0, 2, 1, 1], 6, 32),
          (show - 33, L(**NAR), Rr(**NAR), [0, 0, 2, 1, 1], 6, 32),
          (show, L(**NAR), Rr(**NAR), HIDDEN, 6, 32)]
    for t0 in (T_SOUND, T_SECOND):           # each play: head dips a little, looking up from under the brows; arm up
        WK += [(ms(t0 + 1.0), L(**NAR), Rr(**NAR), HIDDEN, 4, 48), (ms(t0 + 2.0), L(**NAR), Rr(**NAR), HIDDEN, 6, 44)]
    WK += [(hide - 33, L(**NAR), Rr(**NAR), HIDDEN, 10, 32),
           (hide, L(**NAR), Rr(**NAR), F0, 10, 32),
           (hide + 250, L(), Rr(), F0, 12, 32),
           (hide + 450, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.03, 1.03], 14, 32),   # just kidding!
           (hide + 850, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.03, 1.03], 14, 32),
           (hide + 1150, L(), Rr(), F0, 10, 32)]
    return WK

def face_frames():
    from wally_anim import face_keyframes
    WK = design()
    return [k for k in face_keyframes(WK, WK[-1][0], no_blink=[(0, int(round(T_HIDE * 1000)) + 850)])
            if k.get("Name") == "ProceduralFaceKeyFrame"]

def build_anim():
    from wally_anim import head_lift, body, sprite, write, _akf
    from merge_banks import fnv1
    ms = lambda t: int(round(t * 1000))
    WK = design()
    ev = "Play__Wally_Sfx__How_Bad"
    kf = face_frames() + head_lift(WK)
    kf += [_akf(ms(T_SOUND), ev, fnv1(ev.lower())), sprite(ms(T_SHOW), SEQ, "Clear"), sprite(ms(T_HIDE), "clear_sprite_box"),
           {"$type": "AnimationTool.BackpackLightsPointData, AnimationTool", "Left": [1, .1, .05, 1], "Front": [1, .1, .05, 1],
            "Middle": [1, .1, .05, 1], "Back": [1, .1, .05, 1], "Right": [1, .1, .05, 1],
            "triggerTime_ms": ms(T_SHOW), "durationTime_ms": ms(T_HIDE - T_SHOW), "Name": "BackpackLightsKeyFrame"},
           body(ms(T_SOUND) + 700, 500, -24), body(ms(T_SOUND) + 1300, 500, 24),       # a slow sideways look, net zero
           body(ms(T_SECOND) + 700, 500, 24), body(ms(T_SECOND) + 1300, 500, -24)]    # (body locked on the charger)
    write(ANIM, kf, sounds=False)

def screen(T, faces, sprite_cache):
    """his screen at time T, composited like vic-anim: picture layer, then his procedural face on top (black is
    see-through), then ApplyScanlines(0.4) on rows with bit 1 set while a picture is on"""
    from face_render import draw_eyes, SX, SY
    t = int(round(T * 1000))
    k = max((f for f in faces if f["triggerTime_ms"] <= t), key=lambda f: f["triggerTime_ms"])
    face = C()
    l, r = k["leftEye"][:], k["rightEye"][:]
    for e in (l, r): e[SX] *= EYE_SIZE; e[SY] *= EYE_SIZE
    draw_eyes(face, l, r, (k["faceAngle"], k["faceCenterX"], k["faceCenterY"], k["faceScaleX"], k["faceScaleY"]),
              HIS, 1.0, canvas=C)
    for y in range(0, H, 2):                                        # his scanlines (even rows dark)
        face.p[y * W * 3:(y + 1) * W * 3] = [0.0] * (W * 3)
    i = int(round((T - T_SHOW) / STEP))
    if not (0 <= i < NFR): return face, False
    if i not in sprite_cache: sprite_cache[i] = frame(T_SHOW + i * STEP)
    out = C(sprite_cache[i].p)
    drawn = False
    for j in range(0, W * H * 3, 3):
        if face.p[j] > 0.5 or face.p[j + 1] > 0.5 or face.p[j + 2] > 0.5:
            out.p[j:j + 3] = face.p[j:j + 3]; drawn = True
    for y in range(H):
        if y & 2: out.p[y * W * 3:(y + 1) * W * 3] = [v * .4 for v in out.p[y * W * 3:(y + 1) * W * 3]]
    return out, drawn

def build_preview(d):
    os.makedirs(d, exist_ok=True)
    faces = face_frames(); cache = {}
    end = faces[-1]["triggerTime_ms"] / 1000 + .3
    n = int(end / STEP) + 1
    leaks = []
    for i in range(n):
        img, drawn = screen(i * STEP, faces, cache)
        if drawn: leaks.append(i)
        img.png(os.path.join(d, '%04d.png' % i))
    print('preview frames:', n, 'face drawn over the picture on frames:', leaks or 'none')

if __name__ == '__main__':
    if sys.argv[1] == 'seq': build_seq(sys.argv[2])
    elif sys.argv[1] == 'anim': build_anim()
    elif sys.argv[1] == 'still': frame(float(sys.argv[2])).png(sys.argv[3])
    elif sys.argv[1] == 'preview': build_preview(sys.argv[2])
