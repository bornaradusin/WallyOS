#!/bin/sh
# WallyOS: build the merged sound + animation set and put it into the build's staging folder.
# Run after build/build-v.sh, before build/deploy-v.sh.  Viccyware first, WireOS fills the gaps.
set -e
R=$(cd "$(dirname "$0")/.." && pwd)
T=$R/wallyos/tools
export WALLYOS_ROOT=${WALLYOS_ROOT:-/mnt/media/builder/projects/wallyos}
WORK=${WALLYOS_WORK:-$WALLYOS_ROOT/banks-work}
VL=${VICCY_AUDIO:-$WALLYOS_ROOT/viccyware-assets/EXTERNALS/victor-audio-assets/victor_robot/victor_linux}
WL=$R/EXTERNALS/victor-audio-assets/victor_robot/victor_linux
STAGE=${1:-$R/_build/vicos/Release/data/assets/cozmo_resources}
S=$WORK/sound-test
# --- sounds
rm -rf "$S"; mkdir -p "$S"
for z in "$VL"/*.zip; do (cd "$S" && unzip -q -o "$z"); done
python3 "$T/merge_banks.py" | tail -1
cp "$WORK/merged/Init.bnk" "$WORK/merged/Wally_TTS.bnk" "$S/"
[ -f "$S/audioBehaviorSceneEvents.json" ] || cp "$WL/audioBehaviorSceneEvents.json" "$S/"
python3 - "$VL" "$WL" "$S" <<'PY'
import json, os, shutil, sys
vl, wl, s = sys.argv[1:]
d = json.load(open(os.path.join(vl, "SoundbankBundleInfo.json")))
d.append({"bundle_name": "Wally_TTS", "language": "SFX", "path": "Wally_TTS.bnk", "soundbank_name": "Wally_TTS"})
json.dump(d, open(os.path.join(s, "SoundbankBundleInfo.json"), "w"))
have = {f for _, _, fs in os.walk(s) for f in fs if f.endswith(".wem")}
n = 0
for dp, _, fs in os.walk(wl):
    for f in fs:
        if f.endswith(".wem") and f not in have:
            rel = os.path.relpath(os.path.join(dp, f), wl)
            os.makedirs(os.path.dirname(os.path.join(s, rel)), exist_ok=True)
            shutil.copy2(os.path.join(dp, f), os.path.join(s, rel)); n += 1
print("WireOS-only streamed sounds added:", n)
PY
python3 "$T/extra_bank.py" | tail -2
python3 "$T/wally_sounds.py" "$S"
python3 "$T/fix_shadowed_events.py" "$S"
# --- animations
python3 "$T/merge_anims.py" | tail -3
# --- into the staging folder
if [ -d "$STAGE" ]; then
  rm -rf "$STAGE/sound"; cp -a "$S" "$STAGE/sound"
  A=$WORK/anim-merge/robot
  for p in assets/animations assets/animationGroups assets/sprites assets/compositeImageResources config/engine/animations; do
    rm -rf "$STAGE/$p"; cp -a "$A/$p" "$STAGE/$p"
  done
  cp "$A/assets/anim_manifest.json" "$STAGE/assets/"
  # Wally's own authored animations (originals) on top
  for f in "$R"/wallyos/animations/*.json; do [ -e "$f" ] && cp "$f" "$STAGE/config/engine/animations/"; done
  python3 "$T/add_to_manifest.py" "$STAGE/assets/anim_manifest.json" "$R"/wallyos/animations/*.json
  # Wally's boot screen (solar charge panel), drawn by the generator
  python3 "$T/gen_boot.py" "$STAGE/config/engine/animations/boot_anim.raw"
  # image sequence shown by anim_wally_solar_01 (the boot screen panel)
  python3 "$T/gen_boot.py" seq "$STAGE/config/sprites/spriteSequences" wally_solar_charge 0 110
  # face pictures for the voice games: dice, coin, rock paper scissors, magic 8-ball answers, X eyes
  python3 "$T/gen_faces.py" "$STAGE/config/sprites/spriteSequences"
  # Wild West whistle: eyes -> desert sunset with galloping cowboys -> eyes
  python3 "$T/gen_wildwest.py" seq "$STAGE/config/sprites/spriteSequences"
  # "how bad are you": red devil eyes with horns
  python3 "$T/gen_howbad.py" seq "$STAGE/config/sprites/spriteSequences"
  # screen-effect copies of stock clips (glitch, sparkle), added to the stock groups next to the originals
  python3 "$T/fx_variants.py" "$STAGE"
  # more of Anki's own sounds: silent head/arm moves get a sound, unused sounds become extra variants
  python3 "$T/sound_variety.py" "$STAGE"
  # engine JSON animations -> binary (faster boot); a clip is converted only if it reads back identical
  python3 "$T/anims_to_bin.py" "$STAGE/config/engine/animations"
  echo "WallyOS assets staged in $STAGE"
else
  echo "no staging folder at $STAGE (build first); merged sets left in $WORK"
fi
