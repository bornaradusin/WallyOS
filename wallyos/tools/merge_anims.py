#!/usr/bin/env python3
"""WallyOS animation merge: Viccyware first, WireOS fills the gaps. Output mirrors the robot's assets layout."""
import os, sys, shutil, tarfile, json, glob
ROOT="/mnt/media/builder/projects/wireos"
WO=ROOT+"/wire-os-victor/EXTERNALS/animation-assets"
VI=ROOT+"/viccyware-assets/EXTERNALS/animation-assets"
WE=ROOT+"/wire-os-victor/resources/config/engine/animations"
VE=ROOT+"/viccyware-assets/animation-assets"
OUT=ROOT+"/banks-work/anim-merge"; M=OUT+"/src"; D=OUT+"/robot"
sys.path.insert(0,ROOT+"/wire-os-victor/project/buildScripts"); os.chdir(ROOT+"/wire-os-victor/project/buildScripts")
import dependencies as dep
shutil.rmtree(OUT,ignore_errors=True); os.makedirs(M)
def files(base):
    return {os.path.relpath(os.path.join(d,f),base) for d,_,fs in os.walk(base) for f in fs
            if not f.endswith(".bin") and not (f.endswith(".json") and "/animations/" in "/"+os.path.relpath(d,base)+"/")}
def clips(tar):
    with tarfile.open(tar) as t: return {os.path.splitext(os.path.basename(n))[0].lower() for n in t.getnames() if n.endswith(".json")}
vf=files(VI); wf=files(WO); stats={"viccy":0,"wireos_fill":0,"wireos_skipped_dup_clips":0}
vclips=set()
for r in vf:
    if r.startswith("animations/") and r.endswith(".tar"): vclips|=clips(os.path.join(VI,r))
for r in sorted(vf):
    os.makedirs(os.path.dirname(os.path.join(M,r)) or M,exist_ok=True); shutil.copy2(os.path.join(VI,r),os.path.join(M,r)); stats["viccy"]+=1
for r in sorted(wf-vf):
    if r.startswith("animations/") and r.endswith(".tar"):
        c=clips(os.path.join(WO,r))
        if c and c<=vclips: stats["wireos_skipped_dup_clips"]+=1; continue
    os.makedirs(os.path.dirname(os.path.join(M,r)) or M,exist_ok=True); shutil.copy2(os.path.join(WO,r),os.path.join(M,r)); stats["wireos_fill"]+=1
print("files:",stats)
mapping={}
for t in sorted(glob.glob(M+"/animations/*.tar")): mapping.update(dep.unpack_tarball(t,[".json"]))
for sub in dep.UNPACK_INTO_SUBDIR:
    for t in sorted(glob.glob(f"{M}/sprites/{sub}/*.tar")): dep.unpack_tarball(t,put_in_subdir=True)
dep.write_animation_manifest(M,mapping)
print("clips in manifest:",len(mapping))
# robot layout
os.makedirs(D+"/assets/animations")
for b in glob.glob(M+"/animations/*.bin"): shutil.copy2(b,D+"/assets/animations/")
for sub in ("animationGroups","sprites","compositeImageResources"):
    shutil.copytree(M+"/"+sub,D+"/assets/"+sub,ignore=shutil.ignore_patterns("*.tar"))
shutil.copy2(M+"/anim_manifest.json",D+"/assets/")
# engine JSON animations (Viccyware keeps its new ones here)
os.makedirs(D+"/config/engine/animations"); n=[0,0]
for f in os.listdir(VE):
    if f.endswith(".json"): shutil.copy2(os.path.join(VE,f),D+"/config/engine/animations/"); n[0]+=1
for f in os.listdir(WE):
    if not os.path.exists(D+"/config/engine/animations/"+f): shutil.copy2(os.path.join(WE,f),D+"/config/engine/animations/"); n[1]+=1
print("engine json anims: viccy",n[0],"wireos fill",n[1])
print("robot bins:",len(glob.glob(D+"/assets/animations/*.bin")))

# ---- sound swaps for Cozmo sounds that exist in no pack (Viccyware is silent there too)
import re as _re
def _fnv(s):
    h=2166136261
    for c in s.lower().encode(): h=(h*16777619)&0xffffffff; h^=c
    return h
SWAP={"Play__Robot_Sfx__Mvt_Tread_Forward_Start":"Play__Robot_Vic_Sfx__Tread_Loop_Play",
      "Play__Robot_Sfx__Mvt_Tread_Forward_Stop":"Stop__Robot_Vic_Sfx__Tread_Loop_Stop",
      "Play__Robot_Sfx__Mvt_Tread_Backward_Loop_Play":"Play__Robot_Vic_Sfx__Tread_Loop_Play",
      "Stop__Robot_Sfx__Mvt_Tread_Backward_Loop_Stop":"Stop__Robot_Vic_Sfx__Tread_Loop_Stop",
      "Play__Robot_Sfx__Scan_Stop_Bell":"Play__Robot_Sfx__Scan_Single"}
LOOP_START={"Play__Robot_Sfx__Mvt_Tread_Forward_Start","Play__Robot_Sfx__Mvt_Tread_Backward_Loop_Play"}
LOOP_STOP={"Play__Robot_Sfx__Mvt_Tread_Forward_Stop","Stop__Robot_Sfx__Mvt_Tread_Backward_Loop_Stop"}
done=[]; skipped=[]
for f in glob.glob(D+"/config/engine/animations/*.json"):
    t=open(f).read(); used={k for k in SWAP if k in t}
    if not used: continue
    if (used & LOOP_START) and not (used & LOOP_STOP):
        # one-shot spin-up in Cozmo: play Vector's tread loop and stop it 600 ms later
        a=json.loads(t); name=next(iter(a)); kf=a[name]; extra=[]
        for k in kf:
            if k.get("Name")=="RobotAudioKeyFrame" and any(n in LOOP_START for n in k.get("audioName",[])):
                st=dict(k); st["audioName"]=["Stop__Robot_Vic_Sfx__Tread_Loop_Stop"]; st["audioEventId"]=[_fnv("Stop__Robot_Vic_Sfx__Tread_Loop_Stop")]
                st["triggerTime_ms"]=k["triggerTime_ms"]+600; st["probability"]=1.0; st["hasAlts"]=False; extra.append(st)
        aud=[k for k in kf if k.get("Name")=="RobotAudioKeyFrame"]+extra
        aud.sort(key=lambda k:k["triggerTime_ms"]); it=iter(aud)
        kf=[next(it) if k.get("Name")=="RobotAudioKeyFrame" else k for k in kf]+list(it)
        a[name]=kf; t=json.dumps(a,indent=2); skipped.append(os.path.basename(f))
    for old in used:
        t=t.replace('"%s"'%old,'"%s"'%SWAP[old]); t=_re.sub(r"\b%d\b"%_fnv(old),str(_fnv(SWAP[old])),t)
    if used: open(f,"w").write(t); done.append(os.path.basename(f))
print("sound swaps applied in",len(done),"animations; spin-up stop added in:",skipped)
open(OUT+"/swapped.txt","w").write("\n".join(done))
shutil.rmtree(M)
