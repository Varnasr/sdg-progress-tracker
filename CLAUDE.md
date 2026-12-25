# SDG Progress Tracker: India

Shared engineering standard: @.claude/engineering-standards.md. It applies to all work in this repository. This file adds what is specific to the project, and wins where the two disagree.

India's SDG scores, from data held inline in the page. Single page, no build step, deployed on Netlify.

## Commands

```bash
python3 scripts/check.py        # static checks, run by CI
python3 -m http.server 8000     # then open http://localhost:8000
```

Note that a local server does **not** send the `netlify.toml` headers, so the
Content-Security-Policy you see locally is only the `<meta http-equiv>` one.

## The CSP is declared twice, and that is the thing to get right

`index.html` carries a `<meta http-equiv="Content-Security-Policy">` and
`netlify.toml` sets the same header. A browser enforces the **intersection**, so
whichever is tighter governs and the looser one is invisible.

They had drifted. The header was carried over verbatim when this site was split
out of the Experiments repository, which hosts many tools, so it allowed ten
origins this site never touches: unpkg, cdnjs, openlibrary.org, the three
open-meteo endpoints, api.dhsprogram.com, tessdata.projectnaptha.com,
basemaps.cartocdn.com and licensebuttons.net.

Nothing broke, and nothing would have. The meta policy was a strict subset of
the header for every directive, so the intersection already equalled the meta
policy. The hazard ran the other way: delete the meta tag believing the header
covered it, and the policy silently widens by ten origins.

The header is now the meta policy verbatim, plus `object-src`, `worker-src` and
`media-src`, which a meta tag has no reason to carry. `scripts/check.py` fails
if the two drift apart again.

## The top bar and the look come from ImpactMojo

Since 25 December 2026 the page opens with the ImpactMojo top bar. It fills
`<div class="im-bar-slot" data-im-bar data-theme-key="sdg.theme">`; without
JavaScript the slot shows one link to impactmojo.in. `site-chrome/` is a copy.
Edit the originals in the ImpactMojo repository, run
`python3 scripts/sync-guest-chrome.py` there, and commit the result here.

- The bar owns the theme and the reading font. It keeps `light`, `dark` or
  `system` under `sdg.theme`, sets `data-theme` on `<html>` and sends `im:theme`.
  A script in `<head>` that sets the theme before first paint must treat
  `system` as no choice.
- Google Analytics loads only after the reader presses Accept on the notice the
  bar shows (`site-chrome/ga-load.js`). The choice is kept in `im-analytics-consent`, and
  "Cookie settings" in the bar's Aa panel asks again. A page with analytics needs
  `ga-load.js` and the consent default before `gtag('config')`. Never put a
  googletagmanager tag in a page. `scripts/check.py` checks this.
- Log in always looks signed out here, because the session belongs to
  www.impactmojo.in.
- `data-site.css` is the page's design, shared by Climate Emissions, Development
  Indicators and SDG Progress: Source Serif 4 and Inter, a ruled page, light and
  dark tokens. Put a rule in `index.html` only when it belongs to this page.
- `data-forms.js` draws the forms that replaced long bar charts, at the owner's
  request (25 December 2026: no endless bar charts). They are drawn on canvas,
  redraw on `im:theme`, and each keeps its data table, CSV and PNG. Do not bring
  the bar lists back.
- The site icon is ImpactMojo's and comes from the same script. `_site_icon` in
  `scripts/check.py` fails if a page stops naming it.
- `_shared_bar` in `scripts/check.py` fails if the slot, a file or the theme key
  goes missing. It was fault-injected.

## Watch out for

- **A CSP that is too tight fails silently.** The script does not load, the
  chart does not draw, and only the browser console says why. If you add a CDN,
  add it to **both** policies.
- **Inline event handlers work here only because `script-src` carries
  `'unsafe-inline'`.** Tighten that to a nonce or a hash and every one of them
  stops firing with nothing on the page to show it. A check pairs the two.
- **Fonts and icons are served from this site** since 25 December 2026, so
  `font-src` is `'self'` and Google Fonts and Iconify are out of both policies.

## Data

The figures are inline in `index.html`. There is no API call, so a new edition
of either source has to be entered by hand.

**The page published wrong figures until 24 December 2026.** It showed seven
yearly composites (2018 to 2024) when NITI Aayog has published four editions:
2018 (57), 2019-20 (60), 2020-21 (66) and 2023-24 (71). The values 61.4, 67 and
68.5 came from no edition. Eight goal scores were wrong, among them scores of 70
for Goal 14 and 51 for Goal 17, which have no national score. The labels on
track, stagnating and off track were the page's own and were shown under NITI
Aayog's name. Nothing failed, because nothing compared the figures with each
other.

- **Goal 14 is scored for the nine coastal states only and Goal 17 is assessed
  in words.** Both stay `null`. The composite is the mean of the other fifteen:
  they add to 1,067 in 2023-24 (71.1) and 991 in 2020-21 (66.1).
  `scripts/check.py` holds both sums, so a mistyped score fails.
- **The bands are NITI Aayog's**: aspirant below 50, performer 50 to 64, front
  runner 65 to 99, achiever 100.
- **The 2019-20 goal scores are not used.** Two sources disagree on Goal 10 (64
  and 52), and the report itself was not read.
- **SDSN ranks must not be compared across reports.** The SDSN says so. India is
  94th of 169 in the 2026 report. Its ratings and trends for each goal come from
  the country profile and `database_2026.xlsx`.
- State scores are not on the page: the table in the NITI report could not be
  read from the sandbox, and secondary copies were not used.

When NITI Aayog publishes a fifth edition, change the scores, the edition list,
the sums in `check.py` and the date in the first finding together. `og.png`
carries the composite and the SDSN rank, so redraw it too.

Chart.js 4.6.3 and chartjs-chart-sankey 0.25.2 are copied into `vendor/`, so the
charts do not depend on a CDN and jsDelivr is out of both policies. The source
map comments were removed.

## Testing

`.github/workflows/ci.yml` runs `scripts/check.py` on every push and pull
request. Before 2026-09-22 there was no CI in this repository at all.

## One row, one footer and full width across the ImpactMojo sites (25 December 2026)

The ten sites listed on impactmojo.in/live-projects.html share the ImpactMojo
bar, the row under it (mark, name, this site's pages) and the footer, at the
owner's request. The row and footer rules are `.sr-row` and `.sr-foot`, from
`css/site-row.css` in the ImpactMojo repository, which `sync-guest-chrome.py`
adds to the end of the copied `site-chrome.css`. Change them there.
- `.sr-nav` holds links to the page's own sections, so a renamed section id breaks one.
- Everything runs the width of the window with `--im-edge` at each side, so the
  bar, the row, the page and the footer line up. Do not bring back a centred
  container. Introductions and notes stop at 72rem.
- The device, light and dark buttons are always visible in the bar, except
  under 380px where one button steps through them. The bar's menu folds at 1220px.
- The list of sister sites in the footer is filled by the bar's script into
  `[data-im-family]`; without JavaScript it is one link to the list.
