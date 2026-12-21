#!/bin/sh
# Release notes for WallyOS <version>: the version's own notes (wallyos/release-notes/<version>.md: an opening
# paragraph, then ### New / ### Changed / ### Fixed), with the shared ### Install section after the opening paragraph.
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
sed "s/@VERSION@/$V/g; s|@REPO@|$REPO|g" "$D/ci/release-notes.md" > "${TMPDIR:-/tmp}/wallyos-install.md"
awk -v inst="${TMPDIR:-/tmp}/wallyos-install.md" '
  /^### / && !done { while ((getline l < inst) > 0) print l; print ""; done = 1 }
  { print }' "$N"
rm -f "${TMPDIR:-/tmp}/wallyos-install.md"
