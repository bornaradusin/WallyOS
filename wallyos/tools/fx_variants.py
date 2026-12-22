#!/usr/bin/env python3
"""WallyOS: build the screen-effect variants of stock clips (gen_fx.VARIANTS) into the staging folder.
Each variant is an exact copy of the stock clip (eyes, head, lift, body, lights, sounds) with one or two of Wally's
sounds added; vic-anim draws the effect while it plays (wallyFaceFx.cpp). The variant joins the stock animation
group next to the original clips (weight + cooldown), so the stock reactions keep playing too.
Stock clips come from the merged set: engine JSON (config/engine/animations/<clip>.json) or a compiled .bin
(assets/animations/*.bin, decoded and re-encoded with flatc + cozmo_anim.fbs). Run before anims_to_bin.py.
usage: fx_variants.py <staging cozmo_resources dir>"""
import copy, glob, json, os, subprocess, sys, tempfile, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from gen_fx import VARIANTS, GROUP_ADDS, NEW_GROUPS
from merge_banks import fnv1

STAGE = sys.argv[1]
ENG = os.path.join(STAGE, "config/engine/animations")
BINS = os.path.join(STAGE, "assets/animations")
SCHEMA = os.path.join(REPO, "resources/config/cozmo_anim.fbs")
sys.path.insert(0, os.path.join(REPO, "project/buildScripts"))
cwd = os.getcwd(); os.chdir(os.path.join(REPO, "project/buildScripts"))
import dependencies as dep
FLATC = os.path.join(dep.get_flatc_dir(), "flatc"); os.chdir(cwd)

def sound(short):
    name = "Play__Wally_Sfx__" + short
    return name, fnv1(name.lower())

def from_json(src, new, sounds):
    p = os.path.join(ENG, src + ".json")
    if not os.path.exists(p):
        return None
    kf = copy.deepcopy(json.load(open(p))[src])
    for t, short in sounds:
        n, i = sound(short)
        kf.append({"eventGroups": [{"probabilities": [1.0], "audioName": [n], "eventIds": [i], "volumes": [1.0]}],
                   "triggerTime_ms": t, "Name": "RobotAudioKeyFrame"})
    kf.sort(key=lambda k: k.get("triggerTime_ms", 0))
    json.dump({new: kf}, open(os.path.join(ENG, new + ".json"), "w"))
    return "json"

def from_bin(src, new, sounds, tmp):
    p = os.path.join(BINS, src + ".bin")
    cands = [p] if os.path.exists(p) else [f for f in glob.glob(BINS + "/*.bin") if src.encode() in open(f, "rb").read()]
    for f in cands:
        subprocess.check_call([FLATC, "--json", "--raw-binary", "--strict-json", "-o", tmp, SCHEMA, "--", f])
        d = json.load(open(os.path.join(tmp, os.path.basename(f)[:-4] + ".json")))
        clip = next((c for c in d["clips"] if c["Name"] == src), None)
        if clip is None:
            continue
        clip = copy.deepcopy(clip); clip["Name"] = new
        au = clip["keyframes"].setdefault("RobotAudioKeyFrame", [])
        for t, short in sounds:
            au.append({"triggerTime_ms": t, "eventGroups": [{"eventIds": [sound(short)[1]], "volumes": [1.0], "probabilities": [1.0]}]})
        au.sort(key=lambda k: k.get("triggerTime_ms", 0))
        j = os.path.join(tmp, new + ".json")
        json.dump({"clips": [clip]}, open(j, "w"))
        subprocess.check_call([FLATC, "-b", "-o", ENG, SCHEMA, j])
        return "bin"
    return None

man_p = os.path.join(STAGE, "assets/anim_manifest.json")
man = json.load(open(man_p)); length = {e["name"]: e["length_ms"] for e in man}
groups = {os.path.basename(p)[:-5]: p for p in glob.glob(STAGE + "/assets/animationGroups/**/*.json", recursive=True)}
tmp = tempfile.mkdtemp(prefix="fxvar")
try:
    for new, src, group, weight, cooldown, sounds, _fx in VARIANTS:
        how = from_json(src, new, sounds) or from_bin(src, new, sounds, tmp)
        if not how:
            sys.exit("fx_variants: stock clip %s not found" % src)
        if src not in length:
            sys.exit("fx_variants: %s not in the manifest" % src)
        if new not in length:
            man.append({"name": new, "length_ms": length[src]}); length[new] = length[src]
        gp = groups.get(group)
        if not gp:
            sys.exit("fx_variants: group %s not found" % group)
        g = json.load(open(gp))
        if not any(a["Name"] == new for a in g["Animations"]):
            g["Animations"].append({"Name": new, "Weight": weight, "CooldownTime_Sec": float(cooldown), "Mood": "Default"})
            json.dump(g, open(gp, "w"), indent=2)
        print("fx variant", new, "<-", src, "(%s)" % how, "in", group)
    for clip, group, weight, cooldown in GROUP_ADDS:
        if clip not in length:
            sys.exit("fx_variants: %s not in the manifest" % clip)
        g = json.load(open(groups[group]))
        if not any(a["Name"] == clip for a in g["Animations"]):
            g["Animations"].append({"Name": clip, "Weight": weight, "CooldownTime_Sec": float(cooldown), "Mood": "Default"})
            json.dump(g, open(groups[group], "w"), indent=2)
        print("fx clip", clip, "in", group)
    for group, clips in NEW_GROUPS.items():
        for clip, _ in clips:
            if clip not in length:
                sys.exit("fx_variants: %s not in the manifest" % clip)
        gp = os.path.join(STAGE, "assets/animationGroups/wally", group + ".json")
        os.makedirs(os.path.dirname(gp), exist_ok=True)
        json.dump({"Animations": [{"Name": c, "Weight": w, "CooldownTime_Sec": 0.0, "Mood": "Default"} for c, w in clips]},
                  open(gp, "w"), indent=2)
        print("fx group", group, [c for c, _ in clips])
finally:
    shutil.rmtree(tmp)
json.dump(man, open(man_p, "w"))
