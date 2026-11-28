#!/bin/sh
# Build PowerThesaurus-<version>.alfredworkflow (a zip of src/) in the repo root.
set -e
cd "$(dirname "$0")/.."
version=$(cat src/version)
plutil -lint src/info.plist >/dev/null
out="PowerThesaurus-$version.alfredworkflow"
rm -f "$out"
(cd src && zip -qr -X "../$out" . -x '*__pycache__*' '*.pyc' '.DS_Store')
echo "built $out"
