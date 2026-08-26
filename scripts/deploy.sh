#!/usr/bin/env bash
# Deploy public/ to the gh-pages branch, which is what azuralivingbali.com serves.
#
#   bash scripts/deploy.sh "commit message"
#
# Uses a throwaway worktree so the working branch is never touched.
set -euo pipefail

cd "$(dirname "$0")/.."
MSG="${1:-Update azuralivingbali.com}"
WT="$(mktemp -d)"

# Refuse to ship a home page that lost its SEO edits, or a guide page built
# from an older version of that home page.
#
# The brand assets go first: the favicon set and the share image are what the
# HTML gates then check the markup against, and a rebuilt asset that no longer
# matches its source would otherwise ship under a passing HTML check.
python3 scripts/build-brand-assets.py --check
node scripts/seo-patch.mjs --check
node scripts/build-guide.mjs --check
node scripts/analytics-cleanup.mjs --check

# The HTML gates read markup; this one opens the built pages in a phone-sized browser
# and checks the menu drawer actually fits the screen. Markup alone cannot see it: the
# fault was a height rule that measures fine everywhere except on a real phone.
node scripts/check-menu-fit.mjs --check

# And this one proves the page behind the open drawer is actually frozen. The
# fault it guards against -- overflow:hidden, which iOS ignores for a touch drag --
# looks fine in every desktop browser, so it asserts the mechanism iOS honours
# rather than "the page did not move".
node scripts/check-menu-lock.mjs --check

git fetch origin gh-pages
git worktree add --detach "$WT" origin/gh-pages

rsync -a --delete \
  --exclude '.git' \
  public/ "$WT"/

touch "$WT/.nojekyll"

git -C "$WT" add -A
if git -C "$WT" diff --cached --quiet; then
  echo "gh-pages already up to date — nothing to deploy."
else
  git -C "$WT" commit -m "$MSG"
  git -C "$WT" push origin HEAD:gh-pages
  echo "Deployed to gh-pages."
fi

git worktree remove --force "$WT"
