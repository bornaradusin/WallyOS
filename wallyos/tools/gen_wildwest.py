#!/usr/bin/env python3
"""Wild West whistle (WallyOS 1.3.5, original drawings and moves).
His eyes shrink and fade as a desert sunset fades in; cowboys gallop across on their horses (one swings a lasso, the
last one rides off into the sunset) while the cacti sway to the beat; then the picture fades and his eyes grow back,
and he beams as the whistle ends.
Timed to Play__Wally_Sfx__WildWest_Whistle (wallyos/sounds/wildwest_whistle.wav, steady beat every 551 ms).
  gen_wildwest.py seq <spriteSequences folder>   image sequence wally_wildwest (184x96 PNG frames, run by overlay)
  gen_wildwest.py anim                           anim_wally_wildwest_01 (head, lift, sways, picture, sound)
Pure Python (no numpy), so the release build can run it."""
import colorsys, math, os, random, struct, sys, zlib

W, H = 184, 96
SEQ = "wally_wildwest"
ANIM = "anim_wally_wildwest_01"
T_SHOW, T_HIDE = 21 * 0.033, 561 * 0.033  # picture on / off on robot frames (0.693 / 18.513 s); the whistle ends ~18.9 s
OPEN, CLOSE = 0.8, 0.8                  # eyes -> scene and scene -> eyes
BEAT0, BEAT = 0.320, 0.551              # the tune's knock
HZ = 64                                 # horizon row
# his eye colour (Wally's settings: custom hue 0.10, saturation 0.90) as the face drawer makes it: hue and
# saturation in 0..255, HSV to RGB, then RGB565. The pictures are shown in their own colours (renderInEyeHue false),
# so the eyes in the hand-over are drawn in this colour at his eye size
HUE, SAT = 0.10, 0.90
EYE_SIZE = 0.9                              # his eye size setting (medium); his procedural eyes are drawn this size
def his_colour(v=1.0):
    r, g, b = colorsys.hsv_to_rgb(round(255 * HUE) / 255, round(255 * SAT) / 255, v)
    q = lambda x, bits: (int(x * 255) >> (8 - bits)) * 255 // ((1 << bits) - 1)
    return (q(r, 5), q(g, 6), q(b, 5))
EYE = his_colour()
SIL = (30, 14, 32)                      # silhouettes against the sunset
NFR = int(round((T_HIDE - T_SHOW) / 0.033))

def ease(x): x = max(0.0, min(1.0, x)); return 4 * x * x * x if x < .5 else 1 - ((-2 * x + 2) ** 3) / 2
def mixc(a, b, u): return tuple(a[i] + (b[i] - a[i]) * u for i in range(3))

# ---------------- canvas with anti-aliased shapes ----------------
class C:
    def __init__(self, src=None):
        self.p = list(src) if src is not None else [0.0] * (W * H * 3)
    def blend(self, x, y, c, a):
        if a <= 0 or not (0 <= x < W and 0 <= y < H): return
        if a > 1: a = 1.0
        i = (y * W + x) * 3; p = self.p
        p[i] += (c[0] - p[i]) * a; p[i + 1] += (c[1] - p[i + 1]) * a; p[i + 2] += (c[2] - p[i + 2]) * a
    def row(self, y, c, x0=0, x1=W):
        i = (y * W + x0) * 3
        for x in range(x0, x1):
            self.p[i:i + 3] = c; i += 3
    def poly(self, pts, c, a=1.0):
        """exact horizontal coverage on 4 sub-rows per pixel row (even-odd)"""
        ys = [q[1] for q in pts]; y0 = max(0, int(math.floor(min(ys)))); y1 = min(H - 1, int(math.ceil(max(ys))))
        n = len(pts)
        for y in range(y0, y1 + 1):
            cov = {}
            for s in (0.125, 0.375, 0.625, 0.875):
                yy = y + s; xs = []
                for k in range(n):
                    ax, ay = pts[k]; bx, by = pts[(k + 1) % n]
                    if (ay <= yy < by) or (by <= yy < ay):
                        xs.append(ax + (yy - ay) * (bx - ax) / (by - ay))
                xs.sort()
                for j in range(0, len(xs) - 1, 2):
                    xa, xb = max(0.0, xs[j]), min(float(W), xs[j + 1])
                    if xb <= xa: continue
                    for x in range(int(xa), int(math.ceil(xb))):
                        o = min(xb, x + 1) - max(xa, x)
                        if o > 0: cov[x] = cov.get(x, 0.0) + o * 0.25
            for x, v in cov.items(): self.blend(x, y, c, v * a)
    def ellipse(self, cx, cy, rx, ry, c, a=1.0, rot=0.0, n=28):
        cr, sr = math.cos(rot), math.sin(rot)
        self.poly([(cx + rx * math.cos(t) * cr - ry * math.sin(t) * sr, cy + rx * math.cos(t) * sr + ry * math.sin(t) * cr)
                   for t in (2 * math.pi * k / n for k in range(n))], c, a)
    def line(self, x0, y0, x1, y1, w, c, a=1.0, w1=None):
        w1 = w if w1 is None else w1
        dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy) or 1e-6; nx, ny = -dy / L, dx / L
        self.poly([(x0 + nx * w / 2, y0 + ny * w / 2), (x1 + nx * w1 / 2, y1 + ny * w1 / 2),
                   (x1 - nx * w1 / 2, y1 - ny * w1 / 2), (x0 - nx * w / 2, y0 - ny * w / 2)], c, a)
        self.ellipse(x1, y1, w1 / 2, w1 / 2, c, a, n=10)
    def rrect(self, x0, y0, x1, y1, r, c, a=1.0):
        r = min(r, (x1 - x0) / 2, (y1 - y0) / 2); pts = []
        for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
            for k in range(7):
                t = math.radians(a0 + 15 * k); pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
        self.poly(pts, c, a)
    def png(self, path):
        raw = bytearray()
        for y in range(H):
            raw.append(0)
            raw += bytes(int(max(0, min(255, v + .5))) for v in self.p[y * W * 3:(y + 1) * W * 3])
        ch = lambda t, b: struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b))
        open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
                               + ch(b'IDAT', zlib.compress(bytes(raw), 9)) + ch(b'IEND', b''))

# ---------------- the desert ----------------
SKY = [(0, (38, 16, 66)), (.35, (96, 30, 98)), (.62, (176, 52, 88)), (.82, (236, 104, 58)), (1.0, (255, 176, 74))]
def sky(u):
    for (a, ca), (b, cb) in zip(SKY, SKY[1:]):
        if u <= b: return mixc(ca, cb, (u - a) / (b - a))
    return SKY[-1][1]
_bg = {}
def background(sun_y):
    key = int(round(sun_y * 4))
    if key in _bg: return _bg[key]
    c = C()
    for y in range(HZ):
        c.row(y, sky(y / (HZ - 1)))
    c.ellipse(118, sun_y, 25, 25, (255, 190, 110), .22)                        # glow
    c.ellipse(118, sun_y, 18, 18, (255, 226, 150))                             # sun
    for k, yy in enumerate((6, 10, 13.5)):                                     # thin cloud streaks over the sun
        c.line(96 + 6 * k, sun_y - 14 + yy, 140 - 4 * k, sun_y - 14 + yy, 1.3, (236, 120, 80), .55)
    c.poly([(8, HZ + .5), (14, HZ - 9), (44, HZ - 9), (52, HZ + .5)], (122, 44, 72))          # far mesas
    c.poly([(132, HZ + .5), (141, HZ - 13), (150, HZ - 15), (166, HZ - 15), (178, HZ + .5)], (122, 44, 72))
    c.poly([(60, HZ + .5), (66, HZ - 4), (80, HZ - 4), (86, HZ + .5)], (140, 52, 74))
    for y in range(HZ, H):
        c.row(y, mixc((178, 84, 42), (104, 44, 26), (y - HZ) / (H - HZ - 1)))
    rnd = random.Random(3)
    for _ in range(26):                                                        # scrub and stones
        y = rnd.uniform(HZ + 2, H - 2); x = rnd.uniform(0, W); L = rnd.uniform(2, 9) * (y - HZ + 6) / 20
        c.line(x, y, x + L, y, .9, (126, 54, 30), .7)
    _bg[key] = c.p
    return c.p

def cactus(c, x, base, h, sway):
    """saguaro: trunk and two arms; sway bends the top sideways"""
    def P(u, v): return (x + u + sway * ((base - v) / h) ** 1.6, v)
    g = (24, 44, 30); w = h * .16
    c.poly([P(-w / 2, base), P(-w / 2, base - h + w / 2), P(-w / 4, base - h), P(w / 4, base - h), P(w / 2, base - h + w / 2), P(w / 2, base)], g)
    for side, ya, yt in ((-1, .45, .78), (1, .58, .88)):
        ax = side * w / 2; ex = side * (w * 1.6)
        c.line(*P(ax, base - h * ya), *P(ex, base - h * ya), w * .75, g)
        c.line(*P(ex, base - h * ya), *P(ex, base - h * yt), w * .75, g)

def tumbleweed(c, x, y, r, ang):
    col = (150, 98, 48)
    for k in range(7):
        a = ang + k * math.pi / 7 * 2
        c.line(x + r * math.cos(a), y + r * math.sin(a), x + r * .9 * math.cos(a + 2.3), y + r * .9 * math.sin(a + 2.3), .9, col)
    c.ellipse(x, y, r, r, col, .25)

# ---------------- cowboy on a galloping horse (silhouette, faces right; facing=-1 mirrors) ----------------
def rider(c, x, gy, s, phase, facing=1, lasso=None, col=SIL):
    bob = -1.0 * abs(math.sin(math.pi * phase * 2))
    def P(u, v): return (x + facing * u * s, gy + v * s)
    def ln(a, b, w, w1=None): c.line(*P(*a), *P(*b), w * s, col, 1.0, None if w1 is None else w1 * s)
    # legs: hip, knee, hoof; gallop = four legs in sequence
    for hip, off, front in (((-9, -14), 0.0, False), ((-7.5, -14), .1, False), ((8, -14), .45, True), ((9.5, -14), .55, True)):
        hp = (hip[0], hip[1] + bob); q = 2 * math.pi * (phase + off)
        up = math.radians(34) * math.sin(q)
        bend = math.radians(55) * (.5 + .5 * math.sin(q + 1.3))
        lo = up - bend if front else up + bend * .7
        kn = (hp[0] + 7 * math.sin(up), hp[1] + 7 * math.cos(up))
        ho = (kn[0] + 7 * math.sin(lo), kn[1] + 7 * math.cos(lo))
        ln(hp, kn, 3.0, 2.2); ln(kn, ho, 2.0, 1.6)
    # body, neck, head, ear, tail
    c.ellipse(*P(0, -18 + bob), 13.5 * s, 6.5 * s, col)
    nod = 1.2 * math.sin(2 * math.pi * phase)
    c.poly([P(6, -22 + bob), P(13, -32 + bob + nod), P(17, -31 + bob + nod), P(12, -15 + bob)], col)
    c.poly([P(12.5, -33 + bob + nod), P(17, -35 + bob + nod), P(24, -28.5 + bob + nod), P(23, -26 + bob + nod), P(17, -27.5 + bob + nod)], col)
    c.poly([P(13.5, -33 + bob + nod), P(14.5, -37 + bob + nod), P(16.5, -33.5 + bob + nod)], col)
    sw = 2.2 * math.sin(2 * math.pi * phase + 1)
    c.poly([P(-12, -21 + bob), P(-19, -18 + sw + bob), P(-23, -12 + sw), P(-17, -14 + sw * .5 + bob), P(-12.5, -17 + bob)], col)
    # cowboy: leg, torso, head, hat, arms
    hb = bob * 1.6
    ln((-1, -24 + hb), (4, -19 + hb), 2.6); ln((4, -19 + hb), (3, -14 + hb), 2.2)
    c.poly([P(-3.2, -23 + hb), P(-1.8, -34 + hb), P(2.6, -34 + hb), P(2.4, -23 + hb)], col)
    c.ellipse(*P(.6, -37.4 + hb), 2.9 * s, 2.9 * s, col)
    c.poly([P(-6.8, -39.2 + hb), P(-5, -40.4 + hb), P(5.6, -40.4 + hb), P(7.6, -39.4 + hb), P(5.5, -38.6 + hb), P(-4.8, -38.6 + hb)], col)  # brim
    c.poly([P(-2.8, -40 + hb), P(-2.4, -44.4 + hb), P(.6, -43.4 + hb), P(3.4, -44.4 + hb), P(3.6, -40 + hb)], col)                       # crown
    ln((1, -32.5 + hb), (8, -27 + hb), 1.8)                                    # reins hand
    if lasso is not None:                                                       # arm up, spinning loop
        hand = (3.5, -47 + hb); ln((0, -33 + hb), hand, 1.8)
        a = lasso; cx, cy = hand[0] + 5 * math.cos(a), hand[1] - 3 + 1.4 * math.sin(a)
        pts = [P(cx + 9 * math.cos(t), cy + 2.6 * math.sin(t)) for t in (2 * math.pi * k / 24 for k in range(25))]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]): c.line(ax, ay, bx, by, 1.0 * s, col)
        c.line(*P(*hand), *pts[6], .9 * s, col)

def hooves_x(x, s, facing): return x - facing * 8 * s

# ---------------- the scene at time T (s from the clip start) ----------------
RIDES = [  # (t0, t1, x0, x1, ground, scale, facing, lasso, lag)
    (1.30, 6.20, -32, 216, 87, 1.0, 1, False),
    (5.80, 10.80, 216, -32, 81, .9, -1, True),
    (10.10, 14.70, -30, 226, 75, .62, 1, False),       # the pair: one farther back, a length ahead
    (10.80, 15.20, -34, 214, 89, 1.05, 1, False),
]
SUNSET = (14.60, 18.40)                                  # last rider: into the sunset

def scene(T):
    sun_y = 47 + 17 * ease((T - T_SHOW) / (T_HIDE - T_SHOW))
    c = C(background(sun_y))
    beat = (T - BEAT0) / BEAT
    stride = beat * 1.5
    riders = []
    for t0, t1, x0, x1, gy, s, f, lasso in RIDES:
        if t0 <= T <= t1:
            u = (T - t0) / (t1 - t0); riders.append((gy, x0 + (x1 - x0) * u, s, f, lasso, t0, x0, x1, t1))
    if SUNSET[0] <= T <= SUNSET[1]:
        u = (T - SUNSET[0]) / (SUNSET[1] - SUNSET[0]); e = 1 - (1 - u) ** 1.6
        riders.append((90 + (HZ + 1.5 - 90) * e, -26 + (112 + 26) * e, 1.1 - .86 * e, 1, False, None, None, None, None))
    riders.sort()
    # dust puffs behind the hooves
    for gy, x, s, f, lasso, t0, x0, x1, t1 in riders:
        if t0 is None: continue
        k0 = int((T - t0) / .16)
        for k in range(max(0, k0 - 4), k0 + 1):
            ts = t0 + k * .16; age = T - ts
            if age < 0 or age > .64: continue
            xs = x0 + (x1 - x0) * (ts - t0) / (t1 - t0) - f * 9 * s
            c.ellipse(xs - f * age * 6, gy - 1 - age * 5, (1.5 + age * 6) * s, (1.2 + age * 4) * s, (236, 176, 118), .55 * (1 - age / .64))
    if 2.8 <= T <= 6.8:                                                        # tumbleweed rolls by
        u = (T - 2.8) / 4.0; tx = 196 - 220 * u
        tumbleweed(c, tx, 90 - 3 * abs(math.sin(u * 9)), 4.5, -u * 18)
    for gy, x, s, f, lasso, *_ in riders:
        rider(c, x, gy, s, stride if s > .5 else stride * .8, f, (T * 9.0) if lasso else None)
    sway = 1.8 * math.sin(math.pi * beat)                                      # cacti dance to the knock
    cactus(c, 13, 97, 44, sway)
    cactus(c, 172, 97, 36, -sway)
    return c

# ---------------- eyes <-> scene ----------------
# His own eyes, drawn the way the robot draws them (face_render: the procedural face's geometry, right eye
# mirrored), so the picture starts and ends on exactly the eyes the clip shows around it (Vector's neutral eyes).
def real_eyes(c, sx=1.0, sy=1.0, alpha=1.0, col=EYE, left=None, right=None):
    from face_render import draw_eyes, SX, SY
    from wally_anim import L, Rr
    l, r = (left or L())[:], (right or Rr())[:]
    for e in (l, r): e[SX] *= sx; e[SY] *= sy
    draw_eyes(c, l, r, (0, 0, 0, 1, 1), col, alpha, canvas=C)

def frame(T):
    """eyes -> scene: his eyes shrink and fade while the desert fades in; scene -> eyes: the reverse. No scanlines in
    the frames: the robot puts his own on every picture"""
    if T < T_SHOW + OPEN: u = (T - T_SHOW) / OPEN
    elif T > T_HIDE - CLOSE: u = (T_HIDE - T) / CLOSE
    else: return scene(T)
    u = ease(max(0.0, min(1.0, u)))
    s = scene(T); c = C([v * u for v in s.p])
    real_eyes(c, EYE_SIZE * (1 - .55 * u), EYE_SIZE * (1 - .55 * u), 1 - u)
    return c

def build_seq(outdir):
    d = os.path.join(outdir, SEQ); os.makedirs(d, exist_ok=True)
    for i in range(NFR):
        frame(T_SHOW + i * 0.033).png(os.path.join(d, '%s_%03d.png' % (SEQ, i)))
    print('wild west pictures:', NFR, 'frames')

# ---------------- the dance ----------------
def build_anim():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from wally_anim import L, Rr, face_keyframes, head_lift, light, body, sprite, write, _akf, hide_face
    from merge_banks import fnv1
    F0 = [0, 0, 0, 1, 1]
    HAPPY = dict(sx=1.24, lLid=.3, lBend=.36)
    ms = lambda t: int(round(t * 1000))
    bt = lambda k: BEAT0 + k * BEAT
    # his neutral eyes hand over to the picture (which starts on the same eyes) and take over again after it
    WK = [(0, L(), Rr(), F0, 10, 32), (250, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.03, 1.03], 16, 32),
          (450, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.03, 1.03], 16, 32), (ms(T_SHOW), L(), Rr(), F0, 14, 32)]
    def row(t, head, lift): WK.append((ms(t), L(), Rr(), F0, head, lift))
    # phrase 1 (beats 2-7): head bobs on the knock
    for k in range(2, 8):
        row(bt(k), 8, 32); row(bt(k) + BEAT / 2, 16, 32 if k % 2 else 40)
    # phrase 2 (beats 8-15): swings the lasso: arm up, waving on the beat, looking up
    for k in range(8, 16):
        row(bt(k), 20, 74 if k % 2 else 86); row(bt(k) + BEAT / 2, 25, 80)
    # phrase 3 (beats 16-23): riding: arm and head bounce like a gallop
    for k in range(16, 24):
        row(bt(k), 8, 34); row(bt(k) + BEAT / 2, 15, 52)
    # phrase 4 (beats 24-31): slower, rocking side to side, settling for the sunset
    for k in range(24, 32, 2):
        row(bt(k), 6, 32); row(bt(k) + BEAT, 14, 40)
    row(T_HIDE - .2, 10, 32)
    WK += [(ms(T_HIDE), L(), Rr(), F0, 10, 32),
           (ms(T_HIDE) + 400, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.03, 1.03], 14, 32),   # beams as the whistle ends
           (ms(T_HIDE) + 900, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.03, 1.03], 14, 32),
           (ms(T_HIDE) + 1300, L(), Rr(), F0, 10, 32)]
    dur = WK[-1][0]
    ev = "Play__Wally_Sfx__WildWest_Whistle"
    kf = face_keyframes(WK, dur, no_blink=[(ms(T_SHOW) - 300, ms(T_HIDE) + 900)]) + head_lift(WK)
    hide_face(kf, ms(T_SHOW), ms(T_HIDE))          # his eyes off the scene (the picture draws them in the hand-over)
    kf += [_akf(0, ev, fnv1(ev.lower())), sprite(ms(T_SHOW), SEQ, "Clear"), sprite(ms(T_HIDE), "clear_sprite_box"),
           light(ms(T_SHOW), ms(T_HIDE - T_SHOW), [1.0, 0.45, 0.08])]
    # gentle sways in place, two beats each way (net zero); the body track is locked on the charger
    for k in range(2, 30, 2):
        sp = 22 if k < 24 else 16
        kf.append(body(ms(bt(k)), ms(BEAT) - 20, sp if (k // 2) % 2 else -sp))
        kf.append(body(ms(bt(k + 1)), ms(BEAT) - 20, -sp if (k // 2) % 2 else sp))
    write(ANIM, kf, sounds=False)

if __name__ == '__main__':
    if sys.argv[1] == 'seq': build_seq(sys.argv[2])
    elif sys.argv[1] == 'anim': build_anim()
    elif sys.argv[1] == 'still':          # preview: one frame at time T
        frame(float(sys.argv[2])).png(sys.argv[3])
