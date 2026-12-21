#!/usr/bin/env python3
"""Generate anim_wally_treasure_01.json (real Vector animation) from Wally's eased 'Treasure!' design.
Face sampled at 30 fps with easing (robot interpolates linearly between face keyframes); head/lift as
keyframes with durations; a signature backpack glow; audio from events verified present in the sound packs.
Original work: no film assets, only parameters and synthesised-equivalent Vector SFX already on the robot."""
import json, os, glob, struct, sys

ANIM = "anim_wally_treasure_01"
ROOT = "/mnt/media/builder/projects/wireos"
ENG  = ROOT + "/banks-work/anim-merge/robot/config/engine/animations"
BANKS= ROOT + "/banks-work/sound-test"
OUTDIR = ROOT + "/wire-os-victor/wallyos/animations"

# ---- eye parameter order (identical to the animation files' leftEye/rightEye) ----
P = dict(cx=0,cy=1,sx=2,sy=3,ang=4,liRX=5,liRY=6,uiRX=7,uiRY=8,uoRX=9,uoRY=10,loRX=11,loRY=12,
         uLid=13,uAng=14,uBend=15,lLid=16,lAng=17,lBend=18)
# Viccyware-style resting eyes (corner radii 0.61 like the real files; wide, slightly squared)
BASE_L=[9.7,0,1.21,.91,0, .61,.61,.61,.61,.61,.61,.61,.61, 0,0,0, 0,0,0]
BASE_R=[-10.8,0,1.22,.91,0, .61,.61,.61,.61,.61,.61,.61,.61, 0,0,0, 0,0,0]
def E(base,o):
    e=base[:]
    for k,v in o.items(): e[P[k]]=v
    return e
def L(**o): return E(BASE_L,o)
def Rr(**o): return E(BASE_R,o)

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
def ease(x): return 4*x*x*x if x<.5 else 1-((-2*x+2)**3)/2
def lerp(a,b,u): return a+(b-a)*u
def lerpA(a,b,u): return [x+(y-x)*u for x,y in zip(a,b)]
def sampleAt(t):
    i=0
    while i<len(WK)-2 and t>=WK[i+1][0]: i+=1
    a,b=WK[i],WK[i+1]
    u=ease(min(1,max(0,(t-a[0])/(b[0]-a[0])))) if b[0]>a[0] else 0
    Le=lerpA(a[1],b[1],u); Re=lerpA(a[2],b[2],u); f=lerpA(a[3],b[3],u)
    return Le,Re,f,lerp(a[4],b[4],u),lerp(a[5],b[5],u)

# ---- audio: pick events that are actually present in the loaded sound packs ----
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from merge_banks import chunks, hirc_parse
loaded=set()
for f in glob.glob(BANKS+"/**/*.bnk", recursive=True):
    c=dict(chunks(open(f,"rb").read()))
    if b"HIRC" in c: loaded |= {i for i,r in hirc_parse(c[b"HIRC"]) if r[0]==4}
# collect (name,id) audio pairs from existing engine animations, keep only loaded ones
import re
events={}
for f in glob.glob(ENG+"/*.json"):
    t=open(f).read()
    for m in re.finditer(r'"audioName":\s*\[\s*"([^"]+)"[^\]]*\][^}]*?"audioEventId":\s*\[\s*(\d+)', t, re.S):
        if int(m.group(2)) in loaded: events[m.group(1)]=int(m.group(2))
def pick(*subs):
    for s in subs:
        for n,i in sorted(events.items()):
            if s.lower() in n.lower(): return n,i
    return None
# cue list: (time_ms, preferred event-name fragments)
CUES=[(1300,["Scan_Single","Scan_Raise","Curious"]),
      (2100,["Mvt_Tread_Loop","Tread_Loop","Drive_Loop"]),
      (2550,["Scan_Single","Reaction_Level01","Curious"]),
      (4100,["Success","Positive","Reaction_Level03","Woohoo"]),
      (4950,["Lift","Win","Celebrate","Reaction_Level03"]),
      (5200,["Reaction_Level01","Chirp","Positive"]),
      (5700,["Reaction_Level01","Chirp","Positive"]),
      (6700,["Curious","Reaction_Level01","Positive"])]
audio_kf=[]
used=[]
for t,subs in CUES:
    p=pick(*subs)
    if p:
        audio_kf.append({"$type":"AnimationTool.RobotAudioPointData, AnimationTool",
                         "audioName":[p[0]],"audioEventId":[p[1]],"volume":1.0,"probability":1.0,
                         "hasAlts":False,"triggerTime_ms":t,"Name":"RobotAudioKeyFrame"})
        used.append((t,p[0]))
        # a looping movement sound must be stopped, or it plays forever after the clip ends
        if p[0].endswith("_Loop_Play"):
            stop_name=p[0].replace("Play__","Stop__").replace("_Loop_Play","_Loop_Stop")
            sid=events.get(stop_name)
            if sid:
                audio_kf.append({"$type":"AnimationTool.RobotAudioPointData, AnimationTool",
                                 "audioName":[stop_name],"audioEventId":[sid],"volume":1.0,"probability":1.0,
                                 "hasAlts":False,"triggerTime_ms":t+600,"Name":"RobotAudioKeyFrame"})
                used.append((t+600,stop_name))

# ---- build keyframes ----
kf=[]
# face at 30 fps (33 ms), eased
STEP=33; t=0
while t<=DUR:
    Le,Re,f,_,_=sampleAt(t)
    kf.append({"$type":"AnimationTool.ProceduralFacePointData, AnimationTool",
               "faceAngle":round(f[0],2),"faceCenterX":round(f[1],1),"faceCenterY":round(f[2],1),
               "faceScaleX":round(f[3],3),"faceScaleY":round(f[4],3),
               "leftEye":[round(x,3) for x in Le],"rightEye":[round(x,3) for x in Re],
               "triggerTime_ms":t,"durationTime_ms":0,"Name":"ProceduralFaceKeyFrame"})
    t+=STEP
# head + lift as keyframes at each design transition where value changes
def track(idx,name,typ,field,var,default):
    out=[]; prev=default; pt=0
    for i in range(len(WK)):
        val=WK[i][idx]
        if i>0 and val!=prev:
            out.append({"$type":typ,field:round(val,1),var:0,
                        "triggerTime_ms":WK[i-1][0],"durationTime_ms":max(1,WK[i][0]-WK[i-1][0]),"Name":name})
        prev=val
    return out
kf+=track(4,"HeadAngleKeyFrame","AnimationTool.HeadAnglePointData, AnimationTool","angle_deg","angleVariability_deg",0)
kf+=track(5,"LiftHeightKeyFrame","AnimationTool.LiftHeightPointData, AnimationTool","height_mm","heightVariability_mm",32)
# signature backpack glow: warm amber swell when he realises it's treasure, fading as he settles
def light(t,dur,rgb,name="BackpackLightsKeyFrame"):
    on=[rgb+[1.0] for _ in range(3)]
    return {"$type":"AnimationTool.BackpackLightsPointData, AnimationTool",
            "Left":on[0],"Front":on[1],"Middle":on[2],"Back":on[1],"Right":on[2],
            "triggerTime_ms":t,"durationTime_ms":dur,"Name":name}
kf.append(light(4100,600,[1.0,0.55,0.0]))   # amber up
kf.append(light(4950,900,[1.0,0.75,0.2]))    # proud brighter
kf.append(light(6700,900,[0.2,0.08,0.0]))    # settle to a dim ember
kf+=audio_kf

kf.sort(key=lambda k:(k["triggerTime_ms"], 0 if k["Name"]=="ProceduralFaceKeyFrame" else 1))
os.makedirs(OUTDIR, exist_ok=True)
json.dump({ANIM:kf}, open(OUTDIR+"/"+ANIM+".json","w"), indent=1)
print("wrote", OUTDIR+"/"+ANIM+".json")
print("keyframes:", len(kf), "| face:", sum(1 for k in kf if k["Name"]=="ProceduralFaceKeyFrame"),
      "head:", sum(1 for k in kf if k["Name"]=="HeadAngleKeyFrame"),
      "lift:", sum(1 for k in kf if k["Name"]=="LiftHeightKeyFrame"),
      "lights:", sum(1 for k in kf if k["Name"]=="BackpackLightsKeyFrame"))
print("audio placed:", used)
