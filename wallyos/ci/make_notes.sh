#!/bin/sh
# Release notes for WallyOS <version>: the version's own notes (wallyos/release-notes/<version>.md: an opening
# paragraph, then ### New / ### Changed / ### Fixed) and one line that links to the install guide.
# Only what is new in that version goes in: no install steps, nothing from other versions or from wire-pod's notes.
# Usage: make_notes.sh <version> <owner/repo> > notes.md      Fails if the version has no notes.
set -e
V=$1; REPO=$2
D=$(cd "$(dirname "$0")/.." && pwd)
N=$D/release-notes/$V.md
if [ ! -s "$N" ]; then
  echo "::error::No release notes for $V: write wallyos/release-notes/$V.md (opening paragraph, then ### New / ### Changed / ### Fixed)" >&2
  exit 1
fi
if ! grep -q '^### ' "$N"; then
  echo "::error::wallyos/release-notes/$V.md has no ### New / ### Changed / ### Fixed section" >&2
  exit 1
fi
cat "$N"
printf '\nTo install or update, see the [install guide](https://github.com/%s/wiki/Install).\n' "$REPO"
