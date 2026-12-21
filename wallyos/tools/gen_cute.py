#!/usr/bin/env python3
"""Wally's cute idle animations (original designs): curious peek, hiccups, stretch & yawn, peekaboo.
Sounds: Wally's own (Wally_Sounds.bnk, from wally_sounds.py) plus Vector SFX already on the robot."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wally_anim import L, Rr, face_keyframes, head_lift, light, body, audio, write, _akf, events
from merge_banks import fnv1

def wsound(t, short):
    name = "Play__Wally_Sfx__" + short
    return _akf(t, name, fnv1(name.lower()))

# sanity: our hash is the one Wwise uses for Vector's own events
n, i = sorted(events().items())[0]
assert fnv1(n.lower()) == i, (n, i, fnv1(n.lower()))

N = {}
WIDE   = dict(sx=1.14, sy=1.16)
HAPPY  = dict(sx=1.24, lLid=.3, lBend=.36)
SHUT   = dict(sy=.06)
SQUEEZE= dict(sy=.22, uLid=.25, lLid=.25)
SLEEPY = dict(uLid=.5, sy=.85)
PUZZLE_L = dict(uLid=.15, uAng=-8); PUZZLE_R = dict(uLid=.15, uAng=8)
RELIEF = dict(uLid=.35, lLid=.15, lBend=.2)
F0 = [0,0,0,1,1]

# ---------- curious peek (exploring) ----------
WK=[(0,L(),Rr(),F0,0,32),
    (400,L(**WIDE),Rr(**WIDE),[0,0,-4,1.05,1.05],12,32),            # perks up, leans in
    (700,L(**WIDE),Rr(**WIDE),[0,0,-6,1.08,1.08],15,32),
    (1300,L(cx=18,**WIDE),Rr(cx=-2,**WIDE),[0,-14,-6,1.08,1.08],15,32),   # peeks one way
    (1900,L(cx=18,**WIDE),Rr(cx=-2,**WIDE),[0,-14,-6,1.08,1.08],15,32),
    (2300,L(cx=2,**WIDE),Rr(cx=-18,**WIDE),[0,14,-6,1.08,1.08],15,32),    # and the other
    (2900,L(cx=2,**WIDE),Rr(cx=-18,**WIDE),[0,14,-6,1.08,1.08],15,32),
    (3300,L(**WIDE),Rr(**WIDE),[0,0,-6,1.08,1.08],12,32),
    (3420,L(**SHUT),Rr(**SHUT),[0,0,-6,1.08,1.08],12,32),               # blink
    (3540,L(**HAPPY),Rr(**HAPPY),[0,0,-4,1.04,1.04],8,32),              # "oh, nothing", happy
    (4100,L(**HAPPY),Rr(**HAPPY),[0,0,-2,1.02,1.02],4,32),
    (4600,L(),Rr(),F0,0,32)]
kf=face_keyframes(WK,4600)+head_lift(WK)
kf+=[body(400,300,25,"STRAIGHT"), body(1300,300,50), body(2300,600,-50), body(3300,300,50), body(4100,300,-25,"STRAIGHT")]
kf+=[wsound(450,"Hmm_Curious")]
kf+=audio([(3540,["Chirp","Positive","Reaction_Level01"])])[0]
N["anim_wally_peek_01"]=kf

# ---------- hiccups (idle) ----------
WK=[(0,L(),Rr(),F0,0,32),(500,L(**PUZZLE_L),Rr(**PUZZLE_R),F0,0,32)]
for k,H in enumerate((1000,2100,3000)):
    tilt=4 if k%2 else -4
    WK+=[(H,L(**PUZZLE_L),Rr(**PUZZLE_R),[0,0,0,1,1],0,32),
         (H+70,L(cy=-8,sy=1.22,sx=1.05),Rr(cy=-8,sy=1.22,sx=1.05),[0,0,-7,1.04,1.1],8,48),   # hic!
         (H+260,L(**PUZZLE_L),Rr(**PUZZLE_R),[tilt,0,0,1,1],0,32),
         (H+700,L(**PUZZLE_L),Rr(**PUZZLE_R),[tilt,0,0,1,1],0,32)]
WK+=[(3800,L(**PUZZLE_L),Rr(**PUZZLE_R),F0,2,32),
     (4200,L(**RELIEF),Rr(**RELIEF),[0,0,3,1,.98],-6,32),                  # phew
     (5000,L(**RELIEF),Rr(**RELIEF),[0,0,3,1,.98],-4,32),
     (5600,L(),Rr(),F0,0,32)]
kf=face_keyframes(WK,5600)+head_lift(WK)
for H in (1000,2100,3000):
    kf+=[wsound(H,"Hiccup"), light(H,180,[0.5,0.9,1.0])]
kf+=[wsound(4150,"Sigh_Relief"), light(3200,100,[0,0,0])]
N["anim_wally_hiccups_01"]=kf

# ---------- stretch & yawn (idle, no wheels) ----------
WK=[(0,L(),Rr(),F0,0,32),
    (300,L(**SQUEEZE),Rr(**SQUEEZE),[0,0,-4,1.02,.96],20,60),
    (1100,L(**SQUEEZE),Rr(**SQUEEZE),[0,0,-10,1.06,.9],42,92),          # big stretch, arm all the way up
    (1450,L(**SQUEEZE),Rr(**SQUEEZE),[0,0,-10,1.06,.9],39,90),          # little shiver
    (1750,L(**SQUEEZE),Rr(**SQUEEZE),[0,0,-10,1.06,.9],42,92),
    (2200,L(sy=.6,uLid=.4),Rr(sy=.6,uLid=.4),[0,0,-4,1,1],12,32),        # relax
    (2600,L(sy=.15,uLid=.3),Rr(sy=.15,uLid=.3),[0,0,-8,.96,1.14],26,32), # yawn
    (3300,L(sy=.15,uLid=.3),Rr(sy=.15,uLid=.3),[0,0,-8,.96,1.14],28,32),
    (3900,L(**SLEEPY),Rr(**SLEEPY),[0,0,2,1,1],4,32),                    # sleepy
    (4300,L(**SHUT),Rr(**SHUT),[0,0,3,1,1],2,32),                        # slow blink
    (4800,L(**SLEEPY),Rr(**SLEEPY),[0,0,2,1,1],3,32),
    (5300,L(**SHUT),Rr(**SHUT),[0,0,2,1,1],2,32),
    (5550,L(uLid=.3),Rr(uLid=.3),[0,0,0,1,1],0,32),
    (6800,L(),Rr(),F0,0,32)]
kf=face_keyframes(WK,6800)+head_lift(WK)
kf+=[wsound(300,"Stretch_Effort"), wsound(2300,"Yawn"), light(2300,1200,[0.25,0.15,0.5]), light(3500,600,[0,0,0])]
N["anim_wally_yawn_01"]=kf

# ---------- peekaboo (social, after turning to a face) ----------
WK=[(0,L(),Rr(),F0,10,32)]
for k,(hide,pop) in enumerate(((400,1300),(2300,3200))):
    WK+=[(hide,L(**SHUT),Rr(**SHUT),[0,0,4,1,1],-2,78),                 # arm up in front, eyes shut
         (pop-120,L(**SHUT),Rr(**SHUT),[0,0,4,1,1],-4,78),
         (pop,L(sx=1.18,sy=1.26),Rr(sx=1.18,sy=1.26),[0,0,-6,1.1,1.1],16+2*k,32),   # boo!
         (pop+400,L(**HAPPY),Rr(**HAPPY),[0,0,-4,1.06,1.06],13+2*k,32)]
WK+=[(4000,L(**HAPPY),Rr(**HAPPY),[0,0,-2,1.06,1.06],10,32),             # giggly bounce
     (4300,L(**HAPPY),Rr(**HAPPY),[0,0,-4,1.06,1.06],16,32),
     (4600,L(**HAPPY),Rr(**HAPPY),[0,0,-2,1.06,1.06],11,32),
     (5200,L(),Rr(),F0,10,32)]
kf=face_keyframes(WK,5200)+head_lift(WK)
for pop in (1300,3200):
    kf+=[wsound(pop,"Peekaboo_Pop"), light(pop,500,[1.0,0.85,0.1])]
kf.append(light(3700,500,[0,0,0]))
a,used=audio([(400,["Lift_High_Up_Micro_Curious","Lift_High_Up_Short_Surprised"]),(2300,["Lift_High_Up_Micro_Curious","Lift_High_Up_Short_Surprised"]),(3650,["Giggle","Laugh","Chirp"])])
kf+=a; print("peekaboo vector sfx:",used)
N["anim_wally_peekaboo_01"]=kf

for anim,kf in N.items(): write(anim,kf)
