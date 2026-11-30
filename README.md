# Azura Living Bali — static recovery

Plain HTML/CSS/JavaScript recovery of the existing Azura Living Bali website.

- `scripts/mirror.mjs` captures the live page and its same-domain assets.
- `recovery/maps/` replaces the deleted Netlify map dependency.
- `recovery/silk/` replaces the deleted Netlify silk dependency.
- `public/` is the deployable document root.

Run `node scripts/mirror.mjs`, then copy `recovery/` into `public/recovery/` before preview or deployment.

## SEO

Two pages target the search term **bali property investment**: the home page
and the guide at `/bali-property-investment/`.

| Page | Yoast SEO | Yoast readability |
| --- | --- | --- |
| `/` | 94 | 90 |
| `/bali-property-investment/` | 99 | 90 |

Both numbers are the ceiling for their URL, not a shortfall. Three limits are
properties of Yoast's own scale rather than of these pages:

- **Readability tops out at 90.** The readability roll-up only ever returns
  30, 60 or 90. There is no 100.
- **SEO tops out at 99.** Two assessments (`textCompetingLinks`, `singleH1`)
  return 8 as their best possible result, so the weighted average cannot
  reach 9.
- **`slugKeyword` cannot pass on the home page.** It wants the keyphrase in
  the slug, and the home page's slug is empty because it is the root. Tested
  with the slug empty, null and omitted: all three score 3. That gap is why
  the guide page exists.

### Files

- `scripts/seo-copy.json` — every word of the home page's added copy, plus its
  title, meta description, Open Graph text and figure captions.
- `scripts/guide-copy.json` — the same for the guide page.
- `scripts/seo-patch.mjs` — applies the home page edits to `public/index.html`.
  `scripts/mirror.mjs` calls it at the end, so re-mirroring the site cannot
  silently un-optimise the page.
  - `node scripts/seo-patch.mjs` — patch.
  - `node scripts/seo-patch.mjs --check` — exit 1 if any edit is missing.
  - It keeps the last unpatched page in `scripts/.pristine-index.html` and
    always patches from that, so editing the copy and re-running actually
    changes the output. A page with no injected section is treated as a fresh
    mirror and becomes the new source.
- `scripts/build-guide.mjs` — builds the guide page out of `public/index.html`,
  so its header, footer and stylesheet stay byte-identical to the rest of the
  site. Re-run it after any home page change. `--check` fails if it is stale.
- `scripts/invest-css.mjs` — the one stylesheet behind both pages. Both used to
  carry a near-identical copy of it in an inline `<style>` block, which is how
  they drifted apart. `seo-patch.mjs` writes it to
  `public/assets/css/azura-invest.css` and links it with a content hash in the
  query string, so a change lands on both pages or on neither and no visitor
  gets a stale copy. `--check` fails if the file on disk is missing or stale.
- `scripts/yoast-check.mjs` — scores **both** pages with Yoast SEO's own
  compiled analysis engine (via
  `Live Projects/DM UK/wordpress-dmuk/bin/yoast-score.mjs`) and prints every
  assessment that is not green. Each page is held to its own ceiling from the
  table above, so the guide has to reach 99 and the home page 94; exit 0 only
  when both are there. Add `home` or `guide` to score just one.

### Two things worth knowing before editing

**Headings.** Elementor built several visual section titles as plain text
widgets, which left a 400-word run after the H1 with no subheading in it.
`seo-patch.mjs` promotes two of them — "Overview" and "Interior Design. Built
for Well–being." — to real `<h2>`s, with a class that resets every inherited
heading style so nothing moves on screen. "Why invest with Azura Living Bali?"
looks like the obvious third candidate and is deliberately left alone: both
copies of it sit inside an `elementor-hidden` container, so no visitor ever
sees it. Verify heading changes by rendering the page, not by reading the
HTML — the markup gives no hint that a block is hidden.

**Length.** The first three sections of the added block read straight down the
page — they answer "can a foreigner buy property in Bali?", which is what the
search traffic is asking. The remaining eleven are `<details>` rows, one
question each. Written out in full the block was 9,659px tall on a 18,741px
home page: more than half the site was body copy, and scrolling it felt
broken. As disclosure rows it is about 3,000px and the home page is 12,100px.
Every word is still in the HTML, so the Yoast scores are unchanged and a
crawler reads all of it. `seo-patch.mjs --check` counts the rows and fails if
the number is short — a presence test would pass on a half-built wall. Each
row carries an id built from its heading, and a small script opens the matching
row when someone arrives on a link to it, so a shared link still lands on an
answer. The guide page takes the other route: twelve headings is too many to
scroll blind, so it opens with a jump list. Every jump target — headings, rows
and the home page's calculator — carries `scroll-margin-top: 98px`, because the
site header is fixed and 74px tall and would otherwise sit on top of whatever
you jumped to.

**Where the two buttons at the end of each page point.** The footer's own
buttons are `display:none` site-wide, so without them the end of a long page
has nothing to click. Both reuse the client's own destinations, not new ones:
"Book Discovery Call" goes to the LeadConnector booking widget, and "Download
Brochure" goes to the same WhatsApp link as the page's own three brochure
buttons. There *is* an Elementor brochure form in the page source, but it sits
inside a popup template that never reaches the DOM — `document.querySelector`
finds no form on the rendered page at all — so an anchor to it is a dead link.
Check a target by querying the rendered page, not by searching the HTML.

**Specificity.** `.azura-invest p` is a class plus an element, so it beats any
bare component class on a paragraph, and `.azura-invest a` beats one on a link.
Both have already shipped as bugs: a black button with black text, and a legal
note rendering at body size in body colour. Every rule for a paragraph or a
link in `invest-css.mjs` therefore names its element — `p.azura-invest-note`,
`a.azura-invest-btn`. Confirm by reading the computed style, not the source.

**The word "freehold".** No foreigner can hold Indonesian freehold — Hak Milik
is reserved for Indonesian citizens — and the section we added says so plainly.
The client's older copy called the same villas freehold in five places, so the
page contradicted itself. `seo-patch.mjs` replaces the legal word and leaves
every figure alone: the lease still runs 80 years, the model still shows 18%.
"ROI up to 18% p.a." became "Projected ROI up to 18% p.a." for the same reason.
`--check` cuts our own section out of the page first, then fails if the word
survives anywhere in the client copy — inside our section it is correct and
frequent. Copy written by Fable 5.

Two of those five sat in a container that is `display:none` at every width, so
no visitor ever read them. They were changed anyway: a crawler reads hidden
text, and a page that argues with itself in its own markup is still a page that
argues with itself.

**The ROI calculator was a whole second HTML document.** It had been pasted
into an Elementor HTML widget complete with its own `<!DOCTYPE>`, `<html>`,
`<head>`, `<title>` and `<body>`, in the middle of the page. Three things
followed from that, and all three are now fixed by `seo-patch.mjs`:

- The page carried **two `<title>` elements**.
- The stray `</body></html>` sat thousands of lines above the real one, so
  `build-guide.mjs` sliced the site's scripts backwards and came out with
  nothing. **The guide page had been shipping with no JavaScript at all** —
  no smooth scroll, no menu behaviour. Removing the tag restored 43KB of it.
  The seven Elementor popup templates in the same region are dropped from the
  guide on purpose: they never open there, and each embeds a LeadConnector
  iframe, so keeping them would call a third party on load for nothing.
- Its Tailwind build came from **jsdelivr at run time**, on a WP Rocket
  "load once the visitor interacts" tag. Every style in the calculator is a
  Tailwind utility class, so until someone moved a mouse it rendered unstyled:
  no dark panel, no rounded corners, sliders at full page width. Tailwind is
  now served from this site and loads itself when the calculator comes within
  600px of the screen. `--check` fails on a live jsdelivr script, on a second
  `<title>`, `<!DOCTYPE>` or `</body>`, and on a missing or truncated build.

**`sub()` decides it has already run by looking for its own output.** That is
fine for a title or a heading and wrong for anything ordinary: every page
contains the empty string and every page contains `</div>`, so `sub()` reads
itself as done and silently changes nothing. Deletions and structural edits go
through `rewrite()`, which has no such shortcut. Patching always starts from
the pristine page, so a missing needle there is a real failure.

**`/early-bird/` is the third indexed URL.** It is a straight mirror of the
WordPress page, so section 4g of `seo-patch.mjs` fixes up everything Google
reads about it: canonical, `lang="en-GB"`, `og:locale`, title, description,
Open Graph and Twitter cards, and the same leasehold correction as the home
page. Rank Math had built its social description out of an auto-excerpt, so it
shipped with a literal `<a class="read-more">` tag and a "…" inside a meta tag;
its title ran to 103 characters and its description to 162. Replacement copy by
Fable 5, inside Google's limits (58 / 146 / 54 / 177). Unlike the home page
this one is patched **in place**, not from a pristine copy, so every edit there
has to be idempotent.

**A check that repairs what it is checking always passes.** Three separate
versions of that bug lived in this file at once, and finding one exposed the
next:

- `--check` ran the whole patch pass over the *finished* page instead of the
  pristine one, so every deletion — the calculator's nested `<!DOCTYPE>`, its
  stray `</body>` — found nothing to delete and recorded a failure.
- Those failures were then never printed: the `--check` block called
  `process.exit(0)` above the line that reads `failures`. Four broken edits
  reported a clean run.
- The early-bird edits rewrote `early` in memory before asserting on it, so
  `--check` fixed the page it was inspecting and passed. Anything that mutates
  in `--check` mode is now gated behind `if (CHECK) fail else fix`.

Negative-test every check by breaking the thing it guards and watching it fail.
Seven of them are broken deliberately on each change to this section.

**Image alt text.** The photographs describe what they show and where it is.
The icons keep `alt=""` on purpose: each one sits beside its own text label,
so a screen reader that announced them would only repeat itself.

## Three things only the client can fix

**The phone number on the profiles.** The site now shows +62 823-2284-6087
everywhere — the top bar, the mobile menu, the footer on all three pages, the
brochure buttons. The Facebook Page and the Instagram profile still publish
+62 812-4196-0867. Nothing in this repo can change that; it is two edits in
their own accounts. Until they are made, Google sees two numbers for one
business, and the mismatch works against the local listing.

**The floating WhatsApp bubble is on the home page only.** The guide and
`/early-bird/` do not have it — the guide is built from the home page's head,
header and footer, and the bubble lives in the body. The new chip row covers
all three pages, so nobody is stranded, but the two page types do not look the
same at the bottom right. Adding it is a client-side widget setting.

**The green.** The WhatsApp chip is `#49E670`, taken from that bubble rather
than chosen. White on it is 1.7:1, well under the 4.5:1 every other icon here
clears, and it is exempt on WCAG's logotype exception because it is the
WhatsApp mark in WhatsApp's own colours. If the client ever recolours the
bubble, the render gate fails rather than shipping two greens; the fix then is
to move both together.

## The mobile menu, and why it looked fine when it was not

The open menu has to show everything at once on a phone: seven nav links, the
Contact button, the WhatsApp line and the four icons. It did not, and every
measurement said it did.

The drawer sized itself with `height:100svh;min-height:100vh`. The two cancel
out and the taller one wins. On iOS `100vh` is the height with Safari's bars
*hidden*, so the drawer laid itself out about 114px taller than the screen it
was on, pushing the icons under the toolbar. In a desktop browser at exactly
the same pixel size the two values are identical, so the bug was invisible to
every check that had been run against it. It now sizes with `100dvh`, after a
plain `100vh` for anything that does not know `dvh`.

The page's own attempt at a fix, `@media (max-width:767px) and
(max-height:760px)`, could never fire. Media queries are answered with the
large viewport height, so an iPhone 14 reports 844 and keeps the roomy layout
while actually having about 724px. Sizes therefore come off `svh` — the least
room a visitor ever has — through `clamp()`, with 44px floors on everything you
tap, which is Apple's minimum target.

Two traps sat underneath it, both of which make a broken drawer *measure* as a
fitting one:

- The contact block is a flex item, and a flex item shrinks before it scrolls.
  Squeezed, it kept its contents at full size and they rode up over the last
  nav links — while the panel itself got shorter, so `scrollHeight` still
  matched `clientHeight` and the drawer reported that everything fit. It is
  now `flex-shrink:0`, so a genuine shortage of room scrolls, which is at
  least honest.
- The old WordPress menu CSS is still on the page and its phone block says
  `.contact-button{margin-top:-100px! important}`. It is a landmine rather
  than a live fault: the panel above it has `margin-top:auto`, so while there
  is free space the pull is absorbed and nothing moves. It bites only once the
  room runs out — and a pulled-up button makes the panel measure shorter, so
  again nothing reports a problem. Overridden.

`node scripts/check-menu-fit.mjs` opens both pages at the bars-showing height
of five iPhones and fails if the drawer scrolls, if fewer than four icons are
visible, if the row ends below the screen, or if any two parts of the menu are
drawn on top of each other. It runs in `deploy.sh` with the other gates, and
it was negative-tested five ways: a nav item grown, the icon row pushed down,
an icon hidden, a part moved over another, and the clean build.

The tightest fit is the iPhone SE with both bars showing — 553px, of which the
menu needs 534. Below about 535px the drawer scrolls rather than overlapping.
No iPhone in service is that short; a fold-out or a very old Android could be.

### Freezing the page behind the open menu

A fitting drawer was still not a working one. With the menu open you could
scroll, and the site slid past underneath a panel that is only as tall as the
screen — reported as "scrolling down will go beyond menu seeing parts of the
underlying website".

The page's lock was `overflow:hidden` on `<html>` and `<body>`. Every desktop
browser obeys that. iOS Safari does not obey it for a touch drag, so on the one
device the drawer is built for, the lock did nothing. What iOS does obey is a
body that is no longer in the scroll flow, so `body.azura-scroll-lock` sets
`position:fixed` and the script stores the scroll position in `top:-Ypx` and
hands it back on close, with `scroll-behavior` forced to `auto` so the page
lands rather than visibly travelling. Lenis is stopped and restarted around it.
The drawer itself gets `overscroll-behavior:contain`, so a drag inside it stops
at its own edge instead of chaining to the page. `touch-action:none` was
considered and rejected: it is intersected down the ancestor chain, so it would
also kill the drawer's own scrolling on a very short screen.

The script watches the `azura-menu-open` class the menu already puts on
`<html>`, so every way of opening and closing it — the button, Enter, Space,
the backdrop, Escape — is covered without touching the menu's code.

One trap in getting it onto the page: the mirrored home page carries the ROI
calculator as a **whole second HTML document**, so while patching there are two
`</body>` tags and the first one is the calculator's, hundreds of lines above
the footer. Anchoring on the first match put the script mid-page, and a later
clean-up step then swallowed the `</body>` it had written — while the end-of-run
invariant still counted exactly one `</body>` and reported a clean build. It
attaches to the **last** `</body>`, and `build-guide.mjs` copies everything
between the footer and that tag onto the guide page, so both pages are locked by
the same script.

`node scripts/check-menu-lock.mjs` opens both pages at three phone sizes from
900px down the page and fails if the body is not fixed, if it is not held at the
visitor's exact position, if the document still has anything left to scroll, if
a scroll attempt moves it, if the drawer's overscroll is not contained, or if
closing does not return to the pixel. It asserts the *mechanism* rather than
"the page did not move", because a desktop browser cannot reproduce an iOS touch
drag and so would pass on the broken build. It runs in `deploy.sh`, and it was
negative-tested three ways: the body forced back to `position:static` (24
failures, including "the page moved 3100px while the menu was open"), the
drawer's overscroll set back to `auto` (6 failures), and the previous build with
the script stripped out (24 failures).

## Deploying

`gh-pages` is the live branch. rsync `public/` into a worktree of
`origin/gh-pages`, re-`touch .nojekyll`, commit, push.

## The handover date

The owner, Ayham, moved the handover from **Q1 2027 to Q1 2028** on
2026-08-26, then from **Q1 2028 to Q4 2028** on 2026-11-29 (WhatsApp).
The copy now reads "Q4 2028", "late 2028" and "fourth quarter of 2028";
`seo-patch.mjs --check` fails on any leftover Q1 wording.

The date sits in eight places, and no two of them are edited the same way:

| Where | Source of truth |
| --- | --- |
| JSON-LD `offering_description` | `scripts/seo-copy.json` |
| Hero lede | `scripts/seo-copy.json` |
| Two body sentences | `scripts/seo-copy.json` |
| Elementor timeline, desktop **and** mobile | `scripts/seo-patch.mjs`, section 5b |
| Two sentences on `/bali-property-investment/` | `scripts/guide-copy.json` |

The two Elementor ones are the client's own copy, so a re-mirror would put
2027 straight back. That is why they are a counted `subAll()` in the patch
script rather than a hand edit, exactly like the leasehold wording.
`node scripts/seo-patch.mjs --check` fails on any surviving `2027` and on
anything other than six `2028`s, and that gate was negative-tested by putting
one `2027` back and watching it fail.

`/early-bird/` names the handover milestone but carries no date, so it needed
no change. The brochure itself is not a file on this site — "Ask for the
brochure" now leads to the enquiry card in the hero — so whatever date the brochure PDF carries is the
client's to fix.

## Change log

| Date | Change |
| --- | --- |
| 2026-11-30 | UI pass on all three pages: hero shortened to about two-thirds of the screen on desktop with the brochure enquiry card beside the headline (below it on phones, same GoHighLevel form as before); one phone number and one email in the top bar (text on desktop, 44×44 icons on phones); five dead buttons given real destinations; empty and wordless links fixed; dead pop-ups and the unused 30.8 MB WhatsApp video removed; scroll lines fixed (clear header at the top and solid once scrolled, no blur, menu shadow only when open, cream page backdrop, lighter borders, no glass blur or leftover will-change). Local preview: `scripts/dev-watch.mjs` with browser-sync on port 5501. |
| 2026-11-29 | Handover date moved from Q1 2028 to Q4 2028 on both pages (Ayham, WhatsApp); new gate rejects any Q1 2028 / "early 2028" / "first quarter" leftover. |
| 2026-08-26 | Page frozen behind the open mobile menu — `position:fixed` body with the scroll position stored and restored, `overscroll-behavior:contain` on the drawer, new `check-menu-lock.mjs` gate in `deploy.sh`. |
| 2026-08-26 | Mobile menu made to fit one phone screen: `dvh` sizing, `svh` clamps, flex-shrink and margin traps closed, new `check-menu-fit.mjs` gate in `deploy.sh`. |
| 2026-08-26 | WhatsApp and phone chips added to the contact row in all three placements; chip counts and both links gated. |
| 2026-08-26 | Handover date moved from Q1 2027 to Q1 2028 across both pages, with a counted gate in `--check`. |
| 2026-08-16 | `/early-bird/` made fit to index; `--check` repaired in three places. |
| 2026-08-15 | Optimised both pages for "bali property investment"; leasehold wording; calculator un-nested. |
