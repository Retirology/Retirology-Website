"""Check the website's calculators against Retirology's engine.

    RETIROLOGY_APP_DIR=../Retirology_App_2027 \
      ../Retirology_App_2027/backend/.venv/bin/python _build/check_calculators.py

Run it after `build.py`, before publishing. It pulls each calculator's
script out of the built page, runs it in Node with a stub page, feeds it a
grid of inputs, and compares the results with the app's own Python
functions. Exits non-zero on any difference over a cent.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import taxcalc
from taxcalc import calculators, state_tax, tax_engine

SITE = Path(__file__).resolve().parents[1]
Y = taxcalc.YEAR

HARNESS = r"""
const fs = require("fs");
const els = {};
// Starting values the pages' own first update() reads (the real defaults).
const start = { "sc-bal": "500000", "sc-age": "50", "sc-rate": "5", "ac-inc": "60000", "ac-prem": "24000",
                "ac-size": "2", "ac-state": "NC", "rc-status": "mfj", "rc-conv": "60000", "rc-other": "0" };
const el = (id) => (els[id] ||= { value: start[id] ?? "", textContent: "", addEventListener() {} });
global.window = global; global.document = { getElementById: el };
for (const f of process.argv.slice(2, -1)) eval(fs.readFileSync(f, "utf8"));
const cases = JSON.parse(fs.readFileSync(process.argv[process.argv.length - 1], "utf8"));
const out = {};
out.sepp = cases.sepp.map(([b, a, r, m]) => window.retirologySepp(b, a, m, r));
out.aca = cases.aca.map(([inc, n, st, p]) => { const o = window.retirologyAca(inc, n, st, p); return [o.fpl, o.cost]; });
out.roth = cases.roth.map(([st, c, o]) => window.retirologyRothTax(st, c, o).tax);
console.log(JSON.stringify(out));
"""


def script(page: str, marker: str) -> str:
    html = (SITE / page).read_text()
    m = re.search(r"<script>\s*(// " + re.escape(marker) + r".*?)</script>", html, re.S)
    if not m:
        sys.exit(f"{page}: no script starting '// {marker}'")
    return m.group(1)


def main() -> int:
    states = ["", "NC", "TX", "WI", "AK", "HI", "CA", "FL", "NY"]
    cases = {
        "sepp": [[b, a, r, m] for b in (100_000, 500_000, 1_234_567) for a in (40, 50, 55, 57)
                 for r in (0, 0.03, 0.05, 0.0612) for m in ("RMD", "Amortization", "Annuitization")],
        "aca": [[inc, n, st, p] for inc in range(0, 200_001, 7_500) for n in (1, 2, 3, 5, 8)
                for st in states for p in (0, 12_000, 24_000)],
        "roth": [[st, c, o] for st in ("single", "mfj", "hoh") for c in (0, 10_000, 40_000, 60_000, 150_000, 400_000)
                 for o in (0, 15_000, 50_000, 120_000)],
    }
    with tempfile.TemporaryDirectory() as d:
        files = []
        for name, page, marker in (("sepp.js", "guides/72t-sepp.html", "72(t) SEPP payments"),
                                   ("aca.js", "guides/aca-subsidy-cliff.html", "ACA premium tax credit"),
                                   ("roth.js", "guides/roth-conversion-ladder.html", "Federal tax on a Roth conversion")):
            p = Path(d) / name
            p.write_text(script(page, marker))
            files.append(str(p))
        (Path(d) / "h.cjs").write_text(HARNESS)
        (Path(d) / "cases.json").write_text(json.dumps(cases))
        res = subprocess.run(["node", str(Path(d) / "h.cjs"), *files, str(Path(d) / "cases.json")],
                             capture_output=True, text=True)
        if res.returncode:
            sys.exit("Node failed:\n" + res.stderr[-2000:])
        js = json.loads(res.stdout.strip().splitlines()[-1])

    bad = []
    for (b, a, r, m), v in zip(cases["sepp"], js["sepp"]):
        want = calculators.calculate_sepp_limit(b, a, m, r)
        if abs(v - want) > 0.01:
            bad.append(("sepp", b, a, r, m, v, want))
    for (inc, n, st, p), (fpl, cost) in zip(cases["aca"], js["aca"]):
        line = tax_engine.aca_fpl_base("single", n - 1, Y, state_code=st or None)
        want = calculators.calculate_healthcare_cost_aca(inc, line, p, year=Y, state_code=st or None)
        if abs(fpl - line) > 0.01 or abs(cost - want) > 0.01:
            bad.append(("aca", inc, n, st, p, (fpl, cost), (line, want)))
    fed = taxcalc.FED
    for (st, c, o), v in zip(cases["roth"], js["roth"]):
        sd = fed.standard_deduction(st, Y)
        want = fed.federal_income_tax(max(0, o + c - sd), st, Y) - fed.federal_income_tax(max(0, o - sd), st, Y)
        if abs(v - want) > 0.01:
            bad.append(("roth", st, c, o, v, want))

    n = sum(len(v) for v in cases.values())
    if bad:
        for b in bad[:20]:
            print("MISMATCH", b)
        print(f"{len(bad)} of {n} cases differ from the engine")
        return 1
    print(f"All {n} calculator cases match the engine ({len(cases['sepp'])} SEPP, "
          f"{len(cases['aca'])} ACA, {len(cases['roth'])} Roth conversion; {Y} figures).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
