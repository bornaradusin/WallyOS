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

# --- second set: remixed from Vector's own sounds (cut, re-pitched, recombined), mostly WireOS-only ones ---
import wally_voice as _wv
VDIR = None          # merged sound folder, set by build()
_S = "Play__Robot_Vic_Sfx__"
def _src(name, which, semis, where):
    ev = name if name.startswith("Play__") else _S + name
    x = _wv.voice(where, ev, which)
    return _wv.pitch(x, semis) if semis else x
def W(name, which=0, semis=0.0): return _src(name, which, semis, _wv.WIREOS)   # WireOS's own sound packs
def M(name, which=0, semis=0.0): return _src(name, which, semis, VDIR)         # merged packs on the robot
def cut(x, a=0.0, b=None, fade=0.012):
    x = x[int(a * SR):int(b * SR) if b else len(x)]
    f = min(int(fade * SR), len(x) // 2)
    for i in range(f):
        x[i] *= i / f; x[-1 - i] *= i / f
    return x
def amp(x, g): return [s * g for s in x]
def join(*parts, gap=0.04):
    out = []
    for p in parts:
        if isinstance(p, (int, float)): out += [0.0] * int(p * SR)
        else: out += list(p) + [0.0] * int(gap * SR)
    return out

SOUNDS.update({
    # happy tune: his happy mood sounds sung up a melody
    "Play__Wally_Sfx__Happy_Tune": lambda: join(cut(W("Tread_Happy", 0, 0), 0, .24), cut(W("Tread_Happy", 1, 4), 0, .24),
                                                cut(W("Tread_Happy", 2, 7), 0, .24), .04, cut(W("Tread_Happy_Long", 0, 5), 0, .75), gap=.03),
    # grumble + hmph: long angry mood sound, then a short angry one
    "Play__Wally_Sfx__Grumble_Hmph": lambda: join(cut(W("Tread_Angry_Long", 0, -3), 0, .7), .06, cut(W("Tread_Angry", 1, 0), 0, .28)),
    # lonely "hel-lo?": his hello greeting, softer, then a sad mood sound
    "Play__Wally_Sfx__Lonely_Hello": lambda: join(amp(cut(W("Emote_Greeting_Hello", 0, -1)), .85), .1, amp(cut(W("Tread_Sad", 0, 0), 0, .5), .7)),
    # proud ta-da: concentrate-success ding, then a long happy mood sound
    "Play__Wally_Sfx__Proud_Tada": lambda: join(cut(W("Concentrate_Success", 0, 0)), cut(W("Tread_Happy_Long", 1, 3), 0, .8), gap=.02),
    # sniff-sniff: three quick pieces of his breath, a little higher
    "Play__Wally_Sfx__Sniff": lambda: join(*(cut(M("Play__Robot_Vo__Shared_Inhale_Breath_Medium", k, 4), .05, .17, .01) for k in range(3)), gap=.07),
    # startled squeak: surprised mood sound, a bit higher
    "Play__Wally_Sfx__Startle_Squeak": lambda: cut(W("Tread_Surprised", 0, 3), 0, .38),
    # dreamy hum: his "love" feedback emote, a little lower
    "Play__Wally_Sfx__Dreamy_Hum": lambda: amp(cut(W("Emote_Feedback_Love", 0, -2), 0, None, .1), .85),
    # patrol be-boop: binary-eyes digit blip, high then low
    "Play__Wally_Sfx__Patrol_Beep": lambda: join(cut(W("Binary_Eyes_Digit", 0, 3)), cut(W("Binary_Eyes_Digit", 0, -3)), gap=.05),
    # shy giggle: little happy mood bits, up high
    "Play__Wally_Sfx__Shy_Giggle": lambda: join(cut(W("Tread_Happy", 3, 6), 0, .15), cut(W("Tread_Happy", 4, 5), 0, .15),
                                                cut(W("Tread_Happy", 5, 4), 0, .18), gap=.03),
    # pick-me chirps: curious mood sound three times, rising
    "Play__Wally_Sfx__PickMe_Chirps": lambda: join(*(cut(W("Tread_Curious", k, s), 0, .22) for k, s in enumerate((0, 3, 6))), gap=.05),
})

# --- third set (synthesised, Vector-style): sneeze, humming tunes, giggle, gasp, ta-da, beatbox, found-you and
# the sounds for the games. Hums use public-domain melodies from his own songbook.
def noise(dur, a0, a1, lp=0.3, hp=0.0, seed=1):
    """filtered noise: one-pole low-pass lp (0..1, higher = brighter); hp subtracts a slower low-pass"""
    rnd = random.Random(seed); n = int(dur * SR); out = []; l1 = 0.0; l2 = 0.0
    for i in range(n):
        u = i / max(1, n - 1); x = rnd.uniform(-1, 1)
        l1 += lp * (x - l1); l2 += hp * (l1 - l2)
        out.append((a0 + (a1 - a0) * u) * (l1 - l2 if hp else l1))
    e = min(int(0.003 * SR), n // 2)
    for i in range(e): out[i] *= i / e; out[-1 - i] *= i / e
    return out

def mix(length, *parts):
    """parts: (start_s, samples[, gain])"""
    out = [0.0] * int(length * SR)
    for p in parts:
        t, x = p[0], p[1]; g = p[2] if len(p) > 2 else 1.0; o = int(t * SR)
        for i, s in enumerate(x):
            if o + i < len(out): out[o + i] += g * s
    return out

def drive(x, k=2.5):
    return [math.tanh(k * s) for s in x]

NOTE = lambda m: 440.0 * 2 ** ((m - 69) / 12)

def hum(notes, root, beat, seed=1):
    """notes: (semitones from root or None for a rest, beats); soft closed-mouth tone with little glides"""
    segs = []; prev = None
    for st, b in notes:
        d = b * beat
        if st is None:
            segs += gap(d); prev = None; continue
        f = NOTE(root + st)
        g = min(0.035, d * .2)
        if prev: segs.append((g, prev, f, .42, .5))
        else: segs.append((g, f * .97, f, .1, .5))
        segs.append((d - g - 0.02, f, f, .5, .44)); segs.append((0.02, f, f, .44, .3))
        prev = f
    return voice(segs + gap(.05), harm=(1, .32, .1, .04), vib=(5.5, .012), breath=.025, crush=2, seed=seed)

C, D, E, F, G, A, B = 0, 2, 4, 5, 7, 9, 11
TUNES = {   # (melody, root midi, seconds per beat)
    # Offenbach, Galop infernal ("Can-Can")
    "CanCan": ([(C, .5), (C, .5), (D, .5), (F, .5), (E, .5), (D, .5), (G, .5), (G, .5), (G, .5), (A, .5), (E, .5), (F, .5),
                (D, .5), (D, .5), (D, .5), (F, .5), (E, .5), (D, .5), (C, .5), (12, .5), (B, .5), (A, .5), (G, .5), (F, .5),
                (E, .5), (D, .5), (C, 1)], 67, .3),
    # Grieg, In the Hall of the Mountain King
    "MountainKing": ([(0, .5), (2, .5), (3, .5), (5, .5), (7, .5), (3, .5), (7, 1), (6, .5), (2, .5), (6, 1), (5, .5), (1, .5),
                      (5, 1), (0, .5), (2, .5), (3, .5), (5, .5), (7, .5), (3, .5), (7, .5), (12, .5), (10, .5), (7, .5),
                      (3, .5), (7, .5), (10, 1.5)], 69, .32),
    # Beethoven, Symphony No. 5
    "Beethoven5": ([(7, .5), (7, .5), (7, .5), (3, 2), (None, .5), (5, .5), (5, .5), (5, .5), (2, 2.5), (None, .5),
                    (7, .5), (7, .5), (7, .5), (3, .5), (8, .5), (8, .5), (8, .5), (7, .5), (15, .5), (15, .5), (15, .5), (12, 2)], 67, .28),
    # Londonderry Air ("Danny Boy")
    "DannyBoy": ([(C - 5, .5), (D - 5, .5), (E - 5, .5), (F - 5, 1.5), (E - 5, .5), (F - 5, .5), (A - 5, .5), (G - 5, .5),
                  (F - 5, .5), (D - 5, 1.5), (C - 5, .5), (D - 5, .5), (F - 5, .5), (A - 5, .5), (B - 5, .5), (12 - 5, 2.5)], 72, .42),
    # Frere Jacques
    "FrereJacques": ([(C, 1), (D, 1), (E, 1), (C, 1), (C, 1), (D, 1), (E, 1), (C, 1), (E, 1), (F, 1), (G, 2), (E, 1), (F, 1),
                      (G, 2), (G, .5), (A, .5), (G, .5), (F, .5), (E, 1), (C, 1), (G, .5), (A, .5), (G, .5), (F, .5),
                      (E, 1), (C, 1), (C, 1), (G - 12, 1), (C, 2)], 67, .24),
}

def kick():
    n = int(.13 * SR); out = []; ph = 0.0
    for i in range(n):
        u = i / n; f = 230 * (1 - u) + 85 * u; ph += 2 * math.pi * f / SR
        out.append((1 - u) ** 2 * (math.sin(ph) + .3 * math.sin(2 * ph)))
    return out
def snare(seed): return [a + b for a, b in zip(noise(.11, .8, 0, .5, .05, seed), voice([(.11, 330, 300, .5, 0)], harm=(1, .2)))]
def hat(seed): return noise(.035, .5, 0, .9, .4, seed)
def bip(f0, f1, d=.07): return voice([(d, f0, f1, .6, .3)], harm=(1, .3, .1), crush=3)

def beatbox():
    st = .15; parts = []; rnd = random.Random(5)
    for bar in range(4):
        b0 = bar * 16 * st
        for k in range(16):
            t = b0 + k * st
            if k in (0, 6, 10): parts.append((t, kick(), 1.0))
            if k in (4, 12): parts.append((t, snare(bar * 16 + k), .8))
            if k % 2 == 0: parts.append((t, hat(k + bar), .35))
        if bar % 2 == 1:        # Vector "bip-boop" fills
            parts += [(b0 + 14 * st, bip(900, 1300), .5), (b0 + 15 * st, bip(1100, 700), .5)]
        else:
            parts.append((b0 + 8 * st, bip(700, 1000, .1), .45))
    parts.append((64 * st, kick(), 1.0)); parts.append((64 * st, bip(800, 1600, .25), .5))
    return mix(64 * st + .35, *parts)

def power_chord(f, d, mute=False):
    n = int(d * SR); out = []; ph1 = ph2 = 0.0
    for i in range(n):
        u = i / n; ph1 += 2 * math.pi * f / SR; ph2 += 2 * math.pi * f * 1.5 / SR
        s = sum(math.sin(k * ph1) / k + math.sin(k * ph2) / k for k in range(1, 7))
        env = (1 - u) ** (3 if mute else .6)
        out.append(.25 * env * s)
    return drive(out, 3.0)

def air_guitar():
    riff = [(40, .18, 1), (40, .18, 1), (43, .18, 0), (45, .36, 0), (40, .18, 1), (40, .18, 1), (46, .18, 0), (45, .36, 0),
            (40, .18, 1), (40, .18, 1), (43, .18, 0), (45, .27, 0), (43, .27, 0), (40, .9, 0)]
    parts = []; t = 0
    for m, d, mute in riff:
        parts.append((t, power_chord(NOTE(m + 12), d + .05, mute), .8)); t += d
    out = mix(t + .2, *parts)
    return [out[i - i % 3] for i in range(len(out))]       # a bit of digital grit

SOUNDS.update({
    # sneeze: "ah... ah... CHOO!" then a tiny sniffle
    "Play__Wally_Sfx__Sneeze": lambda: mix(1.7,
        (0, voice([(.35, 480, 640, .1, .45)], harm=(1, .3, .1), breath=.2, vib=(6, .01), seed=21)),
        (.55, voice([(.4, 560, 860, .15, .55)], harm=(1, .3, .1), breath=.25, vib=(7, .015), seed=22)),
        (1.05, noise(.22, 1.0, 0, .6, .05, 23), 1.1),
        (1.05, voice([(.2, 950, 320, .7, 0)], harm=(1, .5, .2), crush=3, seed=24)),
        (1.45, noise(.09, .35, 0, .35, 0, 25))),
    # giggle: quick "hee-hee-hee" bubbles, tumbling down
    "Play__Wally_Sfx__Giggle": lambda: join(*(voice([(.07, f * 1.05, f, .6, .25)], harm=(1, .35, .12), vib=(30, .03), crush=2, seed=30 + k)
                                              for k, f in enumerate((1250, 1180, 1120, 1060, 1000, 940))), gap=.045),
    # gasp: quick breath in and an "oh!"
    "Play__Wally_Sfx__Gasp": lambda: mix(.6, (0, noise(.16, .1, .6, .45, .1, 31)), (.12, voice([(.28, 520, 980, .6, .1)], harm=(1, .3, .1), crush=2, seed=32))),
    # ta-da: two bright notes, the second one held with vibrato and a sparkle
    "Play__Wally_Sfx__Tada": lambda: mix(1.1, (0, voice([(.12, NOTE(79), NOTE(79), .7, .6)], harm=(1, .35, .15, .05), crush=2)),
                                         (.16, voice([(.8, NOTE(84), NOTE(84), .8, 0)], harm=(1, .35, .15, .05), vib=(7, .02), crush=2)),
                                         (.2, voice([(.6, NOTE(96), NOTE(96), .15, 0)], harm=(1,)), .6)),
    # found you: rising "ba-da-dah!"
    "Play__Wally_Sfx__Found_You": lambda: join(voice([(.08, NOTE(76), NOTE(76), .6, .5)], harm=(1, .3, .1), crush=2),
                                               voice([(.08, NOTE(79), NOTE(79), .6, .5)], harm=(1, .3, .1), crush=2),
                                               voice([(.5, NOTE(84), NOTE(86), .7, 0)], harm=(1, .3, .1), vib=(8, .02), crush=2), gap=.03),
    "Play__Wally_Sfx__Beatbox": beatbox,
    "Play__Wally_Sfx__Air_Guitar": air_guitar,
    # tiptoe: four tiny careful steps
    "Play__Wally_Sfx__Tiptoe": lambda: join(*(voice([(.04, 1500 + 80 * (k % 2), 1400, .35, 0)], harm=(1, .2)) for k in range(4)), gap=.36),
    # tired grumble when his battery is getting low
    "Play__Wally_Sfx__Grumble_Tired": lambda: join(voice([(.9, 330, 190, .5, .35), (.3, 190, 170, .35, 0)], harm=(1, .6, .4, .2),
                                                         vib=(9, .04), breath=.06, crush=4, seed=41), .1,
                                                   noise(.5, .25, 0, .25, 0, 42)),
    # dice rattle in his "hands"
    "Play__Wally_Sfx__Dice_Rattle": lambda: mix(.9, *((random.Random(50 + k).uniform(0, .8), noise(.025, .7, 0, .85, .3, 60 + k), .7) for k in range(16))),
    # coin flick "ting"
    "Play__Wally_Sfx__Coin_Ting": lambda: mix(.9, (0, voice([(.8, 2100, 2100, .6, 0)], harm=(1, 0, .2))), (0, voice([(.6, 3170, 3170, .25, 0)], harm=(1,)))),
    # magic answer appearing: shimmering rising chord
    "Play__Wally_Sfx__Magic_Reveal": lambda: mix(1.0, *((k * .08, voice([(.7, NOTE(m), NOTE(m) * 1.01, .4, 0)], harm=(1, .2), vib=(9, .015)), .5)
                                                     for k, m in enumerate((72, 76, 79, 84)))),
    # dramatic fall (playing dead): sliding down, then a soft thump
    "Play__Wally_Sfx__Dramatic_Fall": lambda: mix(1.5, (0, voice([(1.0, 1300, 220, .6, .4)], harm=(1, .15), vib=(6, .02), seed=70)), (1.05, kick(), 1.0)),
    # pop back up: boing
    "Play__Wally_Sfx__Boing": lambda: voice([(.35, 300, 900, .7, 0)], harm=(1, .3), vib=(18, .08), crush=2),
    # dizzy whirr (chasing his tail)
    "Play__Wally_Sfx__Dizzy_Whirr": lambda: join(voice([(1.2, 500, 1100, .3, .5)], harm=(1, .3, .1), vib=(14, .05), crush=3),
                                                 voice([(.8, 900, 600, .5, 0)], harm=(1, .3), vib=(5, .08), crush=3)),
    # losing the staring contest: wah-wah-waaah
    "Play__Wally_Sfx__Lose_Wah": lambda: join(*(voice([(d, NOTE(m), NOTE(m) * (.94 if d > .5 else 1), .6, 0)], harm=(1, .45, .25, .1), vib=(6, .03 if d > .5 else .005), crush=2)
                                                for m, d in ((67, .3), (66, .3), (65, .9))), gap=.05),
    # counting beeps for hide and seek
    "Play__Wally_Sfx__Count_Beeps": lambda: join(*(voice([(.09, 880, 880, .5, .3)], harm=(1, .2), crush=2) for _ in range(3)), gap=.5),
})
for _k, (_mel, _root, _beat) in TUNES.items():
    SOUNDS["Play__Wally_Sfx__Hum_" + _k] = (lambda m=_mel, r=_root, b=_beat: hum(m, r, b))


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
    global VDIR
    VDIR = sound_dir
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
