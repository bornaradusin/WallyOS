"""Building blocks for Wally's own animations (shared by gen_treasure, gen_solar, gen_tidy).
Face sampled at 30 fps with easing (the robot interpolates linearly between face keyframes); head, lift
and treads as keyframes with durations; backpack glow; audio only from events present in the sound packs.
Original work: no film assets, only parameters and Vector SFX already on the robot."""
import json, os, glob, re, sys

ROOT   = os.environ.get("WALLYOS_ROOT", "/mnt/media/builder/projects/wireos")
ENG    = ROOT + "/banks-work/anim-merge/robot/config/engine/animations"
BANKS  = ROOT + "/banks-work/sound-test"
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

def ease(x): return 4*x*x*x if x<.5 else 1-((-2*x+2)**3)/2
def lerp(a,b,u): return a+(b-a)*u
def lerpA(a,b,u): return [x+(y-x)*u for x,y in zip(a,b)]

# design rows: (t_ms, L, R, [faceAngle,faceX,faceY,faceScaleX,faceScaleY], head_deg, lift_mm)
def sampler(WK):
    def sampleAt(t):
        i=0
        while i<len(WK)-2 and t>=WK[i+1][0]: i+=1
        a,b=WK[i],WK[i+1]
        u=ease(min(1,max(0,(t-a[0])/(b[0]-a[0])))) if b[0]>a[0] else 0
        Le=lerpA(a[1],b[1],u); Re=lerpA(a[2],b[2],u); f=lerpA(a[3],b[3],u)
        return Le,Re,f,lerp(a[4],b[4],u),lerp(a[5],b[5],u)
    return sampleAt

def face_keyframes(WK, dur, step=33):
    sampleAt=sampler(WK); kf=[]; t=0
    while t<=dur:
        Le,Re,f,_,_=sampleAt(t)
        kf.append({"$type":"AnimationTool.ProceduralFacePointData, AnimationTool",
                   "faceAngle":round(f[0],2),"faceCenterX":round(f[1],1),"faceCenterY":round(f[2],1),
                   "faceScaleX":round(f[3],3),"faceScaleY":round(f[4],3),
                   "leftEye":[round(x,3) for x in Le],"rightEye":[round(x,3) for x in Re],
                   "triggerTime_ms":t,"durationTime_ms":0,"Name":"ProceduralFaceKeyFrame"})
        t+=step
    return kf

# head + lift as keyframes at each design transition where value changes
def track(WK,idx,name,typ,field,var,default):
    out=[]; prev=default
    for i in range(len(WK)):
        val=WK[i][idx]
        if i>0 and val!=prev:
            out.append({"$type":typ,field:round(val,1),var:0,
                        "triggerTime_ms":WK[i-1][0],"durationTime_ms":max(1,WK[i][0]-WK[i-1][0]),"Name":name})
        prev=val
    return out
def head_lift(WK):
    return (track(WK,4,"HeadAngleKeyFrame","AnimationTool.HeadAnglePointData, AnimationTool","angle_deg","angleVariability_deg",0)
          + track(WK,5,"LiftHeightKeyFrame","AnimationTool.LiftHeightPointData, AnimationTool","height_mm","heightVariability_mm",32))

def light(t,dur,rgb,name="BackpackLightsKeyFrame"):
    on=[rgb+[1.0] for _ in range(3)]
    return {"$type":"AnimationTool.BackpackLightsPointData, AnimationTool",
            "Left":on[0],"Front":on[1],"Middle":on[2],"Back":on[1],"Right":on[2],
            "triggerTime_ms":t,"durationTime_ms":dur,"Name":name}

def body(t,dur,speed,radius="TURN_IN_PLACE"):
    # TURN_IN_PLACE: speed in deg/s (+ = left); STRAIGHT: speed in mm/s (+ = forward)
    return {"$type":"AnimationTool.BodyMotionPointData, AnimationTool","radius_mm":radius,"speed":speed,
            "triggerTime_ms":t,"durationTime_ms":dur,"Name":"BodyMotionKeyFrame"}

def sprite(t,asset,end_type="Clear"):
    # full-screen image sequence drawn over the face
    return {"Name":"SpriteBoxKeyFrame","spriteBoxName":"SpriteBox_1","layer":"Layer_1","xPos":0,"yPos":0,
            "width":184,"height":96,"renderMethod":"RGBA","assetName":asset,"alpha":100,
            "triggerTime_ms":t,"spriteSeqEndType":end_type}

# ---- audio: only events that are actually present in the loaded sound packs ----
_events=None
def events():
    global _events
    if _events is None:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from merge_banks import chunks, hirc_parse
        loaded=set()
        for f in glob.glob(BANKS+"/**/*.bnk", recursive=True):
            c=dict(chunks(open(f,"rb").read()))
            if b"HIRC" in c: loaded |= {i for i,r in hirc_parse(c[b"HIRC"]) if r[0]==4}
        _events={}
        for f in glob.glob(ENG+"/*.json"):
            t=open(f).read()
            for m in re.finditer(r'"audioName":\s*\[\s*"([^"]+)"[^\]]*\][^}]*?"audioEventId":\s*\[\s*(\d+)', t, re.S):
                if int(m.group(2)) in loaded: _events[m.group(1)]=int(m.group(2))
    return _events
def pick(*subs):
    for s in subs:
        for n,i in sorted(events().items()):
            if s.lower() in n.lower(): return n,i
    return None
def _akf(t,name,eid):
    return {"$type":"AnimationTool.RobotAudioPointData, AnimationTool",
            "audioName":[name],"audioEventId":[eid],"volume":1.0,"probability":1.0,
            "hasAlts":False,"triggerTime_ms":t,"Name":"RobotAudioKeyFrame"}
def audio(cues):
    """cues: (time_ms, [preferred event-name fragments]) or (time_ms, fragments, loop_ms)"""
    kf=[]; used=[]
    for cue in cues:
        t,subs=cue[0],cue[1]; loop_ms=cue[2] if len(cue)>2 else 600
        p=pick(*subs)
        if not p: continue
        kf.append(_akf(t,p[0],p[1])); used.append((t,p[0]))
        # a looping movement sound must be stopped, or it plays forever after the clip ends
        if p[0].endswith("_Loop_Play"):
            stop_name=p[0].replace("Play__","Stop__").replace("_Loop_Play","_Loop_Stop")
            sid=events().get(stop_name)
            if sid:
                kf.append(_akf(t+loop_ms,stop_name,sid)); used.append((t+loop_ms,stop_name))
    return kf,used

def write(anim, kf):
    kf.sort(key=lambda k:(k["triggerTime_ms"], 0 if k["Name"]=="ProceduralFaceKeyFrame" else 1))
    os.makedirs(OUTDIR, exist_ok=True)
    json.dump({anim:kf}, open(OUTDIR+"/"+anim+".json","w"), indent=1)
    print("wrote", OUTDIR+"/"+anim+".json")
