#!/usr/bin/env python3
"""Wally's 1.4.8 set (original designs): "okay, I won't", the tune-up after an update and Simon says.

Okay: a salute with a wink, a sing-song "okie-dokie" head sway, a bouncy double nod while he says it, and "my lips
are sealed" (eyes squeeze, a zip across his face, then a giggle).
Tune-up: he wakes up fresh from tiny eyes, checks his treads and arms, shakes himself off, then lights up
impressed; while he says the line he puffs up proud and flexes.
Simon says: rubbing his arms together ready to play, every move as its own little scene (turn around, look up,
look down, arms up, arms down, dance), a ta-da pose after each good move, the "oops" (starts the move, freezes,
glances around guiltily, sneaks back and blushes), laughing "you got me", and the champion's confetti.

Faces are Vector's procedural eyes (wally_anim building blocks); sparkles, confetti, blush and the power-on are
vic-anim face effects (FX below, merged by gen_fx.py). Moves: treads, head (-22..45 deg), lift. Clips played on the
charger only move the treads where the behaviour locks them there (Okay, tune-up). Sounds: only events that already
ship in his banks (Cozmo voice from the Viccyware banks, Vector SFX), several per moment as one random group.
Spoken lines are his TTS voice, said by the behaviours, never baked into a clip.
Run: python3 gen_simon.py (writes wallyos/animations/); then python3 -c "import gen_fx; gen_fx.write_header()"."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wally_anim
from wally_anim import L, Rr, face_keyframes, head_lift, light, body, write
from merge_banks import fnv1

VO = "Play__Robot_Vo__"; V = "Play__Robot_Vic_Sfx__"; C = "Play__Robot_Sfx__"

def snd(t, events, prob=1.0, vol=1.0):
    """one sound moment: one of the events, picked at random (prob = chance that anything plays at all)"""
    n = len(events)
    each = int(prob / n * 10000) / 10000.0
    return {"Name": "RobotAudioKeyFrame", "triggerTime_ms": int(t),
            "eventGroups": [{"audioName": list(events), "eventIds": [fnv1(e.lower()) for e in events],
                             "volumes": [vol] * n, "probabilities": [each] * n}]}

F0 = [0, 0, 0, 1, 1]
HAPPY = dict(sx=1.24, lLid=.3, lBend=.36)
HSQ = dict(sx=1.24, sy=.78, lLid=.42, lBend=.42)               # giggly, squeezed up from below
WIDE = dict(sx=1.14, sy=1.16)
XWIDE = dict(sx=1.22, sy=1.3)
EAG = dict(sx=1.2, sy=1.2)
SHUT = dict(sy=.62, lLid=.32, lBend=.42)                       # closed: Vector's happy arcs, never two flat lines
TALL = dict(sx=.92, sy=1.32)
PIN = dict(sx=.42, sy=.42)
OPEN = dict(sx=1.16, sy=1.12, lLid=.1, lBend=.16)                # bright, just a hint of a smile
SHY = dict(sx=.9, sy=.8, uLid=.18, lLid=.22, lBend=.3)
def H(**o): return dict(HAPPY, **o)

GOLD = [1.0, 0.8, 0.1]; PINK = [1.0, 0.35, 0.55]; WHITE = [0.85, 0.9, 1.0]; OFF = [0, 0, 0]
N = {}
FX = {}           # clip -> [(type, start_ms, dur_ms, param)], merged into gen_fx's table

def anim(name, WK, extra, fx=(), blink=True):
    dur = WK[-1][0]
    N[name] = face_keyframes(WK, dur, blink=blink) + head_lift(WK) + extra
    if fx:
        FX[name] = list(fx)

GIGGLE = [VO + "Shared_Giggle_Short", VO + "Pyramid_Giggle", VO + "Gp_Mm_Pattern_Win_Giggle"]
HAPPYV = [VO + "Shared_Happy_Short", VO + "Onboarding_Happy", V + "Scrn_Happy_Short"]
WOW = [VO + "Gp_Shared_Win_Wow_Short", VO + "Shared_Excited", VO + "Onboarding_Cube_Lifted_React_Woohoo"]

# ======================= "okay, I won't" =======================
# salute: the lift snaps up to his "brow", head tilts, a wink, a proud hold, arm back down
WK = [(0, L(), Rr(), F0, 14, 32),
      (180, L(**H()), Rr(**H()), [-4, 0, -3, 1.04, 1.04], 20, 76),
      (330, L(**OPEN), Rr(**SHUT), [-8, 0, -5, 1.06, 1.06], 22, 72),
      (520, L(**OPEN), Rr(**SHUT), [-8, 0, -5, 1.06, 1.06], 22, 74),
      (700, L(**H()), Rr(**H()), [-6, 0, -4, 1.05, 1.05], 21, 72),
      (1050, L(**H()), Rr(**H()), [-6, 0, -4, 1.05, 1.05], 21, 72),
      (1350, L(**H()), Rr(**H()), [0, 0, -2, 1.03, 1.03], 18, 32),
      (1650, L(), Rr(), F0, 16, 32)]
anim("anim_wally_okay_salute_01", WK,
     [snd(160, [C + "Wink"]), snd(420, HAPPYV, .8), light(150, 1300, GOLD), light(1450, 200, OFF)],
     [("Sparkle", 300, 700, 0)], blink=False)
wally_anim.VARIANTS["anim_wally_okay_salute_01"] = .95

# okie-dokie: tall happy eyes, the whole face sways side to side in a sing-song rhythm, little lift pumps on the beat
WK = [(0, L(), Rr(), F0, 14, 32), (200, L(**H(sy=1.08)), Rr(**H(sy=1.08)), [0, 0, -3, 1.04, 1.04], 20, 32)]
for i in range(4):
    t = 450 + i * 300; s = 1 if i % 2 == 0 else -1
    WK.append((t, L(cy=-2 * s, **H(sy=1.08)), Rr(cy=2 * s, **H(sy=1.08)),
               [10 * s, 4 * s, -5, 1.06, 1.06], 24 if i % 2 == 0 else 19, 50 if i % 2 == 0 else 32))
WK += [(1800, L(**H()), Rr(**H()), [0, 0, -4, 1.05, 1.05], 22, 32), (2100, L(), Rr(), F0, 16, 32)]
anim("anim_wally_okay_okiedokie_01", WK,
     [body(450 + i * 300, 280, 35 if i % 2 == 0 else -35) for i in range(4)] +
     [snd(420, GIGGLE, .9), light(200, 1700, GOLD), light(1900, 200, OFF)],
     [("Sparkle", 1500, 600, 0)])
wally_anim.VARIANTS["anim_wally_okay_okiedokie_01"] = 1.05

# while he says "Okay!": two bouncy nods with happy eyes, a little arm bump on the second
WK = [(0, L(**H()), Rr(**H()), F0, 18, 32),
      (180, L(cy=3, **H()), Rr(cy=3, **H()), [0, 0, -1, 1.05, 1.03], 8, 32),
      (360, L(cy=-2, **H()), Rr(cy=-2, **H()), [0, 0, -6, 1.07, 1.08], 24, 32),
      (540, L(cy=3, **H()), Rr(cy=3, **H()), [0, 0, -1, 1.05, 1.03], 8, 44),
      (740, L(cy=-2, **H()), Rr(cy=-2, **H()), [0, 0, -6, 1.07, 1.08], 24, 32),
      (1100, L(**H()), Rr(**H()), [0, 0, -3, 1.04, 1.04], 18, 32),
      (1400, L(), Rr(), F0, 16, 32)]
anim("anim_wally_okay_nod_01", WK, [light(0, 1200, GOLD), light(1200, 200, OFF)], blink=False)

# my lips are sealed: eyes squeeze, a zip across his face (left to right), he peeks, then can't hold a giggle
# (shy but not narrow: with mostly narrow eyes vic-anim takes a clip for Cozmo-size and the eye size setting enlarges it)
ZSHY = dict(SHY, sx=1.12)
WK = [(0, L(), Rr(), F0, 16, 32),
      (200, L(**ZSHY), Rr(**ZSHY), [0, -16, 2, 1.0, 1.0], 14, 32),
      (380, L(**ZSHY), Rr(**ZSHY), [0, -16, 2, 1.0, 1.0], 14, 40),
      (700, L(**dict(ZSHY, sy=.5)), Rr(**dict(ZSHY, sy=.5)), [0, 16, 2, 1.0, 0.96], 14, 40),
      (900, L(**dict(ZSHY, sy=.5)), Rr(**dict(ZSHY, sy=.5)), [0, 16, 2, 1.0, 0.96], 14, 32),
      (1100, L(cx=13, **ZSHY), Rr(cx=-6, **ZSHY), [0, 6, 0, 1.0, 1.0], 16, 32),
      (1400, L(cx=13, **ZSHY), Rr(cx=-6, **ZSHY), [0, 6, 0, 1.0, 1.0], 16, 32),
      (1600, L(**HSQ), Rr(**HSQ), [4, 0, -3, 1.06, 1.06], 22, 36),
      (1800, L(**HSQ), Rr(**HSQ), [-4, 0, -5, 1.07, 1.07], 18, 32),
      (2000, L(**HSQ), Rr(**HSQ), [4, 0, -3, 1.06, 1.06], 22, 36),
      (2300, L(**H()), Rr(**H()), [0, 0, -2, 1.04, 1.04], 18, 32),
      (2600, L(), Rr(), F0, 16, 32)]
anim("anim_wally_okay_zip_01", WK,
     [snd(380, [VO + "Shared_Curious_Short"], .5),
      snd(1550, GIGGLE), light(1550, 800, PINK), light(2350, 200, OFF)],
     [("Blush", 1550, 800, 0)])

# ======================= tune-up after an update =======================
# waking up fresh: the screen powers on, tiny eyes grow with two quick blinks, he checks his left and right tread,
# lifts his arms to look at them, shakes himself off, then lights up: "ooh!"
SHAKE = 2900
WK = [(0, L(**PIN), Rr(**PIN), [0, 0, 0, .7, .7], 0, 32),
      (500, L(**PIN), Rr(**PIN), [0, 0, 0, .7, .7], 0, 32),
      (900, L(), Rr(), [0, 0, 0, .96, .96], 6, 32),
      (980, L(sy=.1), Rr(sy=.1), [0, 0, 0, .96, .96], 6, 32),
      (1060, L(), Rr(), F0, 6, 32),
      (1140, L(sy=.1), Rr(sy=.1), F0, 6, 32),
      (1220, L(**WIDE), Rr(**WIDE), F0, 8, 32),
      # his left tread, then the right
      (1600, L(cx=18, cy=4, **WIDE), Rr(cx=-1, cy=4, **WIDE), [0, -14, 5, 1, 1], -16, 32),
      (1950, L(cx=18, cy=4, **WIDE), Rr(cx=-1, cy=4, **WIDE), [0, -14, 5, 1, 1], -16, 32),
      (2250, L(cx=1, cy=4, **WIDE), Rr(cx=-19, cy=4, **WIDE), [0, 14, 5, 1, 1], -16, 32),
      (2550, L(cx=1, cy=4, **WIDE), Rr(cx=-19, cy=4, **WIDE), [0, 14, 5, 1, 1], -16, 32),
      # arms up to look at them
      (SHAKE - 100, L(cy=-4, **WIDE), Rr(cy=-4, **WIDE), [0, 0, -4, 1, 1], 4, 80),
      (SHAKE + 300, L(cy=-6, **WIDE), Rr(cy=-6, **WIDE), [0, 0, -6, 1, 1], 6, 88)]
# shake off: squeezed eyes jiggling with the treads
for i in range(6):
    t = SHAKE + 450 + i * 110; s = 1 if i % 2 == 0 else -1
    WK.append((t, L(cx=9.7 + 3 * s, **dict(HSQ, sy=.6)), Rr(cx=-10.8 + 3 * s, **dict(HSQ, sy=.6)),
               [6 * s, 3 * s, -2, 1.02, 1.02], 10, 40 if i % 2 == 0 else 32))
POP = SHAKE + 450 + 6 * 110 + 150
WK += [(POP, L(**XWIDE), Rr(**XWIDE), [0, 0, -6, 1.1, 1.1], 28, 56),
       (POP + 250, L(**XWIDE), Rr(**XWIDE), [0, 0, -7, 1.12, 1.12], 30, 40),
       (POP + 700, L(**H(sx=1.3)), Rr(**H(sx=1.3)), [0, 0, -5, 1.08, 1.08], 26, 32),
       (POP + 1000, L(**H(sx=1.3)), Rr(**H(sx=1.3)), [0, 0, -5, 1.08, 1.08], 26, 32)]
anim("anim_wally_tuneup_wake_01", WK,
     [body(SHAKE + 450 + i * 110, 105, 140 if i % 2 == 0 else -140) for i in range(6)] +
     [snd(450, [V + "Scrn_Happy_Short"], .7),
      snd(1600, [VO + "Shared_Curious_Short", VO + "Onboarding_Curious_Huh"], .8),
      snd(SHAKE + 450, [VO + "Shared_Hiccup_Relief", VO + "Sparked_Workout_Break_Lift_Startled"], .7),
      snd(POP, [VO + "Shared_Upgrade_Impressed"]),
      light(0, 900, WHITE), light(900, 200, OFF), light(POP, 1000, GOLD)],
     [("Black", 0, 200, 0), ("PowerOn", 200, 900, 0), ("Sparkle", POP + 50, 900, 0)], blink=False)

# while he says "I just had a little tune-up. I feel great!": puffed up and proud, head high, then two flexes
WK = [(0, L(**H(sx=1.3)), Rr(**H(sx=1.3)), [0, 0, -5, 1.08, 1.08], 26, 32),
      (400, L(**H(sx=1.3)), Rr(**H(sx=1.3)), [3, 0, -6, 1.1, 1.1], 32, 32),
      (1200, L(**H(sx=1.3)), Rr(**H(sx=1.3)), [-3, 0, -6, 1.1, 1.1], 30, 32),
      (1700, L(**TALL), Rr(**TALL), [0, 0, -7, 1.1, 1.12], 30, 84),
      (1950, L(**H()), Rr(**H()), [0, 0, -4, 1.06, 1.06], 26, 52),
      (2200, L(**TALL), Rr(**TALL), [0, 0, -7, 1.1, 1.12], 30, 88),
      (2500, L(**H()), Rr(**H()), [0, 0, -4, 1.06, 1.06], 26, 40),
      (3000, L(**H()), Rr(**H()), [0, 0, -3, 1.04, 1.04], 22, 32)]
anim("anim_wally_tuneup_proud_01", WK, [light(0, 3000, GOLD)],
     [("Sparkle", 1700, 600, 0), ("Sparkle", 2200, 700, 0)])

# ======================= Simon says =======================
# ready to play: eager wide eyes leaning in, rubbing his arms together (quick little lift jiggles), a bounce
WK = [(0, L(), Rr(), F0, 14, 32), (250, L(**EAG), Rr(**EAG), [0, 0, -4, 1.06, 1.06], 22, 36)]
for i in range(8):
    t = 450 + i * 110
    WK.append((t, L(cx=9.7 + (2 if i % 2 else -2), **EAG), Rr(cx=-10.8 + (2 if i % 2 else -2), **EAG),
               [0, 0, -5, 1.07, 1.07], 23, 46 if i % 2 == 0 else 36))
WK += [(1500, L(**H()), Rr(**H()), [0, 0, -7, 1.1, 1.1], 28, 32),
       (1700, L(**H()), Rr(**H()), [0, 0, -2, 1.04, 1.04], 18, 32),
       (1900, L(**H()), Rr(**H()), [0, 0, -7, 1.1, 1.1], 28, 32),
       (2300, L(**EAG), Rr(**EAG), [0, 0, -4, 1.06, 1.06], 22, 32)]
anim("anim_wally_simon_ready_01", WK,
     [body(250, 300, 30, "STRAIGHT"), snd(250, [VO + "Shared_Excited", VO + "Gp_Shared_Win_Level_2"]),
      snd(1500, GIGGLE, .6), light(250, 2050, GOLD)],
     [("Sparkle", 1500, 800, 0)])

# turn around: a sly glance to the left, a fast happy half-turn with squeezed eyes, a wobble as he stops
WK = [(0, L(**EAG), Rr(**EAG), F0, 18, 32),
      (250, L(cx=19, **EAG), Rr(cx=0, **EAG), [0, -10, 0, 1.04, 1.04], 18, 32),
      (450, L(cx=19, **EAG), Rr(cx=0, **EAG), [0, -10, 0, 1.04, 1.04], 18, 32),
      (600, L(**HSQ), Rr(**HSQ), [-6, -6, -3, 1.06, 1.06], 22, 44),
      (1200, L(**HSQ), Rr(**HSQ), [-6, -6, -3, 1.06, 1.06], 22, 44),
      (1350, L(**WIDE), Rr(**WIDE), [5, 4, -2, 1.04, 1.04], 16, 32),
      (1500, L(**WIDE), Rr(**WIDE), [-3, -2, -2, 1.03, 1.03], 20, 32),
      (1700, L(**H()), Rr(**H()), [0, 0, -3, 1.04, 1.04], 18, 32),
      (1900, L(**H()), Rr(**H()), F0, 18, 32)]
anim("anim_wally_simon_turn_01", WK,
     [body(600, 640, 285), body(1300, 120, -60), body(1420, 120, 45),
      snd(600, [VO + "Sparked_Driving_Start", VO + "Shared_Celebrate_Spin", VO + "Gp_Explorer_Drive_Start"]),
      light(600, 1100, GOLD), light(1700, 200, OFF)])

# look up: head all the way up, eyes to the top of his screen in wonder, a slow look across the sky, back down happy
WK = [(0, L(), Rr(), F0, 16, 32),
      (450, L(cy=-7, **WIDE), Rr(cy=-7, **WIDE), [0, 0, -8, 1.04, 1.04], 44, 32),
      (900, L(cx=15, cy=-8, **WIDE), Rr(cx=-4, cy=-8, **WIDE), [0, -8, -9, 1.04, 1.04], 44, 32),
      (1400, L(cx=4, cy=-8, **WIDE), Rr(cx=-16, cy=-8, **WIDE), [0, 8, -9, 1.04, 1.04], 44, 32),
      (1700, L(cy=-9, **XWIDE), Rr(cy=-9, **XWIDE), [0, 0, -9, 1.08, 1.08], 44, 32),
      (2100, L(**H()), Rr(**H()), [0, 0, -4, 1.05, 1.05], 20, 32),
      (2400, L(), Rr(), F0, 16, 32)]
anim("anim_wally_simon_lookup_01", WK,
     [snd(450, [VO + "Shared_Curious_Short", VO + "Onboarding_Curious_Look_Around"], .9),
      snd(1700, [VO + "Gp_Shared_Win_Wow_Short", VO + "Shared_Surprised_Short"], .8),
      light(450, 1600, WHITE), light(2050, 200, OFF)],
     [("Sparkle", 1700, 600, 0)])

# look down: head all the way down, peering at the floor, a curious "huh?" and a little lean, then back up
WK = [(0, L(), Rr(), F0, 16, 32),
      (450, L(cy=7, **WIDE), Rr(cy=7, **WIDE), [0, 0, 8, 1.02, 1.02], -22, 32),
      (850, L(cx=15, cy=8, **WIDE), Rr(cx=-4, cy=8, **WIDE), [0, -8, 9, 1.02, 1.02], -22, 32),
      (1250, L(cx=4, cy=8, **WIDE), Rr(cx=-16, cy=8, **WIDE), [0, 8, 9, 1.02, 1.02], -22, 32),
      (1550, L(cy=7, uLid=.22, uAng=8), Rr(cy=7, uLid=.22, uAng=8), [6, 0, 8, 1, 1], -20, 32),
      (2000, L(**H()), Rr(**H()), [0, 0, -4, 1.05, 1.05], 20, 32),
      (2300, L(), Rr(), F0, 16, 32)]
anim("anim_wally_simon_lookdown_01", WK,
     [snd(1550, [VO + "Onboarding_Curious_Huh", VO + "Shared_Curious_Mutter"], .9),
      light(450, 1500, WHITE), light(1950, 200, OFF)])

# arms up: lift shoots all the way up, tall excited eyes, "woohoo!", two happy waves at the top, back down
WK = [(0, L(), Rr(), F0, 16, 32),
      (250, L(**TALL), Rr(**TALL), [0, 0, -6, 1.06, 1.1], 26, 92),
      (650, L(**TALL), Rr(**TALL), [0, 0, -7, 1.06, 1.1], 28, 92),
      (850, L(**H()), Rr(**H()), [4, 0, -6, 1.08, 1.08], 26, 76),
      (1050, L(**H()), Rr(**H()), [-4, 0, -6, 1.08, 1.08], 26, 92),
      (1250, L(**H()), Rr(**H()), [4, 0, -6, 1.08, 1.08], 26, 76),
      (1450, L(**H()), Rr(**H()), [0, 0, -6, 1.08, 1.08], 26, 92),
      (1900, L(**H()), Rr(**H()), [0, 0, -3, 1.04, 1.04], 18, 32),
      (2150, L(), Rr(), F0, 16, 32)]
anim("anim_wally_simon_armsup_01", WK,
     [snd(200, [VO + "Onboarding_Cube_Lifted_React_Woohoo", VO + "Gp_Shared_Win_Level_2"]),
      light(200, 1700, GOLD), light(1900, 200, OFF)],
     [("Sparkle", 600, 700, 0)])

# arms down: a little wind-up, then the lift plonks down; his eyes squash on the landing and he giggles
WK = [(0, L(), Rr(), F0, 16, 32),
      (300, L(cy=-4, **EAG), Rr(cy=-4, **EAG), [0, 0, -6, 1.04, 1.06], 24, 70),
      (600, L(cy=-4, **EAG), Rr(cy=-4, **EAG), [0, 0, -6, 1.04, 1.06], 24, 72),
      (780, L(cy=6, **dict(HSQ, sy=.55)), Rr(cy=6, **dict(HSQ, sy=.55)), [0, 0, 4, 1.1, .9], 10, 32),
      (950, L(**HSQ), Rr(**HSQ), [0, 0, -3, 1.04, 1.06], 20, 38),
      (1100, L(**HSQ), Rr(**HSQ), [3, 0, -2, 1.05, 1.05], 18, 32),
      (1300, L(**HSQ), Rr(**HSQ), [-3, 0, -3, 1.05, 1.05], 20, 32),
      (1600, L(**H()), Rr(**H()), [0, 0, -2, 1.03, 1.03], 18, 32),
      (1850, L(), Rr(), F0, 16, 32)]
anim("anim_wally_simon_armsdown_01", WK,
     [snd(780, [V + "Scrn_Surprised_Short"], .7), snd(950, GIGGLE), light(780, 900, GOLD), light(1680, 170, OFF)])

# dance: head bobs, the face tilts with the beat, lift pumps, treads wiggle, a twirl to finish
WK = [(0, L(), Rr(), F0, 16, 32), (200, L(**H()), Rr(**H()), [0, 0, -3, 1.04, 1.04], 20, 32)]
for i in range(8):
    t = 400 + i * 260; s = 1 if i % 2 == 0 else -1
    WK.append((t, L(cy=-3 if s > 0 else 2, **H()), Rr(cy=2 if s > 0 else -3, **H()),
               [9 * s, 5 * s, -6 if i % 2 == 0 else -2, 1.08, 1.08], 26 if s > 0 else 14, 70 if s > 0 else 34))
END = 400 + 8 * 260
WK += [(END + 200, L(**HSQ), Rr(**HSQ), [0, 0, -6, 1.08, 1.08], 24, 60),
       (END + 1100, L(**HSQ), Rr(**HSQ), [0, 0, -6, 1.08, 1.08], 24, 60),
       (END + 1400, L(**H()), Rr(**H()), [0, 0, -3, 1.04, 1.04], 18, 32),
       (END + 1650, L(), Rr(), F0, 16, 32)]
anim("anim_wally_simon_dance_01", WK,
     [body(400 + i * 260, 240, 60 if i % 2 == 0 else -60) for i in range(8)] + [body(END + 200, 900, 400)] +
     [snd(350, [VO + "Gp_Keepaway_Win_Dance", VO + "Gp_Shared_Win_Chachacha"]),
      snd(END + 200, [VO + "Shared_Celebrate_Spin", VO + "Gp_Shared_Win_Medium"], .8),
      light(200, END + 1200, GOLD), light(END + 1400, 200, OFF)],
     [("Sparkle", 1200, 700, 0), ("Sparkle", END + 300, 700, 0)])

# ta-da after a good move: snaps into a pose (head high, arm up, squinty proud eyes), sparkle, settles
WK = [(0, L(), Rr(), F0, 16, 32),
      (200, L(**H(sx=1.3)), Rr(**H(sx=1.3)), [-5, 0, -7, 1.1, 1.1], 30, 80),
      (650, L(**H(sx=1.3)), Rr(**H(sx=1.3)), [-5, 0, -7, 1.1, 1.1], 30, 78),
      (900, L(**H()), Rr(**H()), [0, 0, -3, 1.05, 1.05], 20, 32),
      (1150, L(**H()), Rr(**H()), [0, 0, -5, 1.07, 1.07], 24, 32),
      (1400, L(), Rr(), F0, 18, 32)]
anim("anim_wally_simon_tada_01", WK,
     [body(200, 180, 25, "STRAIGHT"), body(900, 180, -25, "STRAIGHT"),
      snd(180, [VO + "Sparked_Succeed_Tada", VO + "Gp_Shared_Win_Wow_Short", VO + "Shared_Happy_Short"]),
      light(180, 1000, GOLD), light(1180, 200, OFF)],
     [("Sparkle", 250, 700, 0)], blink=False)
wally_anim.VARIANTS["anim_wally_simon_tada_01"] = 1.06

# oops: he starts the move (turns and lifts, eager), FREEZES wide-eyed, glances left and right, sneaks back where he
# was, then hides a giggle behind squeezed eyes with pink cheeks
FRZ = 420
WK = [(0, L(**EAG), Rr(**EAG), F0, 18, 32),
      (FRZ - 120, L(**HSQ), Rr(**HSQ), [-5, -4, -3, 1.05, 1.05], 22, 58),
      (FRZ, L(**XWIDE), Rr(**XWIDE), [0, 0, -5, 1.1, 1.1], 26, 60),
      (FRZ + 600, L(**XWIDE), Rr(**XWIDE), [0, 0, -5, 1.1, 1.1], 26, 60),
      (FRZ + 800, L(cx=19, **WIDE), Rr(cx=0, **WIDE), [0, -10, -3, 1.04, 1.04], 24, 60),
      (FRZ + 1050, L(cx=19, **WIDE), Rr(cx=0, **WIDE), [0, -10, -3, 1.04, 1.04], 24, 60),
      (FRZ + 1250, L(cx=0, **WIDE), Rr(cx=-21, **WIDE), [0, 10, -3, 1.04, 1.04], 24, 60),
      (FRZ + 1500, L(cx=0, **WIDE), Rr(cx=-21, **WIDE), [0, 10, -3, 1.04, 1.04], 24, 60),
      (FRZ + 2100, L(**SHY), Rr(**SHY), [0, 0, 2, 1.0, 1.0], 14, 32),
      (FRZ + 2350, L(**HSQ), Rr(**HSQ), [6, 0, -2, 1.05, 1.05], 18, 32),
      (FRZ + 2550, L(**HSQ), Rr(**HSQ), [-6, 0, -4, 1.06, 1.06], 22, 32),
      (FRZ + 2750, L(**HSQ), Rr(**HSQ), [6, 0, -2, 1.05, 1.05], 18, 32),
      (FRZ + 3050, L(**H()), Rr(**H()), [0, 0, -2, 1.03, 1.03], 18, 32),
      (FRZ + 3300, L(), Rr(), F0, 16, 32)]
anim("anim_wally_simon_oops_01", WK,
     [body(0, FRZ, 110), body(FRZ + 1500, 500, -92),
      snd(FRZ, [VO + "Gp_Shared_Lose_Surprised_Short", VO + "Shared_Surprised_Short", VO + "Sparked_Surprise"]),
      snd(FRZ + 800, [V + "Scrn_Surprised_Short"], .5),
      snd(FRZ + 2300, GIGGLE),
      light(FRZ, 1500, WHITE), light(FRZ + 2200, 1000, PINK), light(FRZ + 3200, 100, OFF)],
     [("Blush", FRZ + 2150, 1100, 0)], blink=False)
wally_anim.VARIANTS["anim_wally_simon_oops_01"] = 1.05

# while he says "Hee hee, you got me!": laughing, head tipping back with each giggle, arms flapping
WK = [(0, L(**HSQ), Rr(**HSQ), F0, 18, 32)]
for i in range(6):
    t = 250 + i * 230; s = i % 2 == 0
    WK.append((t, L(cy=-3 if s else 2, **HSQ), Rr(cy=-3 if s else 2, **HSQ),
               [5 if s else -3, 0, -7 if s else -2, 1.08, 1.08], 32 if s else 20, 58 if s else 36))
WK += [(1900, L(**H()), Rr(**H()), [0, 0, -3, 1.05, 1.05], 20, 32), (2300, L(**H()), Rr(**H()), F0, 18, 32)]
anim("anim_wally_simon_gotme_01", WK,
     [snd(150, [VO + "Gp_Shared_Win_Laugh", VO + "Gp_Mm_Pattern_Win_Laugh_Short", VO + "Fist_Bump_Giggle"]),
      light(0, 2100, PINK), light(2100, 200, OFF)], blink=False)

# champion: confetti, arms pumping high, bouncing, a half turn each way, star eyes sparkling
WK = [(0, L(**H()), Rr(**H()), F0, 18, 32)]
for i in range(6):
    t = 250 + i * 250; s = i % 2 == 0
    WK.append((t, L(**(TALL if s else H())), Rr(**(TALL if s else H())),
               [0, 0, -8 if s else -3, 1.1 if s else 1.05, 1.12 if s else 1.05], 32 if s else 22, 92 if s else 52))
WK += [(1900, L(**H(sx=1.3)), Rr(**H(sx=1.3)), [-6, 0, -6, 1.08, 1.08], 26, 70),
       (2500, L(**H(sx=1.3)), Rr(**H(sx=1.3)), [6, 0, -6, 1.08, 1.08], 26, 70),
       (3000, L(**H()), Rr(**H()), [0, 0, -3, 1.05, 1.05], 22, 32),
       (3300, L(), Rr(), F0, 18, 32)]
anim("anim_wally_simon_champion_01", WK,
     [body(1900, 550, 160), body(2500, 550, -160),
      snd(200, [VO + "Gp_Shared_Win_Level_2", VO + "Onboarding_Cube_Set_Celebrate", VO + "Gp_Shared_Win_Chachacha"]),
      snd(1900, [VO + "Shared_Celebrate_Spin", VO + "Gp_Keepaway_Win_Dance"]),
      light(200, 2900, GOLD), light(3100, 200, OFF)],
     [("Confetti", 200, 3000, 0), ("Sparkle", 300, 900, 0), ("Sparkle", 1900, 900, 0)])

if __name__ == "__main__":
    for a, kf in N.items():
        write(a, kf)
    print(len(N), "animations")
