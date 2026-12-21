#!/bin/sh
# WallyOS: fetch and unpack what wallyos/overlay_assets.sh needs, into $WALLYOS_ROOT next to this repo.
#   viccyware-assets/EXTERNALS   Viccyware's animations and sound packs (pinned commit)
#   tools/wwiser                 wwiser, used to read the Wwise sound banks (pinned commit)
#   banks-work/wireos, viccy     the sound banks unpacked, plus wwiser dumps of them
# Usage: WALLYOS_ROOT=<folder that holds the repo as wire-os-victor> wallyos/prepare_inputs.sh
set -e
R=$(cd "$(dirname "$0")/.." && pwd)
ROOT=${WALLYOS_ROOT:-$(dirname "$R")}
VICCY_EXTERNALS=9ddc525d16db301f21c58f670cb4d98078cd36c3
WWISER=9412b38
B=$ROOT/banks-work

fetch() {  # url dir commit
  if [ ! -d "$2/.git" ]; then git clone -q --filter=blob:none "$1" "$2"; fi
  git -C "$2" -c advice.detachedHead=false checkout -q "$3"
}
fetch https://github.com/The-Viccyware-Group/EXTERNALS "$ROOT/viccyware-assets/EXTERNALS" "$VICCY_EXTERNALS"
fetch https://github.com/bnnm/wwiser "$ROOT/tools/wwiser" "$WWISER"

unpack() {  # sound folder -> bank folder
  rm -rf "$2"; mkdir -p "$2"
  for z in "$1"/*.zip; do unzip -q -o -j "$z" '*.bnk' -d "$2" 2>/dev/null || true; done
  find "$1" -name '*.bnk' -exec cp {} "$2"/ ';'   # WireOS keeps them as loose files
}
unpack "$R/EXTERNALS/victor-audio-assets/victor_robot/victor_linux" "$B/wireos"
unpack "$ROOT/viccyware-assets/EXTERNALS/victor-audio-assets/victor_robot/victor_linux" "$B/viccy"

W=$ROOT/tools/wwiser/wwiser.py
(cd "$B/wireos" && python3 "$W" -d txt -dn all Init.bnk *.bnk >/dev/null 2>&1 && python3 "$W" -d txt -dn vo_dump Init.bnk Victor_VO.bnk >/dev/null 2>&1)
(cd "$B/viccy" && python3 "$W" -d txt -dn all Init.bnk *.bnk >/dev/null 2>&1)
for f in "$B/wireos/all.txt" "$B/wireos/vo_dump.txt" "$B/viccy/all.txt"; do [ -s "$f" ] || { echo "missing $f"; exit 1; }; done
echo "inputs ready in $ROOT"
