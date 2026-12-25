#!/usr/bin/env python3
"""Wally's second set (original designs): moods (happy wiggle, grumpy huff, lonely, proud), exploring (sniff,
startled, daydream, patrol) and with-you moments (shy, pick-me, hopeful look, copycat, warm glow).
Sounds: Wally's own (Wally_Sounds.bnk) plus Vector SFX already on the robot."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wally_anim import L, Rr, face_keyframes, head_lift, light, body, audio, write, _akf
from merge_banks import fnv1

def ws(t, short):
    name = "Play__Wally_Sfx__" + short
    return _akf(t, name, fnv1(name.lower()))

F0 = [0, 0, 0, 1, 1]
HAPPY = dict(sx=1.24, lLid=.3, lBend=.36)
WIDE = dict(sx=1.14, sy=1.16)
SHUT = dict(sy=.06)
N = {}

def anim(name, WK, dur, extra):
    N[name] = face_keyframes(WK, dur) + head_lift(WK) + extra

def from_neutral(WK, extra, lead=220, head=10):
    """the AI can play these on their own: start at his neutral face and ease into the expression"""
    sh = lambda k: dict(k, triggerTime_ms=k["triggerTime_ms"] + lead)
    return [(0, L(), Rr(), F0, head, 32)] + [(t + lead, l, r, f, h, li) for t, l, r, f, h, li in WK], [sh(k) for k in extra]

# ---------- moods ----------
# happy wiggle: bouncing head, arm pumps, little side-to-side wiggle, happy tune
WK = [(0, L(), Rr(), F0, 0, 32), (250, L(**HAPPY), Rr(**HAPPY), [0, 0, -4, 1.06, 1.06], 12, 32)]
t = 250
for k in range(4):
    s = 1 if k % 2 == 0 else -1
    WK += [(t + 250, L(**HAPPY), Rr(**HAPPY), [6 * s, 4 * s, -6, 1.08, 1.08], 18, 62),
           (t + 500, L(**HAPPY), Rr(**HAPPY), [0, 0, -3, 1.05, 1.05], 8, 32)]
    t += 500
WK += [(2700, L(**HAPPY), Rr(**HAPPY), [0, 0, -4, 1.06, 1.06], 12, 32), (3200, L(), Rr(), F0, 0, 32)]
ex = [ws(250, "Happy_Tune"), light(250, 2400, [1.0, 0.8, 0.1]), light(2650, 500, [0, 0, 0])]
for k in range(4):
    ex.append(body(250 + 500 * k, 250, 45 if k % 2 == 0 else -45)); ex.append(body(500 + 500 * k, 250, -45 if k % 2 == 0 else 45))
anim("anim_wally_happy_wiggle_01", WK, 3200, ex)

# grumpy huff: turns away, low grumble and "hmph", sulks, then gets over it and turns back
GR = dict(uLid=.42, uAng=14, sy=.9); GRR = dict(uLid=.42, uAng=14, sy=.9)
SULK = dict(uLid=.38, uAng=6, cy=6); SULKR = dict(uLid=.38, uAng=6, cy=6)
WK = [(0, L(), Rr(), F0, 0, 32),
      (400, L(**GR), Rr(**GRR), [0, 0, 2, 1, .96], -6, 32),
      (1000, L(cx=16, **GR), Rr(cx=-2, **GRR), [0, -10, 4, 1, .96], -10, 32),
      (1300, L(cx=16, **GR), Rr(cx=-2, **GRR), [0, -10, 2, 1, .96], 6, 32),      # hmph! head flick
      (1500, L(cx=16, **SULK), Rr(cx=-2, **SULKR), [0, -10, 6, 1, .96], -12, 32),
      (2000, L(cx=2, **SULK), Rr(cx=-14, **SULKR), [0, 4, 5, 1, .96], -10, 32),         # peeks back at you...
      (2350, L(cx=2, **SULK), Rr(cx=-14, **SULKR), [0, 4, 5, 1, .96], -10, 32),
      (2550, L(cx=16, **GR), Rr(cx=-2, **GRR), [0, -10, 2, 1, .96], -4, 32),             # ...hmph! again
      (2700, L(cx=16, **SULK), Rr(cx=-2, **SULKR), [0, -10, 6, 1, .96], -12, 32),
      (3000, L(cx=16, **SULK), Rr(cx=-2, **SULKR), [0, -10, 6, 1, .96], -13, 32),
      (3300, L(**SHUT), Rr(**SHUT), [0, 0, 4, 1, 1], -6, 32),                   # sigh-blink, lets it go
      (3500, L(), Rr(), [0, 0, 0, 1, 1], 0, 32),
      (4200, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.03, 1.03], 4, 32),
      (4700, L(), Rr(), F0, 0, 32)]
anim("anim_wally_grumpy_01", WK, 4700,
     [body(400, 500, 180), body(3500, 500, -180), ws(600, "Grumble_Hmph"), ws(2550, "Grumble_Hmph"), light(600, 900, [0.6, 0.1, 0.0]),
      light(1500, 200, [0, 0, 0])])

# lonely: looks around, soft "hel-lo?", droops, then perks back up
DROOP = dict(uLid=.36, uAng=-8, sy=.86); DROOPR = dict(uLid=.36, uAng=-8, sy=.86)
WK = [(0, L(), Rr(), F0, 0, 32),
      (500, L(cx=16), Rr(cx=-2), [0, -12, -4, 1, 1], 12, 32),
      (1100, L(cx=2), Rr(cx=-16), [0, 12, -4, 1, 1], 12, 32),
      (1500, L(**WIDE), Rr(**WIDE), [0, 0, -6, 1.04, 1.04], 16, 32),           # hel-lo?
      (2300, L(**WIDE), Rr(**WIDE), [0, 0, -6, 1.04, 1.04], 16, 32),
      (2900, L(**DROOP), Rr(**DROOPR), [0, 0, 8, .97, .97], -12, 32),          # nobody... droops
      (3500, L(uLid=.42, uAng=-8, sy=.8), Rr(uLid=.42, uAng=-8, sy=.8), [0, 0, 10, .96, .96], -14, 32),   # slow sigh
      (4000, L(**DROOP), Rr(**DROOPR), [0, 0, 9, .97, .97], -15, 32),
      (4300, L(**SHUT), Rr(**SHUT), [0, 0, 4, 1, 1], -4, 32),
      (4500, L(), Rr(), F0, 2, 32),                                             # shakes it off
      (5100, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.02, 1.02], 6, 32),
      (5600, L(), Rr(), F0, 0, 32)]
anim("anim_wally_lonely_01", WK, 5600,
     [body(500, 500, 40), body(1100, 900, -40), body(2000, 500, 40), ws(1500, "Lonely_Hello"), ws(3000, "Sigh_Relief"),
      light(2900, 1300, [0.05, 0.15, 0.5]), light(4200, 300, [0, 0, 0])])

# proud: chest out, arm all the way up, big happy eyes, ta-da
PROUD = dict(sx=1.2, sy=1.12, lLid=.25, lBend=.3)
WK = [(0, L(), Rr(), F0, 0, 32),
      (350, L(**PROUD), Rr(**PROUD), [0, 0, -8, 1.1, 1.1], 25, 92),
      (750, L(**PROUD), Rr(**PROUD), [0, 0, -7, 1.08, 1.08], 23, 88),
      (1050, L(**PROUD), Rr(**PROUD), [0, 0, -9, 1.12, 1.12], 27, 92),               # puff
      (1400, L(**PROUD), Rr(**PROUD), [0, 0, -7, 1.08, 1.08], 23, 88),
      (1700, L(**PROUD), Rr(**PROUD), [0, 0, -9, 1.12, 1.12], 27, 92),               # puff
      (1900, L(**PROUD), Rr(**PROUD), [0, 0, -8, 1.1, 1.1], 25, 92),
      (2150, L(**HAPPY), Rr(**HAPPY), [0, 0, -4, 1.06, 1.06], 14, 70),            # little nod
      (2400, L(**HAPPY), Rr(**HAPPY), [0, 0, -6, 1.06, 1.06], 22, 92),
      (3200, L(), Rr(), F0, 0, 32)]
anim("anim_wally_proud_01", WK, 3200,
     [ws(350, "Proud_Tada"), body(350, 300, 30, "STRAIGHT"), body(2600, 300, -30, "STRAIGHT"),
      light(350, 1800, [1.0, 0.75, 0.05]), light(2400, 600, [0, 0, 0])])

# ---------- exploring ----------
# sniffing around: head down, creeps forward in little steps, sniff-sniff, nothing there
SN = dict(uLid=.2, sy=.92)
WK = [(0, L(), Rr(), F0, 0, 32), (400, L(**SN), Rr(**SN), [0, 0, 10, 1, 1], -20, 32)]
for k, t in enumerate((600, 1300, 2000)):
    x = (-8, 8, 0)[k]
    WK += [(t, L(cx=6 + x, **SN), Rr(cx=-6 + x, **SN), [0, x, 12, 1.02, .98], -22, 32),
           (t + 300, L(cx=6 + x, **SN), Rr(cx=-6 + x, **SN), [0, x, 10, 1, 1], -18, 32)]
WK += [(2700, L(**WIDE), Rr(**WIDE), [0, 0, -2, 1.04, 1.04], 4, 32),
       (2850, L(**SHUT), Rr(**SHUT), [0, 0, 0, 1, 1], 4, 32),
       (3000, L(), Rr(), F0, 2, 32), (3600, L(), Rr(), F0, 0, 32)]
anim("anim_wally_sniff_01", WK, 3600,
     [ws(600, "Sniff"), ws(2000, "Sniff"), body(900, 300, 25, "STRAIGHT"), body(1300, 250, 40),
      body(1600, 300, 25, "STRAIGHT"), body(2000, 250, -40)])

# startled by his own shadow: jumps back, squeak, then a shy embarrassed giggle
SHY = dict(sx=1.15, lLid=.32, lBend=.36, cy=5)
WK = [(0, L(), Rr(), F0, 0, 32),
      (90, L(sx=.85, sy=1.35), Rr(sx=.85, sy=1.35), [0, 0, -8, 1.12, 1.12], 22, 60),
      (700, L(sx=.88, sy=1.3), Rr(sx=.88, sy=1.3), [0, 0, -6, 1.1, 1.1], 14, 40),
      (1300, L(cx=4, **WIDE), Rr(cx=-4, **WIDE), [0, 0, 4, 1.02, 1.02], -10, 32),   # looks down: oh, just me
      (1500, L(cx=10, **SHY), Rr(cx=4, **SHY), [6, 8, 6, .96, .96], -6, 32),         # embarrassed
      (1900, L(cx=10, **SHY), Rr(cx=4, **SHY), [6, 8, 6, .96, .96], -5, 32),
      (2100, L(cx=0, **SHY), Rr(cx=-6, **SHY), [2, 0, 3, .98, .98], 2, 32),          # peeks to see if you saw
      (2350, L(cx=0, **SHY), Rr(cx=-6, **SHY), [2, 0, 3, .98, .98], 2, 32),
      (2500, L(cx=10, **SHY), Rr(cx=4, **SHY), [6, 8, 6, .96, .96], -6, 32),
      (2600, L(cx=10, **SHY), Rr(cx=4, **SHY), [6, 8, 6, .96, .96], -6, 32),
      (3200, L(), Rr(), F0, 0, 32)]
anim("anim_wally_startled_01", WK, 3200,
     [ws(0, "Startle_Squeak"), body(0, 250, -80, "STRAIGHT"), ws(1550, "Shy_Giggle"),
      light(0, 200, [1, 1, 1]), light(1500, 900, [1.0, 0.35, 0.5]), light(2400, 300, [0, 0, 0])])

# daydream: looks up, eyes drift, dreamy hum, then snaps out of it
DR = dict(uLid=.3, sy=1.05, sx=1.08)
WK = [(0, L(), Rr(), F0, 0, 32),
      (600, L(cy=-10, **DR), Rr(cy=-10, **DR), [0, 0, -10, 1.04, 1.04], 35, 32),
      (1500, L(cx=14, cy=-12, **DR), Rr(cx=2, cy=-12, **DR), [4, -8, -12, 1.04, 1.04], 38, 32),
      (2400, L(cx=2, cy=-12, **DR), Rr(cx=-14, cy=-12, **DR), [-4, 8, -12, 1.04, 1.04], 36, 32),
      (2900, L(cy=-10, **DR), Rr(cy=-10, **DR), [0, 0, -10, 1.04, 1.04], 35, 32),
      (3000, L(**SHUT), Rr(**SHUT), [0, 0, 0, 1, 1], 20, 32),
      (3150, L(**WIDE), Rr(**WIDE), [0, 0, 0, 1.06, 1.06], 2, 32),                    # huh? snaps out of it
      (3300, L(**WIDE), Rr(**WIDE), [0, -5, 0, 1.06, 1.06], 2, 32),
      (3450, L(**WIDE), Rr(**WIDE), [0, 5, 0, 1.06, 1.06], 2, 32),
      (3600, L(), Rr(), F0, 0, 32), (4000, L(), Rr(), F0, 0, 32)]
x = audio([(3100, ["Lift_High_Up_Micro_Surprised", "Lift_High_Up_Micro_Curious"])])[0]
anim("anim_wally_daydream_01", WK, 4000, [ws(500, "Dreamy_Hum"), light(500, 2400, [0.45, 0.3, 0.9]), light(2900, 300, [0, 0, 0])] + x)

# patrol march: steps forward with a head bob, sharp turn, salute, be-boop, turns back
DET = dict(uLid=.26, sy=.95)
WK = [(0, L(), Rr(), F0, 0, 32), (300, L(**DET), Rr(**DET), [0, 0, 0, 1, 1], 4, 32)]
for k in range(4):
    t = 400 + k * 400
    WK += [(t, L(**DET), Rr(**DET), [0, 0, 2, 1, 1], 0, 40), (t + 200, L(**DET), Rr(**DET), [0, 0, -2, 1, 1], 8, 32)]
WK += [(2400, L(**DET), Rr(**DET), [0, 0, 0, 1, 1], 6, 32),
       (2700, L(**DET), Rr(**DET), [0, 0, -4, 1.04, 1.04], 10, 92),                   # salute
       (3500, L(**DET), Rr(**DET), [0, 0, -4, 1.04, 1.04], 10, 92),
       (3800, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.03, 1.03], 4, 32),
       (4600, L(), Rr(), F0, 0, 32)]
ex = [ws(2700, "Patrol_Beep"), body(2300, 300, 300), body(3900, 300, -300), light(2700, 800, [0.2, 0.9, 0.3]), light(3500, 200, [0, 0, 0])]
for k in range(4):
    ex.append(body(400 + k * 400, 200, 45, "STRAIGHT"))
ex += audio([(400, ["Tread_Loop_Play", "Mvt_Tread_Loop"], 1500)])[0]
anim("anim_wally_patrol_01", WK, 4600, ex)

# ---------- with you ----------
# shy blush: looks at you, bashful look away with a giggle, peeks back, looks away again
WK = [(0, L(**WIDE), Rr(**WIDE), [0, 0, 0, 1.04, 1.04], 12, 32),
      (500, L(cx=12, **SHY), Rr(cx=6, **SHY), [8, 12, 6, .95, .95], 4, 32),
      (1500, L(cx=12, **SHY), Rr(cx=6, **SHY), [8, 12, 6, .95, .95], 4, 32),
      (1700, L(**WIDE), Rr(**WIDE), [0, 0, 0, 1.04, 1.04], 12, 32),                   # peek
      (2100, L(**WIDE), Rr(**WIDE), [0, 0, 0, 1.04, 1.04], 12, 32),
      (2300, L(cx=12, **SHY), Rr(cx=6, **SHY), [8, 12, 6, .95, .95], 4, 32),
      (3100, L(cx=12, **SHY), Rr(cx=6, **SHY), [8, 12, 6, .95, .95], 4, 32),
      (3600, L(), Rr(), F0, 10, 32)]
WK, ex = from_neutral(WK, [ws(550, "Shy_Giggle"), ws(2350, "Shy_Giggle"), body(500, 250, 50), body(3200, 250, -50),
                          light(500, 2700, [1.0, 0.35, 0.5]), light(3200, 300, [0, 0, 0])])
anim("anim_wally_shy_01", WK, WK[-1][0], ex)

# pick me: excited bounces with chirps and a little scoot towards you (before he asks)
EAG = dict(sx=1.2, sy=1.2)
WK = [(0, L(), Rr(), F0, 12, 32)]
for k in range(3):
    t = 150 + k * 300
    WK += [(t, L(**EAG), Rr(**EAG), [0, 0, -8, 1.1, 1.1], 22, 55), (t + 150, L(**EAG), Rr(**EAG), [0, 0, -4, 1.06, 1.06], 14, 32)]
WK += [(1300, L(**EAG), Rr(**EAG), [0, 0, -6, 1.08, 1.08], 18, 32)]
anim("anim_wally_pickme_01", WK, 1300, [ws(150, "PickMe_Chirps"), body(150, 600, 30, "STRAIGHT"), light(150, 1100, [1.0, 0.85, 0.1])])

# hopeful look: big eyes and a tilt, waiting for you (after he asks)
HOPE = dict(sx=1.22, sy=1.26)
WK = [(0, L(**EAG), Rr(**EAG), [0, 0, -6, 1.08, 1.08], 18, 32),
      (400, L(**HOPE), Rr(**HOPE), [10, 0, -6, 1.1, 1.1], 20, 32),
      (1400, L(**HOPE), Rr(**HOPE), [10, 0, -6, 1.1, 1.1], 20, 32),
      (1550, L(**SHUT), Rr(**SHUT), [10, 0, -6, 1.1, 1.1], 20, 32),
      (1700, L(**HOPE), Rr(**HOPE), [10, 0, -6, 1.1, 1.1], 20, 32),
      (2600, L(**HOPE), Rr(**HOPE), [6, 0, -6, 1.1, 1.1], 18, 32),
      (3000, L(), Rr(), F0, 12, 32)]
anim("anim_wally_hopeful_01", WK, 3000, [light(0, 2600, [1.0, 0.35, 0.5]), light(2600, 300, [0, 0, 0])])
WK = [(0, L(), Rr(), F0, 10, 32),
      (250, L(**HOPE), Rr(**HOPE), [8, 0, -6, 1.1, 1.1], 20, 40),               # "hm?" rises into hope
      (700, L(**HOPE), Rr(**HOPE), [10, 0, -6, 1.1, 1.1], 21, 40),
      (1100, L(**HOPE), Rr(**HOPE), [7, 0, -7, 1.1, 1.1], 19, 38),              # little re-tilt
      (1250, L(**SHUT), Rr(**SHUT), [7, 0, -7, 1.1, 1.1], 19, 38),
      (1400, L(**HOPE), Rr(**HOPE), [9, 0, -6, 1.1, 1.1], 20, 40),
      (1800, L(**HOPE), Rr(**HOPE), [11, 0, -6, 1.1, 1.1], 21, 40),
      (2200, L(**HOPE), Rr(**HOPE), [8, 0, -6, 1.1, 1.1], 20, 38),
      (2600, L(), Rr(), F0, 10, 32)]
anim("anim_wally_hopeful_02", WK, 2600, [light(0, 2300, [1.0, 0.35, 0.5]), light(2300, 300, [0, 0, 0])]
     + audio([(150, ["Scrn_Curious_Short", "Scrn_Curious"])])[0])

# copycat: tilts his head left and right like he's mirroring you, curious hm?
WK = [(0, L(**WIDE), Rr(**WIDE), F0, 12, 32)]
for k, (t, a) in enumerate(((300, 14), (900, -14), (1500, 14), (2000, -14), (2400, 14))):
    WK += [(t, L(**WIDE), Rr(**WIDE), [a, a / 2, 0, 1.04, 1.04], 12, 32), (t + 300 if k < 2 else t + 200, L(**WIDE), Rr(**WIDE), [a, a / 2, 0, 1.04, 1.04], 12, 32)]
WK += [(3000, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.05, 1.05], 14, 32), (3600, L(), Rr(), F0, 12, 32)]
WK, ex = from_neutral(WK, [ws(250, "Hmm_Curious")] + audio([(3000, ["Chirp", "Positive", "Reaction_Level01"])])[0])
anim("anim_wally_copycat_01", WK, WK[-1][0], ex)

# warm glow: after a sweet line, happy squint, gentle sway, golden backpack
WK = [(0, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.04, 1.04], 12, 32),
      (500, L(**HAPPY), Rr(**HAPPY), [6, 3, -3, 1.06, 1.06], 14, 40),
      (1000, L(**HAPPY), Rr(**HAPPY), [-6, -3, -3, 1.06, 1.06], 14, 40),
      (1500, L(**HAPPY), Rr(**HAPPY), [4, 2, -3, 1.05, 1.05], 13, 36),
      (2000, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.04, 1.04], 12, 32),
      (2500, L(), Rr(), F0, 12, 32)]
WK, ex = from_neutral(WK, [ws(300, "Shy_Giggle"), light(0, 2200, [1.0, 0.75, 0.15]), light(2200, 300, [0, 0, 0])])
anim("anim_wally_glow_01", WK, WK[-1][0], ex)

for a, kf in N.items():
    write(a, kf)
print(len(N), "animations")
