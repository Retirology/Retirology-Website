# Site build

Nothing in this folder is published (Jekyll skips folders starting with `_`).
The site itself stays plain static HTML; these scripts only regenerate files
that are then committed.

```bash
# from Retirology_Website/
node _build/build-css.mjs                                     # styles/site.css — first,
../Retirology_App/backend/.venv/bin/python _build/build.py   # pages + sitemap (they link to the CSS by its hash)
```

Both need the app repo checked out next to this one (`../Retirology_App`),
or `RETIROLOGY_APP_DIR` pointing at another checkout (the 2027 refresh used
`RETIROLOGY_APP_DIR=../Retirology_App_2027` and that worktree's venv):
`build.py` imports the app's state tax data and tax engine, and
`build-css.mjs` uses the Tailwind compiler in the app's `frontend/node_modules`.

Then check the calculators (the 72(t), ACA, Roth conversion and FI
calculators embed the app's tables, and the every-state calculator reads
curves the build computes with the app's engine; this runs their JavaScript
in Node against the app's own Python on tens of thousands of inputs and
fails on any difference — a cent, or $2.50 for the every-state curves):

```bash
RETIROLOGY_APP_DIR=../Retirology_App_2027 ../Retirology_App_2027/backend/.venv/bin/python _build/check_calculators.py
```

## What `build.py` writes

- `retirement-taxes/` — the state hub and one page per state, from the app's
  `state_tax_data/*.yaml` and the worked examples in `taxcalc.py` (computed
  with the app's own engines, so the site matches the app).
- `retirement-taxes/data/*.json` — the every-state calculator's figures
  (`statecalc.py`): for each filing status, age band and kind of income, each
  state's tax as a curve over the income, worked out with the app's engine.
  This is most of the build's minute; the files are rewritten only when the
  figures change.
- `guides/`, `alternatives/` — one page per fragment in `content/guides/` and
  `content/alternatives/` (JSON metadata in the leading `<!-- -->` comment,
  then the article body; `{{root}}` becomes the relative path to the site root).
- The shared header, footer and stylesheet links inside the `<!-- site:… -->`
  markers of the hand-written pages (index, privacy, changelog, download, 404),
  plus the version number on the home page (from `version.json`).
- `sitemap.xml`.

## When to run it

- **Every release:** after bumping `version.json`, run `build.py` (updates the
  home page's version and the sitemap dates).
- **Yearly tax refresh:** after the app's state tax YAMLs change, run
  `build.py` — every state page and example is recomputed. Re-check the
  guides' dollar figures (brackets, FPL, ACA percentages) by hand.
- **After adding or changing Tailwind classes** anywhere: run `build-css.mjs`.
- **Competitor prices** in `content/alternatives/` were checked October 2026;
  re-check them when you touch those pages.

## Telling Bing about changes (IndexNow)

`_build/indexnow.py` sends changed page URLs to IndexNow (Bing, Yandex and
others; Google reads the sitemap instead). The key is the `<32 hex>.txt`
file at the site root; keep it. `_build/release.sh` runs it after each
release. After any other push that changes pages, once it's live:

```bash
python3 _build/indexnow.py <commit before the push>..HEAD
```

`--all` sends every sitemap URL; `--dry-run` lists without sending.
