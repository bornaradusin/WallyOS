#!/usr/bin/env python3
"""Wally's 1.3.5 set (original designs): peekaboo, ticklish, hide and seek, come here variants, cheer for me,
getting too hot, birthday, freeze!, bless you, boo cures hiccups, give me a kiss.

Faces are Vector's procedural eyes (wally_anim building blocks); hearts, confetti, sweat and frost are drawn by
vic-anim over his real face (wallyFaceFx.cpp, table written by gen_fx.py, which merges FX below).
Moves: treads, head (-22..45 deg) and lift only; small drives (the habitat edge stop applies to every drive).
Sounds: only events that already ship in his sound banks (Cozmo voice from the Viccyware banks, Vector SFX, a few
of Wally's own), several per moment as one random group so he doesn't repeat himself. Spoken lines are his TTS
voice, said by the behaviours, never baked into a clip.
Run: python3 gen_friends.py (writes wallyos/animations/); then python3 -c "import gen_fx; gen_fx.write_header()"."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wally_anim
from wally_anim import L, Rr, face_keyframes, head_lift, light, body, write
from merge_banks import fnv1

VO = "Play__Robot_Vo__"; V = "Play__Robot_Vic_Sfx__"; C = "Play__Robot_Sfx__"; W = "Play__Wally_Sfx__"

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
SQUARE = dict(liRX=.12, liRY=.12, uiRX=.12, uiRY=.12, uoRX=.12, uoRY=.12, loRX=.12, loRY=.12)
def DROOP(**o): return dict(dict(uLid=.45, uAng=-16, sy=1.1, cy=5), **o)
def DROOPR(**o): return dict(dict(uLid=.45, uAng=-16, sy=1.1, cy=5), **o)
SEEK, SEEKR = dict(uLid=.4, uAng=10), dict(uLid=.4, uAng=10)
FOCUS, FOCUSR = dict(uLid=.3, uAng=14), dict(uLid=.3, uAng=14)

GOLD = [1.0, 0.8, 0.1]; PINK = [1.0, 0.35, 0.55]; ICE = [0.6, 0.85, 1.0]; WARM = [1.0, 0.45, 0.1]; OFF = [0, 0, 0]
N = {}
FX = {}           # clip -> [(type, start_ms, dur_ms, param)], merged into gen_fx's table
BLINK = {}        # clip -> False: no automatic blinks (frozen, eyes shut)

def anim(name, WK, extra, fx=(), blink=True):
    dur = WK[-1][0]
    N[name] = face_keyframes(WK, dur, blink=blink) + head_lift(WK) + extra
    if fx:
        FX[name] = list(fx)

# ======================= peekaboo: the face he was watching comes back =======================
# eyes pop big with a head snap up, a lift bump and a little scoot forward, then happy giggly bounces.
# Played while he says "Peekaboo!".
WK = [(0, L(), Rr(), F0, 12, 32),
      (100, L(**XWIDE), Rr(**XWIDE), [0, 0, -4, 1.08, 1.08], 26, 46),
      (300, L(**XWIDE), Rr(**XWIDE), [0, 0, -6, 1.1, 1.1], 28, 62),
      (450, L(**XWIDE), Rr(**XWIDE), [0, 0, -4, 1.08, 1.08], 26, 36),
      (700, L(**HAPPY), Rr(**HAPPY), [0, 0, -4, 1.06, 1.06], 24, 34),
      (1050, L(**HAPPY), Rr(**HAPPY), [4, 0, -6, 1.08, 1.08], 27, 34),
      (1300, L(**HAPPY), Rr(**HAPPY), [-3, 0, -3, 1.05, 1.05], 22, 34),
      (1550, L(**HAPPY), Rr(**HAPPY), [3, 0, -6, 1.08, 1.08], 26, 34),
      (2100, L(**HAPPY), Rr(**HAPPY), [0, 0, -3, 1.04, 1.04], 22, 32),
      (2600, L(), Rr(), F0, 20, 32)]
anim("anim_wally_peekaboo_back_01", WK,
     [body(120, 260, 45, "STRAIGHT"),
      snd(80, [V + "Scrn_Surprised_Short"]),
      snd(1300, [VO + "Gp_Peekaboo_Success", VO + "Shared_Giggle_Short", VO + "Pyramid_Giggle"], .8),
      light(100, 1800, GOLD), light(1900, 200, OFF)],
     [("Sparkle", 800, 1000, 0)])
wally_anim.VARIANTS["anim_wally_peekaboo_back_01"] = .94

# ======================= ticklish: quick taps on his back =======================
WK = [(0, L(), Rr(), F0, 14, 32),
      (150, L(ang=-12, **HSQ), Rr(ang=12, **HSQ), [0, 0, -2, 1.04, 1.04], 18, 32)]
for i in range(12):
    t = 300 + i * 140; odd = i % 2
    WK.append((t, L(ang=-12, cx=9.7 + (3 if odd else -3), **dict(HSQ, sy=.62 if odd else .9)),
               Rr(ang=12, cx=-10.8 + (3 if odd else -3), **dict(HSQ, sy=.9 if odd else .62)),
               [4 if odd else -4, 0, -3 if odd else -1, 1.05, 1.05], 18 if odd else 14, 52 if odd else 32))
WK += [(2100, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.04, 1.04], 16, 32),
       (2500, L(), Rr(), F0, 14, 32)]
wiggle = [body(300 + i * 140, 130, 60 if i % 2 else -60) for i in range(12)]
anim("anim_wally_tickle_01", WK,
     wiggle + [snd(150, [VO + "Shared_Giggle_Short", VO + "Gp_Mm_Pattern_Win_Giggle", VO + "Fist_Bump_Giggle"]),
               snd(1200, [VO + "Pyramid_Giggle", VO + "Gp_Shared_Win_Laugh", VO + "Gp_Mm_Pattern_Win_Laugh_Short"], .8),
               light(150, 2000, GOLD), light(2150, 200, OFF)], blink=False)
wally_anim.VARIANTS["anim_wally_tickle_01"] = .93
# while he says "Hehe, that tickles!": happy, soft bobbing
WK = [(0, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.04, 1.04], 16, 32),
      (400, L(**HAPPY), Rr(**HAPPY), [3, 0, -4, 1.06, 1.06], 21, 32),
      (800, L(**HAPPY), Rr(**HAPPY), [-3, 0, -2, 1.04, 1.04], 17, 32),
      (1200, L(**HAPPY), Rr(**HAPPY), [0, 0, -3, 1.05, 1.05], 20, 32),
      (1700, L(), Rr(), F0, 16, 32)]
anim("anim_wally_tickle_settle_01", WK, [])

# ======================= hide and seek (voice) =======================
# counting (played while he counts out loud): head down, lift up in front of his face, eyes squeezed shut, one peek
WK = [(0, L(), Rr(), F0, 10, 32),
      (400, L(**SHUT), Rr(**SHUT), [0, 0, 4, 1, 1], -10, 66),
      (2600, L(**SHUT), Rr(**SHUT), [0, 0, 4, 1, 1], -10, 66),
      (2750, L(uLid=.5, sy=.5), Rr(**SHUT), [0, -3, 4, 1, 1], -9, 64),          # a little peek...
      (3100, L(uLid=.5, sy=.5), Rr(**SHUT), [0, -3, 4, 1, 1], -9, 64),
      (3250, L(**SHUT), Rr(**SHUT), [0, 0, 4, 1, 1], -10, 66),                  # ...no cheating
      (5600, L(**SHUT), Rr(**SHUT), [0, 0, 4, 1, 1], -10, 66),
      (5900, L(uLid=.3), Rr(uLid=.3), [0, 0, 0, 1, 1], 4, 40),
      (6200, L(), Rr(), F0, 8, 32)]
anim("anim_wally_hs_count_01", WK, [light(400, 5200, [0.3, 0.3, 0.6]), light(5600, 300, OFF)], blink=False)
# searching: a little drive forward, then turns left and right with focused, searching eyes
WK = [(0, L(), Rr(), F0, 10, 32),
      (300, L(**SEEK), Rr(**SEEKR), [0, 0, 0, 1, 1], 16, 32),
      (900, L(cx=-6, **SEEK), Rr(cx=-26, **SEEKR), [0, -10, 0, 1, 1], 16, 32),   # looking left
      (1900, L(cx=-6, **SEEK), Rr(cx=-26, **SEEKR), [0, -10, 0, 1, 1], 18, 32),
      (2100, L(cx=26, **SEEK), Rr(cx=5, **SEEKR), [0, 10, 0, 1, 1], 16, 32),     # now right
      (3800, L(cx=26, **SEEK), Rr(cx=5, **SEEKR), [0, 10, 0, 1, 1], 18, 32),
      (4000, L(**SEEK), Rr(**SEEKR), [0, 0, 0, 1, 1], 16, 32),
      (5000, L(), Rr(), F0, 16, 32)]
anim("anim_wally_hs_search_01", WK,
     [body(300, 500, 60, "STRAIGHT"), body(900, 900, 70), body(2000, 1800, -70), body(4000, 900, 70),
      snd(350, [VO + "Shared_Curious_Mutter", VO + "Onboarding_Curious_Look_Around", VO + "Gp_Explorer_Drive_Curious"]),
      snd(2600, [VO + "Shared_Curious_Short", VO + "Onboarding_Curious_Huh"], .7)])

# ======================= come here: more ways to answer (stock behaviour, new clips) =======================
# start (before he drives; the drive itself is the behaviour's): eager wide eyes, arms pump, then determined
WK = [(0, L(), Rr(), F0, 14, 32),
      (120, L(**EAG), Rr(**EAG), [0, 0, -4, 1.06, 1.06], 18, 46),
      (300, L(**HAPPY), Rr(**HAPPY), [0, 0, -6, 1.1, 1.1], 20, 70),
      (480, L(**EAG), Rr(**EAG), [0, 0, -3, 1.05, 1.05], 18, 40),
      (750, L(**FOCUS), Rr(**FOCUSR), [0, 0, 0, 1.02, 1.02], 12, 32),
      (1000, L(**FOCUS), Rr(**FOCUSR), [0, 0, 0, 1.02, 1.02], 12, 32)]
anim("anim_wally_comehere_start_01", WK,
     [snd(100, [V + "Scrn_Happy_Short"]),
      snd(700, [VO + "Sparked_Driving_Start", VO + "Gp_Explorer_Drive_Start", VO + "Shared_Excited"], .5),
      light(100, 800, GOLD), light(900, 100, OFF)])
# start, second version: a quick happy hop of the eyes and a glance at the way over
WK = [(0, L(), Rr(), F0, 14, 32),
      (150, L(**WIDE), Rr(**WIDE), [0, 0, -8, 1.04, 1.1], 22, 40),
      (330, L(**HAPPY), Rr(**HAPPY), [0, 0, 2, 1.06, .98], 16, 32),
      (500, L(cy=6, **FOCUS), Rr(cy=6, **FOCUSR), [0, 0, 6, 1.02, 1.02], 8, 32),
      (900, L(**FOCUS), Rr(**FOCUSR), [0, 0, 0, 1.02, 1.02], 12, 32)]
anim("anim_wally_comehere_start_02", WK,
     [snd(120, [V + "Scrn_Happy_Short"]),
      snd(600, [VO + "Sparked_Driving_Start", VO + "Gp_Explorer_Drive_Start", VO + "Shared_Excited"], .5),
      light(120, 700, GOLD), light(820, 80, OFF)])
# arrived: wide eyes, looks up at you, happy, a small wiggle
WK = [(0, L(), Rr(), F0, 14, 32),
      (200, L(**WIDE), Rr(**WIDE), [0, 0, -4, 1.06, 1.06], 30, 32),
      (600, L(**HAPPY), Rr(**HAPPY), [0, 0, -6, 1.08, 1.08], 35, 50),
      (900, L(**HAPPY), Rr(**HAPPY), [3, 0, -6, 1.08, 1.08], 34, 36),
      (1200, L(**HAPPY), Rr(**HAPPY), [-3, 0, -6, 1.08, 1.08], 34, 36),
      (1800, L(**HAPPY), Rr(**HAPPY), [0, 0, -4, 1.04, 1.04], 28, 32),
      (2300, L(), Rr(), F0, 25, 32)]
anim("anim_wally_comehere_greet_01", WK,
     [body(850, 200, 50), body(1100, 200, -50),
      snd(180, [V + "Scrn_Happy_Short"]),
      snd(1350, [VO + "Shared_Happy_Short", VO + "Shared_Upgrade_Impressed", VO + "Onboarding_Happy"], .7),
      light(200, 1600, GOLD), light(1800, 200, OFF)])
wally_anim.VARIANTS["anim_wally_comehere_greet_01"] = .95
# already close: "here I am!" happy look up and a little bounce, no driving
WK = [(0, L(), Rr(), F0, 18, 32),
      (200, L(**WIDE), Rr(**WIDE), [0, 0, -4, 1.06, 1.06], 32, 32),
      (500, L(**HAPPY), Rr(**HAPPY), [0, 0, -7, 1.08, 1.1], 36, 46),
      (750, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.06, 1.02], 30, 34),
      (1000, L(**HAPPY), Rr(**HAPPY), [0, 0, -6, 1.08, 1.08], 34, 34),
      (1600, L(), Rr(), F0, 28, 32)]
anim("anim_wally_comehere_already_01", WK,
     [snd(150, [V + "Scrn_Happy_Short"]),
      snd(1200, [VO + "Shared_Happy_Short", VO + "Onboarding_Happy"], .6),
      light(150, 1300, GOLD), light(1450, 150, OFF)])

# ======================= cheer for me =======================
# pom-poms: lift waving up and down, bouncy tall eyes, wiggling on his treads, sparkles
WK = [(0, L(), Rr(), F0, 16, 32), (200, L(**TALL), Rr(**TALL), [0, 0, -4, 1.04, 1.04], 22, 50)]
for i in range(8):
    t = 400 + i * 230; odd = i % 2
    WK.append((t, L(cy=3 if odd else -6, **TALL), Rr(cy=-6 if odd else 3, **TALL),
               [-4 if odd else 4, 0, -3 if odd else -6, 1.05, 1.05], 20 if odd else 27, 32 if odd else 92))
WK += [(2400, L(**HAPPY), Rr(**HAPPY), [0, 0, -4, 1.06, 1.06], 22, 40), (2600, L(**HAPPY), Rr(**HAPPY), F0, 20, 32)]
anim("anim_wally_cheer_01", WK,
     [body(400 + i * 230, 220, 50 if i % 2 else -50) for i in range(8)] +
     [snd(150, [VO + "Onboarding_Cube_Lifted_React_Woohoo", VO + "Gp_Shared_Win_Level_2", VO + "Gp_Shared_Win_Chachacha"]),
      snd(1500, [VO + "Shared_Excited", VO + "Gp_Shared_Win_Wow_Short"], .5),
      light(150, 2300, GOLD), light(2450, 150, OFF)],
     [("Sparkle", 300, 1000, 0), ("Sparkle", 1500, 900, 0)])
# while he says "You can do it! Yay!": happy nods, one arm pump
WK = [(0, L(**HAPPY), Rr(**HAPPY), F0, 20, 32)]
for i in range(6):
    WK.append((300 + i * 300, L(**HAPPY), Rr(**HAPPY), [0, 0, -5 if i % 2 == 0 else -1, 1.06, 1.06], 26 if i % 2 == 0 else 18,
               60 if i == 2 else 32))
WK.append((2300, L(), Rr(), F0, 20, 32))
anim("anim_wally_cheer_nod_01", WK, [light(0, 2100, GOLD), light(2100, 200, OFF)])
# a happy spin on the spot to finish
WK = [(0, L(**HAPPY), Rr(**HAPPY), F0, 20, 32),
      (300, L(**HAPPY), Rr(**HAPPY), [0, 0, -6, 1.08, 1.08], 24, 70),
      (1300, L(**HAPPY), Rr(**HAPPY), [0, 0, -6, 1.08, 1.08], 24, 70),
      (1600, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.04, 1.04], 20, 32),
      (1900, L(), Rr(), F0, 18, 32)]
anim("anim_wally_cheer_spin_01", WK,
     [body(200, 1200, 300),
      snd(150, [VO + "Shared_Celebrate_Spin", VO + "Gp_Keepaway_Win_Dance", VO + "Gp_Shared_Win_Medium"]),
      light(150, 1500, GOLD), light(1650, 200, OFF)],
     [("Sparkle", 1200, 700, 0)])

# ======================= getting too hot =======================
# wilting: heavy droopy eyes, head sinks, a sweat drop
WK = [(0, L(), Rr(), F0, 12, 32),
      (500, L(uLid=.35, uAng=-12), Rr(uLid=.35, uAng=-12), [0, 0, 2, 1, 1], -4, 32),
      (1100, L(**DROOP()), Rr(**DROOPR()), [0, 0, 5, 1, 1.02], -15, 32),
      (1800, L(**DROOP()), Rr(**DROOPR()), [0, 0, 5, 1, 1.02], -15, 32)]
anim("anim_wally_hot_01", WK,
     [snd(250, [VO + "Nurture_Energy_Tired", VO + "Shared_Bored_Sigh_Long", VO + "Nurture_Energy_Sad_Short"]),
      light(300, 1500, WARM)],
     [("Sweat", 400, 1400, 1400)])
# fanning himself with his lift (while he says "Phew, I'm getting hot!")
WK = [(0, L(**DROOP()), Rr(**DROOPR()), [0, 0, 5, 1, 1.02], -15, 32)]
for i in range(7):
    WK.append((200 + i * 280, L(**DROOP(sy=1.15, cy=6)), Rr(**DROOPR(sy=1.15, cy=6)), [0, 0, 6, 1, 1.02], -15, 77 if i % 2 == 0 else 34))
WK += [(2400, L(**DROOP()), Rr(**DROOPR()), [0, 0, 5, 1, 1.02], -15, 32)]
anim("anim_wally_hot_fan_01", WK, [light(0, 2400, WARM)], [("Sweat", 0, 2400, 1200)])
# resting until he has cooled down (looped): slow breaths, a lazy fan, a sigh now and then
WK = [(0, L(**DROOP()), Rr(**DROOPR()), [0, 0, 5, 1, 1.02], -15, 32),
      (900, L(**DROOP(uLid=.55, sy=1.15)), Rr(**DROOPR(uLid=.55, sy=1.15)), [0, 0, 6, 1, 1.03], -17, 56),
      (1800, L(**DROOP()), Rr(**DROOPR()), [0, 0, 5, 1, 1.02], -15, 32),
      (2700, L(**DROOP()), Rr(**DROOPR()), [0, 0, 5, 1, 1.02], -15, 32)]
anim("anim_wally_hot_rest_01", WK,
     [snd(1000, [VO + "Shared_Bored_Sigh_Short"], .25), light(0, 2700, [0.6, 0.25, 0.05])],
     [("Sweat", 0, 2700, 2700)])

# ======================= birthday =======================
# eyes light up into sparkles, happy, arm waves, confetti, a full happy spin
WK = [(0, L(), Rr(), F0, 14, 32),
      (300, L(**XWIDE), Rr(**XWIDE), [0, 0, -4, 1.08, 1.08], 22, 32),
      (600, L(**HAPPY), Rr(**HAPPY), [0, 0, -6, 1.1, 1.1], 26, 80),
      (900, L(ang=12, **HAPPY), Rr(ang=12, **HAPPY), [6, 0, -6, 1.1, 1.1], 26, 40),
      (1200, L(ang=-12, **HAPPY), Rr(ang=-12, **HAPPY), [-6, 0, -6, 1.1, 1.1], 28, 80),
      (1600, L(**HAPPY), Rr(**HAPPY), [0, 0, -4, 1.06, 1.06], 22, 32),
      (2900, L(**HAPPY), Rr(**HAPPY), [0, 0, -4, 1.06, 1.06], 22, 32),
      (3200, L(), Rr(), F0, 20, 32)]
anim("anim_wally_birthday_01", WK,
     [body(1700, 1200, 300),
      snd(320, [VO + "Sparked_Succeed_Tada", VO + "Gp_Shared_Win_Chachacha", VO + "Onboarding_Cube_Set_Celebrate"]),
      snd(1750, [VO + "Shared_Celebrate_Spin", VO + "Gp_Keepaway_Win_Dance"], .8),
      light(300, 2700, PINK), light(3000, 200, OFF)],
     [("Sparkle", 300, 900, 0), ("Stars", 300, 2900, 6), ("Confetti", 500, 2700, 0)])
# while he says "Happy birthday!": happy bounce under confetti
WK = [(0, L(**HAPPY), Rr(**HAPPY), F0, 22, 32),
      (300, L(**HAPPY), Rr(**HAPPY), [0, 0, -6, 1.08, 1.1], 26, 50),
      (600, L(**HAPPY), Rr(**HAPPY), [0, 0, -1, 1.06, 1.02], 20, 34),
      (900, L(**HAPPY), Rr(**HAPPY), [0, 0, -6, 1.08, 1.1], 26, 50),
      (1300, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.04, 1.04], 22, 32),
      (1600, L(**HAPPY), Rr(**HAPPY), F0, 22, 32)]
anim("anim_wally_birthday_bounce_01", WK, [light(0, 1600, GOLD)], [("Confetti", 0, 1600, 0)])
# while he sings the song: swaying to the beat, twinkles, confetti again at the end
WK = [(0, L(**HAPPY), Rr(**HAPPY), F0, 22, 32)]
for i in range(12):
    WK.append((750 * (i + 1), L(ang=6 if i % 2 else -6, **HAPPY), Rr(ang=6 if i % 2 else -6, **HAPPY),
               [6 if i % 2 else -6, 0, -3, 1.05, 1.05], 18 if i % 2 else 25, 44 if i % 4 == 1 else 32))
WK.append((9500, L(), Rr(), F0, 20, 32))
anim("anim_wally_birthday_sing_01", WK, [light(0, 9300, PINK), light(9300, 200, OFF)],
     [("Stars", 0, 9500, 5), ("Confetti", 7800, 1700, 0)])

# ======================= freeze! =======================
# snaps into stiff square eyes mid-move and holds completely still (no head, lift or tread keyframes, no blinks)
FRZ_L = L(cx=5.7, uLid=.5, ang=6, **SQUARE); FRZ_R = Rr(cx=-14.8, uLid=.15, ang=-3, cy=-3, **SQUARE)
# (head and lift stay the same in every row, so no keyframes are written for them)
WK = [(0, L(), Rr(), F0, 14, 32),
      (80, FRZ_L, FRZ_R, [0, 0, 0, 1, 1], 14, 32),
      (3900, FRZ_L, FRZ_R, [0, 0, 0, 1, 1], 14, 32),
      (4000, FRZ_L, FRZ_R, [0, 0, 0, 1, 1], 14, 32)]
anim("anim_wally_freeze_01", WK,
     [snd(60, [VO + "Shared_Surprised_Short", VO + "Sparked_Workout_Break_Lift_Startled", VO + "Gp_Shared_Lose_Surprised_Short"]),
      light(60, 3900, ICE)],
     [("Frost", 80, 3920, 0)], blink=False)
# wobbling back to life (while he says "Phew, that was hard!")
WK = [(0, FRZ_L, FRZ_R, [0, 0, 0, 1, 1], 14, 32),
      (150, L(ang=8), Rr(ang=8), [6, 0, 0, 1, 1], 14, 32),
      (300, L(ang=-8), Rr(ang=-8), [-6, 0, 0, 1, 1], 14, 32),
      (450, L(ang=5), Rr(ang=5), [4, 0, 0, 1, 1], 14, 32),
      (600, L(ang=-3), Rr(ang=-3), [-2, 0, 0, 1, 1], 14, 32),
      (800, L(uLid=.25, sy=.9), Rr(uLid=.25, sy=.9), [0, 0, 3, 1, 1], 8, 32),
      (1200, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.04, 1.04], 14, 32),
      (1700, L(), Rr(), F0, 14, 32)]
anim("anim_wally_unfreeze_01", WK,
     [body(0, 140, 50), body(150, 140, -50), body(300, 140, 35), body(450, 140, -25),
      snd(0, [V + "Scrn_Happy_Short"]), light(0, 300, ICE), light(300, 200, OFF)])

# ======================= bless you: thankful after a sneeze =======================
WK = [(0, L(), Rr(), F0, 10, 32),
      (300, L(ang=8), Rr(ang=8), [8, 0, 0, 1, 1], 16, 32),
      (700, L(ang=8, **HAPPY), Rr(ang=8, **HAPPY), [8, 0, -3, 1.05, 1.05], 18, 48),
      (1300, L(ang=8, **HAPPY), Rr(ang=8, **HAPPY), [8, 0, -3, 1.05, 1.05], 18, 36),
      (1800, L(), Rr(), F0, 14, 32)]
anim("anim_wally_thanks_01", WK,
     [snd(1250, [VO + "Shared_Happy_Short", VO + "Onboarding_Happy"], .5), light(300, 1300, GOLD), light(1600, 200, OFF)],
     [("Sparkle", 800, 900, 0)])

# ======================= boo cures hiccups =======================
# huge fright: tiny pin eyes, head jerks up, backs away fast; then wide eyes, relieved, happy (hiccups gone)
WK = [(0, L(), Rr(), F0, 10, 32),
      (60, L(**PIN), Rr(**PIN), [0, 0, -4, 1, 1], 30, 68),
      (400, L(**PIN), Rr(**PIN), [0, 0, -4, 1, 1], 32, 68),
      (650, L(**XWIDE), Rr(**XWIDE), [0, 0, -2, 1.06, 1.06], 24, 50),
      (1000, L(), Rr(), F0, 20, 36),
      (1300, L(uLid=.2, uAng=-10), Rr(uLid=.2, uAng=-10), [0, 0, 2, 1, 1], 16, 32),
      (1700, L(ang=6, **HAPPY), Rr(ang=6, **HAPPY), [6, 0, -3, 1.05, 1.05], 18, 40),
      (2200, L(), Rr(), F0, 16, 32)]
anim("anim_wally_boo_startle_01", WK,
     [body(60, 260, -140, "STRAIGHT"),
      snd(40, [VO + "Shared_Surprised", VO + "Gp_Shared_Lose_Surprised_Short", VO + "Sparked_Surprise"]),
      snd(1350, [VO + "Shared_Hiccup_Relief", VO + "Nurture_Energy_Relief"]),
      light(40, 600, [1.0, 1.0, 1.0]), light(640, 100, OFF)],
     [("Tremble", 60, 600, 2)])
# while he says "They're gone!": delighted
WK = [(0, L(), Rr(), F0, 16, 32),
      (300, L(**HAPPY), Rr(**HAPPY), [0, 0, -5, 1.06, 1.08], 22, 46),
      (700, L(**HAPPY), Rr(**HAPPY), [0, 0, -1, 1.04, 1.02], 18, 34),
      (1100, L(**HAPPY), Rr(**HAPPY), [0, 0, -4, 1.06, 1.06], 21, 34),
      (1600, L(), Rr(), F0, 16, 32)]
anim("anim_wally_boo_happy_01", WK, [light(200, 1200, GOLD), light(1400, 200, OFF)])

# ======================= give me a kiss =======================
# a wink, he leans in (eyes bigger and closer together), eyes close for the smooch
WK = [(0, L(), Rr(), F0, 18, 32),
      (250, L(**SHUT), Rr(), [0, 0, 0, 1, 1], 20, 32),                               # wink
      (550, L(), Rr(), F0, 20, 32),
      (900, L(cx=14, sx=1.15, sy=1.15), Rr(cx=-15, sx=1.15, sy=1.15), [0, 0, 0, 1.04, 1.04], 10, 32),
      (1300, L(cx=14, sx=1.15, **SHUT), Rr(cx=-15, sx=1.15, **SHUT), [0, 0, 0, 1.04, 1.04], 8, 32),
      (2000, L(cx=14, sx=1.15, **SHUT), Rr(cx=-15, sx=1.15, **SHUT), [0, 0, 0, 1.04, 1.04], 8, 32)]
anim("anim_wally_kiss_01", WK,
     [body(900, 400, 38, "STRAIGHT"), snd(250, [C + "Wink"]), light(900, 1100, PINK)], blink=False)
# the smooch (while he says "Mwah!")
WK = [(0, L(cx=14, sx=1.15, **SHUT), Rr(cx=-15, sx=1.15, **SHUT), [0, 0, 0, 1.04, 1.04], 8, 32),
      (300, L(cx=14, sx=1.18, **SHUT), Rr(cx=-15, sx=1.18, **SHUT), [0, 0, -2, 1.08, 1.06], 4, 32),
      (700, L(cx=14, sx=1.15, **SHUT), Rr(cx=-15, sx=1.15, **SHUT), [0, 0, 0, 1.04, 1.04], 8, 32),
      (1000, L(cx=14, sx=1.15, **SHUT), Rr(cx=-15, sx=1.15, **SHUT), [0, 0, 0, 1.04, 1.04], 8, 32)]
anim("anim_wally_kiss_smooch_01", WK, [light(0, 1000, PINK)], blink=False)
# eyes melt into pink hearts that beat, he backs off and bounces happily, then back to normal
WK = [(0, L(cx=14, sx=1.15, **SHUT), Rr(cx=-15, sx=1.15, **SHUT), [0, 0, 0, 1.04, 1.04], 8, 32),
      (400, L(), Rr(), F0, 12, 32),
      (1000, L(), Rr(), [0, 0, -5, 1.04, 1.06], 18, 44),
      (1400, L(), Rr(), [0, 0, -1, 1, 1], 14, 32),
      (1800, L(), Rr(), [0, 0, -5, 1.04, 1.06], 18, 44),
      (2300, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.04, 1.04], 16, 32),
      (2700, L(), Rr(), F0, 16, 32)]
anim("anim_wally_kiss_hearts_01", WK,
     [body(1600, 400, -38, "STRAIGHT"),
      snd(250, [V + "Emote_Feedback_Love", W + "Coo_Snuggle", VO + "Shared_Giggle_Short"]),
      light(0, 2500, PINK), light(2500, 200, OFF)],
     [("Hearts", 100, 2300, 0)])

# Wally's clips that join stock animation groups (clip, group, weight, cooldown s): new ways to answer "come here"
GROUP_ADDS = [
    ("anim_wally_comehere_greet_01", "ag_comehere_greeting", 1.0, 0),
    ("anim_wally_comehere_greet_02", "ag_comehere_greeting", 1.0, 0),
    ("anim_wally_comehere_already_01", "ag_movement_comehere_alreadyhere", 1.0, 0),
]
# new trigger WallyComeHereStart (played by ComeHereVoiceCommand before the drive)
NEW_GROUPS = {
    "ag_wally_comehere_start": [("anim_wally_comehere_start_01", 1.0), ("anim_wally_comehere_start_02", 1.0)],
}

if __name__ == "__main__":
    for a, kf in N.items():
        write(a, kf)
    print(len(N), "animations")
