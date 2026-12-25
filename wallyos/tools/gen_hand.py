#!/usr/bin/env python3
"""Wally's "come to my hand" / "pick me up" / "let me see" set (original designs).
Come to my hand: "coming!", waiting for the hand, nuzzle (+ mirrored _02), hand hold, shy, confused give-up.
Pick me up: the ask (arms bouncing up, big hopeful eyes), the wait, the happy snuggle when picked up, the shrug.
Let me see (before a photo): curious "ooh?" and a focusing squint; these two are played with the head and wheels
locked (the behaviour aims the head), so their head never moves.
Sounds: Wally_Sounds.bnk (wally_sounds.py) plus Vector SFX already on the robot."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wally_anim
from wally_anim import L, Rr, face_keyframes, head_lift, light, body, audio, write, _akf
from merge_banks import fnv1

def ws(t, short):
    name = "Play__Wally_Sfx__" + short
    return _akf(t, name, fnv1(name.lower()))

F0 = [0, 0, 0, 1, 1]
HAPPY = dict(sx=1.24, lLid=.3, lBend=.36)
SNUG = dict(sx=1.26, sy=.9, lLid=.45, lBend=.45)            # very happy, eyes squeezed up from below
WIDE = dict(sx=1.14, sy=1.16)
EAG = dict(sx=1.2, sy=1.2)
HOPE = dict(sx=1.22, sy=1.26)
CUR = dict(sx=1.1, sy=1.18)
FOCUS = dict(uLid=.25, lLid=.15, sy=.9)
SHY = dict(sx=1.15, lLid=.32, lBend=.36, cy=5)
DROOP = dict(uLid=.36, uAng=-8, sy=.86); DROOPR = dict(uLid=.36, uAng=-8, sy=.86)
CONF = dict(uLid=.28, uAng=12); CONFR = dict(uLid=.05, uAng=4, sy=1.08)   # one brow down: "hm?"
GOLD = [1.0, 0.8, 0.1]; WARM = [1.0, 0.6, 0.2]; PINK = [1.0, 0.4, 0.55]; BLUE = [0.05, 0.15, 0.5]; OFF = [0, 0, 0]
N = {}

def anim(name, WK, extra):
    dur = WK[-1][0]
    N[name] = face_keyframes(WK, dur) + head_lift(WK) + extra

# ---------- come to my hand ----------
# "coming!": excited eyes, both arms pump, bright "doo-dee!". Played while he turns to you (head and wheels belong
# to the turn), so the head stays put here.
WK = [(0, L(), Rr(), F0, 20, 34),
      (120, L(**WIDE), Rr(**WIDE), [0, 0, -4, 1.06, 1.06], 20, 45),
      (260, L(**HAPPY), Rr(**HAPPY), [0, 0, -6, 1.1, 1.1], 20, 72),
      (420, L(**HAPPY), Rr(**HAPPY), [0, 0, -4, 1.06, 1.06], 20, 40),
      (580, L(**HAPPY), Rr(**HAPPY), [4, 2, -6, 1.1, 1.1], 20, 66),
      (740, L(**HAPPY), Rr(**HAPPY), [0, 0, -3, 1.05, 1.05], 20, 34),
      (1000, L(**EAG), Rr(**EAG), [0, 0, -2, 1.04, 1.04], 20, 32),
      (1250, L(), Rr(), F0, 20, 32)]
anim("anim_wally_coming_01", WK, [ws(110, "Coming"), light(100, 1000, GOLD), light(1100, 150, OFF)])

# waiting for the hand: hopeful look up at you, then down at the floor in front, eyes searching, "hm?"
WK = [(0, L(), Rr(), F0, 14, 32),
      (300, L(**HOPE), Rr(**HOPE), [6, 0, -6, 1.08, 1.08], 26, 32),
      (1000, L(**HOPE), Rr(**HOPE), [6, 0, -6, 1.08, 1.08], 27, 32),
      (1300, L(cy=8, **CUR), Rr(cy=8, **CUR), [0, 0, 8, 1.02, 1.02], -4, 32),          # where's your hand?
      (1550, L(cx=16, cy=8, **CUR), Rr(cx=-4, cy=8, **CUR), [0, -6, 8, 1.02, 1.02], -4, 32),
      (1850, L(cx=3, cy=8, **CUR), Rr(cx=-17, cy=8, **CUR), [0, 6, 8, 1.02, 1.02], -4, 32),
      (2100, L(cy=8, **CUR), Rr(cy=8, **CUR), [0, 0, 8, 1.02, 1.02], -3, 32),
      (2400, L(**HOPE), Rr(**HOPE), [-6, 0, -6, 1.08, 1.08], 24, 36),                  # looks back up at you
      (2900, L(), Rr(), F0, 14, 32)]
anim("anim_wally_hand_wait_01", WK, [ws(1350, "Hmm_Curious"), light(250, 2400, [1.0, 0.85, 0.3]), light(2650, 250, OFF)])

# nuzzle: leans in with a happy squint and rubs his face against your hand, turning a little left and right,
# contented purr, then looks up at you
WK = [(0, L(), Rr(), F0, 8, 32),
      (300, L(**HAPPY), Rr(**HAPPY), [0, 0, 2, 1.04, 1.04], -2, 32),
      (600, L(**SNUG), Rr(**SNUG), [8, 3, 4, 1.06, 1.02], -6, 34),
      (1050, L(**SNUG), Rr(**SNUG), [-8, -3, 4, 1.06, 1.02], -4, 37),
      (1550, L(**SNUG), Rr(**SNUG), [8, 3, 4, 1.06, 1.02], -6, 34),
      (2050, L(**SNUG), Rr(**SNUG), [-6, -2, 4, 1.06, 1.02], -4, 37),
      (2450, L(**SNUG), Rr(**SNUG), [0, 0, 3, 1.05, 1.03], -5, 33),
      (2900, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.05, 1.05], 10, 32),
      (3500, L(), Rr(), F0, 10, 32)]
anim("anim_wally_nuzzle_01", WK, [ws(550, "Purr"), ws(2900, "Shy_Giggle"), light(300, 2900, WARM), light(3200, 300, OFF),
                                   body(600, 450, 22), body(1050, 500, -22), body(1550, 500, 22), body(2050, 450, -22)])

# hand hold: looks down at your fingers, lifts his arm over them and lowers it gently onto them (never pushing),
# happy wiggle with the arm resting there, little pats, looks up at you
WK = [(0, L(), Rr(), F0, 6, 32),
      (300, L(cy=6, **FOCUS), Rr(cy=6, **FOCUS), [0, 0, 6, 1, 1], -6, 50),
      (650, L(cy=6, **FOCUS), Rr(cy=6, **FOCUS), [0, 0, 6, 1, 1], -8, 70),
      (1350, L(**SNUG), Rr(**SNUG), [0, 0, 3, 1.05, 1.03], -4, 45),                    # gently down onto the fingers
      (1650, L(**SNUG), Rr(**SNUG), [6, 3, 2, 1.06, 1.04], 2, 45),
      (1900, L(**SNUG), Rr(**SNUG), [-6, -3, 2, 1.06, 1.04], -2, 51),                  # pat
      (2150, L(**SNUG), Rr(**SNUG), [6, 3, 2, 1.06, 1.04], 2, 45),
      (2400, L(**SNUG), Rr(**SNUG), [-6, -3, 2, 1.06, 1.04], -2, 51),                  # pat
      (2650, L(**SNUG), Rr(**SNUG), [0, 0, 2, 1.05, 1.03], 0, 45),
      (3150, L(**HAPPY), Rr(**HAPPY), [0, 0, -3, 1.05, 1.05], 12, 50),
      (3750, L(), Rr(), F0, 10, 32)]
anim("anim_wally_handhold_01", WK, [ws(1350, "Coo_Snuggle"), ws(1700, "Giggle"), light(1300, 2100, WARM), light(3400, 300, OFF)])

# shy: bashful look away with a giggle, scoots back a little, peeks at you, comes back (the nuzzle follows)
WK = [(0, L(), Rr(), F0, 8, 32),
      (300, L(cx=12, **SHY), Rr(cx=6, **SHY), [8, 12, 6, .95, .95], 0, 32),
      (1100, L(cx=12, **SHY), Rr(cx=6, **SHY), [8, 12, 6, .95, .95], 0, 32),
      (1400, L(**WIDE), Rr(**WIDE), [0, 0, 0, 1.04, 1.04], 10, 32),                    # peek
      (1800, L(**WIDE), Rr(**WIDE), [0, 0, 0, 1.04, 1.04], 10, 32),
      (2050, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.05, 1.05], 6, 32),                  # comes back
      (2900, L(**HAPPY), Rr(**HAPPY), [0, 0, 0, 1.04, 1.04], 4, 32),
      (3200, L(), Rr(), F0, 8, 32)]
anim("anim_wally_hand_shy_01", WK, [ws(330, "Shy_Giggle"), ws(2050, "Giggle"), light(300, 2700, PINK), light(3000, 200, OFF),
                                     body(350, 600, -50, "STRAIGHT"), body(2100, 700, 36, "STRAIGHT")])

# no face / no hand: looks around, one-brow "hm?", shrugs, droops, gives up
WK = [(0, L(), Rr(), F0, 14, 32),
      (300, L(cx=16, **CUR), Rr(cx=-2, **CUR), [0, -10, -2, 1.02, 1.02], 18, 32),
      (800, L(cx=2, **CUR), Rr(cx=-16, **CUR), [0, 10, -2, 1.02, 1.02], 18, 32),
      (1200, L(**CONF), Rr(**CONFR), [6, 0, 0, 1, 1], 12, 32),
      (1500, L(**CONF), Rr(**CONFR), [6, 0, 0, 1, 1], 12, 56),                         # shrug
      (1750, L(**CONF), Rr(**CONFR), [6, 0, 0, 1, 1], 10, 32),
      (2250, L(**DROOP), Rr(**DROOPR), [0, 0, 4, .98, .98], 2, 32),
      (2900, L(), Rr(), F0, 6, 32)]
anim("anim_wally_hand_confused_01", WK, [ws(1200, "Hmm_Curious"), ws(2200, "Sigh_Relief"),
                                          body(250, 300, 50), body(700, 500, -60), body(1250, 300, 50)])

# ---------- pick me up ----------
# the ask: looks up at you, big hopeful eyes, both arms bounce up "pick me up!", pleading "uh-uh, uh-uh?"
WK = [(0, L(), Rr(), F0, 10, 32),
      (300, L(**WIDE), Rr(**WIDE), [0, 0, -6, 1.06, 1.06], 38, 40),
      (500, L(**HOPE), Rr(**HOPE), [0, 0, -8, 1.1, 1.1], 40, 85),
      (700, L(**HOPE), Rr(**HOPE), [4, 0, -6, 1.08, 1.08], 38, 52),
      (900, L(**HOPE), Rr(**HOPE), [0, 0, -9, 1.11, 1.11], 41, 88),
      (1100, L(**HOPE), Rr(**HOPE), [-4, 0, -6, 1.08, 1.08], 38, 52),
      (1300, L(**HOPE), Rr(**HOPE), [0, 0, -9, 1.11, 1.11], 41, 86),
      (1650, L(**HOPE), Rr(**HOPE), [8, 0, -7, 1.1, 1.1], 40, 80),
      (2400, L(**HOPE), Rr(**HOPE), [8, 0, -7, 1.1, 1.1], 40, 78)]
anim("anim_wally_pickme_ask_01", WK, [ws(330, "Plead"), light(300, 2100, PINK)])

# the second ask, half way through the wait: even bigger eyes, bigger bounces, pleading "uh-uh-uh, uhhh?"
BIG = dict(sx=1.34, sy=1.28)                                # wider than HOPE, still fits on the screen
WK = [(0, L(**HOPE), Rr(**HOPE), [8, 0, -7, 1.1, 1.1], 40, 78),
      (250, L(**BIG), Rr(**BIG), [0, 0, -4, 1.08, 1.08], 44, 92),
      (450, L(**BIG), Rr(**BIG), [5, 0, -2, 1.06, 1.06], 40, 40),
      (650, L(**BIG), Rr(**BIG), [0, 0, -4, 1.08, 1.08], 44, 92),
      (850, L(**BIG), Rr(**BIG), [-5, 0, -2, 1.06, 1.06], 40, 40),
      (1050, L(**BIG), Rr(**BIG), [0, 0, -4, 1.08, 1.08], 44, 92),
      (1250, L(**BIG), Rr(**BIG), [5, 0, -2, 1.06, 1.06], 40, 40),
      (1500, L(**BIG), Rr(**BIG), [0, 0, -4, 1.08, 1.08], 44, 92),
      (2100, L(**BIG), Rr(**BIG), [10, 0, -2, 1.06, 1.06], 42, 86),
      (2600, L(**HOPE), Rr(**HOPE), [8, 0, -7, 1.1, 1.1], 40, 78)]
anim("anim_wally_pickme_plead_01", WK, [ws(200, "Plead_Big"), light(150, 2300, PINK)])

# the wait (loops): hopeful tilt, little arm reaches, a soft chirp now and then; starts and ends in the ask's pose
P = [8, 0, -7, 1.1, 1.1]
WK = [(0, L(**HOPE), Rr(**HOPE), P, 40, 78),
      (500, L(**HOPE), Rr(**HOPE), [10, 0, -7, 1.11, 1.11], 41, 84),
      (900, L(**HOPE), Rr(**HOPE), [9, 0, -7, 1.1, 1.1], 40, 72),
      (1500, L(**HOPE), Rr(**HOPE), [4, 0, -8, 1.11, 1.11], 39, 86),                   # reach
      (1700, L(**HOPE), Rr(**HOPE), [4, 0, -7, 1.1, 1.1], 39, 74),
      (1900, L(**HOPE), Rr(**HOPE), [4, 0, -8, 1.11, 1.11], 40, 86),                   # reach
      (2150, L(**HOPE), Rr(**HOPE), [6, 0, -7, 1.1, 1.1], 40, 76),
      (2600, L(**HOPE), Rr(**HOPE), [8, 0, -7, 1.1, 1.1], 40, 78),
      (3000, L(**HOPE), Rr(**HOPE), P, 40, 78)]
anim("anim_wally_pickme_wait_01", WK, [ws(1450, "PickMe_Chirps"), light(0, 3000, PINK)])

# picked up after asking: happy snuggly coo, squeezed-happy eyes, little hugs with his arms, purr (no wheels: in the air)
WK = [(0, L(**WIDE), Rr(**WIDE), [0, 0, -4, 1.06, 1.06], 30, 60),
      (250, L(**SNUG), Rr(**SNUG), [0, 0, 0, 1.08, 1.04], 20, 50),
      (600, L(**SNUG), Rr(**SNUG), [8, 3, 2, 1.08, 1.04], 14, 38),
      (950, L(**SNUG), Rr(**SNUG), [-8, -3, 2, 1.08, 1.04], 18, 50),
      (1300, L(**SNUG), Rr(**SNUG), [8, 3, 2, 1.08, 1.04], 14, 38),
      (1650, L(**SNUG), Rr(**SNUG), [0, 0, 1, 1.07, 1.04], 16, 46),
      (2200, L(**HAPPY), Rr(**HAPPY), [0, 0, -3, 1.05, 1.05], 20, 34),
      (2800, L(), Rr(), F0, 14, 32)]
anim("anim_wally_pickme_snuggle_01", WK, [ws(150, "Coo_Snuggle"), ws(1200, "Purr"), ws(2200, "Giggle"),
                                           light(100, 2400, GOLD), light(2500, 300, OFF)])

# nobody picked him up: arms drop, droopy "awww", a little shrug, then "oh well" and a small smile
WK = [(0, L(**HOPE), Rr(**HOPE), P, 40, 78),
      (400, L(**DROOP), Rr(**DROOPR), [0, 0, 4, .98, .98], 24, 40),
      (800, L(**DROOP), Rr(**DROOPR), [0, 0, 6, .97, .97], 10, 32),
      (1100, L(**DROOP), Rr(**DROOPR), [0, 0, 4, .98, .98], 12, 58),                   # shrug
      (1350, L(**DROOP), Rr(**DROOPR), [0, 0, 6, .97, .97], 8, 32),
      (1900, L(uLid=.3), Rr(uLid=.3), [0, 0, 3, 1, 1], 4, 32),
      (2300, L(**HAPPY), Rr(**HAPPY), [0, 0, 0, 1.02, 1.02], 8, 32),                   # oh well
      (2700, L(), Rr(), F0, 6, 32)]
anim("anim_wally_pickme_shrug_01", WK, [ws(350, "Aww"), light(400, 1100, BLUE), light(1500, 300, OFF)])

# ---------- let me see (before a photo; head and wheels locked by the behaviour) ----------
# curious "ooh?": eyes go wide and lean in, arm down out of the camera's way
WK = [(0, L(), Rr(), F0, 20, 36),
      (150, L(**WIDE), Rr(**WIDE), [0, 0, -3, 1.06, 1.06], 20, 32),
      (400, L(**CUR), Rr(**CUR), [6, 0, -4, 1.08, 1.08], 20, 32),
      (750, L(**CUR), Rr(**CUR), [6, 0, -4, 1.08, 1.08], 20, 32),
      (1000, L(**WIDE), Rr(**WIDE), [0, 0, -2, 1.04, 1.04], 20, 32)]
anim("anim_wally_letmesee_01", WK, [ws(120, "Ooh_See"), light(100, 850, [0.6, 0.85, 1.0]), light(950, 50, OFF)])
# focusing squint, then ready
WK = [(0, L(**WIDE), Rr(**WIDE), [0, 0, -2, 1.04, 1.04], 20, 32),
      (250, L(**FOCUS), Rr(**FOCUS), [0, 0, 0, 1.02, 1.02], 20, 32),
      (450, L(**FOCUS), Rr(**FOCUS), [0, 0, 0, 1.02, 1.02], 20, 32),
      (650, L(), Rr(), F0, 20, 32)]
anim("anim_wally_letmesee_focus_01", WK, audio([(200, ["Scrn_Curious_Short", "Scrn_Look"])])[0])

# a mirrored, slightly slower nuzzle so it isn't always the same side first
wally_anim.VARIANTS["anim_wally_nuzzle_01"] = 1.08

for a, kf in N.items():
    write(a, kf)
print(len(N), "animations")
