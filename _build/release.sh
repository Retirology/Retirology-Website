#!/usr/bin/env bash
# The website half of a release — LAST, after the app release is uploaded and
# checked (Retirology_App_2027/scripts/release.sh). From this repo's root:
#
#   _build/release.sh 2027.0.1
#
# Write the changelog entry first (<article id="v2027-0-1"> in changelog.html,
# snippet in Retirology_Stuff/0-Retirology-Release-Process.md). This script
# then: updates version.json, rebuilds (CSS, pages, sitemap), checks the
# calculators against the engine, commits, pushes main, waits until
# retirology.app/version.json shows the new version, and tells Bing and the
# other IndexNow engines which pages changed (_build/indexnow.py).
#
# RETIROLOGY_APP_DIR picks the app checkout the pages are built from
# (default ../Retirology_App_2027).

set -euo pipefail

VERSION="${1:-}"
if [[ ! "$VERSION" =~ ^(20[0-9]{2})\.([0-9]+)\.([0-9]+)$ ]]; then
  echo "Usage: _build/release.sh YYYY.M.P   (releases only, not release candidates)" >&2
  exit 2
fi
YEAR="${BASH_REMATCH[1]}"
ANCHOR="v${VERSION//./-}"
SITE="$(cd "$(dirname "$0")/.." && pwd)"
cd "$SITE"
export RETIROLOGY_APP_DIR="${RETIROLOGY_APP_DIR:-../Retirology_App_2027}"
PY="$RETIROLOGY_APP_DIR/backend/.venv/bin/python"

say() { printf '\n\033[1m== %s\033[0m\n' "$*"; }
die() { printf '\n\033[31mStopped: %s\033[0m\n' "$*" >&2; exit 1; }

say "Preflight"
[[ "$(git branch --show-current)" == "main" ]] || die "not on main"
[[ -z "$(git status --porcelain)" ]] || die "uncommitted changes — commit or set them aside first"
grep -q "<article id=\"$ANCHOR\"" changelog.html || die "changelog.html has no <article id=\"$ANCHOR\"> — write the entry first"
LIVE="$(curl -fsS "https://download.retirology.app/updates/latest-mac.yml" | sed -n 's/^version: //p')"
[[ "$LIVE" == "$VERSION" ]] || die "the update feed says $LIVE — release the app first"

say "version.json → $VERSION"
python3 - "$VERSION" "$YEAR" "$ANCHOR" <<'PY'
import datetime, json, sys
v, year, anchor = sys.argv[1:]
d = json.load(open("version.json"))
d["version"] = v
d["major"] = year
d["released_at"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT00:00:00Z")
d["major_upgrade_url"] = d["minor_update_portal_url"] = "https://download.retirology.app"
d["release_notes_url"] = f"https://retirology.app/changelog.html#{anchor}"
with open("version.json", "w") as f:
    f.write('{\n' + ',\n'.join(f'  "{k}": {json.dumps(val)}' for k, val in d.items()) + '\n}\n')
PY
cat version.json

say "Build"
node _build/build-css.mjs
"$PY" _build/build.py
node _build/build-css.mjs
"$PY" _build/check_calculators.py || die "a calculator no longer matches the engine"

say "Publish"
BEFORE="$(git rev-parse HEAD)"
git add -A
git commit -qm "Release $VERSION: version.json and rebuilt pages

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
if git remote get-url origin | grep -q '^git@'; then
  git push origin main
else
  gh auth switch --hostname github.com --user Retirology >/dev/null
  git -c credential.helper= -c 'credential.helper=!gh auth git-credential' push origin main
  gh auth switch --hostname github.com --user BlakeBalbirnie >/dev/null
fi
for _ in $(seq 1 40); do
  v="$(curl -fsS "https://retirology.app/version.json?nocache=$RANDOM" | python3 -c 'import json,sys; print(json.load(sys.stdin)["version"])' 2>/dev/null || true)"
  if [[ "$v" == "$VERSION" ]]; then
    echo "live: retirology.app/version.json → $v"
    # Not fatal: the engines also read the sitemap; rerun by hand if it fails.
    python3 _build/indexnow.py "$BEFORE..HEAD" || echo "IndexNow didn't take it — run: python3 _build/indexnow.py $BEFORE..HEAD"
    exit 0
  fi
  sleep 10
done
die "version.json isn't live after ~7 minutes — if GitHub Pages hung, push an empty commit"
