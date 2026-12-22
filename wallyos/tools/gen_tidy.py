#!/usr/bin/env python3
"""anim_wally_tidy_01: while exploring, Wally looks down, lowers his arm and sweeps the floor in front of him
(little turns left and right, a push forward and back), then lifts his head with a satisfied squint. Original design."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wally_anim import L, Rr, face_keyframes, head_lift, light, body, audio, write

ANIM = "anim_wally_tidy_01"
FOCUS = dict(uLid=.24, uAng=4)
HAPPY = dict(sx=1.24, lLid=.3, lBend=.36)
WK=[
 (0,    L(), Rr(), [0,0,0,1,1], 0, 32),
 (300,  L(**FOCUS), Rr(**FOCUS), [0,0,6,1,1], -10, 45),                     # arm up a little...
 (450,  L(**FOCUS), Rr(**FOCUS), [0,0,10,1,1], -20, 32),                    # ...and down to the floor
 (900,  L(cx=15,**FOCUS), Rr(cx=-5,**FOCUS), [0,6,10,1,1], -20, 38),        # glances with each sweep, arm scrubs
 (1100, L(cx=15,**FOCUS), Rr(cx=-5,**FOCUS), [0,6,10,1,1], -20, 32),
 (1500, L(cx=4,**FOCUS), Rr(cx=-16,**FOCUS), [0,-6,10,1,1], -20, 38),
 (1900, L(cx=4,**FOCUS), Rr(cx=-16,**FOCUS), [0,-6,10,1,1], -20, 32),
 (2100, L(cx=15,**FOCUS), Rr(cx=-5,**FOCUS), [0,6,10,1,1], -20, 38),
 (2500, L(**FOCUS), Rr(**FOCUS), [0,0,12,1,1], -22, 32),                    # push forward and back
 (2950, L(**FOCUS), Rr(**FOCUS), [0,0,12,1,1], -22, 37),
 (3400, L(**FOCUS), Rr(**FOCUS), [0,0,10,1,1], -20, 32),
 (3800, L(cx=15,**FOCUS), Rr(cx=-5,**FOCUS), [0,6,10,1,1], -20, 38),
 (4200, L(cx=4,**FOCUS), Rr(cx=-16,**FOCUS), [0,-6,10,1,1], -20, 32),
 (4700, L(**HAPPY), Rr(**HAPPY), [0,0,-4,1.06,1.06], 8, 32),                # done: head up, satisfied squint
 (5000, L(**HAPPY), Rr(**HAPPY), [0,0,-2,1.06,1.06], 14, 32),               # little nod
 (5300, L(**HAPPY), Rr(**HAPPY), [0,0,-4,1.06,1.06], 4, 32),
 (6000, L(), Rr(), [0,0,0,1,1], 0, 32),
]
DUR=6000
CUES=[(450,["Lift_High_Down","Lift","Head_Down"]),
      (700,["Mvt_Tread_Loop","Tread_Loop","Drive_Loop"],3500),
      (4700,["Success","Positive","Reaction_Level01"]),
      (5000,["Chirp","Positive","Reaction_Level01"])]

kf=face_keyframes(WK,DUR)+head_lift(WK)
# sweeps: (start, duration, turn speed deg/s); net turn is zero so he ends facing the same way
for t,d,s in [(700,400,60),(1100,800,-60),(1900,400,60),(3800,400,50),(4200,400,-50)]:
    kf.append(body(t,d,s))
kf.append(body(2500,450,30,"STRAIGHT")); kf.append(body(2950,450,-30,"STRAIGHT"))
kf.append(light(4700,700,[1.0,0.7,0.1])); kf.append(light(5400,600,[0.2,0.08,0.0]))
kf+=audio(CUES)[0]
write(ANIM,kf)
