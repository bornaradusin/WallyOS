#!/usr/bin/env python3
"""Wally_Sounds.bnk: Wally's own sound effects, synthesised in Vector's style (bright electronic chirps,
blips and pitch glides) and packed as Wwise events -> play actions -> embedded PCM sounds.
The objects are copied from an embedded-PCM sound of Vector's Performances bank, so the new sounds go
through the same parent mixer (volume, bus, effects) as his own. Original sounds, no recordings.
Usage: wally_sounds.py <sound folder> [preview_dir]"""
import json, math, os, random, struct, sys, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from merge_banks import chunks, pack, hirc_parse, hirc_pack, fnv1

SR = 48000
BANK = "Wally_Sounds"
TEMPLATE_BANK, TEMPLATE_SOUND = "Performances.bnk", 160748060

# ---------- synthesis ----------
def voice(segs, harm=(1.0, 0.25, 0.1), vib=(0, 0), breath=0.0, crush=0, seed=1):
    """segs: (dur_s, f_start, f_end, amp_start, amp_end); phase-continuous glides; Vector-like bright tone"""
    rnd = random.Random(seed); out = []; ph = 0.0; t = 0.0; lp = 0.0
    for dur, f0, f1, a0, a1 in segs:
        n = int(dur * SR)
        for i in range(n):
            u = i / max(1, n - 1)
            f = f0 * (f1 / f0) ** u if f0 > 0 and f1 > 0 else 0
            f *= 1 + vib[1] * math.sin(2 * math.pi * vib[0] * t)
            ph += 2 * math.pi * f / SR
            a = a0 + (a1 - a0) * u
            s = sum(h * math.sin(ph * (k + 1)) for k, h in enumerate(harm)) if f else 0.0
            if breath:
                lp += 0.15 * (rnd.uniform(-1, 1) - lp); s += breath * lp * 3
            out.append(a * s); t += 1 / SR
    # click-free edges
    e = int(0.004 * SR)
    for i in range(min(e, len(out))): out[i] *= i / e; out[-1 - i] *= i / e
    if crush:   # light sample-and-hold grit, like Vector's digital voice
        out = [out[i - i % crush] for i in range(len(out))]
    return out

def gap(d): return [(d, 0, 0, 0, 0)]

SOUNDS = {
    # curious "hm-hmm?": a low blip, then a rising questioning glide with a little wobble
    "Play__Wally_Sfx__Hmm_Curious": lambda: voice([(0.11, 540, 600, .6, .5)] + gap(0.05) + [(0.24, 560, 980, .55, .35)], vib=(7, .02), crush=3),
    # hiccup: tiny upward hop
    "Play__Wally_Sfx__Hiccup": lambda: voice([(0.025, 700, 900, .2, .8), (0.06, 900, 1600, .8, 0)], harm=(1, .35, .15), crush=2, seed=3),
    # relieved sigh: soft falling tone with breath
    "Play__Wally_Sfx__Sigh_Relief": lambda: voice([(0.12, 640, 600, 0, .45), (0.55, 600, 330, .45, 0)], harm=(1, .15), breath=.12, seed=5),
    # yawn: rises, opens up, then a long sleepy fall
    "Play__Wally_Sfx__Yawn": lambda: voice([(0.35, 380, 760, .1, .55), (0.25, 760, 820, .55, .5), (0.75, 820, 260, .5, 0)],
                                           harm=(1, .45, .25, .1), vib=(5, .015), breath=.08, seed=7),
    # stretch effort: small strained buzzy rise
    "Play__Wally_Sfx__Stretch_Effort": lambda: voice([(0.45, 300, 470, .25, .5), (0.12, 470, 440, .5, 0)], harm=(1, .6, .4, .25), vib=(18, .03), crush=4, seed=9),
    # peekaboo pop: bright "boop!"
    "Play__Wally_Sfx__Peekaboo_Pop": lambda: voice([(0.02, 880, 1000, .2, .9), (0.13, 1000, 1350, .9, 0)], harm=(1, .3), seed=11),
}

# --- second set (moods, exploring, with you) ---
def notes(seq, harm=(1, .3, .12), crush=2, seed=21):
    segs = []
    for f, d in seq:
        segs += [(0.012, f * .97, f, 0, .7), (d, f, f * 1.01, .7, .45), (0.02, f, f, .45, 0)] if f else gap(d)
    return voice(segs, harm=harm, crush=crush, seed=seed)

SOUNDS.update({
    # happy tune: bouncy rising blips
    "Play__Wally_Sfx__Happy_Tune": lambda: notes([(660, .09), (0, .03), (830, .09), (0, .03), (990, .09), (0, .05), (880, .08), (0, .03), (1320, .2)]),
    # grumble: low buzzy wobble ending in a short "hmph"
    "Play__Wally_Sfx__Grumble_Hmph": lambda: voice([(0.5, 210, 180, .3, .45), (0.06, 0, 0, 0, 0), (0.05, 520, 560, .2, .8), (0.13, 560, 300, .8, 0)],
                                                   harm=(1, .7, .5, .3), vib=(14, .05), crush=5, seed=23),
    # lonely "hel-lo?": soft falling then questioning rise
    "Play__Wally_Sfx__Lonely_Hello": lambda: voice([(0.18, 620, 560, .1, .45), (0.06, 0, 0, 0, 0), (0.34, 470, 690, .4, 0)],
                                                   harm=(1, .2, .06), vib=(6, .02), breath=.05, seed=25),
    # proud ta-da
    "Play__Wally_Sfx__Proud_Tada": lambda: notes([(784, .07), (0, .04), (1047, .32)], harm=(1, .45, .25, .1), seed=27),
    # sniff-sniff: little breathy bursts
    "Play__Wally_Sfx__Sniff": lambda: voice([(0.07, 0, 0, 0, .6), (0.05, 0, 0, .6, 0), (0.06, 0, 0, 0, 0),
                                              (0.07, 0, 0, 0, .7), (0.06, 0, 0, .7, 0), (0.05, 0, 0, 0, 0), (0.1, 0, 0, .5, 0)],
                                             breath=1.0, seed=29),
    # startled squeak
    "Play__Wally_Sfx__Startle_Squeak": lambda: voice([(0.03, 900, 1900, .3, .9), (0.12, 1900, 1500, .9, 0)], harm=(1, .25), seed=31),
    # dreamy hum: soft, slow warble
    "Play__Wally_Sfx__Dreamy_Hum": lambda: voice([(0.3, 330, 392, 0, .3), (0.5, 392, 349, .3, .3), (0.6, 349, 294, .3, 0)],
                                                 harm=(1, .1), vib=(4.5, .025), breath=.04, seed=33),
    # patrol "be-boop"
    "Play__Wally_Sfx__Patrol_Beep": lambda: notes([(988, .07), (0, .05), (740, .14)], harm=(1, .5, .3, .2), crush=3, seed=35),
    # shy giggle: three tiny falling blips
    "Play__Wally_Sfx__Shy_Giggle": lambda: notes([(1250, .05), (0, .04), (1120, .05), (0, .04), (1000, .07)], harm=(1, .2), seed=37),
    # pick-me chirps: excited rising chirps
    "Play__Wally_Sfx__PickMe_Chirps": lambda: voice([(0.09, 700, 1150, .2, .8), (0.05, 0, 0, 0, 0), (0.09, 780, 1300, .2, .8),
                                                     (0.05, 0, 0, 0, 0), (0.14, 860, 1500, .2, 0)], harm=(1, .3, .1), crush=2, seed=39),
})

def pcm16(samples, peak=0.7):
    m = max(1e-9, max(abs(s) for s in samples))
    return b"".join(struct.pack("<h", int(32767 * peak * s / m)) for s in samples)

def wem(data):
    # same layout as Vector's own PCM .wem files (WAVE_FORMAT_EXTENSIBLE, mono, 16-bit, JUNK, data)
    fmt = struct.pack("<HHIIHHHHI", 0xFFFE, 1, SR, SR * 2, 2, 16, 6, 0, 0x4101)
    body = b"WAVE" + b"fmt " + struct.pack("<I", len(fmt)) + fmt + b"JUNK" + struct.pack("<I", 4) + b"\0" * 4 \
           + b"data" + struct.pack("<I", len(data)) + data
    return b"RIFF" + struct.pack("<I", len(body)) + body

# ---------- bank ----------
def build(sound_dir, preview=None):
    tb = dict(chunks(open(os.path.join(sound_dir, TEMPLATE_BANK), "rb").read()))
    objs = dict(hirc_parse(tb[b"HIRC"]))
    s_tpl = objs[TEMPLATE_SOUND]
    a_tpl = next(r for i, r in objs.items() if r[0] == 3 and struct.unpack_from("<I", r, 11)[0] == TEMPLATE_SOUND)
    bank_id = fnv1(BANK.lower())
    bkhd = bytearray(tb[b"BKHD"]); struct.pack_into("<I", bkhd, 4, bank_id)
    sounds, actions, events, media = [], [], [], []
    for name, make in SOUNDS.items():
        data = wem(pcm16(make()))
        if preview:
            w = wave.open(os.path.join(preview, name.split("__")[-1] + ".wav"), "wb"); w.setnchannels(1); w.setsampwidth(2)
            w.setframerate(SR); w.writeframes(data[data.index(b"data") + 8:]); w.close()
        eid, aid, sid, mid = fnv1(name.lower()), fnv1("wally_a_" + name.lower()), fnv1("wally_s_" + name.lower()), fnv1("wally_m_" + name.lower())
        s = bytearray(s_tpl); struct.pack_into("<I", s, 5, sid); struct.pack_into("<I", s, 14, mid); struct.pack_into("<I", s, 18, len(data))
        a = bytearray(a_tpl); struct.pack_into("<I", a, 5, aid); struct.pack_into("<I", a, 11, sid); struct.pack_into("<I", a, len(a) - 4, bank_id)
        e = bytes([4]) + struct.pack("<I", 9) + struct.pack("<I", eid) + bytes([1]) + struct.pack("<I", aid)
        sounds.append((sid, bytes(s))); actions.append((aid, bytes(a))); events.append((eid, e)); media.append((mid, data))
    didx, blob = b"", b""
    for mid, data in sorted(media):
        blob += b"\0" * (-len(blob) % 16)
        didx += struct.pack("<III", mid, len(blob), len(data)); blob += data
    out = pack([(b"BKHD", bytes(bkhd)), (b"DIDX", didx), (b"DATA", blob), (b"HIRC", hirc_pack(sounds + actions + events))])
    open(os.path.join(sound_dir, BANK + ".bnk"), "wb").write(out)
    # load it with the other sound packs
    p = os.path.join(sound_dir, "SoundbankBundleInfo.json"); d = json.load(open(p))
    if not any(b["soundbank_name"] == BANK for b in d):
        d.append({"bundle_name": BANK, "language": "SFX", "path": BANK + ".bnk", "soundbank_name": BANK})
        json.dump(d, open(p, "w"))
    print(BANK, "sounds:", len(SOUNDS), "| bytes:", len(out))

if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
