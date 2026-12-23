#!/usr/bin/env python3
"""WallyOS: more of Anki's own sounds. Runs in overlay_assets.sh on the staging folder, after fx_variants.py and
before anims_to_bin.py. Uses only sounds that already ship in the sound banks; no new audio data.

1. Silent moments: Anki left the Wwise containers of some head/arm moves "with a mood" empty, so those
   animation moments play nothing. Their Play action is pointed at a fitting Vector head/arm movement sound
   (FILL). Only the action's target id changes; the banks keep everything else.
2. Variants: sounds that ship in the banks but that nothing plays become extra choices at existing sound
   moments (ALT: the keyframe's event group gets the variant at a share of the original's probability, so the
   original still plays most of the time), or an optional new sound moment (ADD, with its own probability).
3. The quiet "thinking" hum while he waits for an answer is stopped by the event that ends the searching
   loop (the answer has arrived), so it never talks over him.
usage: sound_variety.py <staging cozmo_resources dir>"""
import copy, glob, json, os, re, shutil, struct, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from merge_banks import chunks, pack, hirc_parse, hirc_pack, fnv1

STAGE = sys.argv[1]
SND = os.path.join(STAGE, "sound")
SCHEMA = os.path.join(REPO, "resources/config/cozmo_anim.fbs")
sys.path.insert(0, os.path.join(REPO, "project/buildScripts"))
_cwd = os.getcwd(); os.chdir(os.path.join(REPO, "project/buildScripts"))
import dependencies as dep
FLATC = os.path.join(dep.get_flatc_dir(), "flatc"); os.chdir(_cwd)

V = "Play__Robot_Vic_Sfx__"; VO = "Play__Robot_Vo__"; W = "Play__Wally_Sfx__"

# ---------- 1. silent moment -> sound it gets (same direction and length where Vector has one)
FILL = {
    "Head_Down_Long_Angry": "Head_Down_Long_Neutral", "Head_Down_Long_Curious": "Head_Down_Long_Neutral",
    "Head_Down_Micro_Angry": "Head_Up_Micro_Neutral", "Head_Down_Micro_Curious": "Head_Up_Micro_Excited",
    "Head_Down_Micro_Excited": "Head_Up_Micro_Excited", "Head_Down_Micro_Neutral": "Head_Up_Micro_Neutral",
    "Head_Down_Micro_Sad": "Head_Up_Micro_Neutral", "Head_Down_Short_Angry": "Head_Up_Short_Angry",
    "Head_Down_Short_Curious": "Head_Down_Short_Neutral", "Head_Down_Short_Effort": "Head_Down_Short_Neutral",
    "Head_Up_Long_Effort": "Head_Up_Long_Neutral", "Head_Up_Micro_Angry": "Head_Up_Micro_Neutral",
    "Head_Up_Micro_Curious": "Head_Up_Micro_Excited", "Head_Up_Micro_Sad": "Head_Up_Micro_Neutral",
    "Head_Up_Short": "Head_Up_Short_Neutral", "Head_Up_Short_Sad": "Head_Up_Long_Sad",
    "Lift_High_Down_Short_Angry": "Lift_Low_Down_Short", "Lift_High_Down_Short_Curious": "Lift_Low_Down_Short",
    "Lift_High_Down_Short_Excited": "Lift_Low_Down_Short",
    "Lift_High_Up_Long_Angry": "Lift_Low_Up_Long", "Lift_High_Up_Long_Curious": "Lift_High_Up_Long",
    "Lift_High_Up_Long_Excited": "Lift_Up_Long",
    "Lift_High_Up_Short_Angry": "Lift_Low_Up_Short", "Lift_High_Up_Short_Effort": "Lift_Low_Up_Short",
    "Lift_High_Up_Short_Sad": "Lift_Low_Up_Short",
}
for _m in ("Angry", "Curious", "Excited", "Neutral", "Sad"):
    FILL["Lift_High_Down_Long_" + _m] = "Lift_Low_Down_Long"
    FILL["Lift_High_Down_Micro_" + _m] = "Lift_High_Down_Short"
    FILL["Lift_High_Up_Micro_" + _m] = "Lift_High_Up_Short"

# ---------- 2. variants
# ALT: (clip regex, existing event(s), [(variant, share of the original's probability)], first keyframe only)
# ADD: (clip regex, time ms, [(event, probability, volume)])
ALT = [
    # frustrated / angry: Cozmo's grumbles next to Vector's angry screen sound and Wally's "hmph"
    (r".*", [V + "Scrn_Angry_Long"], [(VO + "Shared_Angry", .15), (VO + "Shared_Angry_Short", .15)], False),
    (r"anim_wally_grumpy_0\d", [W + "Grumble_Hmph"], [(VO + "Shared_Angry_Short", .3)], False),
    # surprised: the longer tread jolt
    (r".*", [V + "Tread_Surprised"], [(V + "Tread_Surprised_Long", .35)], False),
    # waking up / going to sleep
    (r"anim_gotosleep_getout_0\d", [3559153577], [(VO + "Shared_Wake_Up_P1", .35)], False),
    (r"anim_launch_wakeup_0\d", [V + "Scrn_Curious_Long"], [(VO + "Shared_Wake_Up_P1", .3)], True),
    (r"anim_gotosleep_getin_01", [3524061431], [(VO + "Gp_Guard_Dog_Yawn", .35)], False),
    (r"anim_wally_yawn_0\d", [W + "Yawn"], [(VO + "Gp_Guard_Dog_Yawn", .35)], False),
    # timer: little counting chirps among the beeps
    (r"anim_timer_beep_0\d|anim_timersup_beep_01", [V + "Timer_Beep"],
     [(VO + "Codelab_Countdown_01", .08), (VO + "Codelab_Countdown_02", .08), (VO + "Codelab_Countdown_03", .08)], False),
    # wins and losses
    (r"anim_blackjack_victor(win|bjackwin)_01", [V + "Emote_Happy_Short", V + "Emote_Happy_Long"],
     [(VO + "Gp_Shared_Win_Laugh", .15), (VO + "Gp_Shared_Win_Medium", .1), (VO + "Gp_Shared_Win_Wow_Short", .1)], False),
    (r"anim_blackjack_victor(lose|bust|bjacklose)_01", [V + "Emote_Sad_Long_Stim", V + "Emote_Sad_Short_Stim"],
     [(VO + "Gp_Shared_Lose_Level_2", .2), (VO + "Gp_Shared_Lose_Level_3", .15)], False),
    (r"anim_wally_snake_win_01", [W + "Snake_Win"], [(VO + "Gp_Shared_Win_Laugh", .3)], False),
    (r"anim_wally_tada_01", [W + "Tada"], [(VO + "Gp_Shared_Win_Wow_Short", .25)], False),
    (r"anim_wally_snake_lose_01", [W + "Aww"], [(VO + "Gp_Shared_Lose_Level_2", .3)], False),
    (r"anim_wally_stare_lose_01", [W + "Lose_Wah"], [(VO + "Gp_Shared_Lose_Level_3", .3)], False),
    # exploring: off he goes / here we are
    (r"anim_explorer_planning_getout_0\d", [V + "Scrn_Curious", V + "Scrn_Happy"], [(VO + "Gp_Explorer_Drive_Start", .25)], True),
    (r"anim_explorer_scan_short_0\d", [V + "Scrn_Curious", V + "Emote_Curious_Short_Stim", V + "Scrn_Angry"],
     [(VO + "Gp_Explorer_Drive_Stop", .2)], True),
    (r"anim_launch_wakeup_drivingloop_0\d", [V + "Scrn_Curious_Short"], [(VO + "Sparked_Driving", .25)], False),
    (r"anim_launch_wakeup_enddriving_01", [V + "Scrn_Curious"], [(VO + "Gp_Explorer_Drive_Stop", .3)], True),
    # low battery
    (r"anim_wally_low_battery_01", [W + "Grumble_Tired"], [(VO + "Nurture_Energy_Sad_Short", .2), (VO + "Nurture_Energy_Sad_Long", .2)], False),
    # petting
    (r"anim_petting_\w+", [V + "Emote_Happy_Short"], [("Play__Robot_Vic_Vo__React_Happy", .3)], False),
    # hiccups: Cozmo's hiccup among Wally's
    (r"anim_wally_hiccups_0\d", [W + "Hiccup"], [(VO + "Shared_Hiccup", .4)], False),
    # Cozmo's conducting clip names an event that doesn't exist; its sound is in the banks under _01
    (r"anim_codelab_tinyorchestra_conducting", [VO + "Codelab_Conducting"], [(VO + "Codelab_Conducting_01", 1.0)], False),
]
ADD = [
    # waiting for the AI answer: sometimes a quiet, short "hmm" (stopped when the answer arrives, see THINK_STOP)
    (r"anim_knowledgegraph_searching_getin_01", 33, [(VO + "Gp_Cs_Thinking_Medium", .35, .5)]),
    # hearing a sound while awake: sometimes a curious "huh?"
    (r"anim_rtsound_(off|on)charger_observe_\w+", 165, [(VO + "Onboarding_Curious_Huh", .25, 1.0)]),
    # power off / restart: Vector's power-off sound as the lights go out
    (r"anim_wally_poweroff_01", 2200, [(V + "Power_Off_End", 1.0, 1.0)]),
    (r"anim_wally_restart_01", 1550, [(V + "Power_Off_End", 1.0, 1.0)]),
]
THINK_STOP = ("Stop__Robot_Vic_Sfx__Knowledge_Graph_Searching_Loop_Stop", VO + "Gp_Cs_Thinking_Medium")


def eid(e): return e if isinstance(e, int) else fnv1(e.lower())


# ================= banks
def load_banks():
    banks = {}
    for f in sorted(glob.glob(SND + "/**/*.bnk", recursive=True)):
        chs = chunks(open(f, "rb").read())
        h = next((d for t, d in chs if t == b"HIRC"), None)
        if h is not None:
            banks[f] = (chs, hirc_parse(h))
    return banks

def save_bank(f, chs, objs):
    open(f, "wb").write(pack([(t, hirc_pack(objs) if t == b"HIRC" else d) for t, d in chs]))

def actions(r):
    n = r[9]; return list(struct.unpack_from("<%dI" % n, r, 10))

def banks_step():
    banks = load_banks()
    allobj = {}
    for f, (chs, objs) in banks.items():
        for i, r in objs: allobj.setdefault(i, r)

    def play_target(ev):
        r = allobj.get(eid(ev))
        if not r or r[0] != 4: return None
        for a in actions(r):
            ar = allobj.get(a)
            if ar and struct.unpack_from("<H", ar, 9)[0] == 0x0403:
                return struct.unpack_from("<I", ar, 11)[0]
        return None

    import wally_voice as wv
    filled, skipped = [], []
    retarget = {}                                   # action id -> new target
    for silent, src in FILL.items():
        e = allobj.get(eid(V + silent)); tgt = play_target(V + src)
        if not e or tgt is None or not wv.sources(SND, V + src):
            skipped.append((silent, "event or its new sound missing")); continue
        if wv.sources(SND, V + silent):
            skipped.append((silent, "plays a sound already, left alone")); continue
        for a in actions(e):
            ar = allobj.get(a)
            if ar and struct.unpack_from("<H", ar, 9)[0] == 0x0403:
                retarget[a] = tgt
        filled.append(silent)

    # stop the thinking hum with the searching loop
    stop_ev = eid(THINK_STOP[0]); think = play_target(THINK_STOP[1])
    new_act = fnv1("wally_stop_thinking_hum")
    changed = 0
    for f, (chs, objs) in banks.items():
        out = []; dirty = False
        for i, r in objs:
            if r[0] == 3 and i in retarget:
                r = bytearray(r); struct.pack_into("<I", r, 11, retarget[i]); r = bytes(r); dirty = True
            if r[0] == 4 and i == stop_ev and think is not None and new_act not in actions(r):
                acts = actions(r)
                stop = dict(objs).get(acts[0]) or allobj.get(acts[0])
                if stop and struct.unpack_from("<H", stop, 9)[0] in (0x0102, 0x0103):
                    a = bytearray(stop); struct.pack_into("<I", a, 5, new_act); struct.pack_into("<I", a, 11, think)
                    out.append((new_act, bytes(a)))
                    acts.append(new_act)
                    body = struct.pack("<I", i) + bytes([len(acts)]) + struct.pack("<%dI" % len(acts), *acts)
                    r = bytes([4]) + struct.pack("<I", len(body)) + body; dirty = True
                    print("thinking hum stopped by", THINK_STOP[0], "in", os.path.basename(f))
            out.append((i, r))
        if dirty:
            save_bank(f, chs, out); changed += 1
    print("silent moments filled:", len(filled), "| actions re-pointed:", len(retarget), "| banks changed:", changed)
    for s in skipped: print("  skipped", s)
    return filled


# ================= animations
def kf_events_json(k):
    """-> list of (kind, container) where container holds ids/probs lists we can edit"""
    out = []
    if "audioEventId" in k: out.append(("old", k))
    else:
        for g in k.get("eventGroups") or []: out.append(("grp", g))
    return out

def f32sum(xs):
    t = 0.0
    for x in xs:
        t = struct.unpack("<f", struct.pack("<f", t + struct.unpack("<f", struct.pack("<f", x))[0]))[0]
    return t

def alt_apply(ids, probs, vols, names, match, variants):
    """one event group (parallel lists, edited in place): the first matching event gives a share of its probability
    to each variant; returns True if changed"""
    for j, e in enumerate(list(ids)):
        if e not in match or probs[j] <= 0:
            continue
        add = [(eid(v), v if isinstance(v, str) else "", int(probs[j] * s * 10000) / 10000.0) for v, s in variants]
        if any(a[0] in ids for a in add):
            return False                                        # already done
        rest = round(probs[j] - sum(a[2] for a in add), 4)
        vol = vols[j]
        if rest <= 1e-4:                                        # the variant takes the whole moment
            ids.pop(j); probs.pop(j); vols.pop(j)
            if names is not None and j < len(names): names.pop(j)
            at = j
        else:
            probs[j] = rest; at = j + 1
        for n, (vid, vname, a) in enumerate(add):
            ids.insert(at + n, vid); probs.insert(at + n, a); vols.insert(at + n, vol)
            if names is not None: names.insert(at + n, vname)
        k = j if rest > 1e-4 else at
        while f32sum(probs) > 1.0:                              # the loaders refuse a group above 1
            probs[k] = round(probs[k] - 1e-4, 4)
        return True
    return False

def edit_json_clip(name, kfs):
    """engine JSON clip (list of keyframes); returns number of changes"""
    n = 0
    for rx, match, variants, first in ALT:
        if not re.fullmatch(rx, name): continue
        m = {eid(x) for x in match}
        for k in sorted([k for k in kfs if k.get("Name") == "RobotAudioKeyFrame"], key=lambda k: k.get("triggerTime_ms", 0)):
            done = False
            for kind, c in kf_events_json(k):
                if kind == "old":
                    raw = c["audioEventId"]; p = c.get("probability")
                    if isinstance(raw, list):
                        ids = list(raw)
                        probs = list(p) if isinstance(p, list) else ([p] if p is not None else [1.0 / len(ids)] * len(ids))
                    else:
                        ids = [raw]; probs = [p[0] if isinstance(p, list) else (1.0 if p is None else p)]
                    if len(probs) != len(ids):
                        continue
                    vols = [c.get("volume", 1.0)] * len(ids)
                    nm = c.get("audioName"); names = list(nm) if isinstance(nm, list) else ([nm] if isinstance(nm, str) else None)
                    if names is not None and len(names) != len(ids): names = None
                    if alt_apply(ids, probs, vols, names, m, variants):
                        c["audioEventId"] = ids; c["probability"] = probs
                        if names is not None: c["audioName"] = names
                        done = True
                else:
                    ids, probs, vols = list(c.get("eventIds") or []), list(c.get("probabilities") or []), list(c.get("volumes") or [])
                    names = list(c["audioName"]) if isinstance(c.get("audioName"), list) else None
                    if len(ids) == len(probs) == len(vols) and alt_apply(ids, probs, vols, names, m, variants):
                        c["eventIds"], c["probabilities"], c["volumes"] = ids, probs, vols
                        if names is not None: c["audioName"] = names
                        done = True
            if done:
                n += 1
                if first: break
    for rx, t, evs in ADD:
        if not re.fullmatch(rx, name): continue
        have = {eid(e) for k in kfs if k.get("Name") == "RobotAudioKeyFrame" for g in (k.get("eventGroups") or []) for e in (g.get("eventIds") or [])}
        if eid(evs[0][0]) in have: continue
        times = {k.get("triggerTime_ms", 0) for k in kfs if k.get("Name") == "RobotAudioKeyFrame"}
        while t in times: t += 33
        kfs.append({"Name": "RobotAudioKeyFrame", "triggerTime_ms": t,
                    "eventGroups": [{"audioName": [e for e, _, _ in evs], "eventIds": [eid(e) for e, _, _ in evs],
                                     "volumes": [v for _, _, v in evs], "probabilities": [p for _, p, _ in evs]}]})
        kfs.sort(key=lambda k: k.get("triggerTime_ms", 0)); n += 1
    return n

def edit_bin_clip(clip):
    name = clip["Name"]; kf = clip.setdefault("keyframes", {}); au = kf.get("RobotAudioKeyFrame") or []
    n = 0
    for rx, match, variants, first in ALT:
        if not re.fullmatch(rx, name): continue
        m = {eid(x) for x in match}
        for k in sorted(au, key=lambda k: k.get("triggerTime_ms", 0)):
            done = False
            for g in k.get("eventGroups") or []:
                ids, probs, vols = list(g.get("eventIds") or []), list(g.get("probabilities") or []), list(g.get("volumes") or [])
                if len(ids) == len(probs) == len(vols) and alt_apply(ids, probs, vols, None, m, variants):
                    g["eventIds"], g["probabilities"], g["volumes"] = ids, probs, vols; done = True
            if done:
                n += 1
                if first: break
    for rx, t, evs in ADD:
        if not re.fullmatch(rx, name): continue
        if any(eid(evs[0][0]) in (g.get("eventIds") or []) for k in au for g in (k.get("eventGroups") or [])): continue
        times = {k.get("triggerTime_ms", 0) for k in au}
        while t in times: t += 33
        au.append({"triggerTime_ms": t, "eventGroups": [{"eventIds": [eid(e) for e, _, _ in evs],
                                                         "volumes": [v for _, _, v in evs], "probabilities": [p for _, p, _ in evs]}]})
        n += 1
    if n:
        au.sort(key=lambda k: k.get("triggerTime_ms", 0)); kf["RobotAudioKeyFrame"] = au
    return n

def wanted(name):
    return any(re.fullmatch(rx, name) for rx, *_ in ALT + ADD)

def anims_step():
    total = 0; clips = 0
    # engine JSON clips
    for f in sorted(glob.glob(STAGE + "/config/engine/animations/*.json")):
        d = json.load(open(f)); ch = 0
        for name, kfs in d.items():
            c = edit_json_clip(name, kfs); ch += c; clips += bool(c)
        if ch:
            json.dump(d, open(f, "w")); total += ch
    # compiled clips (assets + engine .bin)
    tmp = tempfile.mkdtemp(prefix="sndvar")
    broad_ids = {eid(x) for rx, m, _, _ in ALT if rx == r".*" for x in m}
    try:
        for f in sorted(glob.glob(STAGE + "/assets/animations/*.bin") + glob.glob(STAGE + "/config/engine/animations/*.bin")):
            raw = open(f, "rb").read()
            # cheap pre-check: a clip name an ADD/ALT rule wants, or an event id a broad (.*) rule matches
            names = set(re.findall(rb"anim_[A-Za-z0-9_\-]+", raw))
            broad = any(struct.pack("<I", i) in raw for i in broad_ids)
            if not broad and not any(wanted(n.decode()) for n in names):
                continue
            o = tempfile.mkdtemp(dir=tmp)
            subprocess.run([FLATC, "--json", "--raw-binary", "--strict-json", "-o", o, SCHEMA, "--", f], check=True, capture_output=True)
            jf = glob.glob(o + "/*.json")[0]; d = json.load(open(jf)); ch = 0
            for c in d["clips"]:
                x = edit_bin_clip(c); ch += x; clips += bool(x)
            if not ch:
                continue
            base = os.path.basename(f)[:-4]; j = os.path.join(o, "out", base + ".json"); os.makedirs(os.path.dirname(j))
            json.dump(d, open(j, "w"))
            subprocess.run([FLATC, "-o", os.path.dirname(j), "-b", SCHEMA, j], check=True, capture_output=True)
            shutil.move(os.path.join(os.path.dirname(j), base + ".bin"), f); total += ch
    finally:
        shutil.rmtree(tmp)
    print("sound variants: %d sound moments changed in %d clips" % (total, clips))


if __name__ == "__main__":
    banks_step()
    anims_step()
