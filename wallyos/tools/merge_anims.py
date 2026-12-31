#!/usr/bin/env python3
"""WallyOS animation merge: Viccyware first, WireOS fills the gaps, one copy of every clip.

Mirrors what the real build does (project/buildScripts/dependencies.py + DEPS):
  * animation .tar files are unpacked and compiled to .bin; ready-made .bin files ship as they are
  * the animation manifest = every compiled clip + every JSON clip in config/engine/animations
Rules applied per clip name:
  1. engine JSON clips win (Viccyware's, then WireOS's original ones for names Viccyware lacks)
  2. compiled clips: Viccyware's, then WireOS's for names nobody else has
  3. a compiled clip that an engine JSON clip replaces is left out, so nothing is loaded twice
Non-animation files (groups, sprites, composite images): Viccyware's, WireOS fills missing paths.
Alexa's clips, groups and face pictures are left out (WallyOS has no Alexa; nothing else uses them).
Output mirrors the robot's assets layout in banks-work/anim-merge/robot."""
import os, sys, shutil, tarfile, json, glob, subprocess, tempfile, re
ROOT = os.environ.get("WALLYOS_ROOT", "/mnt/media/builder/projects/wallyos")
REPO = ROOT + "/wallyos"
WIREOS_BASE = "ebf38c28"                     # stock WireOS commit WallyOS started from
VI = ROOT + "/viccyware-assets/EXTERNALS/animation-assets"
WO = REPO + "/EXTERNALS/animation-assets"
VE = REPO + "/resources/config/engine/animations"   # Viccyware engine JSON clips (came in with the merge)
OUT = ROOT + "/banks-work/anim-merge"; M = OUT + "/src"; D = OUT + "/robot"
sys.path.insert(0, REPO + "/project/buildScripts"); os.chdir(REPO + "/project/buildScripts")
import dependencies as dep, binary_conversion as bc, validate_anim_data as vad
FLATC = os.path.join(dep.get_flatc_dir(), "flatc")
shutil.rmtree(OUT, ignore_errors=True); os.makedirs(M); os.makedirs(D + "/assets/animations")
os.makedirs(D + "/config/engine/animations")
TMP = tempfile.mkdtemp(dir=OUT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # merge_banks, below

# ---------- Alexa (removed from WallyOS): its clips, groups and face pictures are not shipped
def alexa_clip(n): return n.startswith("anim_avs_")
def alexa_group(rel): return os.path.basename(rel).startswith("ag_avs_") or rel.split(os.sep)[:2] == ["animationGroups", "AVS"]
def alexa_sprite(rel): return re.search(r"(^|/)face_(alexa|avs)", rel.replace(os.sep, "/")) is not None
alexa_left_out = {"clips": 0, "files": 0}

# ---------- 1. engine JSON clips: Viccyware, then WireOS's originals for missing names
subprocess.run(f"git -C {REPO} archive {WIREOS_BASE} resources/config/engine/animations | tar -x -C {TMP}",
               shell=True, check=True)
WE = TMP + "/resources/config/engine/animations"
engine = {}                                   # clip name -> source
for src, base in (("viccy", VE), ("wireos", WE)):
    for f in sorted(glob.glob(base + "/*.json")):
        dj = json.load(open(f)); names = list(dj)
        if any(alexa_clip(n) for n in names):
            alexa_left_out["clips"] += len(names); continue
        if any(n in engine for n in names):
            continue                          # Viccyware already has this clip
        shutil.copy2(f, D + "/config/engine/animations/")
        for n in names: engine[n] = src
print("engine json clips:", sum(v == "viccy" for v in engine.values()), "viccy,",
      sum(v == "wireos" for v in engine.values()), "wireos fill")

# ---------- 2. compiled clips
def clip_length(kf):                          # same rule as validate_anim_data.get_anim_length
    return max([k.get("triggerTime_ms", 0) + k.get("durationTime_ms", 0)
                for arr in kf.values() for k in arr] + [0])

def decode_bin(path):
    o = tempfile.mkdtemp(dir=TMP)
    subprocess.run([FLATC, "--json", "--raw-binary", "--strict-json", "-o", o, bc.SCHEMA_FILE, "--", path],
                   check=True, capture_output=True)
    return json.load(open(glob.glob(o + "/*.json")[0]))["clips"]

def encode_clips(clips, bin_name):
    o = tempfile.mkdtemp(dir=TMP); j = o + "/" + bin_name[:-4] + ".json"
    json.dump({"clips": clips}, open(j, "w"))
    subprocess.run([FLATC, "-o", o, "-b", bc.SCHEMA_FILE, j], check=True, capture_output=True)
    shutil.move(o + "/" + bin_name, D + "/assets/animations/" + bin_name)

mapping = {}; stats = {"bins": 0, "rebuilt_without_dups": 0, "dropped_all_dup": 0, "dup_clips_left_out": 0}
def add_tar(tar, bin_name, taken, src):
    """compile a .tar of JSON clips, keeping only clips nobody has yet"""
    o = tempfile.mkdtemp(dir=TMP)
    with tarfile.open(tar) as t:
        mem = [m for m in t.getmembers() if m.name.endswith(".json")]
        t.extractall(o, members=mem, **({"filter": "fully_trusted"} if sys.version_info >= (3, 12) else {}))
    keep = []
    for m in mem:
        p = os.path.join(o, m.name); nl = vad.get_anim_name_and_length(p)
        if any(alexa_clip(n) for n in nl): alexa_left_out["clips"] += len(nl); continue
        if any(n in taken for n in nl): stats["dup_clips_left_out"] += len(nl); continue
        keep.append(p); mapping.update(nl); taken.update(nl)
    if not keep: stats["dropped_all_dup"] += 1; return
    if len(keep) < len(mem): stats["rebuilt_without_dups"] += 1
    dep.convert_json_to_binary(keep, bin_name, D + "/assets/animations", dep.get_flatc_dir())
    if not os.path.isfile(D + "/assets/animations/" + bin_name):
        sys.exit("compile failed: " + tar)
    stats["bins"] += 1

def add_bin(path, bin_name, taken, src):
    """committed .bin: ship as is, or rebuilt without clips somebody else already has"""
    clips = decode_bin(path)
    alexa = [c for c in clips if alexa_clip(c["Name"])]
    alexa_left_out["clips"] += len(alexa)
    clips = [c for c in clips if not alexa_clip(c["Name"])]
    if not clips: return
    keep = [c for c in clips if c["Name"] not in taken]
    stats["dup_clips_left_out"] += len(clips) - len(keep)
    if not keep: stats["dropped_all_dup"] += 1; return
    for c in keep: mapping[c["Name"]] = clip_length(c["keyframes"]); taken.add(c["Name"])
    if len(keep) == len(clips): shutil.copy2(path, D + "/assets/animations/" + bin_name)
    else: encode_clips(keep, bin_name); stats["rebuilt_without_dups"] += 1
    stats["bins"] += 1

def out_name(name):
    """never let one compiled file overwrite another (sources differ in letter case)"""
    n, i = name.lower(), 2
    while os.path.exists(D + "/assets/animations/" + n): n = name.lower()[:-4] + "_%d.bin" % i; i += 1
    return n

taken = set(engine)
for src, base in (("viccy", VI), ("wireos", WO)):
    a = base + "/animations"
    for t in sorted(glob.glob(a + "/*.tar")):        # sources first (what the build compiles)
        add_tar(t, out_name(os.path.basename(t)[:-4] + ".bin"), taken, src)
    for b in sorted(glob.glob(a + "/*.bin")):        # then committed compiled files: only clips nobody has
        add_bin(b, out_name(os.path.basename(b)), taken, src)
print("compiled:", stats)

# ---------- 3. everything else: Viccyware first, WireOS fills missing paths
def files(base):
    out = set()
    for d, _, fs in os.walk(base):
        if os.path.relpath(d, base).split(os.sep)[0] == "animations": continue
        for f in fs:
            r = os.path.relpath(os.path.join(d, f), base)
            if alexa_group(r) or alexa_sprite(r): alexa_left_out["files"] += 1; continue
            out.add(r)
    return out
vf, wf = files(VI), files(WO)
for base, rels in ((VI, vf), (WO, wf - vf)):
    for r in rels:
        os.makedirs(os.path.dirname(os.path.join(M, r)) or M, exist_ok=True)
        shutil.copy2(os.path.join(base, r), os.path.join(M, r))
print("other files: viccy", len(vf), "wireos fill", len(wf - vf))
for sub in dep.UNPACK_INTO_SUBDIR:
    for t in sorted(glob.glob(f"{M}/sprites/{sub}/*.tar")): dep.unpack_tarball(t, put_in_subdir=True)
for p in sorted(glob.glob(M + "/sprites/**/*", recursive=True)):   # Alexa pictures that came out of a sprite tarball
    if alexa_sprite(os.path.relpath(p, M)) and os.path.lexists(p):
        shutil.rmtree(p) if os.path.isdir(p) else os.remove(p); alexa_left_out["files"] += 1
print("Alexa left out:", alexa_left_out)
for sub in ("animationGroups", "sprites", "compositeImageResources"):
    shutil.copytree(M + "/" + sub, D + "/assets/" + sub, ignore=shutil.ignore_patterns("*.tar"))

# ---------- 3b. animation groups: every entry must be a real clip
def jl(p): return json.loads(re.sub(r'(?m)^\s*//.*$', '', open(p, encoding="utf-8", errors="ignore").read()))
refs = set(re.findall(r"ag_[A-Za-z0-9_]+", subprocess.run(
    ["git", "-C", REPO, "grep", "-h", "-I", "-o", "-E", "ag_[A-Za-z0-9_]+", "--", "resources", "engine", "animProcess", "clad"],
    capture_output=True, text=True).stdout))
wo_groups = {os.path.basename(p)[:-5]: p for p in glob.glob(WO + "/animationGroups/**/*.json", recursive=True)}
valid = lambda n: n == "_PROCEDURAL_" or n in taken
gstat = {"ok": 0, "pruned": 0, "wireos_group": 0, "dropped_unused": 0, "BROKEN_AND_USED": []}
for p in glob.glob(D + "/assets/animationGroups/**/*.json", recursive=True):
    g = os.path.basename(p)[:-5]; d = jl(p); ents = d.get("Animations", [])
    good = [a for a in ents if valid(a["Name"])]
    if len(good) == len(ents): gstat["ok"] += 1; continue
    if good:
        d["Animations"] = good; json.dump(d, open(p, "w"), indent=2); gstat["pruned"] += 1; continue
    w = wo_groups.get(g)
    wgood = [a for a in jl(w).get("Animations", []) if valid(a["Name"])] if w else []
    if wgood:
        wd = jl(w); wd["Animations"] = wgood; json.dump(wd, open(p, "w"), indent=2); gstat["wireos_group"] += 1
    elif g not in refs:
        os.remove(p); gstat["dropped_unused"] += 1
    else:
        gstat["BROKEN_AND_USED"].append(g)
print("groups:", gstat)

# ---------- 3c. sprite sequences: list only frames that exist (Anki's knowledgegraph list names 3 missing frames)
trimmed = []
for dfn in glob.glob(D + "/assets/sprites/spriteSequences/*/definition.json"):
    d = json.loads(re.sub(r'(?m)^\s*//.*$', '', open(dfn).read())); folder = os.path.dirname(dfn); changed = False
    for seg in d.get("sequence", []):
        fl = seg.get("fileList")
        if fl:
            ok = [f for f in fl if os.path.exists(os.path.join(folder, f))]
            if len(ok) != len(fl): seg["fileList"] = ok; changed = True
    if changed: json.dump(d, open(dfn, "w"), indent=2); trimmed.append(os.path.basename(folder))
print("sprite sequences with missing frames trimmed:", trimmed)

# ---------- 4. sound swaps for Cozmo sounds that exist in no pack (Viccyware is silent there too)
def _fnv(s):
    h = 2166136261
    for c in s.lower().encode(): h = (h * 16777619) & 0xffffffff; h ^= c
    return h
SWAP = {"Play__Robot_Sfx__Mvt_Tread_Forward_Start": "Play__Robot_Vic_Sfx__Tread_Loop_Play",
        "Play__Robot_Sfx__Mvt_Tread_Forward_Stop": "Stop__Robot_Vic_Sfx__Tread_Loop_Stop",
        "Play__Robot_Sfx__Mvt_Tread_Backward_Loop_Play": "Play__Robot_Vic_Sfx__Tread_Loop_Play",
        "Stop__Robot_Sfx__Mvt_Tread_Backward_Loop_Stop": "Stop__Robot_Vic_Sfx__Tread_Loop_Stop",
        "Play__Robot_Sfx__Scan_Stop_Bell": "Play__Robot_Sfx__Scan_Single"}
LOOP_START = {"Play__Robot_Sfx__Mvt_Tread_Forward_Start", "Play__Robot_Sfx__Mvt_Tread_Backward_Loop_Play"}
LOOP_STOP = {"Play__Robot_Sfx__Mvt_Tread_Forward_Stop", "Stop__Robot_Sfx__Mvt_Tread_Backward_Loop_Stop"}
done = []; spun = []
for f in glob.glob(D + "/config/engine/animations/*.json"):
    t = open(f).read(); used = {k for k in SWAP if k in t}
    if not used: continue
    if (used & LOOP_START) and not (used & LOOP_STOP):
        # one-shot spin-up in Cozmo: play Vector's tread loop and stop it 600 ms later
        a = json.loads(t); name = next(iter(a)); kf = a[name]; extra = []
        for k in kf:
            if k.get("Name") == "RobotAudioKeyFrame" and any(n in LOOP_START for n in k.get("audioName", [])):
                st = dict(k); st["audioName"] = ["Stop__Robot_Vic_Sfx__Tread_Loop_Stop"]
                st["audioEventId"] = [_fnv("Stop__Robot_Vic_Sfx__Tread_Loop_Stop")]
                st["triggerTime_ms"] = k["triggerTime_ms"] + 600; st["probability"] = 1.0; st["hasAlts"] = False
                extra.append(st)
        aud = [k for k in kf if k.get("Name") == "RobotAudioKeyFrame"] + extra
        aud.sort(key=lambda k: k["triggerTime_ms"]); it = iter(aud)
        kf = [next(it) if k.get("Name") == "RobotAudioKeyFrame" else k for k in kf] + list(it)
        a[name] = kf; t = json.dumps(a, indent=2); spun.append(os.path.basename(f))
    for old in used:
        t = t.replace('"%s"' % old, '"%s"' % SWAP[old]); t = re.sub(r"\b%d\b" % _fnv(old), str(_fnv(SWAP[old])), t)
    open(f, "w").write(t); done.append(os.path.basename(f))
print("sound swaps applied in", len(done), "animations; spin-up stop added in", len(spun))

# ---------- 4b. audio keyframes with a named event but no event id (Viccyware's upgrade reactions):
#            the id is the Wwise hash of the name; fill it only if that event is in the loaded sound packs
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from merge_banks import chunks, hirc_parse
loaded = set()
for f in glob.glob(ROOT + "/banks-work/sound-test/**/*.bnk", recursive=True):
    c = dict(chunks(open(f, "rb").read()))
    if b"HIRC" in c: loaded |= {i for i, r in hirc_parse(c[b"HIRC"]) if r[0] == 4}
filled, unknown = [], []
for f in glob.glob(D + "/config/engine/animations/*.json"):
    d = json.load(open(f)); changed = False
    for name, kf in d.items():
        for k in kf:
            for g in (k.get("eventGroups") or []) if k.get("Name") == "RobotAudioKeyFrame" else []:
                ids = g.get("eventIds") or [None] * len(g.get("audioName", []))
                for i, ev in enumerate(g.get("audioName", [])):
                    if ids[i] is None:
                        if _fnv(ev) in loaded: ids[i] = _fnv(ev); filled.append((name, ev)); changed = True
                        else: unknown.append((name, ev))
                g["eventIds"] = ids
    if changed: json.dump(d, open(f, "w"), indent=2)
print("audio event ids filled:", len(filled), "| events not in any sound pack:", unknown)

# ---------- 5. manifest, exactly like the build: compiled clips + engine JSON clips
dep.write_animation_manifest(D + "/assets", mapping, [D + "/config/engine/animations"])
n = len(json.load(open(D + "/assets/anim_manifest.json")))
print("manifest clips:", n, "| compiled:", len(mapping), "| engine json:", len(engine))
shutil.rmtree(M); shutil.rmtree(TMP)
