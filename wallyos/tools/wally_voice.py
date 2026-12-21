#!/usr/bin/env python3
"""Vector's own voice as raw material for Wally's sounds: find the media behind a sound event in the loaded
sound packs and decode it (Wwise PCM and Wwise IMA ADPCM) to float samples."""
import glob, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from merge_banks import chunks, hirc_parse, fnv1

DUMP = os.environ.get("WALLYOS_ROOT", "/mnt/media/builder/projects/wireos") + "/banks-work/wireos/all.txt"   # wwiser dump: container children
_db = None

WIREOS = (os.environ.get("WALLYOS_ROOT", "/mnt/media/builder/projects/wireos") + "/banks-work/wireos",                      # WireOS's own sound packs
          os.environ.get("WALLYOS_ROOT", "/mnt/media/builder/projects/wireos") + "/wire-os-victor/EXTERNALS/victor-audio-assets/victor_robot/victor_linux")

def _load(sound_dir):
    """sound_dir: one folder, or (banks folder, folder with the streamed .wem files)"""
    global _db
    if _db and _db["dir"] == sound_dir:
        return _db
    dirs = sound_dir if isinstance(sound_dir, tuple) else (sound_dir,)
    objs, media = {}, {}
    for f in glob.glob(dirs[0] + "/**/*.bnk", recursive=True):
        c = dict(chunks(open(f, "rb").read()))
        if b"HIRC" in c:
            for i, r in hirc_parse(c[b"HIRC"]):
                objs.setdefault(i, r)
        if b"DIDX" in c and b"DATA" in c:
            d = c[b"DIDX"]
            for k in range(0, len(d), 12):
                m, o, l = struct.unpack_from("<III", d, k)
                media.setdefault(m, c[b"DATA"][o:o + l])
    kids, cur = {}, None
    for line in open(DUMP, errors="replace"):
        m = re.search(r"sid\s+ulID = (\d+)$", line.rstrip())
        if m: cur = int(m.group(1)); continue
        m = re.search(r"(?:ulChildID|ChildID) = (\d+)", line)
        if m and cur: kids.setdefault(cur, []).append(int(m.group(1)))
    wems = {}
    for d in dirs:
        for f in glob.glob(d + "/**/*.wem", recursive=True):
            wems.setdefault(int(os.path.basename(f)[:-4]), f)
    _db = dict(dir=sound_dir, objs=objs, media=media, kids=kids, wems=wems)
    return _db

def _sounds(db, oid, seen=None):
    seen = seen or set()
    if oid in seen or oid not in db["objs"]:
        return []
    seen.add(oid); r = db["objs"][oid]
    if r[0] == 2:
        return [oid]
    kids = db["kids"].get(oid)
    if not kids:   # not in the dump: children are the object ids that appear inside the container body
        kids = [k for k in {struct.unpack_from("<I", r, j)[0] for j in range(5, len(r) - 3)} if k != oid and k in db["objs"]
                and db["objs"][k][0] in (2, 5, 6, 9) and k != struct.unpack_from("<I", r, 5)[0]]
    out = []
    for k in sorted(kids):
        out += _sounds(db, k, seen)
    return out

def sources(sound_dir, event_name):
    """(sound id, wem bytes) for every playable sound behind a play event"""
    db = _load(sound_dir)
    e = db["objs"].get(fnv1(event_name.lower()))
    if not e:
        return []
    n = e[9]; acts = struct.unpack_from("<%dI" % n, e, 10)
    out = []
    for a in acts:
        ar = db["objs"].get(a)
        if not ar or struct.unpack_from("<H", ar, 9)[0] != 0x0403:
            continue
        for sid in _sounds(db, struct.unpack_from("<I", ar, 11)[0]):
            s = db["objs"][sid]
            stream, src = s[13], struct.unpack_from("<I", s, 14)[0]
            data = db["media"].get(src) if stream == 0 else None
            if data is None and src in db["wems"]:
                data = open(db["wems"][src], "rb").read()
            if data:
                out.append((sid, data))
    return out

_STEP = [7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97, 107,
         118, 130, 143, 157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449, 494, 544, 598, 658, 724, 796, 876, 963,
         1060, 1166, 1282, 1411, 1552, 1707, 1878, 2066, 2272, 2499, 2749, 3024, 3327, 3660, 4026, 4428, 4871, 5358, 5894,
         6484, 7132, 7845, 8630, 9493, 10442, 11487, 12635, 13899, 15289, 16818, 18500, 20350, 22385, 24623, 27086, 29794, 32767]
_IDX = [-1, -1, -1, -1, 2, 4, 6, 8]

def _ima_block(b, low_first=True):
    pred, idx = struct.unpack_from("<hB", b, 0); idx = min(88, idx)
    out = [pred]
    for byte in b[4:]:
        for nib in ((byte & 15, byte >> 4) if low_first else (byte >> 4, byte & 15)):
            step = _STEP[idx]; diff = step >> 3
            if nib & 4: diff += step
            if nib & 2: diff += step >> 1
            if nib & 1: diff += step >> 2
            pred = max(-32768, min(32767, pred - diff if nib & 8 else pred + diff))
            idx = max(0, min(88, idx + _IDX[nib & 7]))
            out.append(pred)
    return out

def decode(wem):
    """-> (samples as floats -1..1, sample rate); mono mix"""
    i = 12; fmt = data = None
    while i + 8 <= len(wem):
        cid, size = wem[i:i + 4], struct.unpack_from("<I", wem, i + 4)[0]
        if cid == b"fmt ": fmt = wem[i + 8:i + 8 + size]
        if cid == b"data": data = wem[i + 8:i + 8 + size]
        i += 8 + size + (size & 1)
    tag, ch, rate = struct.unpack_from("<HHI", fmt, 0); align, bits = struct.unpack_from("<HH", fmt, 12)
    if tag in (0xFFFE, 1) and bits == 16:
        s = struct.unpack("<%dh" % (len(data) // 2), data[:len(data) // 2 * 2])
        return [sum(s[k:k + ch]) / ch / 32768 for k in range(0, len(s), ch)], rate
    if tag == 2:
        per = align // ch if ch > 1 else align
        out = []
        for k in range(0, len(data) - align + 1, align):
            blk = data[k:k + align]
            chans = [_ima_block(blk[c * per:(c + 1) * per]) for c in range(ch)]
            out += [sum(x) / ch / 32768 for x in zip(*chans)]
        return out, rate
    raise ValueError("codec %#x not supported" % tag)

def voice(sound_dir, event_name, which=0):
    """decoded samples (48 kHz) of one of the sounds behind an event"""
    src = sources(sound_dir, event_name)
    if not src:
        raise KeyError(event_name)
    x, rate = decode(src[which % len(src)][1])
    return resample(x, 48000 / rate) if rate != 48000 else x

def resample(x, factor):
    """factor > 1: longer and lower; < 1: shorter and higher (like a tape speed change)"""
    n = int(len(x) * factor); out = []
    for i in range(n):
        p = i / factor; j = int(p); f = p - j
        out.append(x[j] * (1 - f) + (x[j + 1] if j + 1 < len(x) else 0) * f)
    return out

def pitch(x, semitones):
    return resample(x, 2 ** (-semitones / 12))

if __name__ == "__main__":
    d = sys.argv[1]
    for name in sys.argv[2:]:
        src = sources(d, name)
        info = []
        for sid, w in src:
            tag = struct.unpack_from("<H", w, 20)[0]
            try:
                x, r = decode(w); info.append("%#x %dHz %.2fs" % (tag, r, len(x) / r))
            except Exception as e:
                info.append("%#x %s" % (tag, e))
        print(name.replace("Play__Robot_Vo__", ""), len(src), info[:4])
