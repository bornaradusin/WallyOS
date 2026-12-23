#!/usr/bin/env python3
"""Back-light packs for WallyOS: copies the collected packs (projects/wallyos/lightpacks, see its README and CREDITS)
into resources/config/engine/lights/lightPacks/, which ships in /anki.

  lightPacks/<id>/pack.json                 id, name, credit
  lightPacks/<id>/backpackLights/**.json    only the lights that differ from WallyOS's own (vic-anim swaps those in)
  lightPacks/patterns/pNNN.json             the pattern library for "custom" (colour-free), with a short label
  lightPacks/patterns/index.json            id, label, credit for wire-pod's page
  lightPacks/CREDITS.md

WallyOS's own lights stay in config/engine/lights/backpackLights/ (the "wallyos" pack); extras/ files are left out
(WallyOS has no trigger for them). Usage: lightpacks.py [lightpacks folder]"""
import json, os, shutil, sys

ROOT = os.environ.get("WALLYOS_ROOT", "/mnt/media/builder/projects/wallyos")
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "lightpacks")
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OWN = os.path.join(REPO, "resources/config/engine/lights/backpackLights")
OUT = os.path.join(REPO, "resources/config/engine/lights/lightPacks")

PACKS = {   # id -> (name on wire-pod's page, credit)
    "anki":      ("Anki (original)", "Anki Vector original lights (also 1.6/1.7/1.8-rebuild)"),
    "wireos":    ("WireOS", "WireOS, os-vector/wire-os-victor (kercre123, Switch-modder)"),
    "viccyware": ("Viccyware", "Viccyware, The-Viccyware-Group/Viccyware"),
    "purplos":   ("purplOS", "purplOS, purpl-org/purplOS (froggitti)"),
    "redos":     ("redOS", "redOS, purpl-org/redOS (froggitti)"),
    "rainbos":   ("RainbOS", "RainbOS, gamingtimevr/new-victor"),
    "claudos":   ("ClaudOS", "ClaudOS, Claudix29/claud-os-victor (claudix29)"),
}
# short names for the pattern library (the collected names are generated from the first state that used them)
LABELS = {
    "p001": "Off", "p002": "Steady", "p003": "Shimmer", "p004": "Fill up", "p005": "Top light pulse",
    "p006": "Slow blink", "p007": "Beat flash", "p008": "Ripple", "p009": "Steady, no fade", "p010": "Dim with a flash",
    "p011": "Middle flicker", "p012": "Slow alternate", "p013": "Rare wink", "p014": "Outer sweep",
    "p015": "Soft alternate", "p016": "Chase", "p017": "Slow sweep", "p018": "Fast sweep", "p019": "Soft steady",
    "p020": "Gentle wave", "p021": "Slow pulse", "p022": "Soft middle flicker", "p023": "Reverse chase",
    "p024": "Ends blink", "p025": "Quick chase", "p026": "Long sweep", "p027": "Snappy sweep", "p028": "Gentle sweep",
    "p029": "Breathe", "p030": "Colour wave", "p031": "Strong middle flicker", "p032": "Fill up, dimmed",
    "p033": "Colour chase", "p034": "Very slow breathe", "p035": "Fade pulse", "p036": "Half pulse",
    "p037": "Slow bounce", "p038": "Seesaw", "p039": "Slow alternate glow", "p040": "Running lights",
    "p041": "Colour flicker", "p042": "Sleepy pulse",
}
KEEP = ("onLevels", "offLevels", "onPeriod_ms", "offPeriod_ms", "transitionOnPeriod_ms", "transitionOffPeriod_ms",
        "offset", "originallyMulticolour", "originalOnColors", "originalOffColors")

def lights(folder):
    out = {}
    for d, _, files in os.walk(folder):
        for f in files:
            if f.endswith(".json"):
                p = os.path.join(d, f)
                out[os.path.relpath(p, folder)] = json.load(open(p))
    return out

def dump(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="\n") as f:
        json.dump(obj, f, indent=1)
        f.write("\n")

def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    own = lights(OWN)
    for pid, (name, credit) in PACKS.items():
        pack = lights(os.path.join(SRC, "packs", pid, "backpackLights"))
        missing = sorted(set(own) - set(pack))
        if missing:
            raise SystemExit("%s: missing %s" % (pid, missing))
        diff = {rel: v for rel, v in pack.items() if rel in own and v != own[rel]}
        for rel, v in diff.items():
            dump(v, os.path.join(OUT, pid, "backpackLights", rel))
        dump({"id": pid, "name": name, "credit": credit}, os.path.join(OUT, pid, "pack.json"))
        print("%-10s %2d of %d lights differ from WallyOS's" % (pid, len(diff), len(own)))
    index = []
    for p in json.load(open(os.path.join(SRC, "patterns", "index.json"))):
        pid = p["id"]
        src = json.load(open(os.path.join(SRC, "patterns", pid + ".json")))
        credit = p["credit"].split(" (")[0]
        pat = {"id": pid, "label": LABELS[pid], "credit": credit}
        pat.update({k: src[k] for k in KEEP if k in src})
        dump(pat, os.path.join(OUT, "patterns", pid + ".json"))
        index.append({"id": pid, "label": LABELS[pid], "credit": credit,
                      "twoColours": bool(src.get("originallyMulticolour")) and src["onLevels"] == src["offLevels"]})
    dump(index, os.path.join(OUT, "patterns", "index.json"))
    shutil.copy2(os.path.join(SRC, "CREDITS.md"), os.path.join(OUT, "CREDITS.md"))
    print("patterns:", len(index))

if __name__ == "__main__":
    main()
