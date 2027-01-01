#!/usr/bin/env python3
"""Wally's screen effects (original designs): scares, the big sneeze, upside down, the self-destruct joke, the charge
meter on the charger, the camera viewfinder and the sparkle in his eye.

The effects themselves are drawn by vic-anim on his real face picture (wallyFaceFx.cpp): while one of the clips
below plays, the effect table says what to draw and when. Overlays go through the same scanlines, noise and eye
colour as his eyes. This script is the one place the timings live:
  - writes Wally's own clips (eyes, head, lift, lights, sounds) to wallyos/animations/
  - writes the C++ table animProcess/src/cozmoAnim/animation/wallyFaceFxTable.h
  - VARIANTS: copies of stock clips with an effect and a sound added; fx_variants.py builds them at overlay
    time from the merged stock clips and adds them to the stock animation groups next to the originals.
Sounds come from wally_sounds.py (Wally_Sounds.bnk) and Vector's own sound packs."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wally_anim import L, Rr, body, face_keyframes, head_lift, light, write, _akf
from merge_banks import fnv1

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HEADER = os.path.join(REPO, "animProcess/src/cozmoAnim/animation/wallyFaceFxTable.h")

def ws(t, short, prob=1.0):
    name = "Play__Wally_Sfx__" + short
    k = _akf(t, name, fnv1(name.lower())); k["probability"] = prob
    return k

F0 = [0, 0, 0, 1, 1]
HAPPY = dict(sx=1.24, lLid=.3, lBend=.36)
WIDE = dict(sx=1.14, sy=1.16)
XWIDE = dict(sx=1.22, sy=1.3)
SHUT = dict(sy=.06)
SQ = dict(uLid=.3, sy=.92)
HALF = dict(uLid=.5, sy=.62)
SOFT = dict(uLid=.22, lLid=.12, sy=.92)
SHY = dict(uLid=.28, lLid=.2, lBend=.3, sy=.86)

# effect types (same order as WallyFaceFx::Type in the C++ table)
TYPES = ["Glitch", "Tremble", "Static", "Scatter", "PowerOff", "Black", "Flash", "Warning", "Countdown", "Meter",
         "Viewfinder", "Shutter", "Sparkle", "PowerOn", "Stars", "Effort", "Treasure", "Polaroid", "Bell", "Bars",
         "LetterIn", "LetterRead", "LetterOut", "Hearts", "Confetti", "Sweat", "Frost", "Speed", "SpeedShift", "Blush", "Butterfly", "Plant"]
FX = {}        # clip -> [(type, start_ms, dur_ms, param)]
N = {}

def anim(name, WK, extra, fx=()):
    dur = WK[-1][0]
    N[name] = face_keyframes(WK, dur) + head_lift(WK) + extra
    if fx: FX[name] = list(fx)

def lights_off(t, dur): return light(t, dur, [0, 0, 0])

# ======================= scared: static burst (a real drop / very fast pick-up) =======================
WK = [(0, L(), Rr(), F0, 10, 32), (90, L(**XWIDE), Rr(**XWIDE), [0, 0, -4, 1.08, 1.08], 26, 32),
      (500, L(**XWIDE), Rr(**XWIDE), [0, 0, -4, 1.08, 1.08], 24, 32),
      (800, L(cx=16, **XWIDE), Rr(cx=2, **XWIDE), [0, -10, -2, 1.06, 1.06], 22, 32),
      (1100, L(cx=-2, **XWIDE), Rr(cx=-16, **XWIDE), [0, 10, -2, 1.06, 1.06], 22, 32),
      (1500, L(**WIDE), Rr(**WIDE), [0, 0, 0, 1.04, 1.04], 16, 32)]
anim("anim_wally_fx_static_01", WK, [ws(0, "Static_Crackle"), ws(120, "Gasp"), light(0, 450, [.9, .9, 1.0]), lights_off(450, 100)],
     [("Static", 0, 450, 0), ("Tremble", 0, 1500, 2)])
# still scared, looking around with trembling eyes until things calm down
WK = [(0, L(**WIDE), Rr(**WIDE), [0, 0, 0, 1.04, 1.04], 16, 32),
      (500, L(cx=10, **WIDE), Rr(cx=-2, **WIDE), [0, -6, 0, 1.04, 1.04], 18, 32),
      (1100, L(cx=2, **WIDE), Rr(cx=-10, **WIDE), [0, 6, 0, 1.04, 1.04], 18, 32),
      (1500, L(**WIDE), Rr(**WIDE), [0, 0, 0, 1.04, 1.04], 16, 32)]
anim("anim_wally_fx_scared_loop_01", WK, [], [("Tremble", 0, 1500, 1)])
# relieved sigh once it is calm again
WK = [(0, L(**WIDE), Rr(**WIDE), [0, 0, 0, 1.04, 1.04], 16, 32), (300, L(**SOFT), Rr(**SOFT), [0, 0, 2, 1, 1], 18, 32),
      (900, L(uLid=.4, sy=.8), Rr(uLid=.4, sy=.8), [0, 0, 6, .98, .98], 4, 32), (1300, L(**SHUT), Rr(**SHUT), [0, 0, 6, .98, .98], 2, 32),
      (1450, L(**SOFT), Rr(**SOFT), [0, 0, 2, 1, 1], 8, 32), (1900, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.02, 1.02], 12, 32),
      (2400, L(), Rr(), F0, 10, 32)]
anim("anim_wally_fx_relief_01", WK, [ws(250, "Sigh_Relief")])

# ======================= the big sneeze: his eyes burst into pixels and drift back together =======================
WK = [(0, L(), Rr(), F0, 8, 32), (350, L(uLid=.25, sy=.88), Rr(uLid=.25, sy=.88), [0, 0, -3, 1.02, 1.03], 20, 32),
      (800, L(uLid=.35, sy=.75), Rr(uLid=.35, sy=.75), [0, 0, -6, 1.03, 1.06], 26, 32),
      (1250, L(uLid=.5, sy=.55), Rr(uLid=.5, sy=.55), [0, 0, -10, 1.05, 1.1], 36, 36),
      (1350, L(**SHUT), Rr(**SHUT), [0, 0, 12, 1.14, .88], -18, 58),                       # CHOO! his arm jerks up
      (1500, L(**WIDE), Rr(**WIDE), [0, 0, 6, 1.06, 1.02], -14, 38),
      (1620, L(**WIDE), Rr(**WIDE), [0, 0, 5, 1.05, 1.02], -13, 32),
      (2300, L(**WIDE), Rr(**WIDE), [0, 0, 2, 1.02, 1.02], 0, 32),
      (2450, L(**SHUT), Rr(**SHUT), [0, 0, 2, 1.02, 1.02], 0, 32),                          # blink
      (2600, L(**WIDE), Rr(**WIDE), [0, 0, 0, 1, 1], 2, 32),
      (2900, L(cx=6, **SHY), Rr(cx=-10, **SHY), [0, -12, 8, .98, .98], -4, 32),             # a bit embarrassed
      (3500, L(cx=6, **SHY), Rr(cx=-10, **SHY), [0, -12, 8, .98, .98], -6, 32),
      (3800, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.02, 1.02], 8, 32), (4200, L(), Rr(), F0, 8, 32)]
anim("anim_wally_fx_sneeze_big_01", WK, [ws(0, "Sneeze_Big"), ws(1360, "Scatter_Fizz"), ws(2950, "Shy_Giggle"),
                                         light(1350, 300, [1, 1, 1]), lights_off(1650, 200),
                                         # it throws him back a little, two shakes, and he rolls back (never on the charger)
                                         body(1320, 132, -150, "STRAIGHT"), body(1485, 66, 60), body(1551, 132, -60),
                                         body(1683, 66, 60), body(2310, 330, 60, "STRAIGHT")],
     [("Scatter", 1340, 1000, 0)])

# ======================= held upside down: his eyes slide to the top of the screen =======================
UP = -26
WK = [(0, L(), Rr(), F0, 10, 32), (160, L(**WIDE), Rr(**WIDE), [0, 0, 4, 1.04, 1.04], 14, 32),
      (420, L(sy=.86, sx=1.18), Rr(sy=.86, sx=1.18), [0, 0, UP - 5, 1.06, .96], 20, 32),       # pulled up, a little squashed
      (560, L(**WIDE), Rr(**WIDE), [0, 0, UP + 3, 1.04, 1.06], 20, 32),
      (700, L(**WIDE), Rr(**WIDE), [0, 0, UP, 1.04, 1.04], 18, 32)]
anim("anim_wally_fx_upside_getin_01", WK, [ws(60, "Whoa")])
WK = [(0, L(**WIDE), Rr(**WIDE), [0, 0, UP, 1.04, 1.04], 18, 32)]
for k in range(1, 9):     # dizzy wobble
    WK.append((k * 330, L(**(HAPPY if k in (4, 5) else WIDE)), Rr(**(HAPPY if k in (4, 5) else WIDE)),
               [(-1) ** k * 7, (-1) ** k * 6, UP + (k % 2) * 2, 1.04, 1.04], 18 + (k % 2) * 3, 32))
WK.append((3000, L(**WIDE), Rr(**WIDE), [0, 0, UP, 1.04, 1.04], 18, 32))
anim("anim_wally_fx_upside_loop_01", WK, [ws(1300, "Giggle", .4), ws(2400, "Dizzy_Whirr", .15)])
WK = [(0, L(**WIDE), Rr(**WIDE), [0, 0, UP, 1.04, 1.04], 18, 32),
      (230, L(sy=.8, sx=1.2), Rr(sy=.8, sx=1.2), [0, 0, 9, 1.08, .92], 12, 32),             # they fall back down ...
      (380, L(**WIDE), Rr(**WIDE), [0, 0, -4, 1.02, 1.06], 14, 32),                          # ... bounce ...
      (520, L(**WIDE), Rr(**WIDE), [0, 0, 1, 1.02, 1.02], 14, 32)]
for k, a in enumerate((7, -6, 5, -4, 3, -2)):                                                 # relieved little shake
    WK.append((620 + k * 110, L(**SOFT), Rr(**SOFT), [0, a, 0, 1, 1], 12 + (2 if k % 2 else -2), 32))
WK += [(1500, L(uLid=.4, sy=.8), Rr(uLid=.4, sy=.8), [0, 0, 3, 1, 1], 8, 32), (2100, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.02, 1.02], 12, 32),
       (2500, L(), Rr(), F0, 10, 32)]
anim("anim_wally_fx_upside_getout_01", WK, [ws(170, "Eyes_Plop"), ws(1250, "Sigh_Relief")])

# ======================= self-destruct (a joke) =======================
# warning alarm (1.5 s), then a 10 second countdown with a tick every second. Every number gives him
# a small twitch (head, arm, body; stronger towards zero; the body stays still on the charger)
T0 = 1500
WK = [(0, L(**XWIDE), Rr(**XWIDE), F0, 20, 32), (1500, L(**XWIDE), Rr(**XWIDE), F0, 24, 32)]
ex = [ws(0, "Alarm")]
for k in range(6):
    ex.append(light(k * 250, 125, [1, 0, 0])); ex.append(lights_off(k * 250 + 125, 125))
for k in range(10):
    t = T0 + k * 1000
    ex.append(ws(t, "Tick_High" if k >= 7 else "Tick"))
    ex.append(light(t, 150, [1, 0, 0] if k >= 7 else [1, .6, 0])); ex.append(lights_off(t + 150, 850))
    q = k / 9; side = 1 if k % 2 else -1; v = round(35 + 30 * q)
    if k: WK.append((t, L(**XWIDE), Rr(**XWIDE), F0, 24, 32))
    WK += [(t + 100, L(**XWIDE), Rr(**XWIDE), [2 * side, 2 * side, 2 + 2 * q, 1.03, .96], 19 - 3 * q, 38 + 5 * q),
           (t + 260, L(**XWIDE), Rr(**XWIDE), F0, 25, 32)]
    ex += [body(t, 99, v * side), body(t + 132, 99, -v * side)]
WK.append((T0 + 10000, L(**WIDE), Rr(**WIDE), F0, 24, 32))
anim("anim_wally_fx_selfdestruct_01", WK, ex, [("Warning", 0, T0, 0), ("Countdown", T0, 10000, 10)])
# "It's been real": his own eyes, a bit wistful, looking at you (played while he says it)
WK = [(0, L(**WIDE), Rr(**WIDE), F0, 24, 32), (300, L(**SOFT), Rr(**SOFT), [0, 0, -2, 1.02, 1.02], 26, 32),
      (1300, L(**SOFT), Rr(**SOFT), [-3, 0, -2, 1.02, 1.02], 26, 32), (1900, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.02, 1.02], 24, 32)]
anim("anim_wally_fx_selfdestruct_say_01", WK, [])
# old TV power-off, explosion flash, dark ... then he peeks back with half-open eyes and giggles
B = 700; X = 900; D = 1700; P = 3200
WK = [(0, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.02, 1.02], 24, 32), (B, L(), Rr(), F0, -4, 32), (P, L(), Rr(), F0, -20, 32),
      (P + 1, L(**SHUT), Rr(**SHUT), F0, -20, 32), (P + 500, L(**HALF), Rr(**HALF), [0, 0, 4, 1, 1], -8, 32),
      (P + 900, L(cx=10, **HALF), Rr(cx=-4, **HALF), [0, -8, 4, 1, 1], -2, 32),
      (P + 1300, L(cx=4, **HALF), Rr(cx=-10, **HALF), [0, 8, 4, 1, 1], 0, 32),
      (P + 1600, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.04, 1.04], 10, 32), (P + 2300, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.04, 1.04], 14, 32)]
anim("anim_wally_fx_selfdestruct_boom_01", WK,
     [ws(0, "Power_Down"), ws(X, "Explosion"), ws(P + 1550, "Giggle"), light(0, B, [.6, .6, .6]), lights_off(B, X - B),
      light(X, 250, [1, .8, .4]), light(X + 250, 300, [.4, .2, 0]), lights_off(X + 550, P - X - 550)],
     [("PowerOff", 0, B, 0), ("Black", B, X - B, 0), ("Flash", X, D - X, 0), ("Black", D, P - D, 0)])
# "Just kidding!"
WK = [(0, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.04, 1.04], 14, 32)]
for k in range(1, 6):
    WK.append((k * 260, L(**HAPPY), Rr(**HAPPY), [0, 0, -4 if k % 2 else 0, 1.06 if k % 2 else 1.03, 1.06 if k % 2 else 1.03], 18 if k % 2 else 12, 32))
WK.append((1700, L(), Rr(), F0, 12, 32))
anim("anim_wally_fx_selfdestruct_kidding_01", WK, [])

# ======================= the date and best snake score (BehaviorWallyCard): eyes close before the card, open after it =======================
# eyes only: his head is moved by the behaviour at the same time
def eyes_only(name, WK): N[name] = face_keyframes(WK, WK[-1][0], blink=False)
eyes_only("anim_wally_card_in_01", [(0, L(), Rr(), F0, 10, 32), (99, L(sy=.7), Rr(sy=.7), [0, 0, 1, 1, 1], 10, 32),
                                    (231, L(**SHUT), Rr(**SHUT), [0, 0, 3, 1, 1], 10, 32),
                                    (990, L(**SHUT), Rr(**SHUT), [0, 0, 3, 1, 1], 10, 32)])
eyes_only("anim_wally_card_out_01", [(0, L(**SHUT), Rr(**SHUT), [0, 0, 3, 1, 1], 10, 32), (99, L(**SHUT), Rr(**SHUT), [0, 0, 3, 1, 1], 10, 32),
                                     (297, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.02, 1.02], 10, 32),
                                     (900, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.02, 1.02], 10, 32), (1200, L(), Rr(), F0, 10, 32)])

# ======================= charge meter after he docks (about 10 s, then it fades) =======================
# eyes a bit smaller and higher so the meter fits underneath; he looks down at it while it fills, blinks,
# looks up proud, peeks at it again, a satisfied squint, then it fades out and he is back to normal
MY = -9; LOOK = 2
for n in range(1, 6):
    fill_end = 800 + n * 450
    WK = [(0, L(), Rr(), F0, 10, 32), (500, L(**SOFT), Rr(**SOFT), [0, -8, MY + LOOK, .9, .9], 4, 32)]
    for k in range(1, n + 1):           # the eyes follow each segment as it lights up
        t = 800 + k * 450
        WK.append((t, L(**SOFT), Rr(**SOFT), [0, -8 + 4 * k, MY + LOOK, .9, .9], 4, 32))
    WK += [(fill_end + 300, L(**SHUT), Rr(**SHUT), [0, 0, MY, .9, .9], 6, 32),          # blink
           (fill_end + 450, L(**WIDE), Rr(**WIDE), [0, 0, MY - 2, .92, .92], 12, 32)]
    if n >= 3:   # proud of himself
        WK += [(fill_end + 900, L(**HAPPY), Rr(**HAPPY), [0, 0, MY - 3, .95, .95], 20, 32),
               (fill_end + 1700, L(**HAPPY), Rr(**HAPPY), [0, 0, MY - 3, .95, .95], 16, 32)]
    else:        # phew, charging
        WK += [(fill_end + 900, L(uLid=.35, sy=.82), Rr(uLid=.35, sy=.82), [0, 0, MY, .9, .9], 8, 32),
               (fill_end + 1700, L(**SOFT), Rr(**SOFT), [0, 0, MY, .9, .9], 10, 32)]
    WK += [(6000, L(cx=4, **SOFT), Rr(cx=-4, **SOFT), [0, 6, MY + LOOK, .9, .9], 4, 32),     # another peek at it
           (6700, L(**SHUT), Rr(**SHUT), [0, 6, MY, .9, .9], 6, 32), (6850, L(**SOFT), Rr(**SOFT), [0, 0, MY, .9, .9], 8, 32),
           (7800, L(**HAPPY), Rr(**HAPPY), [0, 0, MY - 2, .92, .92], 12, 32),                 # satisfied squint
           (9000, L(**HAPPY), Rr(**HAPPY), [0, 0, MY - 2, .92, .92], 12, 32),
           (10400, L(), Rr(), F0, 10, 32)]
    ex = [ws(800 + k * 450, "Charge_Chirp_%d" % k) for k in range(1, n + 1)]
    ex.append(ws(fill_end + 950, "Proud_Tada" if n >= 3 else "Sigh_Relief"))
    anim("anim_wally_fx_charge_meter_%d" % n, WK, ex, [("Meter", 0, 10400, n)])


# ======================= polaroid: the photo he just took, beside his eyes =======================
# starts exactly where the stock shutter clip (anim_photo_shutter_01) ends, so the two flow into each other
SH_L = L(); SH_R = Rr()                  # the shutter clip ends on Vector's neutral eyes
PL = dict(cx=-24); PR = dict(cx=-24)       # eyes move left, smaller, to make room
WK = [(0, SH_L, SH_R, F0, 0, 32), (450, L(cx=8, **WIDE), Rr(cx=-8, **WIDE), [0, -30, 0, .8, .8], 4, 32),
      (900, L(cx=14, **WIDE), Rr(cx=-2, **WIDE), [0, -30, 0, .8, .8], 6, 32),                 # looks at the photo
      (1600, L(cx=14, **SOFT), Rr(cx=-2, **SOFT), [0, -30, 0, .8, .8], 6, 32),
      (1800, L(cx=14, **SHUT), Rr(cx=-2, **SHUT), [0, -30, 0, .8, .8], 6, 32), (1950, L(cx=4, **HAPPY), Rr(cx=-10, **HAPPY), [0, -30, -2, .84, .84], 14, 32),
      (2900, L(cx=4, **HAPPY), Rr(cx=-10, **HAPPY), [0, -30, -2, .84, .84], 16, 32),          # proud, at you
      (3400, L(cx=14, **WIDE), Rr(cx=-2, **WIDE), [0, -30, 0, .8, .8], 8, 32),                # one more look
      (4300, L(cx=14, **SOFT), Rr(cx=-2, **SOFT), [0, -30, 0, .8, .8], 8, 32),
      (5000, L(), Rr(), F0, 6, 32)]
anim("anim_wally_fx_polaroid_01", WK, [ws(380, "Photo_Whirr"), ws(2000, "Proud_Tada")], [("Polaroid", 0, 4900, 0)])

# ======================= dancing: jamming moves (one beat each, head and face only) =======================
JAM = [("anim_wally_fx_jam_01", [(0, L(**HAPPY), Rr(**HAPPY), [0, 0, 0, 1.02, 1.02], 10, 32),
                                  (120, L(sy=.8, sx=1.28), Rr(sy=.8, sx=1.28), [0, 0, 5, 1.06, .94], 2, 32),   # squash on the beat
                                  (330, L(**HAPPY), Rr(**HAPPY), [0, 0, 0, 1.02, 1.02], 10, 32)]),
       ("anim_wally_fx_jam_02", [(0, L(**HAPPY), Rr(**HAPPY), [0, 0, 0, 1.02, 1.02], 10, 32),
                                  (150, L(**HAPPY), Rr(**HAPPY), [-9, -6, -2, 1.04, 1.04], 16, 32),          # tilt left
                                  (330, L(**HAPPY), Rr(**HAPPY), [-4, -3, 0, 1.02, 1.02], 10, 32)]),
       ("anim_wally_fx_jam_03", [(0, L(**HAPPY), Rr(**HAPPY), [-4, -3, 0, 1.02, 1.02], 10, 32),
                                  (150, L(**HAPPY), Rr(**HAPPY), [9, 6, -2, 1.04, 1.04], 16, 32),            # tilt right
                                  (330, L(**HAPPY), Rr(**HAPPY), [0, 0, 0, 1.02, 1.02], 10, 32)]),
       ("anim_wally_fx_jam_04", [(0, L(**WIDE), Rr(**WIDE), [0, 0, 0, 1.02, 1.02], 10, 32),
                                  (100, L(**WIDE), Rr(**WIDE), [0, 0, -7, 1.08, 1.1], 20, 32),               # hop up
                                  (230, L(**SQ), Rr(**SQ), [0, 0, 3, 1.04, .96], 4, 32),
                                  (330, L(**HAPPY), Rr(**HAPPY), [0, 0, 0, 1.02, 1.02], 10, 32)])]
# the beat lands on the squash / tilt / hop; dances need exactly one DANCE_BEAT_SYNC event per move
JAM_BEAT = {"anim_wally_fx_jam_01": 120, "anim_wally_fx_jam_02": 150, "anim_wally_fx_jam_03": 150, "anim_wally_fx_jam_04": 100}
for name, WK in JAM:
    anim(name, WK, [{"Name": "EventKeyFrame", "triggerTime_ms": JAM_BEAT[name], "event_id": "DANCE_BEAT_SYNC"}])

# ======================= stargazing: dark at night, a few stars, dreamy, dozes off =======================
WK = [(0, L(), Rr(), F0, 10, 32), (900, L(**SOFT), Rr(**SOFT), [0, 0, -10, .96, .96], 30, 32),      # looks up at them
      (2500, L(cx=12, **SOFT), Rr(cx=-2, **SOFT), [0, -10, -10, .96, .96], 32, 32),
      (4200, L(cx=-2, **SOFT), Rr(cx=-12, **SOFT), [0, 10, -10, .96, .96], 32, 32),
      (5500, L(**SOFT), Rr(**SOFT), [0, 0, -10, .96, .96], 30, 32),
      (6500, L(**HAPPY), Rr(**HAPPY), [0, 0, -8, .96, .96], 26, 32),                                   # dreamy smile
      (8000, L(uLid=.42, sy=.74), Rr(uLid=.42, sy=.74), [0, 0, -8, .95, .95], 18, 32),                 # eyes droop
      (8700, L(uLid=.3, sy=.86), Rr(uLid=.3, sy=.86), [0, 0, -8, .95, .95], 20, 32),                    # tries to stay awake
      (9800, L(uLid=.56, sy=.5), Rr(uLid=.56, sy=.5), [0, 0, -10, .94, .94], 6, 32),
      (11200, L(uLid=.7, sy=.2), Rr(uLid=.7, sy=.2), [0, 0, -12, .94, .94], -6, 32),                     # dozes
      (12000, L(**SHUT), Rr(**SHUT), [0, 0, -12, .94, .94], -10, 32)]
anim("anim_wally_fx_stargaze_01", WK, [ws(700, "Twinkle"), ws(2600, "Dreamy_Hum"), ws(9500, "Yawn")],
     [("Stars", 0, 11600, 6)])

# ======================= morning boot-up: powers on like an old gadget, chirps, stretches =======================
WK = [(0, L(**SHUT), Rr(**SHUT), F0, -10, 32), (900, L(**SHUT), Rr(**SHUT), F0, -8, 32),
      (1100, L(uLid=.45, sy=.6), Rr(uLid=.45, sy=.6), F0, -2, 32), (1500, L(**WIDE), Rr(**WIDE), [0, 0, -2, 1.04, 1.04], 10, 32),
      (1800, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.02, 1.02], 14, 32),
      (2300, L(uLid=.35, sy=.8), Rr(uLid=.35, sy=.8), [0, 0, -6, 1.04, 1.1], 40, 70),               # big stretch
      (3300, L(uLid=.5, sy=.6), Rr(uLid=.5, sy=.6), [0, 0, -8, 1.06, 1.12], 44, 85),
      (3700, L(**SHUT), Rr(**SHUT), [0, 0, 0, 1, 1], 20, 40), (3900, L(**WIDE), Rr(**WIDE), F0, 12, 32),
      (4400, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.02, 1.02], 14, 32), (5000, L(), Rr(), F0, 10, 32)]
anim("anim_wally_fx_morning_01", WK, [ws(1050, "Boot_Chirp"), ws(2250, "Stretch_Effort"), ws(3300, "Yawn"), ws(4300, "Happy_Tune"),
                                      light(1000, 500, [.2, .2, .2]), light(1500, 400, [1, .8, .1]), lights_off(1900, 100)],
     [("Black", 0, 120, 0), ("PowerOn", 120, 1300, 0)])

# ======================= effort meter: lifting his cube (lift and head stay where they are) =======================
WK = [(0, L(**SQ), Rr(**SQ), F0, None, None)]
for k in range(1, 9):     # squeezing with effort, shaking
    WK.append((k * 180, L(uLid=.4, lLid=.25, sy=.7), Rr(uLid=.4, lLid=.25, sy=.7), [0, (-1) ** k * 2, 0, 1.02, .98], None, None))
WK += [(1700, L(**WIDE), Rr(**WIDE), [0, 0, -2, 1.04, 1.04], None, None),                    # made it!
       (2300, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.04, 1.04], None, None), (2800, L(), Rr(), F0, None, None)]
N["anim_wally_fx_effort_01"] = face_keyframes([(t, l, r, f, 0, 32) for t, l, r, f, _, _ in WK], 2800) + \
    [ws(0, "Stretch_Effort"), ws(1650, "Sigh_Relief"), ws(2250, "Shy_Giggle")]
FX["anim_wally_fx_effort_01"] = [("Effort", 0, 2600, 0)]

# ======================= treasure counter after a treasure hunt =======================
WK = [(0, L(), Rr(), F0, 8, 32), (300, L(cx=4, **SOFT), Rr(cx=-4, **SOFT), [0, 0, -8, .9, .9], 4, 32),     # looks at the count
      (700, L(**WIDE), Rr(**WIDE), [0, 0, -10, .92, .92], 6, 32),
      (1000, L(**HAPPY), Rr(**HAPPY), [0, 0, -10, .94, .94], 16, 32), (2200, L(**HAPPY), Rr(**HAPPY), [0, 0, -10, .94, .94], 14, 32),
      (2700, L(), Rr(), F0, 8, 32)]
anim("anim_wally_fx_treasure_count_01", WK, [ws(700, "Charge_Chirp_5"), ws(1000, "Proud_Tada")], [("Treasure", 0, 2600, 0)])

# ======================= reminder bell (wire-pod plays trigger WallyReminderBell before a reminder) =======================
# 01: the bell rings above him: a startled little hop, eyes shoot up to it and follow its swing, two quick blinks,
#     then he bounces excitedly and turns to you with a big happy squint ("it's time!")
WK = [(0, L(), Rr(), F0, 10, 32),
      (90, L(uLid=.18, sy=.9), Rr(uLid=.18, sy=.9), [0, 0, 3, 1.02, .97], 6, 32),                   # tiny anticipation dip
      (220, L(**XWIDE), Rr(**XWIDE), [0, 0, -14, 1.08, 1.12], 30, 50),                             # startled: up at the bell
      (420, L(cx=12, **WIDE), Rr(cx=-2, **WIDE), [-4, 8, -14, 1.06, 1.06], 32, 48),                # follows the swing
      (640, L(cx=-2, **WIDE), Rr(cx=-14, **WIDE), [4, -8, -14, 1.06, 1.06], 32, 46),
      (760, L(cx=-2, **SHUT), Rr(cx=-14, **SHUT), [4, -8, -12, 1.06, 1.06], 31, 44),               # blink
      (860, L(cx=10, **WIDE), Rr(cx=-4, **WIDE), [-3, 6, -14, 1.06, 1.06], 32, 44),
      (1060, L(**WIDE), Rr(**WIDE), [0, 0, -10, 1.06, 1.06], 26, 40),
      (1220, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.1, 1.04], 12, 60),                              # bounce 1, at you
      (1360, L(**HAPPY), Rr(**HAPPY), [0, 0, 4, 1.04, .96], 6, 36),
      (1500, L(**HAPPY), Rr(**HAPPY), [-5, 0, -2, 1.1, 1.06], 14, 62),                             # bounce 2, tilt
      (1640, L(**HAPPY), Rr(**HAPPY), [-3, 0, 3, 1.04, .98], 8, 36),
      (1780, L(**HAPPY), Rr(**HAPPY), [5, 0, -2, 1.1, 1.06], 14, 58),                              # bounce 3, other tilt
      (1950, L(**WIDE), Rr(**WIDE), [0, 0, 0, 1.04, 1.04], 12, 40),
      (2080, L(**SHUT), Rr(**SHUT), [0, 0, 0, 1.04, 1.04], 12, 36),                                # blink
      (2200, L(**WIDE), Rr(**WIDE), [0, 0, -2, 1.04, 1.04], 14, 34),                               # eager: listen!
      (2600, L(), Rr(), F0, 12, 32)]                                                                # back to neutral
anim("anim_wally_fx_reminder_01", WK, [ws(100, "Bell_Ring"), ws(200, "Gasp", .6), ws(1200, "PickMe_Chirps"),
                                      light(100, 300, [1, .85, .2]), light(1200, 250, [1, .85, .2]),
                                      light(1500, 250, [1, .85, .2]), light(1780, 250, [1, .85, .2]), lights_off(2050, 100)],
     [("Bell", 0, 2400, 0)])
# 02: he was a bit dreamy; the bell makes him jump, he looks up, does a double take, then perks up proudly
WK = [(0, L(), Rr(), F0, 10, 32),
      (150, L(**XWIDE), Rr(**XWIDE), [0, 0, -4, 1.1, 1.14], 18, 55),                               # jump!
      (330, L(**WIDE), Rr(**WIDE), [0, 0, -16, 1.06, 1.08], 34, 45),                               # up at the bell
      (600, L(**WIDE), Rr(**WIDE), [0, 0, -16, 1.06, 1.08], 34, 42),
      (720, L(**SHUT), Rr(**SHUT), [0, 0, -14, 1.06, 1.06], 32, 40),                               # blink
      (820, L(**WIDE), Rr(**WIDE), [0, 0, -4, 1.04, 1.04], 16, 38),                                # at you...
      (980, L(**WIDE), Rr(**WIDE), [0, 0, -16, 1.08, 1.1], 34, 40),                                # double take!
      (1250, L(cx=4, **HAPPY), Rr(cx=-4, **HAPPY), [0, 0, -8, 1.1, 1.06], 22, 64),                 # delighted, lift up
      (1500, L(**HAPPY), Rr(**HAPPY), [-6, 0, -2, 1.08, 1.04], 12, 48),
      (1700, L(**HAPPY), Rr(**HAPPY), [6, 0, -2, 1.08, 1.04], 12, 56),                             # happy wiggle
      (1900, L(**HAPPY), Rr(**HAPPY), [0, 0, 0, 1.06, 1.02], 12, 40),
      (2050, L(**SHUT), Rr(**SHUT), [0, 0, 0, 1.04, 1.04], 12, 36),
      (2180, L(**WIDE), Rr(**WIDE), [0, 0, -2, 1.04, 1.04], 14, 34),
      (2600, L(), Rr(), F0, 12, 32)]
anim("anim_wally_fx_reminder_02", WK, [ws(60, "Bell_Ring"), ws(150, "Gasp"), ws(1250, "Tada", .8),
                                      light(60, 300, [1, .85, .2]), light(1250, 450, [1, .85, .2]), lights_off(1900, 100)],
     [("Bell", 0, 2400, 0)])

# ======================= sparkle in his eye during his proud moments (clips from gen_cute2 / gen_wally3)
for clip, t in (("anim_wally_proud_01", 700), ("anim_wally_proud_02", 750), ("anim_wally_tada_01", 450),
                ("anim_wally_highfive_yay_01", 300), ("anim_wally_highfive_yay_02", 320)):
    FX[clip] = [("Sparkle", t, 900, 0)]

# ======================= variants of stock clips (built by fx_variants.py) =======================
# (new clip, stock clip, animation group, weight, cooldown s, [(t, sound)], fx)
VARIANTS = [
    # scared glitch: picked up, grabbed/stopped while driving, a sudden loud sound (off and on the charger)
    ("anim_wally_fx_glitch_pickup_01", "anim_rtpickup_reaction_01", "ag_rtpickup_reaction", 1.0, 240,
     [(60, "Glitch_Zap")], [("Glitch", 66, 300, 0), ("Tremble", 366, 560, 2)]),
    ("anim_wally_fx_glitch_stop_01", "anim_reacttocliff_stop_01", "ag_reacttostop", 1.0, 240,
     [(100, "Glitch_Zap")], [("Glitch", 100, 300, 0), ("Tremble", 400, 700, 2)]),
    ("anim_wally_fx_glitch_sound_01", "anim_rtsound_offcharger_observe_front_01", "ag_rtsound_offcharger_observe_front", 0.5, 600,
     [(60, "Glitch_Zap")], [("Glitch", 66, 300, 0), ("Tremble", 366, 600, 2)]),
    ("anim_wally_fx_glitch_sound_02", "anim_rtsound_offcharger_observe_ambient_01", "ag_rtsound_offcharger_observe_ambient", 0.5, 600,
     [(80, "Glitch_Zap")], [("Glitch", 90, 300, 0), ("Tremble", 390, 600, 2)]),
    ("anim_wally_fx_glitch_sound_03", "anim_rtsound_oncharger_observe_front_01", "ag_rtsound_oncharger_observe_front", 0.5, 600,
     [(60, "Glitch_Zap")], [("Glitch", 66, 300, 0), ("Tremble", 366, 600, 2)]),
    # sparkle: being petted, a known face after a long time
    ("anim_wally_fx_sparkle_pet_01", "anim_petting_lvl2_01", "ag_petting_lvl2", 1.0, 600,
     [(520, "Twinkle")], [("Sparkle", 500, 900, 0)]),
    ("anim_wally_fx_sparkle_pet_02", "anim_petting_blissloop_01", "ag_petting_blissloop", 0.5, 600,
     [(1120, "Twinkle")], [("Sparkle", 1100, 900, 0)]),
    ("anim_wally_fx_sparkle_home_01", "anim_greeting_imhome_01", "ag_greeting_imhome", 1.0, 900,
     [(1750, "Twinkle")], [("Sparkle", 1730, 900, 0)]),
]
for v in VARIANTS:
    FX[v[0]] = v[6]

# ======================= messages and announcements from wire-pod (BehaviorWallyNotify) =======================
# Eyes only (no head, lift or treads), timings from the approved design (wallyos-previews/ha-message):
# message = option C "eyes become the letter" with the "hm-hm" sound, announcement = "hop" with the chime.
def eyes_only(name, WK, extra, fx=()):
    dur = WK[-1][0]
    N[name] = face_keyframes(WK, dur, blink=False) + extra
    if fx: FX[name] = list(fx)

UP = [0, 0, -11, 1, 46 / 52]                       # glance up: 11 px up, eyes a little flatter
def up_blink(f, k): return [f[0], f[1], f[2], f[3], f[4] * k]
# hm-hm: glance up and blink, back to neutral (1.2 s); then he says he got a message (BehaviorWallyNotify)
WK = [(0, L(), Rr(), F0, 0, 0), (150, L(), Rr(), F0, 0, 0), (500, L(), Rr(), UP, 0, 0), (620, L(), Rr(), UP, 0, 0),
      (720, L(), Rr(), up_blink(UP, .1), 0, 0), (820, L(), Rr(), UP, 0, 0), (1100, L(), Rr(), F0, 0, 0),
      (1200, L(), Rr(), F0, 0, 0)]
eyes_only("anim_wally_notify_hmhm_01", WK, [ws(150, "Notify_HmHm")])
# letter in: vic-anim turns his eyes into the letter and opens it (0-1500 ms)
WK = [(0, L(), Rr(), F0, 0, 0), (1500, L(), Rr(), F0, 0, 0)]
eyes_only("anim_wally_fx_letter_in_01", WK, [], [("LetterIn", 0, 1500, 0)])
# reading: 1 s, looped by the behaviour for as long as the text needs (the face underneath is covered)
WK = [(0, L(), Rr(), F0, 0, 0), (1000, L(), Rr(), F0, 0, 0)]
eyes_only("anim_wally_fx_letter_read_01", WK, [], [("LetterRead", 0, 1000, 0)])
# letter out: back to two eyes (0-800 ms, vic-anim), blink, happy squint, neutral
WK = [(0, L(), Rr(), F0, 0, 0), (800, L(), Rr(), F0, 0, 0), (900, L(), Rr(), up_blink(F0, .1), 0, 0),
      (1000, L(), Rr(), F0, 0, 0), (1300, L(**HAPPY), Rr(**HAPPY), F0, 0, 0), (1600, L(), Rr(), F0, 0, 0),
      (2000, L(), Rr(), F0, 0, 0)]
eyes_only("anim_wally_fx_letter_out_01", WK, [], [("LetterOut", 0, 800, 0)])
# announcement: chime, squash, hop, land, glance left and right, smile (1.4 s), then he talks
WK = [(0, L(), Rr(), F0, 0, 0), (200, L(), Rr(), [0, 0, 6, 48 / 44, 40 / 52], 0, 0),
      (450, L(), Rr(), [0, 0, -14, 42 / 44, 56 / 52], 0, 0), (650, L(), Rr(), F0, 0, 0),
      (750, L(), Rr(), [0, -14, 0, 1, 1], 0, 0), (850, L(), Rr(), F0, 0, 0), (950, L(), Rr(), [0, 14, 0, 1, 1], 0, 0),
      (1050, L(), Rr(), F0, 0, 0), (1225, L(**HAPPY), Rr(**HAPPY), F0, 0, 0), (1400, L(), Rr(), F0, 0, 0)]
eyes_only("anim_wally_announce_hop_01", WK, [ws(0, "Notify_Chime")])
# while he talks: a gentle eye bob, looped until he has finished
BOB = [0, 0, -2.5, 1, 49 / 52]
WK = [(0, L(), Rr(), F0, 0, 0), (125, L(), Rr(), BOB, 0, 0), (250, L(), Rr(), F0, 0, 0), (375, L(), Rr(), BOB, 0, 0),
      (500, L(), Rr(), F0, 0, 0)]
eyes_only("anim_wally_announce_talk_01", WK, [])

# Wally's own clips that join a stock animation group: (clip, group, weight, cooldown s)
GROUP_ADDS = [
    ("anim_wally_fx_effort_01", "ag_pickupcube_success", 1.0, 300),
    # Anki clips that ship in the assets but no group ever plays (checked: tracks, length, no wheels where he
    # may be on the charger), as extra, lighter-weighted variants next to the stock ones
    ("anim_timersup_getin_01",               "ag_timer_big_beep",               0.5, 0),  # timer done: 2nd beep
    ("anim_gotosleep_sleeping_03",           "ag_gotosleep_sleeping",           0.4, 0),
    ("anim_gotosleep_sleeping_04",           "ag_gotosleep_sleeping",           0.4, 0),
    ("anim_keepalive_eyesonly_loop_04",      "ag_keepalive_eyesonly_loop_01",   0.5, 0),
    ("anim_keepaway_pounce_05",              "ag_keepaway_pounce",              0.5, 0),
    ("anim_lowlightcharger_search_getin_02", "ag_lowlightcharger_search_getin", 0.7, 0),
    ("anim_petting_bliss_getout_02",         "ag_petting_bliss_getout",         0.5, 0),
    ("anim_eyecolorreact_switch_02",         "ag_eyecolorreact_switch",         0.5, 0),
    ("anim_chargerdocking_severergetout_02", "ag_chargerdocking_severegetout",  0.5, 0),
]
# new animation groups for Wally's own triggers: group -> [(clip, weight)]
NEW_GROUPS = {
    "ag_wally_reminder_bell": [("anim_wally_fx_reminder_01", 1.0), ("anim_wally_fx_reminder_02", 1.0)],
}
# camera: stock photo clips (focus = viewfinder with the blinking red dot, shutter = the shutter closing)
FX["anim_photo_focus_01"] = [("Viewfinder", 0, 3597, 0)]
FX["anim_photo_shutter_01"] = [("Viewfinder", 0, 390, 0), ("Shutter", 390, 380, 0)]

# WallyOS 1.3.5 set (gen_friends.py): its effects and group entries join the same table and lists
import gen_friends as _friends
FX.update(_friends.FX)
# formula one (gen_f1.py): the speed screen behind his eyes, bursting on every gear shift
import gen_f1 as _f1
FX.update(_f1.FX)
# the fart and the ta-da (gen_fart.py): blushing cheeks
import gen_fart as _fart
FX.update(_fart.FX)
# the butterfly on his nose (gen_butterfly.py)
import gen_butterfly as _butterfly
FX.update(_butterfly.FX)
# the plant sign (gen_plant.py)
import gen_plant as _plant
FX.update(_plant.FX)
# the 1.4.8 set (gen_simon.py): okay, the tune-up and Simon says
import gen_simon as _simon
FX.update(_simon.FX)
GROUP_ADDS += _friends.GROUP_ADDS
NEW_GROUPS.update(_friends.NEW_GROUPS)

def write_header():
    lines = ["// Generated by wallyos/tools/gen_fx.py - do not edit by hand.",
             "// WallyOS face effects: clip name -> effects (type, start ms, duration ms, parameter)",
             "#pragma once", "", "// clang-format off",
             "#define WALLY_FACE_FX_TABLE \\"]
    rows = []
    for clip in sorted(FX):
        items = ", ".join("{Type::%s, %d, %d, %d}" % (t, s, d, p) for t, s, d, p in FX[clip])
        rows.append('  {"%s", {%s}}' % (clip, items))
    lines.append(", \\\n".join(rows))
    lines.append("// clang-format on")
    open(HEADER, "w").write("\n".join(lines) + "\n")
    print("wrote", HEADER, len(FX), "clips")

if __name__ == "__main__":
    for a, kf in N.items():
        write(a, kf, sounds=not a.startswith(("anim_wally_fx_letter_", "anim_wally_announce_", "anim_wally_notify_", "anim_wally_card_")))
    write_header()
    print(len(N), "animations")
