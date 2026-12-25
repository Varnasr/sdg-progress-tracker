# SDG Progress Tracker, India

Live at **https://sdgtracker.impactmojo.in/**

India's score on each Sustainable Development Goal in NITI Aayog's SDG India
Index 2023-24, the change since the 2020-21 edition, and the rating of the same
goals in the UN SDSN's Sustainable Development Report 2026. The table can be
sorted and downloaded as CSV.

The page is one static file, `index.html`, with Chart.js and its Sankey plugin
in `vendor/` and the ImpactMojo top bar, design and fonts in `site-chrome/`,
copied from the ImpactMojo repository. Netlify publishes it.

```bash
python3 scripts/check.py        # static checks, run by CI
python3 -m http.server 8000     # then open http://localhost:8000
```

Code is MIT and text and data are CC BY 4.0. The scores belong to NITI Aayog and
the ratings to the UN SDSN.
