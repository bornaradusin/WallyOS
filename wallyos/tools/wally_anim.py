"""Building blocks for Wally's own animations (shared by gen_treasure, gen_solar, gen_tidy).
Face sampled at 30 fps with easing (the robot interpolates linearly between face keyframes); head, lift
and treads as keyframes with durations; backpack glow; audio only from events present in the sound packs.
Original work: no film assets, only parameters and Vector SFX already on the robot."""
import json, os, glob, re, sys

ROOT   = os.environ.get("WALLYOS_ROOT", "/mnt/media/builder/projects/wallyos")
ENG    = ROOT + "/banks-work/anim-merge/robot/config/engine/animations"
BANKS  = ROOT + "/banks-work/sound-test"
OUTDIR = ROOT + "/wallyos/wallyos/animations"

# ---- eye parameter order (identical to the animation files' leftEye/rightEye) ----
P = dict(cx=0,cy=1,sx=2,sy=3,ang=4,liRX=5,liRY=6,uiRX=7,uiRY=8,uoRX=9,uoRY=10,loRX=11,loRY=12,
         uLid=13,uAng=14,uBend=15,lLid=16,lAng=17,lBend=18)
# Vector's neutral eyes (anim_neutral_eyes_01 / NeutralFace): every stock clip starts and ends here, so Wally's
# clips do too (no size jump when a stock clip follows).
BASE_L=[8.1,0,1.517,1.145,0, .6,.6,.6,.6,.6,.6,.6,.6, 0,0,0, 0,0,0]
BASE_R=[-7.3,0,1.517,1.145,0, .6,.6,.6,.6,.6,.6,.6,.6, 0,0,0, 0,0,0]
# The clips were designed on smaller, wider-set eyes: sizes are scaled and eye positions are taken as offsets
# from those old resting positions, so every design keeps its look at Vector's size.
_OLD_CX = (9.7, -10.8)
_SX, _SY = 1.517/1.21, 1.145/.91
def E(base,o):
    e=base[:]
    for k,v in o.items():
        if k=="sx": v=v*_SX
        elif k=="sy": v=v*_SY
        elif k=="cx": v=base[0]+(v-(_OLD_CX[0] if base is BASE_L else _OLD_CX[1]))
        e[P[k]]=v
    return e
# Mirroring: the face drawer draws every eye in left-eye terms and flips the right eye (ProceduralFaceDrawer::DrawEye),
# so the SAME lid angle / bend / lid values on both eyes give mirror-image eyes (uAng > 0 = inner corner lower,
# focused/angry; < 0 = inner corner higher, sad). Never give the right eye the opposite sign for symmetry. Only
# the eye tilt (ang) and eye position (cx) are not flipped.
def L(**o): return E(BASE_L,o)
def Rr(**o): return E(BASE_R,o)
NEUTRAL_FACE=[0,0,0,1,1]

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

_BLINK = [1.0, .45, .05, .05, .35, .75, 1.0]      # sy factor per 33 ms frame: close ~66, hold ~33, open ~100
def _seed(WK):
    return (int(sum(r[0] for r in WK)) * 2654435761 + len(WK) * 97) & 0xffffffff
def blink_times(WK, dur, no_blink=()):
    """Natural blinks every 2.8-4.2 s (Vector keeps no idle blinking while a clip plays), never near a blink or
    shut eyes the clip already has, and never in the given (t0, t1) windows (e.g. a picture on the screen)."""
    import random
    rnd = random.Random(_seed(WK))
    shut = [r[0] for r in WK if r[1][P["sy"]] < .35 or r[2][P["sy"]] < .35]
    out = []; t = rnd.uniform(900, 1800)
    while t < dur - 400:
        ok = all(abs(t - s) > 300 for s in shut) and all(not (a - 300 <= t <= b + 100) for a, b in no_blink)
        if ok: out.append(int(t // 33 * 33))
        t += rnd.uniform(2800, 4200)
    return out

def face_keyframes(WK, dur, step=33, blink=True, no_blink=()):
    sampleAt=sampler(WK); kf=[]; t=0
    blinks = blink_times(WK, dur, no_blink) if blink and dur >= 2500 else []
    while t<=dur:
        Le,Re,f,_,_=sampleAt(t)
        for b in blinks:
            i=(t-b)//33
            if 0<=i<len(_BLINK):
                Le=Le[:]; Re=Re[:]; Le[P["sy"]]*=_BLINK[i]; Re[P["sy"]]*=_BLINK[i]
        kf.append({"$type":"AnimationTool.ProceduralFacePointData, AnimationTool",
                   "faceAngle":round(f[0],2),"faceCenterX":round(f[1],1),"faceCenterY":round(f[2],1),
                   "faceScaleX":round(f[3],3),"faceScaleY":round(f[4],3),
                   "leftEye":[round(x,3) for x in Le],"rightEye":[round(x,3) for x in Re],
                   "triggerTime_ms":t,"durationTime_ms":0,"Name":"ProceduralFaceKeyFrame"})
        t+=step
    for b in blinks:
        p=pick("Scrn_Blink")
        if p: kf.append(_akf(b,p[0],p[1]))
    return kf

# head + lift: sampled every ~100 ms with the same easing as the face (one keyframe per design segment made the
# robot stop dead between chained moves), with a small overshoot that settles after bigger moves
LIFT_MIN = 32.0
def _track(WK, idx, name, typ, field, var, lo, hi, over_max, over_k):
    out=[]
    def key(t, d, v):
        out.append({"$type":typ, field:round(min(hi,max(lo,v)),1), var:0, "triggerTime_ms":int(t),
                    "durationTime_ms":max(1,int(d)), "Name":name})
    for i in range(1, len(WK)):
        t0, t1 = WK[i-1][0], WK[i][0]; a, b = WK[i-1][idx], WK[i][idx]
        if a is None or b is None or a == b or t1 <= t0: continue
        n = max(1, int(round((t1 - t0) / 100.0)))
        for k in range(n):
            ta = t0 + (t1 - t0) * k / n; tb = t0 + (t1 - t0) * (k + 1) / n
            key(ta, tb - ta, a + (b - a) * ease((k + 1) / n))
        # overshoot + settle when the move ends in a hold of at least 300 ms
        nxt = WK[i+1] if i + 1 < len(WK) else None
        hold = (nxt[0] - t1) if nxt is not None and nxt[idx] == b else (300 if nxt is None else 0)
        if abs(b - a) >= 8 and hold >= 300:
            o = max(-over_max, min(over_max, (b - a) * over_k))
            key(t1, 90, b + o); key(t1 + 90, 140, b)
    # keyframes must not overlap
    out.sort(key=lambda k: k["triggerTime_ms"])
    for j in range(len(out) - 1):
        end = out[j]["triggerTime_ms"] + out[j]["durationTime_ms"]
        if end > out[j+1]["triggerTime_ms"]:
            out[j]["durationTime_ms"] = max(1, out[j+1]["triggerTime_ms"] - out[j]["triggerTime_ms"])
    return out
def head_lift(WK):
    return (_track(WK,4,"HeadAngleKeyFrame","AnimationTool.HeadAnglePointData, AnimationTool","angle_deg",
                   "angleVariability_deg",-22,45,2.5,.12)
          + _track(WK,5,"LiftHeightKeyFrame","AnimationTool.LiftHeightPointData, AnimationTool","height_mm",
                   "heightVariability_mm",LIFT_MIN,92,3,.1))

def light(t,dur,rgb,name="BackpackLightsKeyFrame"):
    on=[rgb+[1.0] for _ in range(3)]
    return {"$type":"AnimationTool.BackpackLightsPointData, AnimationTool",
            "Left":on[0],"Front":on[1],"Middle":on[2],"Back":on[1],"Right":on[2],
            "triggerTime_ms":t,"durationTime_ms":dur,"Name":name}

def body(t,dur,speed,radius="TURN_IN_PLACE"):
    # TURN_IN_PLACE: speed in deg/s (+ = left); STRAIGHT: speed in mm/s (+ = forward)
    return {"$type":"AnimationTool.BodyMotionPointData, AnimationTool","radius_mm":radius,"speed":speed,
            "triggerTime_ms":t,"durationTime_ms":dur,"Name":"BodyMotionKeyFrame"}

HIDDEN_FACE = [0, 0, 200, 1, 1]          # face moved down off the screen: nothing of his eyes is drawn
def tick(t):
    """nearest robot frame (33 ms): pictures start/stop on the same frame as a face keyframe"""
    return int(round(t / 33.0)) * 33

def hide_face(kf, on, off):
    """his procedural eyes are drawn over every picture layer (only black is see-through), so while a full-screen
    picture shows (on <= t < off, robot frames) his eyes are moved off the screen"""
    for k in kf:
        if k.get("Name") == "ProceduralFaceKeyFrame" and on <= k["triggerTime_ms"] < off:
            k["faceAngle"], k["faceCenterX"], k["faceCenterY"], k["faceScaleX"], k["faceScaleY"] = HIDDEN_FACE
    return kf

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

# ---- automatic little sounds, like Anki's clips: servo whirrs on bigger head/lift moves, a screen "look" when the
# eyes dart, in the clip's mood. Only where the clip has no sound of its own close by.
def _mood(anim):
    n = anim.lower()
    for keys, m in ((("lonely", "sad", "low_battery", "seek_miss", "stare_lose", "goodnight", "shrug", "snake_lose", "poweroff"), "Sad"),
                    (("grumpy", "angry"), "Angry"),
                    (("startled", "scared", "static", "glitch", "fx_upside", "selfdestruct"), "Surprised"),
                    (("peek", "sniff", "sneak", "curious", "mirror", "copycat", "patrol", "stare", "hopeful",
                      "daydream", "count", "hide_seek", "stargaze", "confused", "hand_wait", "letmesee"), "Curious")):
        if any(k in n for k in keys): return m
    return "Happy"

def _moves(keys, field, thresh):
    """start times of moves (a run of back-to-back keyframes in one direction) that travel at least thresh"""
    out = []; run_t = None; run_d = 0.0; prev_end = None; prev_v = None; sign = 0
    for k in sorted(keys, key=lambda k: k["triggerTime_ms"]):
        v = k[field]; t = k["triggerTime_ms"]
        d = 0.0 if prev_v is None else v - prev_v
        sg = (d > 0) - (d < 0)
        if prev_end is None or t > prev_end + 40 or (sg and sign and sg != sign):
            if run_t is not None and abs(run_d) >= thresh: out.append(run_t)
            run_t = t; run_d = 0.0; sign = 0
        run_d += d; sign = sg or sign; prev_end = t + k["durationTime_ms"]; prev_v = v
    if run_t is not None and abs(run_d) >= thresh: out.append(run_t)
    return out

def _gaze(kf):
    """start times of eye darts of at least 8 px (face position plus average eye offset)"""
    faces = sorted([k for k in kf if k["Name"] == "ProceduralFaceKeyFrame"], key=lambda k: k["triggerTime_ms"])
    out = []; start = None; total = 0.0; prev = None
    for k in faces:
        if k["faceCenterY"] >= HIDDEN_FACE[2]:      # eyes off the screen behind a picture: no dart, no look sound
            if start is not None and total >= 8: out.append(start)
            start = None; prev = None; continue
        x = k["faceCenterX"] + (k["leftEye"][0] - BASE_L[0] + k["rightEye"][0] - BASE_R[0]) / 2
        y = k["faceCenterY"] + (k["leftEye"][1] + k["rightEye"][1]) / 2
        if prev is not None:
            step = ((x - prev[0]) ** 2 + (y - prev[1]) ** 2) ** .5
            if step > 1.0:
                if start is None: start = prev[2]; total = 0.0
                total += step
            else:
                if start is not None and total >= 8: out.append(start)
                start = None
        prev = (x, y, k["triggerTime_ms"])
    if start is not None and total >= 8: out.append(start)
    return out

def auto_sounds(anim, kf):
    mood = _mood(anim)
    have = [k["triggerTime_ms"] for k in kf if k["Name"] == "RobotAudioKeyFrame"]
    def free(t): return all(abs(t - h) > 200 for h in have)
    add = []
    cues = ([(t, ("Srv_%s_Short" % mood, "Srv_%s" % mood)) for t in
             _moves([k for k in kf if k["Name"] == "HeadAngleKeyFrame"], "angle_deg", 10)] +
            [(t, ("Srv_%s" % mood, "Srv_%s_Short" % mood)) for t in
             _moves([k for k in kf if k["Name"] == "LiftHeightKeyFrame"], "height_mm", 15)] +
            [(t, ("Scrn_Look",)) for t in _gaze(kf)])
    for t, subs in sorted(cues):
        if not free(t): continue
        p = pick(*subs)
        if not p or p[0].endswith("_Loop_Play"): continue
        add.append(_akf(t, p[0], p[1])); have.append(t)
    return add

# ---- variants: the same clip mirrored left/right and a little faster or slower, so he doesn't repeat himself
def mirrored(kf, speed):
    import copy
    out = []
    # the drawer mirrors each right-eye shape (lids included), so a swapped eye keeps its lid angles; only the
    # eye tilt (EyeAngle, applied after the mirroring) changes sign
    lid = (P["ang"],)
    for k in copy.deepcopy(kf):
        k["triggerTime_ms"] = int(round(k["triggerTime_ms"] * speed))
        if "durationTime_ms" in k and k["durationTime_ms"]:
            k["durationTime_ms"] = max(1, int(round(k["durationTime_ms"] * speed)))
        if k["Name"] == "ProceduralFaceKeyFrame":
            Le, Re = k["leftEye"], k["rightEye"]
            nL = Re[:]; nR = Le[:]
            nL[0] = round(BASE_L[0] - (Re[0] - BASE_R[0]), 3); nR[0] = round(BASE_R[0] - (Le[0] - BASE_L[0]), 3)
            for e in (nL, nR):
                for i in lid: e[i] = round(-e[i], 3)
            k["leftEye"], k["rightEye"] = nL, nR
            k["faceAngle"] = round(-k["faceAngle"], 2); k["faceCenterX"] = round(-k["faceCenterX"], 1)
        elif k["Name"] == "BodyMotionKeyFrame":
            if k["radius_mm"] == "TURN_IN_PLACE": k["speed"] = -k["speed"]
            elif isinstance(k["radius_mm"], (int, float)): k["radius_mm"] = -k["radius_mm"]
        out.append(k)
    # face keyframes back onto the 33 ms grid the engine expects
    faces = [k for k in out if k["Name"] == "ProceduralFaceKeyFrame"]
    for i, k in enumerate(faces): k["triggerTime_ms"] = i * 33
    return out

# clips that get a mirrored, re-timed _02 variant (wired as "anim_x_01|anim_x_02" in AnimSequence)
VARIANTS = {"anim_wally_peek_01": .92, "anim_wally_sniff_01": 1.08, "anim_wally_startled_01": .94,
            "anim_wally_shy_01": 1.08, "anim_wally_sneeze_01": .93, "anim_wally_hiccups_01": 1.07,
            "anim_wally_yawn_01": 1.1, "anim_wally_daydream_01": .92, "anim_wally_grumpy_01": 1.08,
            "anim_wally_lonely_01": .93, "anim_wally_proud_01": 1.07, "anim_wally_happy_wiggle_01": .92,
            "anim_wally_highfive_yay_01": 1.06}

def _dump(anim, kf):
    kf.sort(key=lambda k:(k["triggerTime_ms"], 0 if k["Name"]=="ProceduralFaceKeyFrame" else 1))
    os.makedirs(OUTDIR, exist_ok=True)
    json.dump({anim:kf}, open(OUTDIR+"/"+anim+".json","w"), indent=1)
    print("wrote", OUTDIR+"/"+anim+".json")

# ---- head height: the 1.3.5 clips hold the head at least where stock Vector clips of the same kind do (median
# head angle of the stock clips, WireOS/Viccyware animation set: greeting/celebrating ~17 deg, affection 12 deg,
# tired/wilting -3 deg). A clip whose median is lower is raised by the difference (same motion, clamped to the
# head's range).
HEAD_TO_PERSON, HEAD_LOVE, HEAD_TIRED = 17.0, 12.0, -3.0
HEAD_MEDIAN = {
    **{a: HEAD_TO_PERSON for a in (
        "anim_wally_birthday_01", "anim_wally_birthday_bounce_01", "anim_wally_birthday_sing_01",
        "anim_wally_boo_happy_01", "anim_wally_boo_startle_01", "anim_wally_cheer_01", "anim_wally_cheer_nod_01",
        "anim_wally_cheer_spin_01", "anim_wally_comehere_already_01", "anim_wally_comehere_greet_01",
        "anim_wally_comehere_start_01", "anim_wally_comehere_start_02", "anim_wally_f1_01", "anim_wally_unfreeze_01",
        "anim_wally_hs_search_01", "anim_wally_peekaboo_back_01", "anim_wally_thanks_01", "anim_wally_tickle_01",
        "anim_wally_tickle_settle_01", "anim_wally_wildwest_01", "anim_wally_tickle_02", "anim_wally_peekaboo_back_02",
        "anim_wally_comehere_greet_02")},
    **{a: HEAD_LOVE for a in ("anim_wally_kiss_01", "anim_wally_kiss_smooch_01", "anim_wally_kiss_hearts_01")},
    "anim_wally_hot_01": HEAD_TIRED, "anim_wally_hot_rest_01": HEAD_TIRED,
    "anim_wally_hs_count_01": 0.0,           # counting with his eyes covered: head level, not on the floor
}
def raise_head(anim, kf):
    want = HEAD_MEDIAN.get(anim)
    hk = [k for k in kf if k["Name"] == "HeadAngleKeyFrame"]
    if want is None or not hk: return kf
    v = sorted(k["angle_deg"] for k in hk); med = v[len(v) // 2] if len(v) % 2 else (v[len(v) // 2 - 1] + v[len(v) // 2]) / 2
    up = want - med
    if up > 0.05:
        for k in hk: k["angle_deg"] = round(max(-22.0, min(45.0, k["angle_deg"] + up)), 1)
    return kf

def write(anim, kf, sounds=True):
    kf = raise_head(anim, kf)
    if sounds:
        kf = kf + auto_sounds(anim, kf)
    _dump(anim, kf)
    if anim in VARIANTS:
        _dump(anim[:-3] + "_02", mirrored(kf, VARIANTS[anim]))
