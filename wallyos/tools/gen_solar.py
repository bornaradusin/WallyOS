#!/usr/bin/env python3
"""anim_wally_solar_01: on the charger in daytime, Wally looks up, squints happily, his screen shows his
solar charge panel (the boot screen's sun and charge meter, frames from gen_boot.py) while his backpack
fills amber, then he settles contentedly. Original design."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wally_anim import L, Rr, face_keyframes, head_lift, light, sprite, audio, write, hide_face

ANIM = "anim_wally_solar_01"
SPRITE = "wally_solar_charge"            # image sequence made by: gen_boot.py seq <dir> wally_solar_charge 0 110
SHOW, FRAMES = 1089, 110                 # panel shows from 1.089 s (a robot frame) for 110 frames (~3.6 s)
HAPPY = dict(lLid=.3, lBend=.36)
WK=[
 (0,    L(), Rr(), [0,0,0,1,1], 0, 32),
 (600,  L(), Rr(), [0,0,-12,1,1], 30, 32),                                  # looks up at the sky
 (950,  L(sx=1.22,**HAPPY), Rr(sx=1.23,**HAPPY), [0,0,-12,1.05,1.05], 30, 32),# warm squint
 (SHOW+900, L(sx=1.22,**HAPPY), Rr(sx=1.23,**HAPPY), [0,0,-12,1.05,1.05], 32, 32),   # head drifts with the meter
 (SHOW+1800, L(sx=1.22,**HAPPY), Rr(sx=1.23,**HAPPY), [0,0,-12,1.05,1.05], 29, 32),
 (SHOW+2700, L(sx=1.22,**HAPPY), Rr(sx=1.23,**HAPPY), [0,0,-12,1.05,1.05], 33, 32),
 (SHOW+FRAMES*33, L(sx=1.22,**HAPPY), Rr(sx=1.23,**HAPPY), [0,0,-12,1.05,1.05], 30, 32),
 (5200, L(sx=1.26,sy=1.02,lLid=.32,lBend=.38), Rr(sx=1.27,sy=1.02,lLid=.32,lBend=.38), [0,0,-8,1.08,1.08], 26, 32),
 (5800, L(uLid=.16,uBend=.1,lLid=.22,lBend=.28), Rr(uLid=.16,uBend=.1,lLid=.22,lBend=.28), [0,0,-2,1,1], 6, 32),
 (6400, L(), Rr(), [0,0,0,1,1], 0, 32),
]
DUR=6400
CUES=[(600,["Scrn_Curious","Curious"]),
      (SHOW,["Charger","Charge","Scan_Raise","Positive"]),
      (SHOW+FRAMES*33,["Success","Positive","Reaction_Level01"]),
      (5300,["Chirp","Positive","Reaction_Level01"])]

kf=hide_face(face_keyframes(WK,DUR,no_blink=[(SHOW,SHOW+FRAMES*33)]),SHOW,SHOW+FRAMES*33)+head_lift(WK)  # eyes off the panel
kf.append(sprite(SHOW,SPRITE))
# backpack fills like the meter on screen, then settles to a dim ember
for i,(t,rgb) in enumerate([(SHOW,[0.25,0.1,0.0]),(SHOW+900,[0.6,0.3,0.0]),(SHOW+1800,[1.0,0.55,0.0]),(SHOW+2700,[1.0,0.8,0.1])]):
    kf.append(light(t,900,rgb))
kf.append(light(SHOW+FRAMES*33,1500,[0.2,0.08,0.0]))
kf+=audio(CUES)[0]
write(ANIM,kf)
