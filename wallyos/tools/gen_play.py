#!/usr/bin/env python3
"""Wally's snake-game moments and the power off / restart goodbyes (original designs).
Snake: "ooh, a game!" before it starts (ends looking up, so the game shows on his screen), then one of three
endings by score: proud "ta-daa!", content little nod, disappointed droop. Played lift-safe, no wheels (he may be
on the charger).
Power off: sleepy "night-night", eyes close slowly, head and arm settle down. Restart: "be right back!", a quick
squeeze-shut and a wink. Neither clip moves the wheels.
Sounds: Wally_Sounds.bnk (wally_sounds.py) plus Vector SFX already on the robot."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wally_anim import L, Rr, face_keyframes, head_lift, light, write, _akf
from merge_banks import fnv1

def ws(t, short):
    name = "Play__Wally_Sfx__" + short
    return _akf(t, name, fnv1(name.lower()))

F0 = [0, 0, 0, 1, 1]
HAPPY = dict(sx=1.24, lLid=.3, lBend=.36)
PROUD = dict(sx=1.28, sy=.92, lLid=.42, lBend=.45)
WIDE = dict(sx=1.14, sy=1.16)
EAG = dict(sx=1.2, sy=1.2)
DROOP = dict(uLid=.36, uAng=-8, sy=.86); DROOPR = dict(uLid=.36, uAng=-8, sy=.86)
SLEEPY = dict(uLid=.5, sy=.8)
SHUT = dict(sy=.08, uLid=.9)
SQUEEZE = dict(sy=.25, sx=1.3, lLid=.5, lBend=.5)
GREEN = [0.2, 1.0, 0.35]; GOLD = [1.0, 0.8, 0.1]; BLUE = [0.05, 0.15, 0.5]; DIM = [0.25, 0.2, 0.5]; OFF = [0, 0, 0]
N = {}

def anim(name, WK, extra):
    N[name] = face_keyframes(WK, WK[-1][0]) + head_lift(WK) + extra

# ---------- snake ----------
# "ooh, a game!": eyes light up wide, he wiggles his arm like grabbing a controller, then looks up so the screen
# (where the game appears) faces you
WK = [(0, L(), Rr(), F0, 10, 32),
      (150, L(**WIDE), Rr(**WIDE), [0, 0, -3, 1.06, 1.06], 14, 32),
      (450, L(**EAG), Rr(**EAG), [0, 0, -5, 1.1, 1.1], 22, 44),
      (650, L(**HAPPY), Rr(**HAPPY), [0, 0, -4, 1.08, 1.08], 26, 36),
      (850, L(**HAPPY), Rr(**HAPPY), [0, 0, -5, 1.1, 1.1], 30, 44),
      (1050, L(**EAG), Rr(**EAG), [0, 0, -4, 1.08, 1.08], 36, 34),
      (1300, L(**WIDE), Rr(**WIDE), [0, 0, -2, 1.04, 1.04], 40, 32)]
anim("anim_wally_snake_getin_01", WK, [ws(120, "Game_Start"), light(100, 1100, GREEN), light(1200, 100, OFF)])

# great game: proud squint, two happy arm pumps, "ta-daa!"
WK = [(0, L(**WIDE), Rr(**WIDE), F0, 40, 32),
      (250, L(**PROUD), Rr(**PROUD), [0, 0, -5, 1.1, 1.1], 36, 32),
      (500, L(**PROUD), Rr(**PROUD), [0, 0, -6, 1.12, 1.12], 34, 70),
      (750, L(**PROUD), Rr(**PROUD), [0, 0, -4, 1.08, 1.08], 32, 40),
      (1000, L(**PROUD), Rr(**PROUD), [0, 0, -6, 1.12, 1.12], 32, 72),
      (1300, L(**HAPPY), Rr(**HAPPY), [0, 0, -3, 1.06, 1.06], 26, 34),
      (1900, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.04, 1.04], 20, 32),
      (2300, L(), Rr(), F0, 14, 32)]
anim("anim_wally_snake_win_01", WK, [ws(230, "Snake_Win"), light(200, 1500, GOLD), light(1700, 300, OFF)])

# okay game: content little nod, "not bad!"
WK = [(0, L(**WIDE), Rr(**WIDE), F0, 40, 32),
      (300, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.04, 1.04], 34, 32),
      (550, L(**HAPPY), Rr(**HAPPY), [0, 0, 0, 1.04, 1.04], 26, 32),
      (800, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.04, 1.04], 32, 32),
      (1300, L(), Rr(), F0, 18, 32)]
anim("anim_wally_snake_ok_01", WK, [light(250, 800, GREEN), light(1050, 200, OFF)])

# lost quickly: eyes droop, head sinks, "awww", a little sigh and a brave small smile
WK = [(0, L(**WIDE), Rr(**WIDE), F0, 40, 32),
      (300, L(**DROOP), Rr(**DROOPR), [0, 0, 4, .98, .98], 24, 32),
      (800, L(**DROOP), Rr(**DROOPR), [0, 0, 6, .97, .97], 4, 32),
      (1500, L(**DROOP), Rr(**DROOPR), [0, 0, 6, .97, .97], 2, 32),
      (1900, L(uLid=.3), Rr(uLid=.3), [0, 0, 3, 1, 1], 6, 32),
      (2300, L(**HAPPY), Rr(**HAPPY), [0, 0, 0, 1.02, 1.02], 10, 32),
      (2700, L(), Rr(), F0, 10, 32)]
anim("anim_wally_snake_lose_01", WK, [ws(250, "Aww"), light(300, 1300, BLUE), light(1600, 300, OFF)])

# ---------- power off / restart ----------
# "night-night": a sleepy look at you, eyes droop and slowly close, head and arm settle down, lights fade
WK = [(0, L(), Rr(), F0, 10, 32),
      (300, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.04, 1.04], 16, 32),
      (900, L(**SLEEPY), Rr(**SLEEPY), [0, 0, 2, 1, 1], 8, 32),
      (1500, L(uLid=.7, sy=.6), Rr(uLid=.7, sy=.6), [0, 0, 5, .98, .98], 0, 32),
      (2100, L(**SHUT), Rr(**SHUT), [0, 0, 8, .96, .96], -10, 32),
      (2700, L(**SHUT), Rr(**SHUT), [0, 0, 8, .96, .96], -10, 32)]
anim("anim_wally_poweroff_01", WK, [ws(300, "Night_Night"), light(200, 1600, DIM), light(1800, 900, OFF)])

# "be right back!": bright look, a quick squeeze-shut and a wink, then the eyes close
WK = [(0, L(), Rr(), F0, 10, 32),
      (200, L(**EAG), Rr(**EAG), [0, 0, -3, 1.06, 1.06], 18, 40),
      (550, L(**SQUEEZE), Rr(**EAG), [0, 0, -3, 1.06, 1.06], 18, 34),        # wink
      (800, L(**EAG), Rr(**EAG), [0, 0, -3, 1.06, 1.06], 16, 32),
      (1200, L(**SQUEEZE), Rr(**SQUEEZE), [0, 0, 0, 1.04, 1.04], 10, 32),
      (1600, L(**SHUT), Rr(**SHUT), [0, 0, 4, 1, 1], 6, 32),
      (2000, L(**SHUT), Rr(**SHUT), [0, 0, 4, 1, 1], 6, 32)]
anim("anim_wally_restart_01", WK, [ws(180, "Be_Right_Back"), light(150, 1300, GREEN), light(1450, 500, OFF)])

for a, kf in N.items():
    write(a, kf)
print(len(N), "animations")
