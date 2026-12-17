#!/usr/bin/env bash
# Upload the demo to a Hugging Face Space.
#
#   demo/deploy.sh <username>/scamshield-cm
#
# Needs a one-time `hf auth login` with a token that can write.
# Builds a small folder (app, Space README and the scamshield package, nothing
# from data/) and uploads it. The Space is created first if it doesn't exist.
set -euo pipefail

SPACE="${1:?usage: demo/deploy.sh <username>/scamshield-cm}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
HF="$ROOT/.venv/bin/hf"

BUILD="$(mktemp -d)"
trap 'rm -rf "$BUILD"' EXIT

cp "$ROOT/demo/app.py" "$ROOT/demo/challenge.py" "$ROOT/demo/rail.js" "$ROOT/demo/README.md" "$BUILD/"
mkdir "$BUILD/scamshield"
# Only what the app imports: the rules (and highlighting). data.py (pandas, dataset loading) stays behind.
cp "$ROOT/src/scamshield/__init__.py" "$ROOT/src/scamshield/rules.py" "$BUILD/scamshield/"

echo "Uploading:"
(cd "$BUILD" && find . -type f | sort)

"$HF" repos create "$SPACE" --repo-type space --space-sdk gradio --public --exist-ok
"$HF" upload "$SPACE" "$BUILD" . --repo-type space --commit-message "Deploy ScamShield CM demo"
