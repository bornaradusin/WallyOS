#!/usr/bin/env python3
"""Wally's third set (original designs).
Voice games: roll a dice, flip a coin, rock paper scissors, high five, count to ten, magic 8-ball, staring contest,
play dead, beatbox, goodnight everyone. On his own: humming while driving (tunes from his songbook), sneeze,
chasing his tail, sneaking, mirror moment, air guitar, hide and seek, low-battery grumble.
Face pictures come from gen_faces.py (image sequences), sounds from wally_sounds.py (Wally_Sounds.bnk)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wally_anim import L, Rr, face_keyframes, head_lift, light, body, sprite, audio, write, _akf, tick, hide_face
from merge_banks import fnv1

def ws(t, short):
    name = "Play__Wally_Sfx__" + short
    return _akf(t, name, fnv1(name.lower()))

F0 = [0, 0, 0, 1, 1]
HAPPY = dict(sx=1.24, lLid=.3, lBend=.36)
WIDE = dict(sx=1.14, sy=1.16)
SHUT = dict(sy=.06)
SQ = dict(uLid=.3, sy=.92)                       # determined squint
COOL = dict(uLid=.34, lLid=.18, sy=.9)           # cool, half-lidded
TIRED = dict(uLid=.46, sy=.84); TIREDR = dict(uLid=.46, sy=.84)
N = {}

def anim(name, WK, extra):
    dur = WK[-1][0]
    N[name] = face_keyframes(WK, dur) + head_lift(WK) + extra

def picture(name, on, off=None):
    """keep his eyes off a full-screen picture while it shows. off=None: the picture runs to the clip's end, so it is
    cleared on the last face frame and his eyes come back there (the next clip starts from them)"""
    kf = N[name]
    if off is None:
        off = max(k["triggerTime_ms"] for k in kf if k.get("Name") == "ProceduralFaceKeyFrame")
        kf.append(sprite(off, "clear_sprite_box"))
    hide_face(kf, on, off)

def leds(t, dur, back, mid, front):
    """backpack lights one by one (Back, Middle, Front); Left/Right follow the front light"""
    on = lambda c: list(c) + [1.0]
    return {"$type": "AnimationTool.BackpackLightsPointData, AnimationTool",
            "Left": on(front), "Front": on(front), "Middle": on(mid), "Back": on(back), "Right": on(front),
            "triggerTime_ms": t, "durationTime_ms": dur, "Name": "BackpackLightsKeyFrame"}

def held(name, seq, dur=2600, head=12, lift=32, sound=None, end="Hold"):
    """speaking animation: a picture held on his face while he says it. He presents it (lift pop and a little head
    bob), then the picture goes away 250 ms before the end and his eyes open from shut, so the next clip has no jump."""
    pop = min(92, lift + 13)
    off = tick(dur - 250)
    WK = [(0, L(**SHUT), Rr(**SHUT), F0, head, lift),
          (150, L(**SHUT), Rr(**SHUT), F0, head + 2, pop),               # reveal: lift pops
          (200, L(**SHUT), Rr(**SHUT), F0, head + 4, pop),
          (400, L(**SHUT), Rr(**SHUT), F0, head + 1, lift),
          (600, L(**SHUT), Rr(**SHUT), F0, head - 2, lift),               # presenting bob
          (1200, L(**SHUT), Rr(**SHUT), F0, head + 1, lift),
          (off, L(**SHUT), Rr(**SHUT), F0, head, lift),
          (dur, L(), Rr(), F0, head, lift)]                               # eyes open as the picture goes
    ex = [sprite(0, seq, end), sprite(off, "clear_sprite_box")]
    if sound: ex.append(ws(0, sound))
    dur_ = WK[-1][0]
    N[name] = hide_face(face_keyframes(WK, dur_, no_blink=[(0, dur_)]), 0, off) + head_lift(WK) + ex   # eyes off the picture

# ======================= voice games =======================
# --- roll a dice: shakes the dice in his lift, throws, the dice tumbles across his face
WK = [(0, L(), Rr(), F0, 0, 32), (250, L(**WIDE), Rr(**WIDE), [0, 0, 6, 1.04, 1.04], -8, 60)]
t = 250
for k in range(8):
    WK.append((t + 110, L(**WIDE), Rr(**WIDE), [0, 0, 6, 1.04, 1.04], -8, 70 if k % 2 == 0 else 56)); t += 110
WK += [(t + 150, L(**SQ), Rr(**SQ), [0, 0, 0, 1, 1], -4, 50),
       (t + 300, L(**WIDE), Rr(**WIDE), [0, 0, -4, 1.06, 1.06], 14, 88),       # throw!
       (t + 600, L(**WIDE), Rr(**WIDE), [0, 0, -4, 1.06, 1.06], 14, 32),
       (2400, L(**WIDE), Rr(**WIDE), [0, 0, 0, 1.04, 1.04], 12, 32)]
anim("anim_wally_dice_roll_01", WK, [ws(250, "Dice_Rattle"), sprite(tick(t + 350), "wally_die_roll", "Clear")]
     + audio([(t + 300, ["Lift_High_Up_Micro_Surprised", "Chirp"])])[0])
picture("anim_wally_dice_roll_01", tick(t + 350))
for n in range(1, 7):
    held("anim_wally_dice_%d" % n, "wally_die_%d" % n, sound="Magic_Reveal")

# --- flip a coin: flicks it up with his lift, follows it up and down with his head
WK = [(0, L(), Rr(), F0, 0, 32), (300, L(**SQ), Rr(**SQ), [0, 0, 4, 1, 1], -4, 45),
      (450, L(**WIDE), Rr(**WIDE), [0, 0, -10, 1.06, 1.06], 30, 92),
      (1000, L(cy=-8, **WIDE), Rr(cy=-8, **WIDE), [0, 0, -12, 1.06, 1.06], 40, 92),
      (1700, L(**WIDE), Rr(**WIDE), [0, 0, 0, 1.04, 1.04], 10, 40),
      (2000, L(**WIDE), Rr(**WIDE), [0, 0, 0, 1.04, 1.04], 12, 32)]
anim("anim_wally_coin_flip_01", WK, [ws(450, "Coin_Ting"), sprite(tick(480), "wally_coin_spin", "Clear")])
picture("anim_wally_coin_flip_01", tick(480), tick(480) + 40 * 33)        # 40 frames
held("anim_wally_coin_heads", "wally_coin_heads", sound="Coin_Ting")
held("anim_wally_coin_tails", "wally_coin_tails", sound="Coin_Ting")

# --- rock paper scissors: three pumps with beeps, then "shoot!"
WK = [(0, L(), Rr(), F0, 10, 32)]
for k in range(3):
    t = k * 590
    WK += [(t + 200, L(**SQ), Rr(**SQ), [0, 0, 0, 1, 1], 14, 70), (t + 450, L(**SQ), Rr(**SQ), [0, 0, 2, 1, 1], 8, 34)]
WK += [(1950, L(**WIDE), Rr(**WIDE), [0, 0, -4, 1.06, 1.06], 16, 80), (2150, L(**WIDE), Rr(**WIDE), [0, 0, -4, 1.06, 1.06], 16, 80)]
anim("anim_wally_rps_01", WK, [ws(150, "Count_Beeps")] + audio([(1950, ["Lift_High_Up_Micro_Surprised", "Chirp"])])[0])
for k in ("rock", "paper", "scissors"):
    held("anim_wally_rps_" + k, "wally_rps_" + k, head=16, lift=80, sound="Magic_Reveal")

# --- high five: lift all the way up, waits with hopeful eyes, celebrates on the slap
EAG = dict(sx=1.2, sy=1.2)
WK = [(0, L(), Rr(), F0, 10, 32), (150, L(**SQ), Rr(**SQ), [0, 0, 3, 1, .98], 6, 36),            # little dip first
      (350, L(**EAG), Rr(**EAG), [0, 0, -6, 1.06, 1.06], 20, 70),                                  # lift goes up...
      (500, L(**EAG), Rr(**EAG), [0, 0, -8, 1.08, 1.08], 26, 92),                                  # ...all the way
      (620, L(**EAG), Rr(**EAG), [0, 0, -8, 1.08, 1.08], 25, 86),                                  # settles
      (750, L(**EAG), Rr(**EAG), [3, 0, -8, 1.08, 1.08], 25, 92), (900, L(**EAG), Rr(**EAG), [0, 0, -8, 1.08, 1.08], 25, 92)]
anim("anim_wally_highfive_request_01", WK, [ws(300, "Giggle"), light(300, 600, [1.0, 0.85, 0.1])]
     + audio([(150, ["Srv_Happy_Short", "Srv_Happy"])])[0])
HOPE = dict(sx=1.22, sy=1.26)
WK = [(0, L(**EAG), Rr(**EAG), [0, 0, -8, 1.08, 1.08], 25, 92)]
for k in range(3):
    t = 400 + k * 1200
    WK += [(t, L(**HOPE), Rr(**HOPE), [6 * (-1) ** k, 0, -8, 1.1, 1.1], 25, 92),
           (t + 250, L(**HOPE), Rr(**HOPE), [6 * (-1) ** k, 0, -8, 1.1, 1.1], 27, 86),               # lift jiggle: c'mon!
           (t + 400, L(**HOPE), Rr(**HOPE), [6 * (-1) ** k, 0, -8, 1.1, 1.1], 25, 92),
           (t + 520, L(**HOPE), Rr(**HOPE), [6 * (-1) ** k, 0, -8, 1.1, 1.1], 27, 87),
           (t + 650, L(**HOPE), Rr(**HOPE), [6 * (-1) ** k, 0, -8, 1.1, 1.1], 25, 92),
           (t + 900, L(**HOPE), Rr(**HOPE), [6 * (-1) ** k, 0, -8, 1.1, 1.1], 25, 92),
           (t + 1000, L(**SHUT), Rr(**SHUT), [0, 0, -8, 1.1, 1.1], 25, 92), (t + 1100, L(**HOPE), Rr(**HOPE), [0, 0, -8, 1.1, 1.1], 25, 92)]
WK += [(4000, L(**HOPE), Rr(**HOPE), [0, 0, -8, 1.1, 1.1], 25, 92)]
anim("anim_wally_highfive_wait_01", WK, [ws(400 + k * 1200 + 230, "PickMe_Chirps") for k in range(3)])
WK = [(0, L(**WIDE), Rr(**WIDE), [0, 0, -8, 1.1, 1.1], 25, 92), (250, L(**HAPPY), Rr(**HAPPY), [0, 0, -8, 1.1, 1.1], 30, 70)]
t = 250
for k in range(3):
    WK += [(t + 250, L(**HAPPY), Rr(**HAPPY), [8, 4, -8, 1.1, 1.1], 30, 92), (t + 500, L(**HAPPY), Rr(**HAPPY), [-8, -4, -6, 1.08, 1.08], 22, 70)]
    t += 500
WK += [(2300, L(), Rr(), F0, 10, 32)]
anim("anim_wally_highfive_yay_01", WK, [ws(0, "Tada"), ws(1100, "Giggle"), light(0, 1900, [1.0, 0.8, 0.1]),
                                        body(250, 250, 50), body(500, 250, -50), body(750, 250, 50), body(1000, 250, -50)])

# --- count to ten: ten little lift bounces and nods while he counts
WK = [(0, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.03, 1.03], 12, 32)]
t = 500
for k in range(10):
    s = 1 if k % 2 == 0 else -1
    WK += [(t + 200, L(**HAPPY), Rr(**HAPPY), [4 * s, 2 * s, -4, 1.05, 1.05], 18, 32 + 3 * (k + 1) + 20), (t + 520, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.03, 1.03], 12, 32 + 3 * (k + 1))]
    t += 520
WK += [(t + 300, L(**WIDE), Rr(**WIDE), F0, 14, 40)]
anim("anim_wally_count_01", WK, [light(500, t - 500, [1.0, 0.8, 0.1])])
PROUD = dict(sx=1.2, sy=1.12, lLid=.25, lBend=.3)
WK = [(0, L(**WIDE), Rr(**WIDE), F0, 14, 40), (300, L(**PROUD), Rr(**PROUD), [0, 0, -8, 1.1, 1.1], 28, 92),
      (550, L(**PROUD), Rr(**PROUD), [0, 0, -7, 1.1, 1.08], 26, 80), (750, L(**PROUD), Rr(**PROUD), [0, 0, -9, 1.12, 1.12], 29, 92),
      (950, L(**PROUD), Rr(**PROUD), [0, 0, -7, 1.1, 1.08], 26, 80), (1150, L(**PROUD), Rr(**PROUD), [0, 0, -9, 1.12, 1.12], 29, 92),
      (1300, L(**PROUD), Rr(**PROUD), [0, 0, -8, 1.1, 1.1], 28, 92), (1800, L(), Rr(), F0, 10, 32)]
anim("anim_wally_tada_01", WK, [ws(250, "Tada"), light(250, 1200, [1.0, 0.75, 0.05])])

# --- magic 8-ball: shakes himself like the ball, eyes squeezed, the ball goes dark, then the answer floats up
WK = [(0, L(), Rr(), F0, 10, 32), (200, L(**SHUT), Rr(**SHUT), [0, 0, 0, 1, 1], 10, 50)]
t = 200
for k in range(10):
    s = 1 if k % 2 == 0 else -1
    WK.append((t + 100, L(**SHUT), Rr(**SHUT), [10 * s, 6 * s, 0, 1, 1], 10 + 5 * s, 50 + 14 * s)); t += 100
WK += [(t + 200, L(**SHUT), Rr(**SHUT), F0, 12, 32), (t + 700, L(**SHUT), Rr(**SHUT), F0, 12, 32)]
anim("anim_wally_8ball_shake_01", WK, [ws(200, "Dice_Rattle"), sprite(tick(t + 200), "wally_8ball_dark", "Hold")])
picture("anim_wally_8ball_shake_01", tick(t + 200))
for k in ("yes", "no", "maybe", "likely", "doubt", "later"):
    held("anim_wally_8ball_" + k, "wally_8ball_" + k, sound="Magic_Reveal")

# --- staring contest: intense stare, eyes start to water and tremble, then a huge dramatic blink
STARE = dict(uLid=.22, sx=1.05, sy=.95)
WK = [(0, L(), Rr(), F0, 18, 32), (500, L(**STARE), Rr(**STARE), [0, 0, -2, 1.04, 1.04], 20, 32), (2800, L(**STARE), Rr(**STARE), [0, 0, -2, 1.04, 1.04], 20, 32)]
t = 2800
for k in range(16):           # trembling
    j = 1.2 if k % 2 == 0 else -1.2
    WK.append((t + 120, L(cx=9.7 + j, **STARE), Rr(cx=-10.8 + j, **STARE), [0, j, -2, 1.04, 1.04], 20, 32)); t += 120
WK += [(t + 100, L(**SHUT), Rr(**SHUT), [0, 0, 4, 1.1, .9], 8, 32),          # BLINK
       (t + 500, L(**SHUT), Rr(**SHUT), [0, 0, 4, 1.1, .9], 6, 32),
       (t + 700, L(**WIDE), Rr(**WIDE), [0, 0, 0, 1.06, 1.06], 14, 32), (t + 1000, L(**WIDE), Rr(**WIDE), [0, 0, 0, 1.06, 1.06], 14, 32)]
anim("anim_wally_stare_01", WK, [ws(t + 80, "Gasp"), body(t + 100, 200, -40, "STRAIGHT")])
DROOP = dict(uLid=.38, uAng=-8, sy=.86); DROOPR = dict(uLid=.38, uAng=-8, sy=.86)
WK = [(0, L(**WIDE), Rr(**WIDE), [0, 0, 0, 1.06, 1.06], 14, 32), (500, L(**DROOP), Rr(**DROOPR), [0, 0, 8, .96, .96], -10, 32),
      (1700, L(**DROOP), Rr(**DROOPR), [0, 0, 8, .96, .96], -12, 32), (2000, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.03, 1.03], 8, 32),
      (2700, L(), Rr(), F0, 8, 32)]
anim("anim_wally_stare_lose_01", WK, [ws(100, "Lose_Wah"), ws(2000, "Giggle"), light(100, 1600, [0.05, 0.15, 0.5]), light(1700, 300, [0, 0, 0])])

# --- play dead: gasp, wobbles, dramatic fall, X eyes, then pops back up with a giggle
WK = [(0, L(), Rr(), F0, 10, 32), (250, L(**WIDE), Rr(**WIDE), [0, 0, -6, 1.1, 1.1], 22, 70)]
for k, t in enumerate((550, 850, 1150, 1450)):
    s = 1 if k % 2 == 0 else -1
    WK.append((t, L(**WIDE), Rr(**WIDE), [12 * s, 6 * s, -4, 1.08, 1.08], 18 - 4 * k, 70 - 6 * k))
WK += [(1700, L(**SHUT), Rr(**SHUT), [0, 0, 10, 1, 1], -22, 32), (4900, L(**SHUT), Rr(**SHUT), [0, 0, 10, 1, 1], -22, 32),
       (5150, L(**WIDE), Rr(**WIDE), [0, 0, -6, 1.1, 1.1], 30, 60), (5600, L(**HAPPY), Rr(**HAPPY), [0, 0, -4, 1.06, 1.06], 20, 40),
       (6600, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.03, 1.03], 12, 32), (7000, L(), Rr(), F0, 10, 32)]
anim("anim_wally_play_dead_01", WK,
     [ws(150, "Gasp"), ws(600, "Dramatic_Fall"), sprite(tick(1750), "wally_x_eyes", "Clear"), body(1650, 180, -70, "STRAIGHT"),
      body(550, 300, 35), body(850, 300, -35), body(1150, 300, 35), ws(4950, "Boing"), ws(5600, "Giggle"),
      light(1700, 3200, [0.3, 0.0, 0.0]), light(4950, 1200, [1.0, 0.8, 0.1])])
picture("anim_wally_play_dead_01", tick(1750), tick(1750) + 90 * 33)    # X eyes: 90 frames

# --- beatbox: head bobs on every beat, lift pumps on the snare, cool half-lidded eyes
BEAT = 600
WK = [(0, L(**COOL), Rr(**COOL), F0, 8, 32)]
for b in range(16):
    t = b * BEAT
    lift = 60 if b % 2 == 1 else 34
    WK += [(t + 150, L(**COOL), Rr(**COOL), [0, 0, 3, 1.02, .98], 2, lift), (t + 450, L(**COOL), Rr(**COOL), [0, 0, -2, 1, 1.02], 14, 34)]
WK += [(16 * BEAT + 300, L(**WIDE), Rr(**WIDE), [0, 0, -6, 1.08, 1.08], 22, 92), (16 * BEAT + 800, L(**HAPPY), Rr(**HAPPY), [0, 0, -4, 1.05, 1.05], 16, 70),
       (16 * BEAT + 1200, L(), Rr(), F0, 10, 32)]
ex = [ws(0, "Beatbox")]
for b in range(16):
    ex.append(light(b * BEAT, 300, [1.0, 0.8, 0.1] if b % 2 else [0.6, 0.3, 0.0]))
anim("anim_wally_beatbox_01", WK, ex)

# --- goodnight everyone: looks around at everyone (head and eyes only), then a sleepy wave
WK = [(0, L(), Rr(), F0, 10, 32), (500, L(cx=18), Rr(cx=2), [0, -20, -2, 1, 1], 20, 32), (1100, L(cx=18), Rr(cx=2), [0, -20, -2, 1, 1], 20, 32),
      (1600, L(cx=-2), Rr(cx=-18), [0, 20, -2, 1, 1], 20, 32), (2200, L(cx=-2), Rr(cx=-18), [0, 20, -2, 1, 1], 20, 32),
      (2600, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.03, 1.03], 16, 32)]
anim("anim_wally_goodnight_look_01", WK, [ws(450, "Dreamy_Hum")])
SLEEPY = dict(uLid=.42, sy=.9, lLid=.2, lBend=.25)
WK = [(0, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.03, 1.03], 16, 32)]
for k, t in enumerate((300, 600, 900, 1200)):
    WK.append((t, L(**SLEEPY), Rr(**SLEEPY), [5 * (-1) ** k, 0, 0, 1, 1], 14, 80 if k % 2 == 0 else 60))
WK += [(1700, L(**SLEEPY), Rr(**SLEEPY), F0, 8, 32), (2400, L(uLid=.5, sy=.7), Rr(uLid=.5, sy=.7), [0, 0, 4, 1, 1], 0, 32), (2800, L(**SLEEPY), Rr(**SLEEPY), F0, 0, 32)]
anim("anim_wally_goodnight_wave_01", WK, [ws(1700, "Yawn"), light(0, 2600, [0.4, 0.25, 0.6])])

# ======================= on his own =======================
# --- humming while he drives around: one tune from his songbook each time
HUMS = {"cancan": ("CanCan", 4250, 300), "mountain_king": ("MountainKing", 5010, 320), "beethoven5": ("Beethoven5", 4530, 560),
        "danny_boy": ("DannyBoy", 5090, 840), "frere_jacques": ("FrereJacques", 6770, 480)}
for key, (snd, length, bob) in HUMS.items():
    dur = length + 700
    WK = [(0, L(), Rr(), F0, 8, 32), (300, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.03, 1.03], 12, 32)]
    t, k = 300, 0
    while t + bob < length:
        s = 1 if k % 2 == 0 else -1
        WK.append((t + bob, L(**HAPPY), Rr(**HAPPY), [5 * s, 3 * s, -2, 1.03, 1.03], 12 + 4 * s, 32)); t += bob; k += 1
    WK += [(length + 300, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.03, 1.03], 10, 32), (dur, L(), Rr(), F0, 8, 32)]
    ex = [ws(200, "Hum_" + snd), light(200, length, [1.0, 0.7, 0.15]), light(length + 200, 300, [0, 0, 0])]
    seg = 1400
    for i, t0 in enumerate(range(300, length - 400, seg)):
        ex.append(body(t0, seg - 300, 35, "STRAIGHT"))                 # rolls along...
        ex.append(body(t0 + seg - 300, 300, 40 if i % 2 == 0 else -40))  # ...with little turns
    anim("anim_wally_hum_%s_01" % key, WK, ex)

# --- sneeze: "ah... ah... CHOO!" with a jolt (head and lift only, safe on the charger), then a sniffle
WK = [(0, L(), Rr(), F0, 8, 32), (450, L(uLid=.3, sy=.85), Rr(uLid=.3, sy=.85), [0, 0, -4, 1.02, 1.04], 24, 32),
      (550, L(uLid=.3, sy=.85), Rr(uLid=.3, sy=.85), [0, 0, -4, 1.02, 1.04], 22, 32),
      (1000, L(uLid=.45, sy=.6), Rr(uLid=.45, sy=.6), [0, 0, -8, 1.04, 1.08], 34, 36),
      (1100, L(**SHUT), Rr(**SHUT), [0, 0, 10, 1.12, .9], -14, 60),                 # CHOO!
      (1300, L(**SHUT), Rr(**SHUT), [0, 0, 8, 1.06, .94], -10, 32),
      (1500, L(**WIDE), Rr(**WIDE), [0, 0, 0, 1.02, 1.02], 4, 32),
      (1650, L(cx=12, **WIDE), Rr(cx=-8, **WIDE), [4, 4, 0, 1.02, 1.02], 4, 32),
      (1800, L(cx=8, **WIDE), Rr(cx=-12, **WIDE), [-4, -4, 0, 1.02, 1.02], 4, 32),
      (2100, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.02, 1.02], 8, 32), (2500, L(), Rr(), F0, 8, 32)]
anim("anim_wally_sneeze_01", WK, [ws(0, "Sneeze"), light(1100, 300, [1, 1, 1]), light(1400, 200, [0, 0, 0])])

# --- chasing his tail: spots his back light, spins after it twice, gets dizzy
BACK = dict(cx=22); BACKR = dict(cx=6)
WK = [(0, L(), Rr(), F0, 0, 32), (400, L(**BACK, **WIDE), Rr(**BACKR, **WIDE), [0, -22, 4, 1.04, 1.04], -6, 32),
      (900, L(**BACK, **WIDE), Rr(**BACKR, **WIDE), [0, -22, 4, 1.04, 1.04], -6, 32),
      (2700, L(**BACK, **SQ), Rr(**BACKR, **SQ), [0, -22, 4, 1, 1], -6, 32), (3000, L(**SHUT), Rr(**SHUT), F0, 0, 32)]
for k in range(8):        # dizzy: the face rolls around
    WK.append((3200 + k * 150, L(**WIDE), Rr(**WIDE), [(-1) ** k * 14, 8 * (-1) ** k, 0, 1.02, 1.02], 4, 32))
WK += [(4700, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.02, 1.02], 8, 32), (5200, L(), Rr(), F0, 8, 32)]
ex = [ws(900, "Dizzy_Whirr"), body(1000, 1600, 270), body(3200, 600, -40), body(3800, 600, 40)]   # a turn and a bit
cols = [[1.0, 0.8, 0.1], [0.15, 0.1, 0.0], [0.15, 0.1, 0.0]]
for i, t in enumerate(range(400, 2900, 150)):           # the light runs around his back, he chases it
    c = cols[-(i % 3):] + cols[:-(i % 3)]
    ex.append(leds(t, 150, *c))
ex.append(light(2900, 300, [0, 0, 0]))
anim("anim_wally_tail_chase_01", WK, ex)

# --- sneaking: slow tiptoe forward, shifty eyes left and right, freezes, sneaks on
SNK = dict(uLid=.32, sy=.88)
WK = [(0, L(), Rr(), F0, 4, 32), (300, L(**SNK), Rr(**SNK), [0, 0, 4, 1, 1], -4, 32)]
t = 300
for k in range(3):
    WK += [(t + 700, L(**SNK), Rr(**SNK), [0, 0, 4, 1, 1], -4, 32),
           (t + 900, L(cx=20, **SNK), Rr(cx=4, **SNK), [0, -16, 4, 1, 1], -4, 32), (t + 1300, L(cx=20, **SNK), Rr(cx=4, **SNK), [0, -16, 4, 1, 1], -4, 32),
           (t + 1500, L(cx=-4, **SNK), Rr(cx=-20, **SNK), [0, 16, 4, 1, 1], -4, 32), (t + 1900, L(cx=-4, **SNK), Rr(cx=-20, **SNK), [0, 16, 4, 1, 1], -4, 32),
           (t + 2000, L(**SNK), Rr(**SNK), [0, 0, 4, 1, 1], -4, 32)]
    t += 2000
WK += [(t + 400, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.02, 1.02], 6, 32), (t + 800, L(), Rr(), F0, 6, 32)]
# tiptoe steps: little head bobs while he creeps; crouched lower when he freezes; a blink and a gulp at each freeze
STEP = []
for k in range(3):
    t0 = 300 + k * 2000
    for j in range(2):
        STEP.append((t0 + 175 + j * 350, -8)); STEP.append((t0 + 350 + j * 350, -6))
    STEP.append((t0 + 800, -9))
WK = sorted(WK + [(t, L(**SNK), Rr(**SNK), [0, 0, 4, 1, 1], h, 32) for t, h in STEP], key=lambda r: r[0])
for k in range(3):     # freezes: a blink
    tf = 300 + k * 2000 + 740
    WK += [(tf, L(**SHUT), Rr(**SHUT), [0, 0, 4, 1, 1], -9, 32), (tf + 60, L(**SNK), Rr(**SNK), [0, 0, 4, 1, 1], -9, 32)]
WK = sorted(WK, key=lambda r: r[0])
WK = [r if r[0] in (0,) or r[0] >= t else (r[0], r[1], r[2], r[3], min(r[4], -6) if r[4] == -4 else r[4], r[5]) for r in WK]
ex = []
for k in range(3):
    t0 = 300 + k * 2000
    ex += [ws(t0, "Tiptoe"), body(t0, 700, 18, "STRAIGHT"), ws(t0 + 760, "Gasp")]
ex += [ws(6300, "Shy_Giggle")]
anim("anim_wally_sneak_01", WK, ex)  # (head bob keys above)

# --- mirror moment: catches his reflection, gasps, admires himself, poses, winks
WK = [(0, L(), Rr(), F0, 8, 32), (250, L(**WIDE), Rr(**WIDE), [0, 0, -4, 1.08, 1.08], 14, 32),
      (900, L(**HAPPY), Rr(**HAPPY), [10, 4, -4, 1.06, 1.06], 16, 32), (1500, L(**HAPPY), Rr(**HAPPY), [10, 4, -4, 1.06, 1.06], 16, 32),
      (1900, L(**HAPPY), Rr(**HAPPY), [-10, -4, -4, 1.06, 1.06], 16, 60), (2600, L(**HAPPY), Rr(**HAPPY), [-10, -4, -4, 1.06, 1.06], 16, 60),
      (2800, L(**HAPPY), Rr(**SHUT), [0, 0, -4, 1.06, 1.06], 18, 40),                 # wink
      (3100, L(**HAPPY), Rr(**HAPPY), [0, 0, -4, 1.06, 1.06], 18, 32), (3900, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.03, 1.03], 12, 32),
      (4300, L(), Rr(), F0, 8, 32)]
anim("anim_wally_mirror_01", WK, [ws(200, "Gasp"), ws(2800, "Giggle"), light(900, 2600, [1.0, 0.45, 0.6]), light(3500, 300, [0, 0, 0])])

# --- air guitar: strums with his lift, head-bangs to the riff, big finish with the lift up high
WK = [(0, L(), Rr(), F0, 8, 40), (200, L(**COOL), Rr(**COOL), [0, 0, 2, 1, 1], 0, 50)]
t = 200
for k in range(18):
    WK.append((t + 180, L(**COOL), Rr(**COOL), [0, 0, 3 if k % 2 else -1, 1.02, .98], 18 if k % 2 else 2, 62 if k % 2 == 0 else 48)); t += 180
WK += [(3500, L(**WIDE), Rr(**WIDE), [0, 0, -8, 1.1, 1.1], 30, 92), (4300, L(**WIDE), Rr(**WIDE), [0, 0, -8, 1.1, 1.1], 30, 92),
       (4700, L(**HAPPY), Rr(**HAPPY), [0, 0, -4, 1.04, 1.04], 12, 40), (5000, L(), Rr(), F0, 8, 32)]
ex = [ws(150, "Air_Guitar"), body(3500, 400, 120), body(3900, 400, -120)]
for k in range(10):
    ex.append(light(200 + k * 330, 165, [1.0, 0.3, 0.0] if k % 2 else [1.0, 0.85, 0.1]))
anim("anim_wally_air_guitar_01", WK, ex)

# --- hide and seek: turns away, rolls off, covers his eyes and counts, peeks, turns back to look for you
WK = [(0, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.03, 1.03], 12, 32), (500, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.03, 1.03], 12, 32),
      (2600, L(**WIDE), Rr(**WIDE), F0, 4, 32),
      (3000, L(**SHUT), Rr(**SHUT), [0, 0, 6, 1, 1], -10, 92),                     # covers his eyes and counts
      ] + [(3000 + 190 + k * 380, L(**SHUT), Rr(**SHUT), [0, 0, 6, 1, 1], -14 if k % 2 == 0 else -10, 92) for k in range(4)] + [
      (4900, L(**SHUT), Rr(**SHUT), [0, 0, 6, 1, 1], -10, 92),
      (5200, L(**WIDE), Rr(**WIDE), [0, 0, 0, 1.06, 1.06], 14, 40),                # ready or not!
      (7000, L(**WIDE), Rr(**WIDE), [0, 0, 0, 1.06, 1.06], 18, 32)]
anim("anim_wally_hide_seek_01", WK, [ws(200, "Giggle"), body(600, 1000, 180), body(1700, 800, 80, "STRAIGHT"),
                                     ws(3100, "Count_Beeps"), body(5600, 1000, -180), light(3000, 1900, [0.2, 0.2, 0.6])])
WK = [(0, L(**WIDE), Rr(**WIDE), [0, 0, 0, 1.06, 1.06], 18, 32), (150, L(**WIDE), Rr(**WIDE), [0, 0, -6, 1.1, 1.1], 20, 40),
      (300, L(**HAPPY), Rr(**HAPPY), [0, 0, -6, 1.1, 1.1], 22, 70),
      (600, L(**HAPPY), Rr(**HAPPY), [0, 0, -4, 1.06, 1.06], 16, 40), (900, L(**HAPPY), Rr(**HAPPY), [0, 0, -6, 1.1, 1.1], 22, 70),
      (1500, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.03, 1.03], 14, 32), (2000, L(), Rr(), F0, 12, 32)]
anim("anim_wally_found_you_01", WK, [ws(0, "Found_You"), ws(900, "Giggle"), light(0, 1600, [1.0, 0.8, 0.1])])
WK = [(0, L(**WIDE), Rr(**WIDE), F0, 14, 32), (500, L(cx=18, **WIDE), Rr(cx=2, **WIDE), [0, -16, 0, 1, 1], 16, 32),
      (1000, L(cx=-2, **WIDE), Rr(cx=-18, **WIDE), [0, 16, 0, 1, 1], 16, 32), (1500, L(**DROOP), Rr(**DROOPR), [0, 0, 6, .98, .98], 0, 55),
      (2200, L(**DROOP), Rr(**DROOPR), [0, 0, 6, .98, .98], 0, 32), (2600, L(), Rr(), F0, 8, 32)]
anim("anim_wally_seek_miss_01", WK, [ws(400, "Hmm_Curious")])

# --- low battery: droopy and tired, grumbles, trudges along slowly
WK = [(0, L(), Rr(), F0, 4, 32), (500, L(**TIRED), Rr(**TIREDR), [0, 0, 8, .97, .97], -10, 32),
      (2200, L(**TIRED), Rr(**TIREDR), [0, 0, 8, .97, .97], -14, 32), (2500, L(**SHUT), Rr(**SHUT), [0, 0, 8, .97, .97], -16, 32),
      (2700, L(**TIRED), Rr(**TIREDR), [0, 0, 8, .97, .97], -12, 32), (4600, L(**TIRED), Rr(**TIREDR), [0, 0, 8, .97, .97], -12, 32),
      (5200, L(uLid=.3), Rr(uLid=.3), F0, 0, 32)]
anim("anim_wally_low_battery_01", WK, [ws(200, "Grumble_Tired"), body(600, 1600, 20, "STRAIGHT"), body(2800, 1600, 14, "STRAIGHT"),
                                        light(200, 2000, [0.5, 0.1, 0.0]), light(2800, 1600, [0.3, 0.05, 0.0])])

for a, kf in N.items():
    write(a, kf)
print(len(N), "animations")
