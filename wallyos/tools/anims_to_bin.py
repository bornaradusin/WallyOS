#!/usr/bin/env python3
"""WallyOS: turn the engine JSON animations (config/engine/animations/*.json) into the binary format
vic-anim also reads, so they load faster at boot.

A clip is converted only if it stays the same animation. For every clip:
  1. the JSON is read the way vic-anim's JSON loader reads it (cannedAnimLib: Animation::DefineFromJson,
     keyframe.cpp SetMembersFromJson, jsoncpp asInt/asUInt/asFloat)
  2. a .bin is written (flatc + resources/config/cozmo_anim.fbs)
  3. the .bin bytes are read back with a FlatBuffers reader, the way the binary loader reads them
     (Animation::DefineFromFlatBuf, SetMembersFromFlatBuf)
  4. both results are compared value by value (every keyframe of every track, trigger times, durations,
     audio events/volumes/probabilities, sprite/face image names, events, body motion, eye parameters as
     32-bit floats). Only a clip with zero differences replaces its JSON file; anything else stays JSON.
Clips that can't be made identical (e.g. body speeds with decimals: the binary stores whole numbers;
sprite-box clips: the JSON loader rescales them on Xray hardware) stay JSON.

usage: anims_to_bin.py <animations dir> [schema.fbs] [flatc]"""
import json, math, os, struct, subprocess, sys, tempfile, shutil, collections

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
DIR = sys.argv[1]
SCHEMA = sys.argv[2] if len(sys.argv) > 2 else os.path.join(REPO, "resources/config/cozmo_anim.fbs")
if len(sys.argv) > 3:
    FLATC = sys.argv[3]
else:
    sys.path.insert(0, os.path.join(REPO, "project/buildScripts"))
    cwd = os.getcwd(); os.chdir(os.path.join(REPO, "project/buildScripts"))
    import dependencies as dep
    FLATC = os.path.join(dep.get_flatc_dir(), "flatc"); os.chdir(cwd)


class Keep(Exception):
    """this clip stays JSON"""


def f32(x):
    return struct.unpack("<f", struct.pack("<f", x))[0]


def num(v, what):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise Keep("%s is not a number" % what)
    if isinstance(v, float) and not math.isfinite(v):
        raise Keep("%s is not finite" % what)
    return v


def as_int(v, what, lo, hi):          # jsoncpp asInt()/asUInt(): whole part, then the C++ member type
    v = num(v, what)
    i = int(v)                          # truncates toward zero, like Int(real)
    if not lo <= i <= hi:
        raise Keep("%s=%r out of range" % (what, v))
    return i


U32 = (0, 2**32 - 1); U16 = (0, 2**16 - 1); S16 = (-2**15, 2**15 - 1); U8 = (0, 255); S8 = (-128, 127)


def as_f32(v, what):
    return f32(num(v, what))


def f32list(v, what):
    if not isinstance(v, list):
        raise Keep("%s is not a list" % what)
    return [as_f32(x, what) for x in v]


# ---------------------------------------------------------------- JSON loader model
def json_trigger(k, what):
    if "triggerTime_ms" not in k:
        raise Keep("%s: no triggerTime_ms" % what)
    return as_int(k["triggerTime_ms"], what + ".triggerTime_ms", *U32)


def need(k, f, what):
    if k.get(f) is None:
        raise Keep("%s: no %s" % (what, f))
    return k[f]


def json_audio(k, what):
    refs = []
    if "audioEventId" in k:                                  # SetMembersFromDeprecatedJson
        vol = as_f32(k["volume"], what) if k.get("volume") is not None else 1.0
        ids = k["audioEventId"]
        if isinstance(ids, list):
            p = k.get("probability")
            if isinstance(p, list):
                probs = [as_f32(x, what) for x in p]
            elif p is not None:
                probs = [as_f32(p, what)]
            else:
                probs = []
            if not probs and ids:
                probs = [f32(f32(1.0) / f32(len(ids)))] * len(ids)
            elif len(probs) != len(ids):
                raise Keep("%s: probability count" % what)
            tot = 0.0
            for x in probs:
                tot = f32(tot + x)
                if tot > 1.0:
                    raise Keep("%s: probabilities > 1" % what)
            ev = []
            for i, e in enumerate(ids):
                e = as_int(e, what + ".id", *U32)
                if e == 0:
                    continue
                ev.append((e, vol, probs[i]))
            if not ev:
                raise Keep("%s: empty event group (binary loader would refuse it)" % what)
            refs.append(("events", tuple(ev)))
        else:
            p = as_f32(k["probability"], what) if k.get("probability") is not None else 1.0
            e = as_int(ids, what + ".id", *U32)
            if e == 0:
                raise Keep("%s: invalid event" % what)
            refs.append(("events", ((e, vol, p),)))
        return refs
    for s in (k.get("states") if isinstance(k.get("states"), list) else []):
        g = as_int(s.get("stateGroupId", 0), what, *U32); st = as_int(s.get("stateId", 0), what, *U32)
        if g != 0 and st != 0:
            refs.append(("state", g, st))
    for s in (k.get("switches") if isinstance(k.get("switches"), list) else []):
        g = as_int(s.get("switchGroupId", 0), what, *U32); st = as_int(s.get("stateId", 0), what, *U32)
        if g != 0 and st != 0:
            refs.append(("switch", g, st))
    for s in (k.get("parameters") if isinstance(k.get("parameters"), list) else []):
        pid = as_int(s.get("parameterID", 0), what, *U32)
        if pid == 0:
            continue
        refs.append(("param", pid, as_f32(s.get("value", 0.0), what), as_int(s.get("time_ms", 0), what, *U32),
                     as_int(s.get("curveType", 0), what, *U8)))
    for g in (k.get("eventGroups") if isinstance(k.get("eventGroups"), list) else []):
        ids, vols, probs = g.get("eventIds") or [], g.get("volumes") or [], g.get("probabilities") or []
        if not (isinstance(ids, list) and isinstance(vols, list) and isinstance(probs, list)):
            raise Keep("%s: event group lists" % what)
        if not (len(ids) == len(vols) == len(probs)):
            continue
        tot = 0.0
        for x in probs:
            tot = f32(tot + as_f32(x, what))
            if tot > 1.0:
                raise Keep("%s: probabilities > 1" % what)
        ev = []
        for i, e in enumerate(ids):
            e = as_int(e, what + ".id", *U32)
            if e == 0:
                continue
            ev.append((e, as_f32(vols[i], what), as_f32(probs[i], what)))
        if not ev:
            raise Keep("%s: empty event group" % what)
        refs.append(("events", tuple(ev)))
    return refs


def json_color(k, f, what):
    v = k.get(f)
    if not (isinstance(v, list) and len(v) in (3, 4)):
        raise Keep("%s: %s is not a 3/4 number list" % (what, f))
    return tuple(f32list(v, what))


def model_json(clip):
    """state vic-anim builds from the JSON keyframes (inputs to the shared track/face/audio code)"""
    t = collections.defaultdict(list)
    for i, k in enumerate(clip):
        if not isinstance(k, dict) or not isinstance(k.get("Name"), str):
            raise Keep("frame %d has no Name" % i)
        n = k["Name"]; w = "%s[%d]" % (n, i)
        if n == "DeviceAudioKeyFrame":
            continue                                         # the loader ignores it
        if n == "SpriteBoxKeyFrame":
            raise Keep("sprite box (JSON loader rescales it on Xray)")
        if n == "FaceAnimationKeyFrame":
            a = need(k, "animName", w)
            if not isinstance(a, str):
                raise Keep(w + ": animName")
            t[n].append((as_int(need(k, "triggerTime_ms", w), w, *U32), a))
            continue
        trig = json_trigger(k, w)
        if n == "HeadAngleKeyFrame":
            t[n].append((trig, as_int(need(k, "durationTime_ms", w), w, *U32), as_int(need(k, "angle_deg", w), w, *S8),
                         as_int(need(k, "angleVariability_deg", w), w, *U8)))
        elif n == "LiftHeightKeyFrame":
            t[n].append((trig, as_int(need(k, "durationTime_ms", w), w, *U32), as_int(need(k, "height_mm", w), w, *U8),
                         as_int(need(k, "heightVariability_mm", w), w, *U8)))
        elif n == "ProceduralFaceKeyFrame":
            if not isinstance(k.get("leftEye"), list) or not isinstance(k.get("rightEye"), list):
                raise Keep(w + ": eye lists")
            ang = as_f32(k["faceAngle"], w) if k.get("faceAngle") is not None else 0.0
            if k.get("faceCenterX") is not None and k.get("faceCenterY") is not None:
                cen = (as_f32(k["faceCenterX"], w), as_f32(k["faceCenterY"], w))
            else:
                cen = (0.0, 0.0)
            if k.get("faceScaleX") is not None and k.get("faceScaleY") is not None:
                sca = (as_f32(k["faceScaleX"], w), as_f32(k["faceScaleY"], w))
            else:
                sca = (1.0, 1.0)
            scan = as_f32(k["scanlineOpacity"], w) if k.get("scanlineOpacity") is not None else 1.0  # kProcFace_DefaultScanlineOpacity
            t[n].append((trig, tuple(f32list(k["leftEye"], w)), tuple(f32list(k["rightEye"], w)), ang, cen, sca, scan))
        elif n == "RobotAudioKeyFrame":
            t[n].append((trig, tuple(json_audio(k, w))))
        elif n == "BackpackLightsKeyFrame":
            t[n].append((trig, as_int(need(k, "durationTime_ms", w), w, *U32),
                         json_color(k, "Front", w), json_color(k, "Middle", w), json_color(k, "Back", w)))
        elif n == "EventKeyFrame":
            e = k.get("event_id")
            if not isinstance(e, str):
                raise Keep(w + ": event_id")
            t[n].append((trig, e))
        elif n == "BodyMotionKeyFrame":
            dur = as_int(need(k, "durationTime_ms", w), w, *U32)
            spd = as_f32(need(k, "speed", w), w)
            r = need(k, "radius_mm", w)
            if isinstance(r, str):
                if any(c.isdigit() for c in r):
                    raise Keep(w + ": radius string with digits")
                rad = ("str", r)
            else:
                rad = ("num", as_int(r, w, *S16))
            if spd != int(spd) or not S16[0] <= spd <= S16[1]:
                raise Keep(w + ": speed %r has decimals (binary stores whole numbers)" % spd)
            t[n].append((trig, dur, spd, rad))
        elif n == "RecordHeadingKeyFrame":
            t[n].append((trig,))
        elif n == "TurnToRecordedHeadingKeyFrame":
            t[n].append((trig, as_int(need(k, "durationTime_ms", w), w, *U32), as_int(need(k, "offset_deg", w), w, *S16),
                         as_int(need(k, "speed_degPerSec", w), w, *S16), as_int(need(k, "accel_degPerSec2", w), w, *S16),
                         as_int(need(k, "decel_degPerSec2", w), w, *S16), as_int(need(k, "tolerance_deg", w), w, *U16),
                         as_int(need(k, "numHalfRevs", w), w, *U16), bool(need(k, "useShortestDir", w))))
            if not isinstance(k["useShortestDir"], bool):
                raise Keep(w + ": useShortestDir")
        else:
            raise Keep("unknown keyframe " + n)
    return dict(t)


# ---------------------------------------------------------------- JSON for flatc, built from the model
def fb_clip(name, m):
    kf = {}
    for n, rows in m.items():
        out = []
        for r in rows:
            if n == "HeadAngleKeyFrame":
                out.append({"triggerTime_ms": r[0], "durationTime_ms": r[1], "angle_deg": r[2], "angleVariability_deg": r[3]})
            elif n == "LiftHeightKeyFrame":
                out.append({"triggerTime_ms": r[0], "durationTime_ms": r[1], "height_mm": r[2], "heightVariability_mm": r[3]})
            elif n == "ProceduralFaceKeyFrame":
                out.append({"triggerTime_ms": r[0], "leftEye": list(r[1]), "rightEye": list(r[2]), "faceAngle": r[3],
                            "faceCenterX": r[4][0], "faceCenterY": r[4][1], "faceScaleX": r[5][0], "faceScaleY": r[5][1],
                            "scanlineOpacity": r[6]})
            elif n == "RobotAudioKeyFrame":
                d = {"triggerTime_ms": r[0], "eventGroups": [], "states": [], "switches": [], "parameters": []}
                for ref in r[1]:
                    if ref[0] == "events":
                        d["eventGroups"].append({"eventIds": [e[0] for e in ref[1]], "volumes": [e[1] for e in ref[1]],
                                                 "probabilities": [e[2] for e in ref[1]]})
                    elif ref[0] == "state":
                        d["states"].append({"stateGroupId": ref[1], "stateId": ref[2]})
                    elif ref[0] == "switch":
                        d["switches"].append({"switchGroupId": ref[1], "stateId": ref[2]})
                    else:
                        d["parameters"].append({"parameterID": ref[1], "value": ref[2], "time_ms": ref[3], "curveType": ref[4]})
                out.append(d)
            elif n == "BackpackLightsKeyFrame":
                out.append({"triggerTime_ms": r[0], "durationTime_ms": r[1], "Front": list(r[2]), "Middle": list(r[3]), "Back": list(r[4])})
            elif n == "FaceAnimationKeyFrame":
                out.append({"triggerTime_ms": r[0], "animName": r[1]})
            elif n == "EventKeyFrame":
                out.append({"triggerTime_ms": r[0], "event_id": r[1]})
            elif n == "BodyMotionKeyFrame":
                out.append({"triggerTime_ms": r[0], "durationTime_ms": r[1], "speed": int(r[2]),
                            "radius_mm": r[3][1] if r[3][0] == "str" else str(r[3][1])})
            elif n == "RecordHeadingKeyFrame":
                out.append({"triggerTime_ms": r[0]})
            elif n == "TurnToRecordedHeadingKeyFrame":
                out.append({"triggerTime_ms": r[0], "durationTime_ms": r[1], "offset_deg": r[2], "speed_degPerSec": r[3],
                            "accel_degPerSec2": r[4], "decel_degPerSec2": r[5], "tolerance_deg": r[6], "numHalfRevs": r[7],
                            "useShortestDir": r[8]})
        kf[n] = out
    return {"Name": name, "keyframes": kf}


# ---------------------------------------------------------------- FlatBuffers reader + binary loader model
class Tab:
    def __init__(s, b, pos):
        s.b, s.pos = b, pos
        s.vt = pos - struct.unpack_from("<i", b, pos)[0]
        s.vlen = struct.unpack_from("<H", b, s.vt)[0]

    def off(s, i):
        o = 4 + 2 * i
        return struct.unpack_from("<H", s.b, s.vt + o)[0] if o < s.vlen else 0

    def sc(s, i, fmt, default):
        o = s.off(i)
        return struct.unpack_from("<" + fmt, s.b, s.pos + o)[0] if o else default

    def ref(s, i):
        o = s.off(i)
        if not o:
            return None
        p = s.pos + o
        return p + struct.unpack_from("<I", s.b, p)[0]

    def string(s, i):
        p = s.ref(i)
        if p is None:
            return None
        n = struct.unpack_from("<I", s.b, p)[0]
        return s.b[p + 4:p + 4 + n].decode()

    def vec(s, i, fmt):
        p = s.ref(i)
        if p is None:
            return None
        n = struct.unpack_from("<I", s.b, p)[0]
        return list(struct.unpack_from("<%d%s" % (n, fmt), s.b, p + 4))

    def tabs(s, i):
        p = s.ref(i)
        if p is None:
            return None
        n = struct.unpack_from("<I", s.b, p)[0]
        return [Tab(s.b, p + 4 + 4 * j + struct.unpack_from("<I", s.b, p + 4 + 4 * j)[0]) for j in range(n)]


def atoi(s):
    s = s.lstrip(" \t\n\r\f\v"); sign = 1; i = 0
    if s[:1] in "+-":
        sign = -1 if s[0] == "-" else 1; i = 1
    n = 0
    while i < len(s) and s[i].isdigit():
        n = n * 10 + int(s[i]); i += 1
    return sign * n


def model_bin(path):
    b = open(path, "rb").read()
    root = Tab(b, struct.unpack_from("<I", b, 0)[0])
    out = {}
    for c in root.tabs(0) or []:
        kfs = Tab(b, c.ref(1))
        t = collections.defaultdict(list)
        for r in kfs.tabs(2) or []:
            t["HeadAngleKeyFrame"].append((r.sc(0, "I", 0), r.sc(1, "I", 0), r.sc(2, "b", 0), r.sc(3, "B", 0)))
        for r in kfs.tabs(0) or []:
            t["LiftHeightKeyFrame"].append((r.sc(0, "I", 0), r.sc(1, "I", 0), r.sc(2, "B", 0), r.sc(3, "B", 0)))
        for r in kfs.tabs(1) or []:
            t["ProceduralFaceKeyFrame"].append((r.sc(0, "I", 0), tuple(r.vec(6, "f")), tuple(r.vec(7, "f")), r.sc(1, "f", 0.0),
                                                (r.sc(2, "f", 0.0), r.sc(3, "f", 0.0)), (r.sc(4, "f", 1.0), r.sc(5, "f", 1.0)),
                                                r.sc(8, "f", 1.0)))
        for r in kfs.tabs(3) or []:
            refs = []
            for s in r.tabs(2) or []:
                if s.sc(0, "I", 0) and s.sc(1, "I", 0):
                    refs.append(("state", s.sc(0, "I", 0), s.sc(1, "I", 0)))
            for s in r.tabs(3) or []:
                if s.sc(0, "I", 0) and s.sc(1, "I", 0):
                    refs.append(("switch", s.sc(0, "I", 0), s.sc(1, "I", 0)))
            for s in r.tabs(4) or []:
                if s.sc(0, "I", 0):
                    refs.append(("param", s.sc(0, "I", 0), s.sc(1, "f", 0.0), s.sc(2, "I", 0), s.sc(3, "B", 0)))
            for g in r.tabs(1) or []:
                ids, vols, probs = g.vec(0, "I"), g.vec(1, "f"), g.vec(2, "f")
                if ids is None or vols is None or probs is None:
                    raise Keep("binary event group with a missing list (would crash)")
                if not (len(ids) == len(vols) == len(probs)):
                    continue
                ev = tuple((e, vols[i], probs[i]) for i, e in enumerate(ids) if e != 0)
                if not ev:
                    raise Keep("binary: empty event group")
                refs.append(("events", ev))
            t["RobotAudioKeyFrame"].append((r.sc(0, "I", 0), tuple(refs)))
        for r in kfs.tabs(4) or []:
            cols = [r.vec(i, "f") for i in (2, 3, 4)]
            if any(x is None or len(x) not in (3, 4) for x in cols):
                raise Keep("binary backpack colour list")
            t["BackpackLightsKeyFrame"].append((r.sc(0, "I", 0), r.sc(1, "I", 0)) + tuple(tuple(x) for x in cols))
        for r in kfs.tabs(5) or []:
            t["FaceAnimationKeyFrame"].append((r.sc(0, "I", 0), r.string(1)))
        for r in kfs.tabs(6) or []:
            t["EventKeyFrame"].append((r.sc(0, "I", 0), r.string(1)))
        for r in kfs.tabs(7) or []:
            rs = r.string(2)
            if any(ch.isdigit() for ch in rs):            # has_any_digits -> atoi, SafeNumericCast to s16
                rad = ("num", max(S16[0], min(S16[1], atoi(rs))))
            else:
                rad = ("str", rs)
            t["BodyMotionKeyFrame"].append((r.sc(0, "I", 0), r.sc(1, "I", 0), float(r.sc(3, "h", 0)), rad))
        for r in kfs.tabs(8) or []:
            t["RecordHeadingKeyFrame"].append((r.sc(0, "I", 0),))
        for r in kfs.tabs(9) or []:
            t["TurnToRecordedHeadingKeyFrame"].append((r.sc(0, "I", 0), r.sc(1, "I", 0), r.sc(2, "h", 0), r.sc(3, "h", 0),
                                                       r.sc(4, "h", 1000), r.sc(5, "h", 1000), r.sc(6, "H", 2),
                                                       r.sc(7, "H", 0), bool(r.sc(8, "B", 0))))
        if kfs.tabs(10):
            raise Keep("binary has sprite boxes")
        out[c.string(0)] = {k: v for k, v in t.items() if v}
    return out


def no_constant(c):
    raise Keep("NaN/Infinity in JSON")


def diff(a, b, path=""):
    """list of differences; floats must be bit-identical"""
    if type(a) != type(b) and not (isinstance(a, (int, float)) and isinstance(b, (int, float))):
        return ["%s: %r vs %r" % (path, a, b)]
    if isinstance(a, dict):
        d = []
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                d.append("%s/%s: only in %s" % (path, k, "json" if k in a else "bin"))
            else:
                d += diff(a[k], b[k], path + "/" + str(k))
        return d
    if isinstance(a, (list, tuple)):
        if len(a) != len(b):
            return ["%s: length %d vs %d" % (path, len(a), len(b))]
        d = []
        for i, (x, y) in enumerate(zip(a, b)):
            d += diff(x, y, "%s[%d]" % (path, i))
        return d
    if isinstance(a, float) or isinstance(b, float):
        return [] if struct.pack("<f", a) == struct.pack("<f", b) else ["%s: %r vs %r" % (path, a, b)]
    return [] if a == b else ["%s: %r vs %r" % (path, a, b)]


def main():
    tmp = tempfile.mkdtemp()
    done, failed = 0, []
    files = sorted(f for f in os.listdir(DIR) if f.endswith(".json"))
    for f in files:
        p = os.path.join(DIR, f)
        try:
            try:
                d = json.load(open(p, encoding="utf-8"), parse_constant=no_constant)
            except ValueError:
                raise Keep("not plain JSON")
            if not isinstance(d, dict) or len(d) != 1:
                raise Keep("not exactly one clip")
            name, clip = next(iter(d.items()))
            if not isinstance(clip, list):
                raise Keep("clip is not a list")
            mj = model_json(clip)
            j = os.path.join(tmp, f[:-5] + ".json")
            json.dump({"clips": [fb_clip(name, mj)]}, open(j, "w"))
            r = subprocess.run([FLATC, "-o", tmp, "-b", SCHEMA, j], capture_output=True, text=True)
            if r.returncode:
                raise Keep("flatc: " + (r.stderr.strip().splitlines() or ["?"])[-1][:120])
            bp = os.path.join(tmp, f[:-5] + ".bin")
            mb = model_bin(bp)
            dd = diff({name: {k: v for k, v in mj.items() if v}}, mb)
            if dd:
                failed.append((f, dd[:3]))
                raise Keep("differs after conversion")
            shutil.move(bp, os.path.join(DIR, f[:-5] + ".bin"))
            os.remove(p)
            done += 1
        except Keep as e:
            kept_files.append((f, str(e)))
    shutil.rmtree(tmp)
    print("engine animations: %d converted to binary, identical after read-back; %d left as JSON" % (done, len(kept_files)))
    for f, why in kept_files:
        print("  JSON kept: %s (%s)" % (f, why))
    for f, dd in failed:
        print("  DIFFERENCE %s: %s" % (f, dd))
    return 0


kept_files = []
if __name__ == "__main__":
    sys.exit(main())
