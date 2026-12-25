#!/usr/bin/env python3
"""An event defined in two sound packs keeps the first one the robot loads. When that first copy plays nothing
(its sound is in no pack) and a later pack has a working copy, drop the broken copy so the working one is used."""
import json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from merge_banks import chunks, pack, hirc_parse, hirc_pack

S = sys.argv[1]
order = [b["path"] for b in json.load(open(os.path.join(S, "SoundbankBundleInfo.json")))]
banks = {}
for b in order:
    p = os.path.join(S, b)
    if os.path.exists(p):
        chs = chunks(open(p, "rb").read())
        h = next((d for t, d in chs if t == b"HIRC"), None)
        if h is not None: banks[b] = (chs, hirc_parse(h))
known = {i for _, (_, objs) in banks.items() for i, _ in objs}
actions = {i: r for _, (_, objs) in banks.items() for i, r in objs if r[0] == 3}

def plays(ev):
    """False if every play action of the event points at an object that exists in no pack"""
    n = ev[9]; ts = []
    for a in struct.unpack_from("<%dI" % n, ev, 10):
        r = actions.get(a)
        if r and struct.unpack_from("<H", r, 9)[0] == 0x0403: ts.append(struct.unpack_from("<I", r, 11)[0])
    return not ts or any(t in known for t in ts)

defs = {}
for b in order:
    if b in banks:
        for i, r in banks[b][1]:
            if r[0] == 4: defs.setdefault(i, []).append((b, r))
drop = {}
for i, ds in defs.items():
    if len(ds) > 1 and not plays(ds[0][1]) and any(plays(r) for _, r in ds[1:]):
        for b, r in ds:
            if plays(r): break
            drop.setdefault(b, set()).add(i)
for b, ids in drop.items():
    chs, objs = banks[b]
    objs = [(i, r) for i, r in objs if i not in ids]
    open(os.path.join(S, b), "wb").write(pack([(t, hirc_pack(objs) if t == b"HIRC" else d) for t, d in chs]))
print("broken duplicate events dropped:", sum(len(v) for v in drop.values()), {b: len(v) for b, v in drop.items()})
