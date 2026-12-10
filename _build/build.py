"""Build the generated pages of retirology.app.

    ../Retirology_App/backend/.venv/bin/python _build/build.py

Writes (all committed, served as static files by GitHub Pages):
  retirement-taxes/        index + one page per state, from the app's
                           state tax data for its base year (taxcalc.YEAR) and tax engine (see taxcalc.py)
  guides/                  index + one page per file in content/guides/
  alternatives/            index + one page per file in content/alternatives/
  sitemap.xml

The hand-written pages (index, privacy, changelog, download, 404) are not
generated, but they share the header/footer markup below — keep them in sync
when changing navigation. Jekyll skips folders starting with "_", so nothing
in _build/ is published.
"""

from __future__ import annotations

import glob
import html
import hashlib
import json
import re
from datetime import date
from pathlib import Path

import yaml

import statecalc
import taxcalc
from taxcalc import EXAMPLES, compute, state_tax

SITE_DIR = Path(__file__).resolve().parents[1]
CONTENT = Path(__file__).resolve().parent / "content"
STATE_DATA = taxcalc.APP_BACKEND / "retirology" / "data" / "state_tax_data"
SITE = "https://retirology.app/"
TODAY = date.today()
REVIEWED = TODAY.strftime("%B %Y")
Y = taxcalc.YEAR  # the tax year the pages describe (the app's base year)
OG_IMAGE = SITE + "assets/og-image.png"

esc = html.escape


# ─────────────────────────────── layout ───────────────────────────────

NAV = [
    ("Features", "index.html#features", "features"),
    ("State taxes", "retirement-taxes/", "taxes"),
    ("Guides", "guides/", "guides"),
    ("Compare", "alternatives/", "compare"),
    ("Pricing", "index.html#pricing", "pricing"),
]

ARROW = ('<svg class="w-4 h-4" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true"><path fill-rule="evenodd" '
         'd="M7.21 14.77a.75.75 0 0 1 .02-1.06L11.168 10 7.23 6.29a.75.75 0 1 1 1.04-1.08l4.5 4.25a.75.75 0 0 1 0 '
         '1.08l-4.5 4.25a.75.75 0 0 1-1.06-.02Z" clip-rule="evenodd"/></svg>')


def header(root: str, active: str = "") -> str:
    links = "\n".join(
        f'        <a href="{root}{href}" class="{"text-slate-900" if key == active else "hover:text-slate-900"}">{label}</a>'
        for label, href, key in NAV
    )
    mobile = "\n".join(
        f'          <a href="{root}{href}" class="block rounded-md px-3 py-2 hover:bg-slate-100">{label}</a>'
        for label, href, _ in NAV
    )
    return f"""  <header class="sticky top-0 z-40 backdrop-blur bg-white/85 border-b border-slate-200">
    <div class="mx-auto max-w-6xl px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
      <a href="{root}index.html" class="flex items-center gap-2.5" aria-label="Retirology home">
        <img src="{root}assets/logo.png" alt="" width="32" height="32" />
        <span class="font-bold text-lg tracking-tight">Retirology</span>
      </a>
      <nav class="hidden md:flex items-center gap-7 text-sm font-medium text-slate-700" aria-label="Primary">
{links}
      </nav>
      <div class="flex items-center gap-2">
        <details class="md:hidden relative">
          <summary class="rounded-lg border border-slate-300 px-3 py-2 text-sm font-medium text-slate-700">Menu</summary>
          <nav class="absolute right-0 mt-2 w-48 rounded-xl border border-slate-200 bg-white p-2 text-sm font-medium text-slate-700 shadow-lg" aria-label="Mobile">
{mobile}
          </nav>
        </details>
        <a href="{root}index.html#pricing" class="inline-flex items-center gap-1.5 rounded-lg btn-brand-gradient text-white text-sm font-semibold px-3.5 py-2 transition">
          Buy
          {ARROW}
        </a>
      </div>
    </div>
  </header>"""


def footer(root: str) -> str:
    def col(title, items):
        lis = "\n".join(f'            <li><a href="{root}{h}" class="hover:text-slate-900">{t}</a></li>' for t, h in items)
        return f"""        <div>
          <p class="font-semibold text-slate-900">{title}</p>
          <ul class="mt-3 space-y-2">
{lis}
          </ul>
        </div>"""

    return f"""  <footer class="border-t border-slate-200 bg-white">
    <div class="mx-auto max-w-6xl px-4 sm:px-6 py-12">
      <div class="grid gap-10 sm:grid-cols-2 lg:grid-cols-6 text-sm text-slate-600">
        <div class="lg:col-span-1">
          <a href="{root}index.html" class="flex items-center gap-2.5">
            <img src="{root}assets/logo.png" alt="" width="28" height="28" />
            <span class="font-bold tracking-tight text-slate-900">Retirology</span>
          </a>
          <p class="mt-3 leading-relaxed">Retirement and FIRE planning software for macOS, Windows and Linux. Buy once and every update is free.</p>
        </div>
{col("Product", [("Features", "index.html#features"), ("Pricing", "index.html#pricing"), ("Changelog", "changelog.html"), ("Refunds", "download.html#refunds"), ("Privacy", "privacy.html")])}
{col("Guides", [("Roth conversion ladder", "guides/roth-conversion-ladder.html"), ("ACA subsidy cliff", "guides/aca-subsidy-cliff.html"), ("Rule of 55 vs. 72(t)", "guides/rule-of-55-vs-72t.html"), ("Monte Carlo success rates", "guides/monte-carlo-success-rate.html"), ("Your FI number", "guides/fi-number.html")])}
{col("Calculators", [(t, p + "#" + a) for t, p, a in CALCULATORS])}
{col("State taxes", [("All 50 states + DC", "retirement-taxes/"), ("California", "retirement-taxes/california.html"), ("Florida", "retirement-taxes/florida.html"), ("New York", "retirement-taxes/new-york.html"), ("Texas", "retirement-taxes/texas.html")])}
{col("Compare", [("All alternatives", "alternatives/"), ("ProjectionLab", "alternatives/projectionlab.html"), ("Boldin", "alternatives/boldin.html"), ("MaxiFi Planner", "alternatives/maxifi.html"), ("Contact", "mailto:contact@retirology.app")]).replace(f'href="{root}mailto:', 'href="mailto:')}
      </div>
      <p class="mt-10 pt-6 border-t border-slate-200 text-xs text-slate-500 leading-relaxed max-w-3xl">
        © {TODAY.year} Retirology. Retirology is an educational tool. Nothing in the app or on this site is financial, tax or legal advice. For advice on your situation, talk to a licensed professional.
      </p>
    </div>
  </footer>"""


def css_version(name: str) -> str:
    """A short hash of a stylesheet, appended to its links. GitHub Pages lets
    browsers cache CSS for 10 minutes, so without it a new page can render
    with the previous stylesheet (2026-10-18: the homepage AI section)."""
    return hashlib.sha256((SITE_DIR / "styles" / name).read_bytes()).hexdigest()[:10]


TOO_LONG: list[str] = []


def page(path: str, *, title: str, description: str, body: str, active: str = "",
         jsonld: list[dict] | None = None, og_type: str = "article") -> None:
    # Search results show about 60 characters of a title and 160 of a
    # description; Google shows the site name on its own line anyway.
    if len(title) > 60 and title.endswith(" | Retirology"):
        title = title[: -len(" | Retirology")]
    if len(title) > 60 or len(description) > 160:
        TOO_LONG.append(f"{path}: title {len(title)}, description {len(description)}")
    depth = path.count("/")
    root = "../" * depth
    url = SITE + (path[: -len("index.html")] if path.endswith("index.html") else path)
    ld = "\n".join(
        f'  <script type="application/ld+json">\n{json.dumps(d, indent=2, ensure_ascii=False)}\n  </script>'
        for d in (jsonld or [])
    )
    out = f"""<!doctype html>
<!-- Generated by _build/build.py — edit the sources there, not this file. -->
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
  <meta name="theme-color" content="#000000" />
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}" />
  <link rel="canonical" href="{url}" />

  <link rel="icon" type="image/x-icon" href="{root}assets/favicon/favicon.ico" />
  <link rel="icon" type="image/png" sizes="96x96" href="{root}assets/favicon/favicon-96x96.png" />
  <link rel="apple-touch-icon" sizes="180x180" href="{root}assets/favicon/apple-touch-icon.png" />
  <link rel="manifest" href="{root}assets/favicon/site.webmanifest" />

  <meta property="og:type" content="{og_type}" />
  <meta property="og:site_name" content="Retirology" />
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(description)}" />
  <meta property="og:url" content="{url}" />
  <meta property="og:image" content="{OG_IMAGE}" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{esc(title)}" />
  <meta name="twitter:description" content="{esc(description)}" />
  <meta name="twitter:image" content="{OG_IMAGE}" />

  <link rel="stylesheet" href="{root}styles/site.css?v={css_version('site.css')}" />
  <link rel="stylesheet" href="{root}styles/custom.css?v={css_version('custom.css')}" />
{ld}
</head>
<body class="bg-white text-slate-900">

  <a href="#main" class="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:bg-white focus:text-slate-900 focus:px-3 focus:py-2 focus:rounded-md focus:shadow">Skip to content</a>

{header(root, active)}

  <main id="main">
{body.replace("{{root}}", root)}
  </main>

{footer(root)}

</body>
</html>
"""
    target = SITE_DIR / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(out)
    SITEMAP.append(url)


def breadcrumb_ld(trail: list[tuple[str, str]]) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": name, "item": SITE + href}
            for i, (name, href) in enumerate(trail)
        ],
    }


def faq_ld(faq: list[tuple[str, str]]) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", a)}}
            for q, a in faq
        ],
    }


CALCULATORS = [  # (footer label, page, anchor) — every free calculator on the site
    ("72(t) SEPP payments", "guides/72t-sepp.html", "sepp-calc"),
    ("ACA subsidy", "guides/aca-subsidy-cliff.html", "aca-calc"),
    ("Roth conversion tax", "guides/roth-conversion-ladder.html", "roth-calc"),
    ("FI number and Coast FI", "guides/fi-number.html", "fi-calc"),
    ("Retirement tax by state", "retirement-taxes/", "calculator"),
]


def calculator_ld(name: str, path: str, anchor: str, description: str) -> dict:
    """A free in-page calculator, described for search engines."""
    return {
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": name,
        "url": SITE + (path[: -len("index.html")] if path.endswith("index.html") else path) + "#" + anchor,
        "description": description,
        "applicationCategory": "FinanceApplication",
        "operatingSystem": "Any",
        "browserRequirements": "Requires JavaScript",
        "isAccessibleForFree": True,
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        "publisher": {"@type": "Organization", "name": "Retirology", "url": SITE},
    }


def jump(anchor: str) -> str:
    return f' · <a href="#{anchor}" class="underline decoration-slate-300 underline-offset-2 hover:decoration-slate-900">Jump to the calculator</a>'


def article_ld(title: str, description: str, path: str, published: str) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": title,
        "description": description,
        "mainEntityOfPage": SITE + (path[: -len("index.html")] if path.endswith("index.html") else path),
        # Full ISO 8601 with a time zone, as Google's Article guidelines ask.
        "datePublished": f"{published}T00:00:00+00:00",
        "dateModified": f"{TODAY.isoformat()}T00:00:00+00:00",
        "author": {"@type": "Organization", "name": "Retirology", "url": SITE},
        "publisher": {"@type": "Organization", "name": "Retirology", "url": SITE,
                      "logo": {"@type": "ImageObject", "url": SITE + "assets/logo.png"}},
        "image": OG_IMAGE,
    }


def crumbs_html(trail: list[tuple[str, str]]) -> str:
    parts = []
    for i, (name, href) in enumerate(trail):
        if i == len(trail) - 1:
            parts.append(f'<span class="text-slate-700">{esc(name)}</span>')
        else:
            parts.append(f'<a href="{{{{root}}}}{href}" class="hover:text-slate-900">{esc(name)}</a>')
    sep = '<span class="text-slate-400" aria-hidden="true">/</span>'
    return f'<nav class="flex flex-wrap items-center gap-2 text-sm text-slate-500" aria-label="Breadcrumb">{sep.join(parts)}</nav>'


def hero(trail, eyebrow: str, h1: str, lede: str, meta: str = "") -> str:
    meta_html = f'\n        <p class="mt-4 text-sm text-slate-500">{meta}</p>' if meta else ""
    return f"""    <section class="hero-halo">
      <div class="mx-auto max-w-3xl px-4 sm:px-6 pt-10 sm:pt-14 pb-8">
        {crumbs_html(trail)}
        <p class="mt-8 text-sm font-semibold uppercase tracking-wider text-brand-green">{esc(eyebrow)}</p>
        <h1 class="mt-3 text-4xl sm:text-5xl font-extrabold tracking-tight leading-[1.1]">{h1}</h1>
        <p class="mt-5 text-lg sm:text-xl text-slate-600 leading-relaxed">{lede}</p>{meta_html}
      </div>
    </section>"""


def cta(heading: str, text: str) -> str:
    return f"""        <aside class="not-prose mt-14 rounded-2xl gradient-ring gradient-ring-glow bg-white p-6 sm:p-8">
          <p class="text-sm font-semibold uppercase tracking-wider text-brand-green">Run it on your own numbers</p>
          <p class="mt-2 text-2xl font-extrabold tracking-tight text-slate-900">{heading}</p>
          <p class="mt-3 text-slate-600 leading-relaxed">{text}</p>
          <div class="mt-5 flex flex-wrap gap-3">
            <a href="{{{{root}}}}index.html#pricing" class="inline-flex items-center gap-2 rounded-lg btn-brand-gradient text-white font-semibold px-5 py-3 no-underline">Buy Retirology, from $19</a>
            <a href="{{{{root}}}}index.html#features" class="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white text-slate-900 font-semibold px-5 py-3 hover:bg-slate-50 no-underline">See the features</a>
          </div>
          <p class="mt-4 text-sm text-slate-500">macOS, Windows and Linux. No account or subscription, and your data stays on your computer.</p>
        </aside>"""


def faq_html(faq: list[tuple[str, str]], heading: str = "Common questions") -> str:
    items = "\n".join(
        f"""          <details class="group p-5">
            <summary class="flex items-center justify-between gap-4"><span class="font-semibold text-slate-900">{esc(q)}</span><span class="chev text-slate-500">{ARROW}</span></summary>
            <p class="mt-3 mb-0">{a}</p>
          </details>"""
        for q, a in faq
    )
    return f"""        <h2>{heading}</h2>
        <div class="not-prose divide-y divide-slate-200 rounded-xl border border-slate-200 bg-white">
{items}
        </div>"""


SITEMAP: list[str] = []


# ─────────────────────────────── states ───────────────────────────────

def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def money(v: float) -> str:
    return f"${v:,.0f}"


def load_states() -> list[dict]:
    states = []
    for p in sorted(glob.glob(str(STATE_DATA / "*.yaml"))):
        d = yaml.safe_load(open(p))
        d["slug"] = slug(d["state"])
        d["bullets"] = state_tax.summarize(d)
        # A state whose figures for the base year aren't out yet: the app
        # leads with a note and raises its indexed amounts (carry-forward).
        d["fig_year"] = int(d.get("data_year") or Y)
        d["carried"] = d["fig_year"] < Y and not d.get("no_income_tax")
        d["figures_note"] = d["bullets"].pop(0) if d["bullets"] and "aren't published yet" in d["bullets"][0] else ""
        d["examples"] = {e["key"]: compute(e, d["code"]) for e in EXAMPLES}
        d["early"] = early_figures(d)
        states.append(d)
    return sorted(states, key=lambda s: s["state"])


def law_phrase(d: dict) -> str:
    """What a page's figures are computed under, said plainly."""
    if not d.get("carried"):
        return f"{Y} law"
    raised = "; amounts the state adjusts for inflation are raised a year" if d.get("indexed") else ""
    return f"{Y} federal law and {d['state']}'s {d['fig_year']} figures ({Y}'s aren't published yet{raised})"


def rate_sentence(d: dict) -> str:
    first = d["bullets"][0]
    name = d["state"]
    if first.startswith("No state income tax"):
        return f"{name} has no state income tax."
    m = re.match(r"Flat ([\d.]+%) income tax", first)
    if m:
        return f"{name} has a flat {m.group(1)} income tax."
    m = re.match(r"Income tax from ([\d.]+%) to ([\d.]+%)", first)
    if m:
        return f"{name}'s income tax rates run from {m.group(1)} to {m.group(2)}."
    return first


def classify(d: dict) -> dict:
    b = d["bullets"][1:]
    ss = [x for x in b if x.startswith("Social Security")]
    retirement = [x for x in b if any(k in x for k in ("401(k)", "IRA", "Retirement income", "Pension income"))]
    extra = [x for x in b if x.startswith("Extra")]
    gains = [x for x in b if "apital gains" in x]
    other = [x for x in b if x not in ss + retirement + extra + gains]
    return {"ss": ss, "retirement": retirement, "extra": extra, "gains": gains, "other": other}


def no_tax(d: dict) -> bool:
    return bool(d.get("no_income_tax"))


def ss_cell(s: dict) -> str:
    if no_tax(s):
        return "No income tax"
    c = classify(s)
    b = c["ss"][0] if c["ss"] else ""
    if "isn't taxed" in b or not b:
        return "Not taxed"
    if "as on your federal return" in b:
        return "Taxed"
    return "Partly exempt"


def state_faq(d: dict) -> list[tuple[str, str]]:
    n = d["state"]
    c = classify(d)
    if no_tax(d):
        nt = f"No. {n} has no state income tax, so Social Security, retirement-account withdrawals, pensions and Roth conversions aren't taxed by the state."
        faq = [
            (f"Does {n} tax Social Security?", f"No. {n} has no state income tax."),
            (f"Does {n} tax 401(k) and IRA withdrawals?", nt),
            (f"Does {n} tax pensions?", f"No. {n} has no state income tax."),
            (f"Does {n} tax Roth conversions?", f"No. {n} has no state income tax. Federal income tax still applies to a conversion."),
        ]
        if c["gains"]:
            faq.append((f"Does {n} tax capital gains?", " ".join(c["gains"]) + " Most retirees fall well under that threshold."))
        return faq

    ss = c["ss"][0] if c["ss"] else "Social Security isn't taxed."
    ss_answer = ("No. " + ss) if "isn't taxed" in ss else ss

    def lead(bullets: list[str]) -> str:
        text = " ".join(bullets)
        if all("fully exempt" in x and "income up to" not in x for x in bullets):
            m = re.search(r"from age ([\d½]+)", text)
            return (f"Not from age {m.group(1)}. Before then, yes. " if m else "No. ") + text
        return "Partly. " + text

    ret_plan = [x for x in c["retirement"] if any(k in x for k in ("401(k)", "IRA", "Retirement income"))]
    ret_pension = [x for x in c["retirement"] if "ension" in x]
    conv = [x for x in c["retirement"] if "Roth conversion" in x]
    taxed = "Yes, at the state's regular income tax rates."
    extra = (" Also: " + " ".join(x[0].lower() + x[1:] for x in c["extra"])) if c["extra"] else ""
    return [
        (f"Does {n} tax Social Security?", ss_answer),
        (f"Does {n} tax 401(k) and IRA withdrawals?",
         (lead(ret_plan) if ret_plan else f"{taxed} {n} has no special exclusion for retirement-account withdrawals.") + extra),
        (f"Does {n} tax pensions?",
         lead(ret_pension) if ret_pension else f"{taxed} {n} has no special pension exclusion."),
        (f"Does {n} tax Roth conversions?",
         lead(conv) + ("" if all("fully exempt" in x for x in conv) else " Anything above that is taxed like other income.")
         if conv else f"Yes. A Roth conversion counts as income in {n} in the year you convert, taxed at the state's regular rates. Qualified Roth withdrawals later aren't taxed."),
        (f"What is {n}'s income tax rate in {Y}?", rate_sentence(d)
         + (f" (Its {d['fig_year']} rates: {Y}'s aren't published yet.)" if d.get("carried") else "")),
    ]


def brackets_html(d: dict) -> str:
    br = d.get("brackets") or {}
    single, mfj = br.get("single") or [], br.get("mfj") or []
    if len(single) <= 1 and len(mfj) <= 1:
        return ""

    def rows(brs):
        out, lo = [], 0
        for upper, rate in brs:
            if upper is None:
                out.append((f"Over {money(lo)}", rate))
            else:
                out.append((f"{money(lo)} – {money(upper)}" if lo else f"Up to {money(upper)}", rate))
                lo = upper
        return out

    s, m = rows(single), rows(mfj)
    n = max(len(s), len(m))
    trs = "\n".join(
        "            <tr>"
        + (f"<td>{s[i][0]}</td><td class=\"num\">{s[i][1] * 100:g}%</td>" if i < len(s) else "<td></td><td></td>")
        + (f"<td>{m[i][0]}</td><td class=\"num\">{m[i][1] * 100:g}%</td>" if i < len(m) else "<td></td><td></td>")
        + "</tr>"
        for i in range(n)
    )
    indexed = " Brackets are adjusted for inflation each year." if d.get("indexed") else ""
    year = f"{d['fig_year']} figures" if d.get("carried") else str(Y)
    pending = (f" {Y}'s brackets aren't published yet; these are {d['fig_year']}'s." if d.get("carried") else "")
    return f"""        <h2>{d['state']} income tax brackets ({year})</h2>
        <p>Rates apply to {d['state']} taxable income, after the state's deductions and the retirement breaks above.{indexed}{pending}</p>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Single</th><th class="num">Rate</th><th>Married filing jointly</th><th class="num">Rate</th></tr></thead>
            <tbody>
{trs}
            </tbody>
          </table>
        </div>"""


def examples_html(d: dict, ranks: dict) -> str:
    n = d["state"]
    rows = []
    for e in EXAMPLES:
        r = d["examples"][e["key"]]
        rows.append(
            f"            <tr><td><span class=\"font-semibold text-slate-900\">{e['title']}</span><br><span class=\"text-sm\">{e['describe'][0].upper() + e['describe'][1:]}</span></td>"
            f"<td class=\"num\">{money(r['total_income'])}</td><td class=\"num font-semibold text-slate-900\">{money(r['state_tax'])}</td>"
            f"<td class=\"num\">{r['rate'] * 100:.1f}%</td></tr>"
        )
    rank, tied = ranks[d["code"]]
    couple = d["examples"]["couple67"]["state_tax"]
    if couple == 0:
        rank_text = f"That couple would owe nothing in {n}, one of {tied} states (counting DC) where they'd pay $0."
    else:
        rank_text = f"For the retired couple, {n} ranks {ordinal(rank)} lowest of the 50 states and DC."
    return f"""        <h2>What retirees pay in {n}: three examples</h2>
        <p>Calculated with Retirology's tax engine under {law_phrase(d)}, using the state's standard deduction, its retirement breaks and the {Y} federal rules for how much Social Security is taxable. {rank_text}</p>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Household</th><th class="num">Total income</th><th class="num">{n} tax</th><th class="num">Share</th></tr></thead>
            <tbody>
{chr(10).join(rows)}
            </tbody>
          </table>
        </div>
        <p class="text-sm text-slate-500">State income tax only, before local taxes, property tax relief and credits not listed above. Federal income tax is extra and the same in every state.</p>
        <p>To compare {n} with every other state on your own income, try the <a href="index.html#calculator">retirement tax calculator for all 50 states</a>.</p>"""


EARLY_AGES = (50, 55, 60, 62, 65)
EARLY_AMOUNT = 40_000


def early_figures(d: dict) -> dict:
    """{kind: {age: state tax}} on $40,000 of IRA, 401(k) or Roth-conversion income for a single
    person with no other income, which is where a state's age-based breaks show up."""
    out = {}
    for kind in ("ira", "plan", "conversion"):
        out[kind] = {a: compute({"status": "single", "people": [{"age": a, kind: EARLY_AMOUNT}], "gains": 0},
                                d["code"])["state_tax"] for a in EARLY_AGES}
    return out


def early_summary(d: dict) -> str:
    n, e = d["state"], d["early"]["ira"]
    first, last = e[EARLY_AGES[0]], e[EARLY_AGES[-1]]
    if no_tax(d):
        return f"No. {n} has no state income tax at any age."
    if first == last:
        return (f"Yes, the same as at any age: {money(EARLY_AMOUNT)} of IRA withdrawals costs about {money(first)} "
                f"in {n} income tax whether you're 50 or 65.")
    drop = next(a for a in EARLY_AGES if e[a] < first)
    return (f"Yes, more than for older retirees. {n}'s tax breaks for older residents start by age {drop}, so "
            f"{money(EARLY_AMOUNT)} of IRA withdrawals costs about {money(first)} in {n} tax at 50 and "
            f"{money(last)} at 65.")


def early_html(d: dict) -> str:
    n = d["state"]
    if no_tax(d):
        return f"""        <h2>Retiring early in {n}</h2>
        <p>{n} has no state income tax, so 401(k) and IRA withdrawals, Roth conversions and early SEPP payments aren't taxed by the state at any age. Before 65, the same income still sets your ACA health insurance subsidy, so it pays to plan withdrawals and conversions together: see the <a href="{{{{root}}}}guides/aca-subsidy-cliff.html">ACA subsidy cliff</a> and the <a href="{{{{root}}}}guides/roth-conversion-ladder.html">Roth conversion ladder</a>.</p>"""
    e = d["early"]
    rows = "\n".join(
        f"            <tr><td>{a}</td><td class=\"num\">{money(e['ira'][a])}</td><td class=\"num\">{money(e['plan'][a])}</td>"
        f"<td class=\"num\">{money(e['conversion'][a])}</td></tr>" for a in EARLY_AGES)
    same = all(len(set(v.values())) == 1 for v in e.values())
    finding = (f"{n} taxes this income the same at every age, so retiring early doesn't cost more in state tax."
               if same else
               f"{n}'s tax breaks for older residents depend on age, so the same income costs more if you retire early.")
    return f"""        <h2>Retiring early in {n}</h2>
        <p>Many states exempt retirement income only from a certain age, so early retirees can pay more than the headline rules suggest. Here is {n} income tax on {money(EARLY_AMOUNT)} of income for a single person with no other income, by age and kind:</p>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Age</th><th class="num">IRA withdrawals</th><th class="num">401(k) withdrawals</th><th class="num">Roth conversion</th></tr></thead>
            <tbody>
{rows}
            </tbody>
          </table>
        </div>
        <p>{finding} Before 65, this income also sets your ACA health insurance subsidy, so plan withdrawals and conversions together: see the <a href="{{{{root}}}}guides/aca-subsidy-cliff.html">ACA subsidy cliff</a>, the <a href="{{{{root}}}}guides/roth-conversion-ladder.html">Roth conversion ladder</a> and <a href="{{{{root}}}}guides/72t-sepp.html">72(t) SEPP payments</a>.</p>
        <p class="text-sm text-slate-500">Calculated with Retirology's tax engine under {law_phrase(d)}: {n} income tax only, single filer, before local taxes and credits not listed above.</p>"""


def ordinal(n: int) -> str:
    suf = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suf}"


def state_page(d: dict, states: list[dict], ranks: dict) -> None:
    n = d["state"]
    path = f"retirement-taxes/{d['slug']}.html"
    c = classify(d)
    couple = d["examples"]["couple67"]
    rank, tied = ranks[d["code"]]
    friendly = (f"It depends on your income, but for a retired couple, both 67, with {money(couple['total_income'])} of "
                f"income (Social Security, IRA and 401(k) withdrawals and dividends), "
                + (f"{n} income tax is $0, one of {tied} states (counting DC) where they'd pay nothing."
                   if couple["state_tax"] == 0 else
                   f"{n} income tax is about {money(couple['state_tax'])}, the {ordinal(rank)} lowest of the 50 states and DC."))
    faq = state_faq(d) + [
        (f"Is {n} tax-friendly for retirees?", friendly),
        (f"Does {n} tax retirement income if I retire early?", early_summary(d)),
    ]
    # The title asks what searchers ask ("does New Jersey tax Social
    # Security"); the description opens with this state's answer.
    nm = "the District of Columbia" if d["code"] == "DC" else n   # mid-sentence
    # Titles stay within ~60 characters and descriptions within 160, so
    # search results show them whole: the fullest wording that fits.
    short = "DC" if d["code"] == "DC" else n
    title = next(t for t in (f"Does {short} Tax Social Security and Retirement Income? ({Y})",
                             f"Does {short} Tax Social Security & Retirement Income? ({Y})",
                             f"Does {short} Tax Social Security & Retirement? ({Y})") if len(t) <= 60)
    if no_tax(d):
        description = (f"No: {n} has no state income tax, so Social Security, IRAs, 401(k)s and pensions aren't taxed. "
                       f"What that means for early retirees in {Y}.")
    else:
        ss_bullet = (c["ss"][0] if c["ss"] else "Social Security isn't taxed.").rstrip(".")
        answer = {"Not taxed": f"No: {nm} doesn't tax Social Security.",
                  "Taxed": f"Yes: {nm} taxes Social Security as on your federal return."}.get(
            ss_cell(d), f"Partly. {ss_bullet}.")
        rate = rate_sentence(d)
        long_tail = f"How {nm} taxes IRAs, 401(k)s, pensions and Roth conversions in {Y}, with examples."
        short_tail = f"How IRAs, pensions and Roth conversions are taxed in {Y}."
        description = next((x for x in (f"{answer} {rate} {long_tail}", f"{answer} {rate} {short_tail}",
                                         f"{answer} {rate}", f"{answer} {short_tail}") if len(x) <= 160), answer)
    lede = (f"{rate_sentence(d)} Here's how {n} treats Social Security, retirement-account withdrawals, pensions and "
            f"Roth conversions in {Y}. For example, a retired couple, both 67, with "
            f"{money(couple['total_income'])} of income pays "
            + (f"<strong class=\"text-slate-900\">nothing</strong> in {n} income tax." if couple["state_tax"] == 0 else
               f"about <strong class=\"text-slate-900\">{money(couple['state_tax'])}</strong> in {n} income tax."))

    rules = "\n".join(f"          <li>{esc(b)}</li>" for b in ([d["figures_note"]] if d["figures_note"] else []) + d["bullets"])
    notes = d.get("notes") or ""
    notes_html = ""
    if notes and not no_tax(d) or (no_tax(d) and c["gains"]):
        notes_html = f"""        <h2>Details and limits</h2>
        <p>{esc(notes)}</p>"""
    locs = sorted(d.get("localities") or [], key=lambda l: l["name"].lower())
    loc_html = ""
    if locs:
        def rate_of(l: dict) -> str:
            taxes = l.get("taxes") or []
            if not l.get("applies_to_retirement_income", True):
                return "wages only"
            if len(taxes) == 1 and taxes[0].get("rate") is not None:
                return f"{float(taxes[0]['rate']) * 100:.4g}%"
            if l.get("type") == "surcharge_on_state":
                return f"{float(l.get('surcharge_pct_of_state_tax') or 0):g}% of state tax"
            return "graduated"
        if len(locs) > 8:
            cells = "\n".join(
                f'          <div class="flex justify-between gap-3 border-b border-slate-100 py-1"><span>{esc(l["name"])}</span>'
                f'<span class="tabular-nums text-slate-500">{rate_of(l)}</span></div>' for l in locs)
            items = f"""        <div class="grid gap-x-8 sm:grid-cols-2 lg:grid-cols-3 text-sm">
{cells}
        </div>"""
        else:
            items = "        <ul>\n" + "\n".join(
                f"          <li>{esc(l['name'])}: {rate_of(l)}</li>" for l in locs) + "\n        </ul>"
        loc_html = f"""        <h2>Local income taxes</h2>
        <p>{"Every county in " + n + " charges" if len(locs) > 8 else "Some places in " + n + " charge"} a local
        income tax on top of the state's (the latest published rates; "graduated" means rates or thresholds that rise with income).
        Retirology includes it when you pick your {"county" if len(locs) > 8 else "locality"}:</p>
{items}"""
    srcs = "\n".join(
        f'          <li><a href="{esc(s)}" rel="noopener">{esc(re.sub(r"^https?://(www\.)?", "", s).split("/")[0])}</a></li>'
        for s in d.get("sources") or []
    )
    others = "\n".join(
        f'          <a href="{s["slug"]}.html" class="rounded-md border border-slate-200 px-2.5 py-1.5 hover:border-slate-400 hover:text-slate-900">{s["state"]}</a>'
        for s in states if s["code"] != d["code"]
    )
    trail = [("Home", ""), ("Retirement taxes by state", "retirement-taxes/"), (n, path)]
    body = f"""{hero(trail, "Retirement taxes by state", f"How {esc(n)} taxes retirement income in {Y}", lede,
                 f"Updated {REVIEWED} · {Y} tax year" + (f" · {d['fig_year']} state figures" if d.get("carried") else ""))}

    <section class="pb-16">
      <div class="mx-auto max-w-3xl px-4 sm:px-6 prose-rt">
        <div class="not-prose rounded-xl border border-slate-200 bg-slate-50 p-5 sm:p-6">
          <p class="text-sm font-semibold uppercase tracking-wider text-slate-500">{esc(n)} at a glance</p>
          <ul class="mt-3 space-y-2 text-slate-700">
{rules}
          </ul>
        </div>

{faq_html(faq, f"{esc(n)} retirement tax questions")}

{examples_html(d, ranks)}

{early_html(d)}

{brackets_html(d)}

{notes_html}

{loc_html}

{cta(f"See your own {esc(n)} tax, year by year",
     f"Retirology applies {esc(n)}'s rules to every year of your retirement, including the age-based breaks and how it taxes Social Security, Roth conversions and capital gains, along with federal tax, ACA subsidies and Medicare IRMAA. Change the state to compare.")}

        <h2>Sources</h2>
        <p>Rates and rules for the {d['fig_year'] if d.get("carried") else Y} tax year, from Retirology's state tax data (reviewed {REVIEWED}):</p>
        <ul>
{srcs}
        </ul>
        <p class="text-sm text-slate-500">This page explains state tax rules in general terms. It isn't tax advice. For your situation, check your state's official instructions or ask a tax professional.</p>

        <h2>Other states</h2>
        <div class="not-prose flex flex-wrap gap-2 text-sm text-slate-600">
{others}
        </div>
      </div>
    </section>"""
    body = re.sub(r"\n{3,}", "\n\n", body)
    page(path, title=title, description=description, body=body, active="taxes",
         jsonld=[article_ld(f"How {n} taxes retirement income in {Y}", description, path, "2026-10-10"),
                 faq_ld(faq), breadcrumb_ld(trail)])


STATE_CALC_INPUT = ('class="mt-1 block w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-base '
                    'font-normal text-slate-900"')


def state_calculator_html(states: list[dict]) -> str:
    """'Your retirement tax in every state': the form, the ranked table and
    the script. The figures come from retirement-taxes/data/*.json, written
    by statecalc.build from the app's engine; checked by
    _build/check_calculators.py."""
    info = {s["code"]: [s["state"], s["slug"], bool(s.get("carried"))] for s in states}
    sel = lambda opts, cur: "".join(  # noqa: E731
        f'<option value="{v}"{" selected" if v == cur else ""}>{esc(lab)}</option>' for v, lab in opts)
    ss_opts = [(str(v), "None" if v == 0 else money(v)) for v in statecalc.SS]
    homes = [("", "Choose a state")] + [(s["code"], s["state"]) for s in states]
    carried = sum(1 for s in states if s.get("carried"))
    carried_note = (f" States marked * hadn't published {Y} figures yet; they use {Y - 1}'s, raised for inflation "
                    "where the state adjusts them each year." if carried else "")
    return f"""        <h2 id="calculator" class="scroll-mt-24">Your retirement tax in every state</h2>
        <p>Enter your own retirement income to see what each state would charge you in {Y}, ranked from lowest to highest.</p>
        <div class="not-prose rounded-xl border border-slate-200 bg-slate-50 p-4 sm:p-6" id="state-calc">
          <form class="grid gap-4 sm:grid-cols-3" onsubmit="return false">
            <label class="block text-sm font-semibold text-slate-900">Filing status
              <select id="cs-status" {STATE_CALC_INPUT}>{sel(statecalc.STATUSES, "mfj")}</select>
            </label>
            <label class="block text-sm font-semibold text-slate-900">Age
              <select id="cs-age" {STATE_CALC_INPUT}>{sel([(k, l) for k, l, _ in statecalc.AGES], "65")}</select>
            </label>
            <label class="block text-sm font-semibold text-slate-900">Your state (optional)
              <select id="cs-home" {STATE_CALC_INPUT}>{sel(homes, "")}</select>
            </label>
            <label class="block text-sm font-semibold text-slate-900">Retirement income, per year
              <input id="cs-w" type="number" inputmode="decimal" min="0" max="{statecalc.MAX_W}" step="1000" value="60000" {STATE_CALC_INPUT} />
            </label>
            <label class="block text-sm font-semibold text-slate-900">Comes from
              <select id="cs-kind" {STATE_CALC_INPUT}>{sel(statecalc.KINDS, "ira")}</select>
            </label>
            <label class="block text-sm font-semibold text-slate-900">Social Security, per year
              <select id="cs-ss" {STATE_CALC_INPUT}>{sel(ss_opts, "40000")}</select>
            </label>
          </form>
          <p class="mt-5 text-sm text-slate-700" id="cs-sum" aria-live="polite">Loading…</p>
          <div class="table-wrap mt-3">
            <table>
              <thead><tr><th class="num">#</th><th>State</th><th class="num">Tax</th><th class="num">Share</th><th class="hidden sm:table-cell w-48"><span class="sr-only">Compared</span></th></tr></thead>
              <tbody id="cs-rows"></tbody>
            </table>
          </div>
          <p class="mt-3 text-xs text-slate-500">State income tax for {Y}, before local taxes. A married couple's income is split evenly and both spouses are the age chosen; Social Security is the household's total, in $5,000 steps. Interest, dividends and capital gains aren't included. Calculated with Retirology's tax engine (the same figures as each state's page), to within about a dollar.{carried_note} An estimate, not tax advice.</p>
        </div>
        <script>
          // Retirement tax in every state ({Y}), from Retirology's engine.
          (function () {{
            var INFO = {json.dumps(info, separators=(",", ":"))};
            function at(cv, w) {{
              var n = cv.length / 2;
              if (!n) return 0;
              if (n === 1 || w <= cv[0]) return cv[1];
              var lo = 0, hi = n - 1;
              if (w >= cv[2 * hi]) lo = hi - 1;
              else while (hi - lo > 1) {{ var m = (lo + hi) >> 1; if (cv[2 * m] <= w) lo = m; else hi = m; }}
              var x0 = cv[2 * lo], y0 = cv[2 * lo + 1], x1 = cv[2 * lo + 2], y1 = cv[2 * lo + 3];
              return y0 + (w - x0) * (y1 - y0) / (x1 - x0);
            }}
            function taxes(data, ss, w) {{
              var i = data.ss.indexOf(ss), out = {{}};
              for (var c in data.states) out[c] = Math.max(0, at(data.states[c][i], w));
              return out;
            }}
            window.retirologyStateTaxes = taxes;
            if (typeof fetch !== "function" || !document.querySelector) return;
            var $ = function (id) {{ return document.getElementById(id); }};
            var fmt = function (v) {{ return "$" + Math.round(v).toLocaleString("en-US"); }};
            var cache = {{}}, seq = 0;
            function ord(n) {{ var s = ["th", "st", "nd", "rd"], v = n % 100; return n + (s[(v - 20) % 10] || s[v] || s[0]); }}
            function render(data) {{
              var w = parseFloat($("cs-w").value), ss = parseInt($("cs-ss").value, 10), home = $("cs-home").value;
              if (!(w >= 0) || w > {statecalc.MAX_W}) {{ $("cs-sum").textContent = "Enter your retirement income, up to {money(statecalc.MAX_W)}."; $("cs-rows").innerHTML = ""; return; }}
              var t = taxes(data, ss, w), total = w + ss;
              var list = Object.keys(t).map(function (c) {{ return [c, Math.round(t[c])]; }});
              list.sort(function (a, b) {{ return a[1] - b[1] || (INFO[a[0]][0] < INFO[b[0]][0] ? -1 : 1); }});
              var max = Math.max(1, list[list.length - 1][1]), rank = 0, rows = [], zero = 0, homeRank = 0;
              list.forEach(function (r, k) {{
                if (k === 0 || r[1] !== list[k - 1][1]) rank = k + 1;
                if (r[1] === 0) zero++;
                if (r[0] === home) homeRank = rank;
                var i = INFO[r[0]];
                rows.push('<tr' + (r[0] === home ? ' class="bg-amber-50"' : '') + '><td class="num">' + rank + '</td><td><a href="' + i[1] + '.html">' + i[0] + '</a>' + (i[2] ? ' *' : '') +
                  '</td><td class="num font-semibold text-slate-900">' + fmt(r[1]) + '</td><td class="num">' + (total > 0 ? (r[1] / total * 100).toFixed(1) : "0.0") +
                  '%</td><td class="hidden sm:table-cell"><span class="block h-4 rounded-md bg-brand-green" style="width:' + (r[1] / max * 100).toFixed(1) + '%"></span></td></tr>');
              }});
              $("cs-rows").innerHTML = rows.join("");
              var top = list[list.length - 1], s = zero + " of 51 states (counting DC) would charge nothing on this income. ";
              if (home) {{
                s += INFO[home][0] + ": " + fmt(t[home]) + " a year, the " + ord(homeRank) + " lowest of 51.";
              }} else s += "The most: " + INFO[top[0]][0] + " at " + fmt(top[1]) + " a year.";
              $("cs-sum").textContent = s;
            }}
            function update() {{
              var file = "data/" + $("cs-status").value + "-" + $("cs-age").value + "-" + $("cs-kind").value + ".json", my = ++seq;
              if (cache[file]) return render(cache[file]);
              fetch(file).then(function (r) {{ return r.json(); }}).then(function (d) {{
                cache[file] = d; if (my === seq) render(d);
              }}).catch(function () {{ $("cs-sum").textContent = "Couldn't load the state figures. Try reloading the page."; }});
            }}
            ["cs-status", "cs-age", "cs-home", "cs-w", "cs-kind", "cs-ss"].forEach(function (id) {{ $(id).addEventListener("input", update); }});
            update();
          }})();
        </script>"""


def state_hub(states: list[dict], ranks: dict) -> None:
    path = "retirement-taxes/index.html"
    none = [s for s in states if no_tax(s)]
    ss_free = [s for s in states if no_tax(s) or any(b.startswith("Social Security isn't taxed") for b in s["bullets"])]
    zero_couple = [s for s in states if s["examples"]["couple67"]["state_tax"] == 0]

    cell_ss = ss_cell

    def cell_ret(s):
        if no_tax(s):
            return "—"
        c = classify(s)
        r = c["retirement"]
        if not r:
            return "None" + (" (senior break only)" if c["extra"] else "")
        covers_iras = any(k in x for x in r for k in ("IRA", "Retirement income"))
        full = all("fully exempt" in x and "income up to" not in x for x in r)
        if full and covers_iras:
            m = re.search(r"from age ([\d½]+)", " ".join(r))
            return "Full exclusion" + (f" from {m.group(1)}" if m else "")
        return "Partial exclusion"

    rows = "\n".join(
        f'            <tr data-tax="{s["examples"]["couple67"]["state_tax"]}" data-name="{s["state"]}">'
        f'<td><a href="{s["slug"]}.html">{s["state"]}</a></td>'
        f'<td>{"None" if no_tax(s) else esc(s["bullets"][0].rstrip(".").replace(" income tax", ""))}</td>'
        f'<td>{cell_ss(s)}</td><td>{cell_ret(s)}</td>'
        f'<td class="num font-semibold text-slate-900">{money(s["examples"]["couple67"]["state_tax"])}</td></tr>'
        for s in states
    )
    cheapest = sorted((s for s in states if not no_tax(s)), key=lambda s: s["examples"]["couple67"]["state_tax"])
    priciest = sorted(states, key=lambda s: -s["examples"]["couple67"]["state_tax"])[:5]
    faq = [
        ("Which states don't tax retirement income?",
         f"{len(none)} states have no income tax at all: {', '.join(s['state'] for s in none)}. "
         f"Several income-tax states also exempt most retirement income. For the example couple below, "
         f"{len(zero_couple) - len(none)} more ({', '.join(s['state'] for s in zero_couple if not no_tax(s))}) collect nothing."),
        (f"Which states tax Social Security in {Y}?",
         f"{51 - len(ss_free)} states can tax some Social Security in {Y}: "
         + ", ".join(s["state"] for s in states if s not in ss_free)
         + ". Most of them exempt it below an income limit or from a certain age."),
        ("Which states tax retirees the most?",
         "For a retired couple with $98,000 of income (half Social Security), the highest state income tax bills are in "
         + ", ".join(f"{s['state']} ({money(s['examples']['couple67']['state_tax'])})" for s in priciest) + "."),
    ]
    trail = [("Home", ""), ("Retirement taxes by state", path)]
    lede = ("How all 50 states and DC tax Social Security, 401(k) and IRA withdrawals, pensions and Roth conversions "
            f"in {Y}, and what a typical retired couple pays in each.")
    carried = [s for s in states if s.get("carried")]
    carried_text = (f" {len(carried)} states hadn't published their {Y} figures by {REVIEWED}; for them it uses their "
                    f"{Y - 1} figures, raised for inflation where the state adjusts them each year, as the app does."
                    if carried else "")
    body = f"""{hero(trail, f"{Y} state tax guide", "How every state taxes retirement income", lede,
                 f"Updated {REVIEWED} · {Y} tax year · {len(states)} jurisdictions" + jump("calculator"))}

    <section class="pb-16">
      <div class="mx-auto max-w-5xl px-4 sm:px-6 prose-rt">
        <div class="not-prose grid sm:grid-cols-3 gap-4">
          <div class="rounded-xl border border-slate-200 bg-white p-5"><p class="text-4xl font-extrabold tracking-tight text-slate-900">{len(none)}</p><p class="mt-1 text-sm text-slate-600">states with no income tax</p></div>
          <div class="rounded-xl border border-slate-200 bg-white p-5"><p class="text-4xl font-extrabold tracking-tight text-slate-900">{len(ss_free)}</p><p class="mt-1 text-sm text-slate-600">states (incl. DC) that don't tax Social Security</p></div>
          <div class="rounded-xl border border-slate-200 bg-white p-5"><p class="text-4xl font-extrabold tracking-tight text-slate-900">{len(zero_couple)}</p><p class="mt-1 text-sm text-slate-600">where our example couple pays $0</p></div>
        </div>

{state_calculator_html(states)}

        <h2>Every state, side by side</h2>
        <p>The last column is the state income tax for a retired couple, both 67, with $48,000 of Social Security, $40,000 drawn from IRAs and 401(k)s, and $10,000 of qualified dividends, $98,000 in all. Calculated with Retirology's tax engine under {Y} law.{carried_text} Click a column to sort; click a state for its full rules and more examples.</p>
        <div class="table-wrap">
          <table id="states">
            <thead><tr><th><button type="button" data-sort="name">State</button></th><th>Income tax</th><th>Social Security</th><th>Retirement income break</th><th class="num"><button type="button" data-sort="tax">Couple pays</button></th></tr></thead>
            <tbody>
{rows}
            </tbody>
          </table>
        </div>
        <p class="text-sm text-slate-500">State income tax only, before local taxes. "Partial exclusion" means a capped amount, an age requirement or an income limit; each state's page has the details.</p>

        <h2>Lowest-tax income-tax states for retirees</h2>
        <p>Among states that do have an income tax, these charged the example couple the least: {", ".join(f'<a href="{s["slug"]}.html">{s["state"]}</a> ({money(s["examples"]["couple67"]["state_tax"])})' for s in cheapest[:8])}.</p>

        <h2>Why the same retiree pays such different amounts</h2>
        <p>States don't just differ in rates. What matters most for retirees is which income each state counts:</p>
        <ul>
          <li><strong>Social Security.</strong> Most states don't tax it at all. A handful tax it only above an income limit or before a certain age.</li>
          <li><strong>Retirement-account withdrawals and pensions.</strong> Many states exclude some or all of it, often only from age 55, 59½, 62 or 65, so an early retiree can pay far more than a 67-year-old with the same income.</li>
          <li><strong>Roth conversions.</strong> A conversion is income in the year you make it. States that exclude "retirement income" sometimes include conversions in that break, and sometimes don't.</li>
          <li><strong>Capital gains.</strong> Most states tax gains like wages; a few exclude part of them or cap the rate.</li>
        </ul>
        <p>So the choice of state can be worth thousands a year, and the answer depends on your age and the mix of your income as well as the headline rate.</p>

{faq_html(faq, "Questions about state retirement taxes")}

{cta("Compare states with your own plan",
     "Retirology applies your state's rules to every year of your retirement, including exclusions by age and how it taxes Social Security, Roth conversions and capital gains, along with federal tax, ACA subsidies and IRMAA. Change the state to see the difference over your lifetime.")}

        <p class="text-sm text-slate-500 mt-10">General information about {Y} state tax rules, not tax advice. Each state page lists its sources.</p>
      </div>
    </section>
    <script>
      // Sort the state table by name or by tax (no tracking, no libraries).
      (function () {{
        var tb = document.querySelector('#states tbody'); var dir = {{}};
        document.querySelectorAll('#states [data-sort]').forEach(function (b) {{
          b.addEventListener('click', function () {{
            var k = b.dataset.sort; dir[k] = !dir[k];
            Array.from(tb.rows).sort(function (x, y) {{
              var a = k === 'tax' ? +x.dataset.tax : x.dataset.name, c = k === 'tax' ? +y.dataset.tax : y.dataset.name;
              return (a > c ? 1 : a < c ? -1 : 0) * (dir[k] ? 1 : -1);
            }}).forEach(function (r) {{ tb.appendChild(r); }});
          }});
        }});
      }})();
    </script>"""
    page(path, title=f"Which States Tax Retirement Income? {Y} Guide + Calculator",
         description=(f"How all 50 states and DC tax Social Security, IRA and 401(k) withdrawals, pensions and Roth "
                      f"conversions in {Y}, with a free calculator that ranks every state."),
         body=body, active="taxes",
         jsonld=[article_ld(f"How every state taxes retirement income in {Y}", lede, path, "2026-10-10"),
                 faq_ld(faq), breadcrumb_ld(trail),
                 calculator_ld(f"Retirement tax by state calculator ({Y})", path, "calculator",
                               f"Ranks all 50 states and DC by the {Y} state income tax on your own retirement "
                               "income: IRA, 401(k), pension or Roth conversion, with Social Security, by age.")])


def build_states() -> None:
    states = load_states()
    taxes = sorted(s["examples"]["couple67"]["state_tax"] for s in states)
    ranks = {}
    for s in states:
        t = s["examples"]["couple67"]["state_tax"]
        ranks[s["code"]] = (taxes.index(t) + 1, taxes.count(t))
    for s in states:
        state_page(s, states, ranks)
    state_hub(states, ranks)
    n = statecalc.build(SITE_DIR / "retirement-taxes" / "data")
    print(f"state calculator: {n} data files")


# ─────────────────────── guides & alternatives ───────────────────────

# ─────────────── computed figures inside guide fragments ───────────────
# A fragment writes {{calc:name}}; the build fills it from the app's own
# formulas, so a guide's numbers can't drift from what the app computes.

def _table(head: list[str], rows: list[list[str]], num_from: int = 1) -> str:
    th = "".join(f'<th{" class=\"num\"" if i >= num_from else ""}>{h}</th>' for i, h in enumerate(head))
    trs = "\n".join("            <tr>" + "".join(
        f'<td{" class=\"num\"" if i >= num_from else ""}>{c}</td>' for i, c in enumerate(r)) + "</tr>" for r in rows)
    return f"""<div class="table-wrap">
          <table>
            <thead><tr>{th}</tr></thead>
            <tbody>
{trs}
            </tbody>
          </table>
        </div>"""


def _sepp_by_age() -> str:
    rows = [[str(a), f"{taxcalc.sepp_life_expectancy(a):g}", money(taxcalc.sepp_payment(500_000, a, "RMD")),
             money(taxcalc.sepp_payment(500_000, a, "Amortization")),
             money(taxcalc.sepp_payment(500_000, a, "Annuitization"))] for a in (45, 50, 55, 57)]
    return _table(["Age at first payment", "Life expectancy (years)", "RMD method, first year",
                   "Fixed amortization at 5%", "Fixed annuitization at 5%"], rows)


def _sepp_by_rate() -> str:
    rows = [[f"{r * 100:g}%", money(taxcalc.sepp_payment(500_000, 50, "Amortization", r))] for r in (0.05, 0.055, 0.06)]
    return _table(["Interest rate", "Yearly payment"], rows)


def _sepp_balance_needed() -> str:
    rows = [[money(p), *(money(round(taxcalc.sepp_balance_for(p, a), -2)) for a in (50, 55))] for p in (24_000, 36_000, 48_000)]
    return _table(["Yearly payment wanted", "Balance needed at 50", "Balance needed at 55"], rows)


def _sepp_lock_in() -> str:
    def until(start: int) -> str:
        return "59½" if start + 5 < 59.5 else str(start + 5)
    rows = [[str(a), until(a), f"{max(5, 59.5 - a):g}"] for a in (45, 50, 54, 55, 57)]
    return _table(["Age at first payment", "Payments must continue until age", "Years locked in"], rows)


def _sepp_calculator() -> str:
    """An interactive 72(t) calculator. The app's own Single Life table and
    mortality rates are embedded as data and the three formulas are ported
    line for line from calculators.calculate_sepp_limit, so the page gives
    the same payments as the app (`_build/check_calculators.py` compares
    them on a grid — run it after every build)."""
    le = [taxcalc.sepp_life_expectancy(a) for a in range(0, 120)]
    qx = list(taxcalc.calculators.MORTALITY_RATES)
    return f"""<div class="not-prose rounded-xl border border-slate-200 bg-slate-50 p-5 sm:p-6" id="sepp-calc">
          <form class="grid gap-4 sm:grid-cols-3" onsubmit="return false">
            <label class="block text-sm font-semibold text-slate-900">Account balance
              <input id="sc-bal" type="number" inputmode="decimal" min="0" step="1000" value="500000" class="mt-1 block w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-base font-normal text-slate-900" />
            </label>
            <label class="block text-sm font-semibold text-slate-900">Age at first payment
              <input id="sc-age" type="number" inputmode="numeric" min="18" max="90" step="1" value="50" class="mt-1 block w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-base font-normal text-slate-900" />
            </label>
            <label class="block text-sm font-semibold text-slate-900">Interest rate (%)
              <input id="sc-rate" type="number" inputmode="decimal" min="0" max="12" step="0.01" value="5" class="mt-1 block w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-base font-normal text-slate-900" />
            </label>
          </form>
          <div class="table-wrap mt-5">
            <table>
              <thead><tr><th>IRS method</th><th class="num">Yearly</th><th class="num">Monthly</th></tr></thead>
              <tbody>
                <tr><td>Fixed amortization</td><td class="num" id="sc-am">–</td><td class="num" id="sc-am-m">–</td></tr>
                <tr><td>Fixed annuitization</td><td class="num" id="sc-an">–</td><td class="num" id="sc-an-m">–</td></tr>
                <tr><td>RMD method (first year)</td><td class="num" id="sc-rmd">–</td><td class="num" id="sc-rmd-m">–</td></tr>
              </tbody>
            </table>
          </div>
          <p class="mt-3 text-sm text-slate-600" id="sc-lock" aria-live="polite"></p>
          <p class="mt-2 text-xs text-slate-500">The RMD method is recalculated each year from the balance. Single Life Expectancy table; the rate can be up to the greater of 5% or 120% of the federal mid-term rate. Same formulas as Retirology's planning engine. An estimate, not tax advice.</p>
        </div>
        <script>
          // 72(t) SEPP payments (Notice 2022-6), ported from Retirology's engine.
          (function () {{
            var LE = {json.dumps(le)};
            var QX = {json.dumps(qx)};
            function lifeExp(age) {{ var a = Math.floor(age); if (a >= 120) return 1; if (a < 0) a = 0; return LE[a]; }}
            function annuityFactor(age, i) {{
              var v = 1 / (1 + i), alive = 1, f = 0, t = 0;
              for (var a = Math.max(0, Math.floor(age)); a < QX.length; a++, t++) {{ f += alive * Math.pow(v, t); alive *= 1 - QX[a]; }}
              return f;
            }}
            function sepp(bal, age, method, i) {{
              var n = lifeExp(age);
              if (method === "RMD") return bal / n;
              if (method === "Amortization") {{ if (i === 0) return bal / n; var g = Math.pow(1 + i, n); return bal * (i * g) / (g - 1); }}
              return bal / annuityFactor(age, i);
            }}
            window.retirologySepp = sepp;
            var $ = function (id) {{ return document.getElementById(id); }};
            var fmt = function (v) {{ return "$" + Math.round(v).toLocaleString("en-US"); }};
            function update() {{
              var bal = parseFloat($("sc-bal").value), age = parseFloat($("sc-age").value), i = parseFloat($("sc-rate").value) / 100;
              var ok = bal > 0 && age >= 18 && age <= 90 && i >= 0 && i <= 0.12;
              [["sc-am", "Amortization"], ["sc-an", "Annuitization"], ["sc-rmd", "RMD"]].forEach(function (m) {{
                var y = ok ? sepp(bal, age, m[1], i) : NaN;
                $(m[0]).textContent = ok ? fmt(y) : "–"; $(m[0] + "-m").textContent = ok ? fmt(y / 12) : "–";
              }});
              if (ok) {{
                var end = Math.max(age + 5, 59.5), yrs = end - age;
                $("sc-lock").textContent = "Payments must continue unchanged until age " + (end === 59.5 ? "59½" : end) + ", " + (yrs % 1 ? yrs.toFixed(1) : yrs) + " years from the first payment.";
              }} else {{ $("sc-lock").textContent = "Enter a balance, an age from 18 to 90 and a rate up to 12%."; }}
            }}
            ["sc-bal", "sc-age", "sc-rate"].forEach(function (id) {{ $(id).addEventListener("input", update); }});
            update();
          }})();
        </script>"""


_INPUT = ('class="mt-1 block w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-base '
          'font-normal text-slate-900"')


def _aca_calculator() -> str:
    """ACA premium tax credit for the plan's base year (coverage year
    taxcalc.YEAR): the app's poverty lines (Alaska and Hawaii have their own),
    applicable-percentage schedule, Medicaid line and coverage gap, ported
    from tax_engine / calculators.calculate_healthcare_cost_aca. Checked by
    `_build/check_calculators.py`."""
    te = taxcalc.tax_engine
    yr = taxcalc.YEAR
    states = state_tax.list_available_states()
    fpl = {code: [te.aca_fpl_base("single", n - 1, yr, state_code=code) for n in range(1, 9)] for code, _ in states}
    fpl[""] = [te.aca_fpl_base("single", n - 1, yr) for n in range(1, 9)]
    sched = te.aca_schedule(yr)
    data = {
        "fpl": fpl, "bands": [list(b) for b in sched.bands], "ceiling": sched.credit_ceiling_fpl,
        "expansionLine": te.MEDICAID_EXPANSION_FPL, "tol": te.FPL_LINE_TOLERANCE,
        "nonExpansion": sorted(te.MEDICAID_NON_EXPANSION_STATES), "to100": sorted(te.MEDICAID_TO_100_PCT_STATES),
    }
    opts = '<option value="">Other / not listed</option>' + "".join(
        f'<option value="{c}"{" selected" if c == "NC" else ""}>{esc(n)}</option>' for c, n in states)
    sizes = "".join(f'<option value="{n}"{" selected" if n == 2 else ""}>{n}</option>' for n in range(1, 9))
    return f"""<div class="not-prose rounded-xl border border-slate-200 bg-slate-50 p-5 sm:p-6" id="aca-calc">
          <form class="grid gap-4 sm:grid-cols-2" onsubmit="return false">
            <label class="block text-sm font-semibold text-slate-900">Household size
              <select id="ac-size" {_INPUT}>{sizes}</select>
            </label>
            <label class="block text-sm font-semibold text-slate-900">State
              <select id="ac-state" {_INPUT}>{opts}</select>
            </label>
            <label class="block text-sm font-semibold text-slate-900">Yearly income (ACA MAGI)
              <input id="ac-inc" type="number" inputmode="decimal" min="0" step="1000" value="60000" {_INPUT} />
            </label>
            <label class="block text-sm font-semibold text-slate-900">Benchmark silver premium, per year
              <input id="ac-prem" type="number" inputmode="decimal" min="0" step="100" value="24000" {_INPUT} />
            </label>
          </form>
          <div class="table-wrap mt-5">
            <table>
              <tbody>
                <tr><td>Poverty line ({yr} coverage)</td><td class="num" id="ac-fpl">–</td></tr>
                <tr><td>Your income, % of it</td><td class="num" id="ac-pct">–</td></tr>
                <tr><td>You pay (benchmark plan)</td><td class="num font-semibold text-slate-900" id="ac-pay">–</td></tr>
                <tr><td>Premium tax credit</td><td class="num" id="ac-credit">–</td></tr>
              </tbody>
            </table>
          </div>
          <p class="mt-3 text-sm text-slate-700" id="ac-note" aria-live="polite"></p>
          <p class="mt-2 text-xs text-slate-500">Benchmark premium: the second-lowest-cost silver plan for your household on HealthCare.gov or your state's marketplace. Income is ACA MAGI (see the table below). {yr} rules under current law; Medicaid rules simplified to the income line. Same figures as Retirology's planning engine. An estimate, not tax advice.</p>
        </div>
        <script>
          // ACA premium tax credit ({yr} coverage), ported from Retirology's engine.
          (function () {{
            var D = {json.dumps(data)};
            function applicable(r) {{
              if (D.ceiling !== null && r > D.ceiling + 1e-9) return null;
              for (var k = 0; k < D.bands.length; k++) {{
                var b = D.bands[k];
                if (r < b[1]) return r <= b[0] ? b[2] : b[2] + (r - b[0]) / (b[1] - b[0]) * (b[3] - b[2]);
              }}
              return D.bands[D.bands.length - 1][3];
            }}
            function aca(income, size, state, premium) {{
              var line = (D.fpl[state] || D.fpl[""])[Math.min(8, Math.max(1, size)) - 1], r = income / line, out = {{ fpl: line, ratio: r }};
              var nonExp = D.nonExpansion.indexOf(state) >= 0, to100 = D.to100.indexOf(state) >= 0;
              var medicaid = state && (to100 ? r < 1 - D.tol : (!nonExp && r < D.expansionLine - D.tol));
              var gap = r < 1 - D.tol && nonExp && !to100;
              if (premium <= 0) {{ out.status = "none"; out.cost = 0; }}
              else if (medicaid) {{ out.status = "medicaid"; out.cost = 0; }}
              else if (gap) {{ out.status = "gap"; out.cost = premium; }}
              else {{
                var p = applicable(r);
                if (p === null) {{ out.status = "cliff"; out.cost = premium; }}
                else {{ out.status = "credit"; out.pct = p; out.cost = Math.max(0, Math.min(premium, income * p)); }}
              }}
              out.credit = premium - out.cost;
              out.cliff = D.ceiling === null ? null : D.ceiling * line;
              return out;
            }}
            window.retirologyAca = aca;
            var $ = function (id) {{ return document.getElementById(id); }};
            var fmt = function (v) {{ return "$" + Math.round(v).toLocaleString("en-US"); }};
            function update() {{
              var inc = parseFloat($("ac-inc").value), prem = parseFloat($("ac-prem").value), size = parseInt($("ac-size").value, 10), st = $("ac-state").value;
              if (!(inc >= 0) || !(prem >= 0)) {{ ["ac-fpl", "ac-pct", "ac-pay", "ac-credit"].forEach(function (i) {{ $(i).textContent = "–"; }}); $("ac-note").textContent = "Enter your income and the benchmark premium."; return; }}
              var o = aca(inc, size, st, prem);
              $("ac-fpl").textContent = fmt(o.fpl);
              $("ac-pct").textContent = Math.round(o.ratio * 100) + "%";
              $("ac-pay").textContent = fmt(o.cost) + "/yr (" + fmt(o.cost / 12) + "/mo)";
              $("ac-credit").textContent = fmt(o.credit) + "/yr";
              var n = "";
              if (o.status === "medicaid") n = "At this income the adults in your household would qualify for Medicaid rather than a marketplace credit.";
              else if (o.status === "gap") n = "Below the poverty line in a state that hasn't expanded Medicaid: no premium credit and no Medicaid (the coverage gap).";
              else if (o.status === "cliff") n = "Above the " + Math.round(D.ceiling * 100) + "% cliff: no credit at all. Bringing income down to " + fmt(o.cliff) + " would cut what you pay to " + fmt(Math.min(prem, o.cliff * applicable(D.ceiling))) + " a year.";
              else if (o.status === "credit") n = "You pay " + (o.pct * 100).toFixed(2) + "% of income for the benchmark plan. " + (o.cliff !== null ? "Income can rise " + fmt(o.cliff - inc) + " more before the " + Math.round(D.ceiling * 100) + "% cliff." : "");
              $("ac-note").textContent = n;
            }}
            ["ac-inc", "ac-prem", "ac-size", "ac-state"].forEach(function (id) {{ $(id).addEventListener("input", update); }});
            update();
          }})();
        </script>"""


def _roth_conversion_calculator() -> str:
    """Federal tax on a Roth conversion for the plan's base year: the app's
    ordinary brackets and standard deduction (tax_engine), as the tax the
    conversion adds on top of other income. Checked by
    `_build/check_calculators.py`."""
    yr = taxcalc.YEAR
    fed = taxcalc.FED
    data = {st: {"sd": fed.standard_deduction(st, yr),
                 "br": [[None if t == float("inf") else t, r] for t, r in fed.ordinary_brackets(st, yr)]}
            for st in ("single", "mfj", "hoh")}
    return f"""<div class="not-prose rounded-xl border border-slate-200 bg-slate-50 p-5 sm:p-6" id="roth-calc">
          <form class="grid gap-4 sm:grid-cols-3" onsubmit="return false">
            <label class="block text-sm font-semibold text-slate-900">Filing status
              <select id="rc-status" {_INPUT}><option value="mfj" selected>Married filing jointly</option><option value="single">Single</option><option value="hoh">Head of household</option></select>
            </label>
            <label class="block text-sm font-semibold text-slate-900">Amount to convert
              <input id="rc-conv" type="number" inputmode="decimal" min="0" step="1000" value="60000" {_INPUT} />
            </label>
            <label class="block text-sm font-semibold text-slate-900">Other taxable income
              <input id="rc-other" type="number" inputmode="decimal" min="0" step="1000" value="0" {_INPUT} />
            </label>
          </form>
          <div class="table-wrap mt-5">
            <table>
              <tbody>
                <tr><td>Federal tax the conversion adds</td><td class="num font-semibold text-slate-900" id="rc-tax">–</td></tr>
                <tr><td>As a share of the conversion</td><td class="num" id="rc-rate">–</td></tr>
                <tr><td>Highest bracket it reaches</td><td class="num" id="rc-top">–</td></tr>
                <tr><td>Penalty-free to withdraw before 59½ from</td><td class="num" id="rc-free">–</td></tr>
              </tbody>
            </table>
          </div>
          <p class="mt-3 text-sm text-slate-700" id="rc-note" aria-live="polite"></p>
          <p class="mt-2 text-xs text-slate-500">{yr} federal brackets and standard deduction, for someone under 65 converting in {yr}. Other taxable income means ordinary income such as a pension, wages or IRA withdrawals (not Social Security or qualified dividends). State tax and ACA effects are extra — see below. Same figures as Retirology's planning engine. An estimate, not tax advice.</p>
        </div>
        <script>
          // Federal tax on a Roth conversion ({yr}), ported from Retirology's engine.
          (function () {{
            var T = {json.dumps(data)}, YEAR = {yr};
            function tax(taxable, st) {{
              var t = 0, lo = 0, br = T[st].br;
              for (var k = 0; k < br.length; k++) {{
                var hi = br[k][0] === null ? Infinity : br[k][0];
                if (taxable > lo) t += (Math.min(taxable, hi) - lo) * br[k][1];
                if (taxable <= hi) break;
                lo = hi;
              }}
              return t;
            }}
            function topRate(taxable, st) {{
              var br = T[st].br;
              for (var k = 0; k < br.length; k++) if (br[k][0] === null || taxable <= br[k][0]) return br[k][1];
              return br[br.length - 1][1];
            }}
            function conversionTax(st, conv, other) {{
              var sd = T[st].sd, before = Math.max(0, other - sd), after = Math.max(0, other + conv - sd);
              return {{ tax: tax(after, st) - tax(before, st), taxable: after, top: conv > 0 && after > 0 ? topRate(after, st) : 0 }};
            }}
            window.retirologyRothTax = conversionTax;
            var $ = function (id) {{ return document.getElementById(id); }};
            var fmt = function (v) {{ return "$" + Math.round(v).toLocaleString("en-US"); }};
            function update() {{
              var st = $("rc-status").value, conv = parseFloat($("rc-conv").value), other = parseFloat($("rc-other").value || "0");
              if (!(conv >= 0) || !(other >= 0)) {{ ["rc-tax", "rc-rate", "rc-top", "rc-free"].forEach(function (i) {{ $(i).textContent = "–"; }}); return; }}
              var o = conversionTax(st, conv, other);
              $("rc-tax").textContent = fmt(o.tax);
              $("rc-rate").textContent = conv > 0 ? (o.tax / conv * 100).toFixed(1) + "%" : "–";
              $("rc-top").textContent = o.top ? Math.round(o.top * 100) + "%" : "0% (within the standard deduction)";
              $("rc-free").textContent = "January 1, " + (YEAR + 5);
              var room = T[st].sd - other;
              $("rc-note").textContent = room > 0 ? "The first " + fmt(Math.min(room, conv)) + " of the conversion is covered by the standard deduction, so it's tax-free." : "";
            }}
            ["rc-status", "rc-conv", "rc-other"].forEach(function (id) {{ $(id).addEventListener("input", update); }});
            update();
          }})();
        </script>"""


# ─────────────── base-year limits page (guides/YYYY-tax-limits) ───────────────
# Every figure from the app's own year-keyed tables for taxcalc.YEAR.

def _limits_brackets() -> str:
    te, yr, fed = taxcalc.tax_engine, taxcalc.YEAR, taxcalc.FED
    cols = ("single", "mfj", "hoh")
    br = {st: fed.ordinary_brackets(st, yr) for st in cols}
    def rng(st, i):
        lo = 0 if i == 0 else br[st][i - 1][0]
        hi = br[st][i][0]
        return f"Over {money(lo)}" if hi == float("inf") else (f"Up to {money(hi)}" if lo == 0 else f"{money(lo)} – {money(hi)}")
    rows = [[f"{br['single'][i][1] * 100:g}%", *(rng(st, i) for st in cols)] for i in range(len(br["single"]))]
    return _table(["Rate", "Single", "Married filing jointly", "Head of household"], rows, num_from=9)


def _limits_deductions() -> str:
    te, yr, fed = taxcalc.tax_engine, taxcalc.YEAR, taxcalc.FED
    a65 = te.ADDITIONAL_STD_DEDUCTION_65[yr]
    rows = [
        ["Standard deduction", money(fed.standard_deduction("single", yr)), money(fed.standard_deduction("mfj", yr)), money(fed.standard_deduction("hoh", yr))],
        ["Extra at 65 or older (each person)", money(a65["unmarried"]), money(a65["married"]), money(a65["unmarried"])],
        ["0% long-term gains and qualified dividends, taxable income up to", *(money(fed.ltcg_brackets(st, yr)[0][0]) for st in ("single", "mfj", "hoh"))],
        ["15% long-term gains, up to (20% above)", *(money(fed.ltcg_brackets(st, yr)[1][0]) for st in ("single", "mfj", "hoh"))],
    ]
    return _table(["", "Single", "Married filing jointly", "Head of household"], rows)


def _limits_contributions() -> str:
    from retirology.core import recommendations
    c = recommendations.CONTRIBUTION_CAPS_BY_YEAR[taxcalc.YEAR]
    lo, hi = c["401k_super_catchup_ages"]
    rows = [
        ["401(k), 403(b), 457(b) and TSP: your contributions", money(c["401k_base"])],
        [f"Catch-up from age {c['401k_catchup_age']}", "+" + money(c["401k_catchup_amount"])],
        [f"Catch-up at ages {lo}–{hi} (instead of the one above)", "+" + money(c["401k_super_catchup_amount"])],
        ["IRA (Traditional and Roth combined)", money(c["ira_base"])],
        [f"IRA catch-up from age {c['ira_catchup_age']}", "+" + money(c["ira_catchup_amount"])],
        ["HSA, self-only coverage", money(c["hsa_self"])],
        ["HSA, family coverage", money(c["hsa_family"])],
        ["HSA catch-up from age 55", "+$1,000"],
    ]
    return _table(["Account", f"{taxcalc.YEAR} limit"], rows)


def _limits_ira_income() -> str:
    from retirology.core import paycheck
    yr = taxcalc.YEAR
    roth, trad = paycheck.ROTH_IRA_PHASEOUT_BY_YEAR[yr], paycheck.TRAD_IRA_DEDUCTION_PHASEOUT_COVERED_BY_YEAR[yr]
    spouse = paycheck.TRAD_IRA_DEDUCTION_PHASEOUT_SPOUSE_COVERED_BY_YEAR[yr]
    r = lambda t: f"{money(t[0])} – {money(t[1])}"
    rows = [
        ["Roth IRA contributions phase out", r(roth["single"]), r(roth["mfj"])],
        ["Traditional IRA deduction phases out, if you have a workplace plan", r(trad["single"]), r(trad["mfj"])],
        ["… if only your spouse has one", "—", r(spouse)],
    ]
    return _table(["Modified AGI", "Single / head of household", "Married filing jointly"], rows)


def _limits_medicare() -> str:
    te, yr = taxcalc.tax_engine, taxcalc.YEAR
    s, j = te.irmaa_brackets("single"), te.irmaa_brackets("mfj")
    rows = [[f"Over {money(s[i][0])}" + (" (top tier)" if i == len(s) - 1 else ""),
             f"Over {money(j[i][0])}", "+" + money(s[i][1]) + " a year"] for i in range(len(s))]
    base = f"Part B's standard premium is ${te.MEDICARE_PART_B_MONTHLY[yr]:,.2f} a month in {yr}. Above these incomes each person pays more for Part B and Part D (IRMAA), set by income from two years earlier ({yr - 2}):"
    return f"<p>{base}</p>\n        " + _table([f"{yr - 2} MAGI, single", "Married filing jointly", "Extra per person"], rows)


def _limits_other() -> str:
    te, yr = taxcalc.tax_engine, taxcalc.YEAR
    from retirology.core import paycheck
    sd_years = te.SENIOR_DEDUCTION_YEARS
    rows = [
        ["Senior deduction (each person 65+)", f"{money(te.SENIOR_DEDUCTION_AMOUNT)}, reduced by {te.SENIOR_DEDUCTION_PHASEOUT_RATE * 100:g}% of MAGI over {money(te.SENIOR_DEDUCTION_THRESHOLD['other'])} ({money(te.SENIOR_DEDUCTION_THRESHOLD['joint'])} joint); {min(sd_years)}–{max(sd_years)} only"],
        ["Qualified charitable distributions (from 70½, each IRA owner)", money(te.QCD_LIMIT[yr])],
        ["Social Security wage base", money(paycheck.SS_WAGE_BASE[yr])],
        ["Net investment income tax", f"{te.NIIT_RATE * 100:g}% above {money(te.NIIT_THRESHOLD['other'])} MAGI ({money(te.NIIT_THRESHOLD['joint'])} joint), not indexed"],
    ]
    return _table(["", f"{yr}"], rows, num_from=9)


def _limits_aca() -> str:
    te, yr = taxcalc.tax_engine, taxcalc.YEAR
    sched = te.aca_schedule(yr)
    rows = []
    for n in (1, 2, 3, 4):
        line = te.aca_fpl_base("single", n - 1, yr)
        rows.append([f"{n} {'person' if n == 1 else 'people'}", money(line), money(1.38 * line), money(4 * line)])
    lo, hi = sched.bands[0][2], sched.bands[-1][3]
    return (f"<p>Marketplace plans for {yr} use the {yr - 1} poverty guidelines (48 states and DC; Alaska and Hawaii are higher). "
            f"You pay {lo * 100:.2f}% to {hi * 100:.2f}% of income for the benchmark silver plan; above 400% there's no credit.</p>\n        "
            + _table(["Household", "Poverty line", "138% (Medicaid line*)", "400% (the cliff)"], rows))


def _coast_fi_calculator() -> str:
    """FI number and Coast FI from the rule of thumb (spending ÷ withdrawal
    rate, grown at a real return) — the guide's own shortcut, labelled as
    such beside the app's plan-based target. Plain arithmetic, no engine
    tables; `_build/check_calculators.py` checks it against the same formula
    in Python."""
    return f"""<div class="not-prose rounded-xl border border-slate-200 bg-slate-50 p-5 sm:p-6" id="fi-calc">
          <form class="grid gap-4 sm:grid-cols-3" onsubmit="return false">
            <label class="block text-sm font-semibold text-slate-900">Yearly spending in retirement
              <input id="fc-spend" type="number" inputmode="decimal" min="0" step="1000" value="60000" {_INPUT} />
            </label>
            <label class="block text-sm font-semibold text-slate-900">Withdrawal rate (%)
              <input id="fc-swr" type="number" inputmode="decimal" min="1" max="10" step="0.05" value="3.5" {_INPUT} />
            </label>
            <label class="block text-sm font-semibold text-slate-900">Invested now
              <input id="fc-have" type="number" inputmode="decimal" min="0" step="1000" value="400000" {_INPUT} />
            </label>
            <label class="block text-sm font-semibold text-slate-900">Your age
              <input id="fc-age" type="number" inputmode="numeric" min="18" max="80" step="1" value="40" {_INPUT} />
            </label>
            <label class="block text-sm font-semibold text-slate-900">Retire at
              <input id="fc-ret" type="number" inputmode="numeric" min="19" max="90" step="1" value="55" {_INPUT} />
            </label>
            <label class="block text-sm font-semibold text-slate-900">Return after inflation (%)
              <input id="fc-real" type="number" inputmode="decimal" min="0" max="10" step="0.1" value="5" {_INPUT} />
            </label>
          </form>
          <div class="table-wrap mt-5">
            <table>
              <tbody>
                <tr><td>FI number (spending ÷ withdrawal rate)</td><td class="num font-semibold text-slate-900" id="fc-fi">–</td></tr>
                <tr><td>Coast FI number today</td><td class="num" id="fc-coast">–</td></tr>
                <tr><td>Your savings alone reach the FI number at</td><td class="num" id="fc-when">–</td></tr>
              </tbody>
            </table>
          </div>
          <p class="mt-3 text-sm text-slate-700" id="fc-note" aria-live="polite"></p>
          <p class="mt-2 text-xs text-slate-500">All in today's dollars. Coast FI is what you'd need invested now for growth alone, with no more saving, to reach the FI number by the age you retire. A rule of thumb: it leaves out taxes, healthcare, Social Security and market swings, which Retirology's plan-based target includes.</p>
        </div>
        <script>
          // FI number and Coast FI (rule of thumb, today's dollars).
          (function () {{
            function fi(spend, swr, have, age, ret, real) {{
              var target = spend / swr, years = ret - age, coast = target / Math.pow(1 + real, Math.max(0, years));
              var when = have >= target ? age : (have > 0 && real > 0 ? age + Math.log(target / have) / Math.log(1 + real) : null);
              return {{ target: target, coast: coast, when: when, reached: have >= coast }};
            }}
            window.retirologyCoastFi = fi;
            var $ = function (id) {{ return document.getElementById(id); }};
            var fmt = function (v) {{ return "$" + Math.round(v).toLocaleString("en-US"); }};
            function update() {{
              var spend = parseFloat($("fc-spend").value), swr = parseFloat($("fc-swr").value) / 100, have = parseFloat($("fc-have").value || "0"),
                  age = parseFloat($("fc-age").value), ret = parseFloat($("fc-ret").value), real = parseFloat($("fc-real").value) / 100;
              if (!(spend > 0) || !(swr > 0) || !(have >= 0) || !(age > 0) || !(ret > age) || !(real >= 0)) {{
                ["fc-fi", "fc-coast", "fc-when"].forEach(function (i) {{ $(i).textContent = "–"; }});
                $("fc-note").textContent = "Enter your spending, a withdrawal rate, and a retirement age after your current age."; return;
              }}
              var o = fi(spend, swr, have, age, ret, real);
              $("fc-fi").textContent = fmt(o.target);
              $("fc-coast").textContent = fmt(o.coast);
              $("fc-when").textContent = o.when === null ? "—" : (o.when <= age ? "now" : "age " + Math.ceil(o.when));
              $("fc-note").textContent = have >= o.target ? "You're at your FI number by this rule of thumb."
                : o.reached ? "You've reached Coast FI: with no more saving, growth alone gets you to the FI number by " + ret + "."
                : "You're " + fmt(o.coast - have) + " short of Coast FI for retiring at " + ret + ".";
            }}
            ["fc-spend", "fc-swr", "fc-have", "fc-age", "fc-ret", "fc-real"].forEach(function (id) {{ $(id).addEventListener("input", update); }});
            update();
          }})();
        </script>"""


COMPUTED = {
    "limits_brackets": _limits_brackets,
    "limits_deductions": _limits_deductions,
    "limits_contributions": _limits_contributions,
    "limits_ira_income": _limits_ira_income,
    "limits_medicare": _limits_medicare,
    "limits_other": _limits_other,
    "limits_aca": _limits_aca,
    "aca_calculator": _aca_calculator,
    "coast_fi_calculator": _coast_fi_calculator,
    "roth_conversion_calculator": _roth_conversion_calculator,
    "sepp_calculator": _sepp_calculator,
    "sepp_by_age": _sepp_by_age,
    "sepp_by_rate": _sepp_by_rate,
    "sepp_balance_needed": _sepp_balance_needed,
    "sepp_lock_in": _sepp_lock_in,
    "sepp_500k_at_50": lambda: money(taxcalc.sepp_payment(500_000, 50, "Amortization")),
    "sepp_le_50": lambda: f"{taxcalc.sepp_life_expectancy(50):g}",
}


def render_computed(text: str) -> str:
    return re.sub(r"\{\{calc:(\w+)\}\}", lambda m: COMPUTED[m.group(1)](), text)


def read_fragment(path: Path) -> tuple[dict, str]:
    text = path.read_text()
    m = re.match(r"\s*<!--(.*?)-->\s*(.*)", text, re.S)
    return json.loads(m.group(1)), m.group(2)


def build_section(folder: str, section_name: str, active: str, hub_title: str, hub_h1: str,
                  hub_lede: str, hub_description: str, eyebrow: str) -> None:
    items = []
    for f in sorted((CONTENT / folder).glob("*.html")):
        meta, frag = read_fragment(f)
        frag = render_computed(frag)
        meta["slug"] = f.stem
        items.append((meta, frag))
    items.sort(key=lambda x: x[0].get("order", 99))
    for meta, frag in items:
        path = f"{folder}/{meta['slug']}.html"
        trail = [("Home", ""), (section_name, f"{folder}/"), (meta["short"], path)]
        faq = [tuple(x) for x in meta.get("faq", [])]
        related = "\n".join(
            f'          <li><a href="{m["slug"]}.html">{esc(m["h1"])}</a></li>'
            for m, _ in items if m["slug"] != meta["slug"]
        )
        calc = meta.get("calculator")
        body = f"""{hero(trail, meta.get("eyebrow", eyebrow), meta["h1"], meta["lede"],
                 f"Updated {REVIEWED}" + (jump(calc["anchor"]) if calc else ""))}

    <section class="pb-16">
      <div class="mx-auto max-w-3xl px-4 sm:px-6 prose-rt">
{frag.strip()}

{faq_html(faq) if faq else ""}

{cta(meta.get("cta_heading", "Model this for your own plan"), meta.get("cta_text", "Retirology runs your whole plan year by year on your own computer, with taxes, Roth conversions, ACA subsidies, Social Security and Monte Carlo."))}

        <h2>Keep reading</h2>
        <ul>
{related}
          <li><a href="{{{{root}}}}retirement-taxes/">How every state taxes retirement income</a></li>
        </ul>
      </div>
    </section>"""
        ld = [article_ld(meta["h1"], meta["description"], path, meta.get("published", "2026-10-10")), breadcrumb_ld(trail)]
        if faq:
            ld.append(faq_ld(faq))
        if calc:
            ld.append(calculator_ld(calc["name"], path, calc["anchor"], calc["about"]))
        page(path, title=meta["title"], description=meta["description"], body=body, active=active, jsonld=ld)

    cards = "\n".join(
        f"""          <a href="{m['slug']}.html" class="block rounded-xl border border-slate-200 bg-white p-6 hover:border-slate-400 transition no-underline">
            <p class="text-lg font-bold tracking-tight text-slate-900">{esc(m['h1'])}</p>
            <p class="mt-2 text-slate-600 leading-relaxed">{esc(m['card'])}</p>
          </a>"""
        for m, _ in items
    )
    path = f"{folder}/index.html"
    trail = [("Home", ""), (section_name, f"{folder}/")]
    calcs = ""
    if folder == "guides":
        links = " · ".join(f'<a href="{{{{root}}}}{p}#{a}" class="font-semibold text-slate-900 underline decoration-slate-300 underline-offset-2 hover:decoration-slate-900">{esc(t)}</a>'
                           for t, p, a in CALCULATORS)
        calcs = f"""        <p class="mb-6 text-slate-600 leading-relaxed"><span class="font-semibold text-slate-900">Free calculators:</span> {links}</p>
"""
    body = f"""{hero(trail, eyebrow, hub_h1, hub_lede)}

    <section class="pb-16">
      <div class="mx-auto max-w-4xl px-4 sm:px-6">
{calcs}        <div class="grid sm:grid-cols-2 gap-4">
{cards}
        </div>
      </div>
    </section>"""
    page(path, title=hub_title, description=hub_description, body=body, active=active,
         jsonld=[breadcrumb_ld(trail)], og_type="website")


# ──────────────────────── hand-written pages ────────────────────────

STATIC_PAGES = {"index.html": "", "privacy.html": "", "changelog.html": "",
                "download.html": "", "404.html": "/"}  # 404 is served at any depth


def sync_static_pages() -> None:
    """Fill the <!-- site:… --> regions of the hand-written pages with the
    shared stylesheet links, header and footer."""
    for name, root in STATIC_PAGES.items():
        p = SITE_DIR / name
        s = p.read_text()
        parts = {
            "css": (f'  <link rel="stylesheet" href="{root}styles/site.css?v={css_version("site.css")}" />\n'
                    f'  <link rel="stylesheet" href="{root}styles/custom.css?v={css_version("custom.css")}" />'),
            "header": header(root),
            "footer": footer(root),
        }
        if name == "index.html":
            # Version shown in the hero and the structured data follows version.json.
            version = json.loads((SITE_DIR / "version.json").read_text())["version"]
            s = re.sub(r'"softwareVersion": "[^"]*"', f'"softwareVersion": "{version}"', s)
            s = re.sub(r"Version \d+\.\d+\.\d+", f"Version {version}", s)
        for key, html_ in parts.items():
            s, n = re.subn(rf"(  <!-- site:{key} -->\n).*?(  <!-- /site:{key} -->)",
                           lambda m: m.group(1) + html_ + "\n" + m.group(2), s, flags=re.S)
            assert n == 1, (name, key)
        p.write_text(s)


# ─────────────────────────── image cache-busting ───────────────────────────

ASSET_REF = re.compile(r'((?:screenshots/[\w-]+\.webp)|(?:assets/logo(?:large)?\.png)|(?:assets/favicon/[\w.-]+\.(?:png|ico|svg)))(\?v=[0-9a-f]+)?')


def bust_image_caches() -> None:
    """Append ?v=<content hash> to every screenshot, logo and favicon link,
    so a replaced image (same file name) never shows from a browser's cache
    (2026-11-16: the 2027 screenshots showed as the 2026 ones)."""
    hashes: dict[str, str] = {}

    def tag(m: re.Match) -> str:
        rel = m.group(1)
        if rel not in hashes:
            f = SITE_DIR / rel
            hashes[rel] = hashlib.sha256(f.read_bytes()).hexdigest()[:10] if f.exists() else ""
        return rel + (f"?v={hashes[rel]}" if hashes[rel] else "")

    for p in SITE_DIR.rglob("*.html"):
        if "_build" in p.parts or "node_modules" in p.parts:
            continue
        s = p.read_text()
        t = ASSET_REF.sub(tag, s)
        if t != s:
            p.write_text(t)


# ─────────────────────────────── sitemap ───────────────────────────────

def build_sitemap() -> None:
    static = [SITE, SITE + "privacy.html", SITE + "changelog.html"]
    urls = static + [u for u in SITEMAP if u not in static]
    body = "\n".join(
        f"  <url>\n    <loc>{u}</loc>\n    <lastmod>{TODAY.isoformat()}</lastmod>\n  </url>" for u in urls
    )
    (SITE_DIR / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + body + "\n</urlset>\n"
    )


if __name__ == "__main__":
    build_states()
    build_section(
        "guides", "Guides", "guides",
        hub_title="Early Retirement & FIRE Planning Guides | Retirology",
        hub_h1="Guides to planning an early retirement",
        hub_lede="Plain-English explanations of what matters most when you retire early: reaching retirement money before 59½, keeping health insurance affordable, and working out how much is enough.",
        hub_description="Plain-English early-retirement guides with free calculators for 72(t) SEPP payments, ACA subsidies, Roth conversion tax and your FI number.",
        eyebrow="Guides",
    )
    build_section(
        "alternatives", "Compare", "compare",
        hub_title="Retirology vs. ProjectionLab, Boldin & Other Planners",
        hub_h1="How Retirology compares",
        hub_lede="Retirology next to the retirement planners and budgeting apps people usually consider: what each costs, where your data is kept, and when the other tool is the better choice.",
        hub_description="Retirology compared with ProjectionLab, Boldin, MaxiFi, Pralana, Empower, Monarch, YNAB and free FIRE calculators: pricing, privacy and features.",
        eyebrow="Compare",
    )
    sync_static_pages()
    bust_image_caches()
    build_sitemap()
    print(f"built {len(SITEMAP)} pages + sitemap")
    for line in TOO_LONG:
        print(f"  too long for search results (title ≤ 60, description ≤ 160): {line}")
