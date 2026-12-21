#!/usr/bin/env python3
"""Generate anim_wally_treasure_01.json (real Vector animation) from Wally's eased 'Treasure!' design.
Original work: no film assets, only parameters and Vector SFX already on the robot."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wally_anim import L, Rr, face_keyframes, head_lift, light, audio, write

ANIM = "anim_wally_treasure_01"
# ---- the design: [t_ms, L, R, [faceAngle,faceX,faceY,faceScaleX,faceScaleY], head_deg, lift_mm] ----
WK=[
 (0,    L(), Rr(), [0,0,0,1,1], 0, 32),
 (500,  L(cx=3), Rr(cx=-17), [0,-8,0,1,1], 0, 32),
 (800,  L(cx=3), Rr(cx=-17), [0,-8,0,1,1], 0, 32),
 (860,  L(cx=3,sy=.1), Rr(cx=-17,sy=.1), [0,-6,0,1,1], 0, 32),
 (960,  L(), Rr(), [0,0,0,1,1], 0, 32),
 (1300, L(sx=1.25,sy=1.14,liRX=.72,liRY=.72,uiRX=.72,uiRY=.72,uoRX=.72,uoRY=.72,loRX=.72,loRY=.72),
        Rr(sx=1.26,sy=1.14,liRX=.72,liRY=.72,uiRX=.72,uiRY=.72,uoRX=.72,uoRY=.72,loRX=.72,loRY=.72),
        [0,6,-6,1.08,1.08], 14, 32),
 (1500, L(sx=1.24,sy=1.1), Rr(sx=1.25,sy=1.1), [0,6,-4,1.05,1.05], 10, 32),
 (2100, L(uLid=.22,uAng=8), Rr(sy=.96), [0,8,8,1,1], -14, 32),
 (2550, L(sx=1.1,sy=.82,uLid=.32,uAng=9,lLid=.18), Rr(sx=1.42,sy=1.08), [0,10,9,1,1], -18, 32),
 (3050, L(sx=1.08,sy=.8,uLid=.34,uAng=10,lLid=.2), Rr(sx=1.46,sy=1.1), [0,12,9,1,1], -18, 32),
 (3350, L(sx=1.46,sy=1.1), Rr(sx=1.08,sy=.8,uLid=.34,uAng=10,lLid=.2), [0,-8,9,1,1], -18, 32),
 (3800, L(sx=1.46,sy=1.1), Rr(sx=1.08,sy=.8,uLid=.34,uAng=10,lLid=.2), [0,-10,9,1,1], -18, 32),
 (4100, L(sx=1.3,sy=1.16,lLid=.12,lBend=.18), Rr(sx=1.31,sy=1.16,lLid=.12,lBend=.18), [0,0,-6,1.1,1.1], 18, 36),
 (4300, L(sx=1.28,sy=1.12,lLid=.14,lBend=.2), Rr(sx=1.29,sy=1.12,lLid=.14,lBend=.2), [0,0,-4,1.08,1.08], 16, 36),
 (4950, L(sx=1.26,sy=1.02,lLid=.3,lBend=.36), Rr(sx=1.27,sy=1.02,lLid=.3,lBend=.36), [0,0,-10,1.05,1.05], 32, 92),
 (5200, L(sx=1.26,lLid=.32,lBend=.38), Rr(sx=1.27,lLid=.32,lBend=.38), [-9,-5,-10,1.05,1.05], 32, 92),
 (5450, L(sx=1.26,lLid=.32,lBend=.38), Rr(sx=1.27,lLid=.32,lBend=.38), [9,5,-10,1.05,1.05], 30, 86),
 (5700, L(sx=1.26,lLid=.32,lBend=.38), Rr(sx=1.27,lLid=.32,lBend=.38), [-9,-5,-10,1.05,1.05], 32, 92),
 (5950, L(sx=1.26,lLid=.3,lBend=.36), Rr(sx=1.27,lLid=.3,lBend=.36), [0,0,-9,1.05,1.05], 30, 92),
 (6700, L(uLid=.16,uBend=.1,lLid=.24,lBend=.3), Rr(uLid=.16,uBend=.1,lLid=.24,lBend=.3), [0,0,-2,1,1], 8, 45),
 (7600, L(), Rr(), [0,0,0,1,1], 0, 32),
]
DUR=7600
CUES=[(1300,["Scan_Single","Scan_Raise","Curious"]),
      (2100,["Mvt_Tread_Loop","Tread_Loop","Drive_Loop"]),
      (2550,["Scan_Single","Reaction_Level01","Curious"]),
      (4100,["Success","Positive","Reaction_Level03","Woohoo"]),
      (4950,["Lift","Win","Celebrate","Reaction_Level03"]),
      (5200,["Reaction_Level01","Chirp","Positive"]),
      (5700,["Reaction_Level01","Chirp","Positive"]),
      (6700,["Curious","Reaction_Level01","Positive"])]

kf=face_keyframes(WK,DUR)+head_lift(WK)
# signature backpack glow: warm amber swell when he realises it's treasure, fading as he settles
kf.append(light(4100,600,[1.0,0.55,0.0]))   # amber up
kf.append(light(4950,900,[1.0,0.75,0.2]))    # proud brighter
kf.append(light(6700,900,[0.2,0.08,0.0]))    # settle to a dim ember
kf+=audio(CUES)[0]
write(ANIM,kf)
