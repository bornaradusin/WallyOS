#!/usr/bin/env python3
"""Wally's face pictures for the voice games (original drawings): dice, coin, rock-paper-scissors, magic 8-ball
answers, X eyes for playing dead. Written as image sequences (184x96 PNG frames) into the sprite folder.
Usage: gen_faces.py <spriteSequences folder> [preview.png]"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_boot import Frame, png1, png, W, H

YEL = (255, 200, 0)
AMB = (255, 140, 0)
DIM = (70, 40, 0)
WHT = (255, 240, 200)
BLU = (40, 90, 255)

# 5x7 font for the words on his face
F5 = {
    'A': "01110 10001 10001 11111 10001 10001 10001", 'B': "11110 10001 10001 11110 10001 10001 11110",
    'C': "01111 10000 10000 10000 10000 10000 01111", 'D': "11110 10001 10001 10001 10001 10001 11110",
    'E': "11111 10000 10000 11110 10000 10000 11111", 'H': "10001 10001 10001 11111 10001 10001 10001",
    'I': "11111 00100 00100 00100 00100 00100 11111", 'K': "10001 10010 10100 11000 10100 10010 10001",
    'L': "10000 10000 10000 10000 10000 10000 11111", 'M': "10001 11011 10101 10101 10001 10001 10001",
    'N': "10001 11001 10101 10011 10001 10001 10001", 'O': "01110 10001 10001 10001 10001 10001 01110",
    'P': "11110 10001 10001 11110 10000 10000 10000", 'R': "11110 10001 10001 11110 10100 10010 10001",
    'S': "01111 10000 10000 01110 00001 00001 11110", 'T': "11111 00100 00100 00100 00100 00100 00100",
    'U': "10001 10001 10001 10001 10001 10001 01110", 'Y': "10001 10001 01010 00100 00100 00100 00100",
    'G': "01111 10000 10000 10011 10001 10001 01111", 'V': "10001 10001 10001 10001 10001 01010 00100", '!': "00100 00100 00100 00100 00100 00000 00100",
    '?': "01110 10001 00001 00110 00100 00000 00100", '.': "00000 00000 00000 00000 00000 00000 00100",
    ' ': "00000 00000 00000 00000 00000 00000 00000",
}

def text_w(s, sc):
    return len(s) * 6 * sc - sc

def text(fr, s, cx, y, c, sc=2, k=1.0):
    x = int(cx - text_w(s, sc) / 2)
    for ch in s:
        rows = F5[ch].split()
        for r, row in enumerate(rows):
            for col, b in enumerate(row):
                if b == '1':
                    for yy in range(sc):
                        for xx in range(sc):
                            fr.put(x + col * sc + xx, y + r * sc + yy, c, k)
        x += 6 * sc

def rrect(fr, x0, y0, x1, y1, r, c, w=2.0, fill=None):
    """rounded square: optional fill, outline width w"""
    for y in range(int(y0) - 2, int(y1) + 3):
        for x in range(int(x0) - 2, int(x1) + 3):
            px, py = x + .5, y + .5
            qx = max(x0 + r - px, 0, px - (x1 - r)); qy = max(y0 + r - py, 0, py - (y1 - r))
            d = math.hypot(qx, qy) - r            # <0 inside
            if fill is not None:
                fr.put(x, y, fill, max(0.0, min(1.0, -d + .5)))
            fr.put(x, y, c, max(0.0, min(1.0, w / 2 - abs(d) + .5)))

# ---------- dice ----------
PIPS = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)], 4: [(-1, -1), (1, -1), (-1, 1), (1, 1)],
        5: [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)], 6: [(-1, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (1, 1)]}

def die(n, cx=92, cy=48, s=34, ang=0.0, k=1.0):
    fr = Frame()
    if ang == 0.0:
        rrect(fr, cx - s, cy - s, cx + s, cy + s, 10, YEL, 3.0)
    else:   # tumbling: rotated outline
        pts = [(cx + s * 1.2 * math.cos(ang + a), cy + s * 1.2 * math.sin(ang + a)) for a in (math.pi / 4, 3 * math.pi / 4, 5 * math.pi / 4, 7 * math.pi / 4)]
        for i in range(4):
            fr.line(*pts[i], *pts[(i + 1) % 4], YEL, 3.0, k)
    for px, py in PIPS[n]:
        x, y = px * s * .55, py * s * .55
        if ang:
            x, y = x * math.cos(ang) - y * math.sin(ang), x * math.sin(ang) + y * math.cos(ang)
        fr.disc(cx + x, cy + y, 6.5, WHT, k)
    return fr

def dice_roll():
    rnd = random.Random(7); out = []
    for i in range(30):                       # 1 s of tumbling, slowing down
        u = i / 29
        out.append(die(rnd.randint(1, 6), 92 + 30 * math.sin(i * .9) * (1 - u), 48 + 8 * math.cos(i * 1.3) * (1 - u),
                       30, ang=(1 - u) ** 1.5 * i * .55 + .01))
    return out

# ---------- coin ----------
def coin(w, face=None, cy=48):
    fr = Frame(); r = 36
    for y in range(cy - r - 2, cy + r + 3):
        for x in range(92 - r - 2, 92 + r + 3):
            dx = (x + .5 - 92) / max(.08, w); dy = y + .5 - cy
            d = math.hypot(dx, dy)
            fr.put(x, y, AMB, max(0.0, min(1.0, r - d + .5)))
            fr.put(x, y, YEL, max(0.0, min(1.0, 2.2 - abs(d - (r - 4)) * max(.3, w))))
    if face == 'H':      # heads: a star
        pts = [(92 + (26 if k % 2 == 0 else 11) * math.sin(k * math.pi / 5), cy - 4 - (26 if k % 2 == 0 else 11) * math.cos(k * math.pi / 5)) for k in range(10)]
        for i in range(10):
            fr.line(*pts[i], *pts[(i + 1) % 10], WHT, 2.4)
    elif face == 'T':    # tails: a lightning bolt
        bolt = [(98, cy - 28), (82, cy + 2), (94, cy + 2), (86, cy + 28), (104, cy - 6), (92, cy - 6), (98, cy - 28)]
        for i in range(len(bolt) - 1):
            fr.line(*bolt[i], *bolt[i + 1], WHT, 2.6)
    return fr

def coin_spin():
    return [coin(abs(math.cos(i * .45)), cy=int(48 - 30 * math.sin(math.pi * i / 39))) for i in range(40)]

def coin_face(f, word):
    fr = coin(1.0, f, cy=40)
    text(fr, word, 92, 80, WHT, 2)
    return fr

# ---------- rock paper scissors ----------
def rps(kind):
    fr = Frame()
    if kind == 'rock':
        rnd = random.Random(3)
        pts = [(92 + (28 + rnd.uniform(-5, 4)) * math.cos(a * math.pi / 6), 40 + (22 + rnd.uniform(-4, 3)) * math.sin(a * math.pi / 6)) for a in range(12)]
        for y in range(10, 70):
            for x in range(55, 130):
                ins = sum(1 for i in range(12) if ((pts[i][1] > y) != (pts[(i + 1) % 12][1] > y)) and
                          x < (pts[(i + 1) % 12][0] - pts[i][0]) * (y - pts[i][1]) / (pts[(i + 1) % 12][1] - pts[i][1]) + pts[i][0]) % 2
                if ins: fr.put(x, y, AMB, .85)
        for i in range(12):
            fr.line(*pts[i], *pts[(i + 1) % 12], YEL, 2.5)
        fr.line(80, 32, 88, 38, DIM, 2); fr.line(100, 46, 108, 42, DIM, 2)
    elif kind == 'paper':
        rrect(fr, 70, 8, 114, 70, 3, YEL, 2.5, fill=(60, 45, 10))
        for k in range(5):
            fr.line(76, 20 + k * 10, 108, 20 + k * 10, AMB, 1.6)
    else:
        for cx, cy in ((76, 56), (108, 56)):
            fr.disc(cx, cy, 11, YEL); fr.disc(cx, cy, 7, (0, 0, 0))
        fr.line(82, 46, 110, 8, WHT, 3.4); fr.line(102, 46, 74, 8, WHT, 3.4)
        fr.disc(92, 33, 2.5, AMB)
    text(fr, kind.upper() + '!', 92, 78, WHT, 2)
    return fr

# ---------- magic 8-ball ----------
def ball(word, glow=1.0):
    fr = Frame()
    fr.disc(92, 48, 44, (25, 25, 35))
    fr.disc(92, 48, 30, (5, 5, 20))
    tri = [(92, 84), (60, 24), (124, 24)]                 # answer triangle, point down
    for y in range(24, 85):
        for x in range(58, 127):
            px, py = x + .5, y + .5
            if py >= 24 and abs(px - 92) <= (84 - py) * 32 / 60:
                fr.put(x, y, BLU, .75 * glow)
    for i in range(3):
        fr.line(*tri[i], *tri[(i + 1) % 3], (120, 160, 255), 1.6, glow)
    y = 30
    for w in word.split('|'):
        sc = 2 if len(w) <= 3 else 1
        text(fr, w, 92, y, WHT, sc, glow)
        y += 7 * sc + 4
    return fr

ANSWERS = {'yes': 'YES', 'no': 'NO', 'maybe': 'MAYBE', 'likely': 'VERY|LIKELY', 'doubt': 'DOUBT|IT', 'later': 'ASK|LATER'}

# ---------- X eyes ----------
def x_eyes():
    fr = Frame()
    for cx in (52, 132):
        fr.line(cx - 16, 32, cx + 16, 64, YEL, 6); fr.line(cx + 16, 32, cx - 16, 64, YEL, 6)
    return fr

def write_seq(outdir, name, frames):
    os.makedirs(os.path.join(outdir, name), exist_ok=True)
    for i, fr in enumerate(frames):
        png1(fr, os.path.join(outdir, name, '%s_%03d.png' % (name, i)))
    return frames

def build(outdir):
    seqs = {'wally_dice_roll': dice_roll(), 'wally_coin_spin': coin_spin(),
            'wally_coin_heads': [coin_face('H', 'HEADS')], 'wally_coin_tails': [coin_face('T', 'TAILS')],
            'wally_x_eyes': [x_eyes()] * 90}       # 3 s, then his eyes come back
    for n in range(1, 7):
        seqs['wally_dice_%d' % n] = [die(n)]
    for k in ('rock', 'paper', 'scissors'):
        seqs['wally_rps_' + k] = [rps(k)]
    for k, w in ANSWERS.items():
        seqs['wally_8ball_' + k] = [ball(w, g / 12) for g in range(1, 13)]   # the answer floats up
    seqs['wally_8ball_dark'] = [ball('', 0.0)]
    for name, frames in seqs.items():
        write_seq(outdir, name, frames)
    print('face pictures:', len(seqs), 'sequences,', sum(len(f) for f in seqs.values()), 'frames')
    return seqs

if __name__ == '__main__':
    s = build(sys.argv[1])
    if len(sys.argv) > 2:
        pick = ['wally_dice_4', 'wally_coin_heads', 'wally_coin_tails', 'wally_rps_rock', 'wally_rps_paper',
                'wally_rps_scissors', 'wally_8ball_likely', 'wally_8ball_yes', 'wally_8ball_later', 'wally_x_eyes']
        png([s[p][-1] for p in pick], sys.argv[2], 1)
