# Publish from WordPress — azuralivingbali.com

Version 1.3 · 01.12.2026

## What this is

The website is edited in WordPress on the test address
`https://happy-lemonchiffon-kudu-60.hostingersite.com` (hidden from Google).
The public site azuralivingbali.com is a static copy of it on GitHub Pages.
The domain settings never change. One command copies WordPress to the public site.

## Publish an edit (about 6 minutes)

1. Make the change in WordPress and save it. Clear the Hostinger cache.
2. In the folder `Clients/Azura Living Bali/Website/Azura Living Bali Static` run:

   ```
   NODE_PATH=<folder holding node_modules/playwright-core> bash scripts/deploy-wp.sh "what changed"
   ```

   The script does three things:
   - It records every file the WordPress pages load, on desktop and on a phone (about 3 min).
   - It copies the pages and files and rewrites the test address to azuralivingbali.com. It removes the "hide from Google" tag on the copy only (about 1 min). The publish stops if a check fails:
     - the handover date is not Q4 2028
     - the test address is left in a page
     - a "hide from Google" tag is left in a page
     - Analytics G-Q8P7PZWE38 or the WhatsApp link is missing
     - CNAME, robots or the sitemap is missing
   - It saves the current public version as a rollback point (`rollback/pre-wp-publish-<date-time>`) and publishes. GitHub Pages is live in about 1–2 min.
3. Open `https://azuralivingbali.com/?nocache=<any number>` on desktop and on a phone and look at the edited part.

## Undo a publish (about 3 minutes)

```
git fetch origin --tags
git push --force origin <rollback tag>:gh-pages
```

GitHub Pages serves the old version again in 1–2 min. List the rollback points with `git tag -l 'rollback/*'`.

Fixed rollback points:
- `rollback/pre-wp-export-2026-11-30`: the last hand-built version before the first WordPress publish
- the branches `backup/gh-pages-2026-11-30-pre-speed` and `backup/gh-pages-2026-11-30-pre-conversion`

## Keep in mind

- The published pages are home and `/bali-property-investment/`. The old offer URL redirects to home from `public/early-bird/index.html`. For a new page, update `PAGES` in `scripts/wp-export.py`, the capture line in `scripts/deploy-wp.sh` and `public/sitemap.xml`.
- Compare each brochure claim with the published pages before replacing the existing PDF in WordPress Media. Keep its URL so both pages continue to serve the same file. The export copies the linked PDF to the public site.
- WordPress stays hidden from Google. Never remove that setting there.
- Forms and the booking calendar come from GoHighLevel and work on the copy unchanged. WordPress-only features do not work on the copy: comments, WordPress search, WordPress forms.

## Changelog
- 1.3 (01.12.2026): documented in-place brochure updates and fact checks.
- 1.2 (01.12.2026): added the WordPress Media brochure to the public export.
- 1.1 (01.12.2026): retired the old offer page from the WordPress export.
- 1.0 (30.11.2026): first version.
