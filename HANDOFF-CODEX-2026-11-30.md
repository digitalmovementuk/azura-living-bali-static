# Handoff to Codex — Azura Living Bali website (azuralivingbali.com)

Version 1.0 · 30.11.2026 · from Claude (Opus 5.5) · repo root: `Clients/Azura Living Bali/Website/Azura Living Bali Static`

All hashes, tags, branches and paths below were verified with git in this repo on 30.11.2026.

## 1. Live state

- Public site: `https://azuralivingbali.com` on GitHub Pages, branch `gh-pages` of `github.com/digitalmovementuk/azura-living-bali-static`. Domain DNS sits in Cloudflare; we have **no Cloudflare login**, so DNS never changes. `CNAME` must stay in every publish.
- Pages: home, `/early-bird/`, `/bali-property-investment/` (investment guide).
- `origin/gh-pages` (newest first):

  | Commit | What |
  |---|---|
  | `f74490c` | **Current live.** Phones get phone-sized hero photos (early-bird + home) |
  | `0273666` | First publish of the WordPress version as static export (speed pass, WebP copies) |
  | `0710683` | Raoul's four edits 30.11. (no speculative scenario labels, "Safe investment routes in Bali", brochure block below availability removed, Tabanan heading spacing). Last hand-built version |
  | `301d5b3` | Speed + scroll-line fixes |
  | `cce3891` | Early-bird restore + conversion pass |

- Source branch: `launch-main` = `origin/launch-main` = `9b0a7e5`:

  | Commit | What |
  |---|---|
  | `9b0a7e5` | Export: phone-sized hero photos (early-bird background, home/guide poster) |
  | `944a682` | Publish-from-WordPress routine: static export, WebP copies, deploy + rollback tag |
  | `022564b` | Conversion pass + Raoul's four live edits |
  | `71a4758` | WordPress staging build: home, early-bird, guide as editable pages |
  | `6ac2f62` | Handover date Q1 2028 → Q4 2028 (Ayham, 29.11.) |

## 2. Rollback (about 3 minutes)

```
git fetch origin --tags
git push --force origin <point>:gh-pages
```

| Point | Commit | Restores |
|---|---|---|
| tag `rollback/pre-wp-publish-2026-11-30-1727` | `0273666` | WordPress export before the phone photos (newest point) |
| tag `rollback/pre-wp-export-2026-11-30` | `0710683` | last hand-built version, before WordPress |
| branch `origin/backup/gh-pages-2026-11-30-pre-speed` | `cce3891` | before the speed pass |
| branch `origin/backup/gh-pages-2026-11-30-pre-conversion` | `26a55db` | before the conversion pass |

Every run of `scripts/deploy-wp.sh` adds a new `rollback/pre-wp-publish-<date-time>` tag first. List: `git tag -l 'rollback/*'`.

## 3. WordPress staging

- URL: `https://happy-lemonchiffon-kudu-60.hostingersite.com` — **noindex, must stay noindex**.
- Hosting: DM Germany Hostinger account, order `1010388987`. Never Martey's account.
- Theme/plugin source in repo: `wordpress/theme/azura`, `wordpress/plugin/azura-addon`, builder `wordpress/build.py`, QA in `wordpress/qa/`.
- The content-import helper (`wordpress/helper/azura-helper.php`) was **removed from the server**. Source stays in the repo; there is currently no scripted path to change staging content — edits happen by hand in WP admin (login in Raoul's open Chrome, never type the password).
- Forms and the booking calendar are GoHighLevel embeds; they work on the static copy unchanged. WP-only features (comments, WP search, WP forms) do not.

## 4. Publish routine

Doc for humans: `PUBLISH-FROM-WORDPRESS.md` (v1.0). Command (about 6 min):

```
NODE_PATH=<dir holding node_modules/playwright-core> bash scripts/deploy-wp.sh "what changed"
```

1. `scripts/wp-export-capture.cjs` loads the three WP pages on desktop and phone and records every file they request (~3 min).
2. `scripts/wp-export.py --capture <json>` copies pages + files into `wordpress/export-dist/`, rewrites the staging host to `https://azuralivingbali.com`, strips noindex on the copy only, makes WebP copies.
   - **Phone-photo step lives here (step 5c, `PHONE` list ~line 184)**, not in WordPress: it writes `-phone.webp` copies of the early-bird background and the home/guide poster and injects `<style id="azura-phone-photos">` with a phone media query plus an early preload. Desktop files and markup stay unchanged. A WP Rocket lazy background (`--wpr-bg-`) gets an `!important` override so phones paint it without waiting for a script.
   - New page: add it to `PAGES` (line 21), to the capture line in `deploy-wp.sh`, and to `public/sitemap.xml`.
3. `deploy-wp.sh` tags `origin/gh-pages` as a rollback point, pushes the tag, rsyncs the export into a worktree of `gh-pages`, adds `.nojekyll`, commits and pushes. Pages is live in 1–2 min. Check `https://azuralivingbali.com/?nocache=<n>` on desktop and phone.

Publish gates in `wp-export.py` (~lines 230–245) stop the run if: handover wording is not Q4 2028, the staging host or a noindex tag is left in a page, Analytics `G-Q8P7PZWE38` or the WhatsApp link is missing, CNAME/robots/sitemap is missing, or the phone-photo style is missing on home or early-bird.

## 5. Q4 2028 guard

Handover date is **Q4 2028** (changed from Q1 2028 by Ayham, 29.11., commit `6ac2f62`). `wp-export.py` line 235 fails on `Q1 2028`, `Q1 2027` or `early 2028` on the home page, and line 234 compares the Q4 2028 count between WordPress and the build. Live count: 5 mentions. Never reintroduce Q1 2028 anywhere.

## 6. Speed (largest paint, Playwright; ms, before → now on live)

| Page | Desktop | Phone |
|---|---|---|
| Home | 1248 → 1136 | 1816 → 1862 |
| Early-bird | 1184 → ~1800 (noisy, 1408–2496) | 4820 → 3000 |
| Investment guide | 1080 → 652 | 1524 → 1648 |

Baselines before the WordPress export: home 1.47 s / 1.80 s, early-bird 2.15 / 5.24, guide 0.83 / 1.44.
Targets: largest paint < 1.0 s desktop and < 1.5 s phone; layout shift < 0.05 (met everywhere except guide desktop at 0.05); server response < 200 ms.
**Phone target unmet on all three pages.** Passing: forms, booking calendar, WhatsApp, Analytics, offer prices $69,000 / $391,000, Q4 2028.
Checks: Playwright Chromium at 1440 and WebKit iPhone at 375.

## 7. Open items

1. Phone largest paint above 1.5 s on every page; early-bird phone is worst (3.0 s). Desktop early-bird varies widely between runs.
2. Three script errors on the home page at phone width — not investigated.
3. Proof section (audit item 9) needs real Azura material (photos, handovers, testimonials); nothing invented.
4. No scripted way to change staging content (helper removed). Decide: reinstall a guarded helper, or edit by hand.
5. `info@azuraboutiquevillas.com` has no mail service behind it.
6. Font licence not confirmed.
7. Footer company name to confirm.
8. Gallery ("Real pictures" page) is being built in a separate chat — do not touch it here.
9. Three uncommitted check scripts are not ours, leave them alone: `scripts/check-menu-fit.mjs`, `scripts/check-menu-lock.mjs`, `scripts/yoast-check.mjs`.
10. Mac disk is low. Cleanup candidates (caches and own scratch only): Google cache 336 MB, old Playwright download 377 MB, `wordpress/qa/azwp2` 41 MB, scratch backup 166 MB.

## 8. Standing rules

- No real test enquiries through the live forms or calendar.
- Client WordPress only on the DM Germany Hostinger account. No Cloudflare changes, no paid Cloudflare.
- Never use `raoul@azuraboutiquevillas.com`; Google work as `alex@digitalmovement.uk`.
- No purchases, top-ups or subscriptions: stop at checkout, Raoul pays.
- Never print or commit credentials.
- Raoul's edits always count as confirmed and are locked.
- Never email external people without an individual OK; draft only.
- Always commit; version + changelog on every doc; internal reports get an HTML twin.
- Final visual check at 1440 and 375 before every publish; screenshots as proof.
- Scraping and search via Firecrawl.

## Changelog
- 1.0 (30.11.2026): first version.
