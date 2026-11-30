#!/usr/bin/env bash
# Publish the WordPress site to azuralivingbali.com (GitHub Pages, branch gh-pages).
#
#   NODE_PATH=<dir with playwright-core/node_modules> bash scripts/deploy-wp.sh "commit message"
#
# 1. records every file a real browser loads on the WordPress pages (desktop + phone)
# 2. exports the pages + files to wordpress/export-dist (scripts/wp-export.py, gates included)
# 3. tags the current live commit as a rollback point, then pushes the export to gh-pages
set -euo pipefail

cd "$(dirname "$0")/.."
MSG="${1:-Publish WordPress export to azuralivingbali.com}"
WP="https://happy-lemonchiffon-kudu-60.hostingersite.com/"
CAP="$(mktemp -t azura-capture).json"
WT="$(mktemp -d)"

node scripts/wp-export-capture.cjs "$WP" "$CAP" "" early-bird/ bali-property-investment/
python3 scripts/wp-export.py --capture "$CAP"
rm -f "$CAP"

git fetch origin gh-pages --tags
TAG="rollback/pre-wp-publish-$(date +%Y-%m-%d-%H%M)"
git tag "$TAG" origin/gh-pages
git push origin "$TAG"
echo "Rollback point: $TAG"

git worktree add --detach "$WT" origin/gh-pages
rsync -a --delete --exclude '.git' wordpress/export-dist/ "$WT"/
touch "$WT/.nojekyll"
git -C "$WT" add -A
if git -C "$WT" diff --cached --quiet; then
  echo "gh-pages already up to date — nothing to deploy."
else
  git -C "$WT" commit -q -m "$MSG"
  git -C "$WT" push origin HEAD:gh-pages
  echo "Deployed to gh-pages: $(git -C "$WT" rev-parse --short HEAD)"
fi
git worktree remove --force "$WT"
