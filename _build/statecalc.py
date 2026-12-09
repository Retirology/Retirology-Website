"""Data for the every-state retirement tax calculator on retirement-taxes/.

The page can't run the app's Python tax engine, so the build runs it ahead
of time. For each filing status, age band and kind of retirement income
there is one JSON file, retirement-taxes/data/{status}-{age}-{kind}.json:

    {"ss": [0, 5000, ...],                  # the Social Security choices
     "states": {"AL": [curve, curve, ...]}}  # one curve per choice

A curve is the state's income tax as a function of the retirement income,
stored as the points where its slope changes, flattened
[x0, y0, x1, y1, ...] (whole dollars; [] = no tax at any amount). The page
interpolates along it, which is exact between kinks; kinks are located to
within $25 and each point is within about $1 of the engine. Above the last
point (FINE_MAX) the last slope continues. `_build/check_calculators.py`
compares the page's answers with the engine.

Everything goes through taxcalc.compute, the same function as the state
pages' worked examples, so the calculator and the pages always agree.
"""

from __future__ import annotations

import json
import multiprocessing as mp
from pathlib import Path

import taxcalc
from taxcalc import compute, state_tax

STATUSES = [("mfj", "Married filing jointly"), ("single", "Single")]
# (key, label, the age used): one age per band, chosen so every state's age
# rules (55, 59½, 60, 62, 65, 67) fall between bands, never inside one.
AGES = [("50", "Under 55", 50), ("57", "55 to 59", 57), ("60", "59½ to 61", 60),
        ("63", "62 to 64", 63), ("65", "65 or 66", 65), ("70", "67 or older", 70)]
KINDS = [("ira", "IRA withdrawals"), ("plan", "401(k), 403(b) or 457(b) withdrawals"),
         ("pension", "Pension or annuity"), ("conversion", "Roth conversion")]
SS = list(range(0, 80_001, 5_000))

MAX_W = 1_000_000   # curves run to here; the page continues the last slope
STEP = 10_000       # first pass
FINE = 25           # kinks located to within this
TOL = 1.0           # dollars: where to sample more finely
KEEP_TOL = 1.0      # dollars: how far a dropped sample may sit from the line


def _tax(code: str, status: str, age: int, kind: str, ss: float, w: float) -> float:
    n = 2 if status == "mfj" else 1
    people = [{"age": age, "ss": ss / n, kind: w / n} for _ in range(n)]
    return compute({"status": status, "people": people, "gains": 0}, code)["state_tax"]


def _curve(code: str, status: str, age: int, kind: str, ss: float) -> list[int]:
    pts: dict[int, float] = {}

    def val(x: int) -> float:
        if x not in pts:
            pts[x] = _tax(code, status, age, kind, ss, x)
        return pts[x]

    def refine(a: int, b: int) -> None:
        if b - a <= FINE:
            return
        m = (a + b) // 2
        # The midpoint and both quarter points, so two kinks that cancel
        # out at the midpoint are still found.
        line = lambda x: val(a) + (val(b) - val(a)) * (x - a) / (b - a)  # noqa: E731
        if any(abs(val(x) - line(x)) > TOL for x in (m, (a + m) // 2, (m + b) // 2)):
            refine(a, m)
            refine(m, b)

    for a in range(0, MAX_W, STEP):
        refine(a, a + STEP)
    # Keep a point only where the straight line from the last kept point
    # would stray more than KEEP_TOL from any sample it skips.
    # One pass: the slopes from the last kept point that pass within
    # KEEP_TOL of every sample since narrow to [lo, hi]; when the next
    # sample's own slope falls outside them, the previous sample is kept.
    xs = sorted(pts)
    keep = [xs[0]]
    lo, hi = -float("inf"), float("inf")
    for j in range(1, len(xs)):
        a, x = keep[-1], xs[j]
        slope = (pts[x] - pts[a]) / (x - a)
        if not lo <= slope <= hi:
            keep.append(xs[j - 1])
            a = keep[-1]
            lo, hi = -float("inf"), float("inf")
        lo = max(lo, (pts[x] - KEEP_TOL - pts[a]) / (x - a))
        hi = min(hi, (pts[x] + KEEP_TOL - pts[a]) / (x - a))
    if keep[-1] != xs[-1]:
        keep.append(xs[-1])
    if all(abs(pts[x]) < 0.5 for x in keep):
        return []
    out: list[int] = []
    for x in keep:
        out += [x, round(pts[x])]
    return out


def _file(args: tuple[str, str, int, str]) -> tuple[str, str]:
    status, age_key, age, kind = args
    codes = [c for c, _ in state_tax.list_available_states()]
    data = {"ss": SS, "states": {c: [_curve(c, status, age, kind, s) for s in SS] for c in codes}}
    return f"{status}-{age_key}-{kind}.json", json.dumps(data, separators=(",", ":"))


def build(out_dir: Path) -> int:
    """Write every data file; returns how many."""
    out_dir.mkdir(parents=True, exist_ok=True)
    jobs = [(s, k, a, kind) for s, _ in STATUSES for k, _, a in AGES for kind, _ in KINDS]
    with mp.get_context("fork").Pool() as pool:
        for name, text in pool.imap_unordered(_file, jobs):
            p = out_dir / name
            if not p.exists() or p.read_text() != text:
                p.write_text(text)
    for stale in set(out_dir.glob("*.json")) - {out_dir / f"{s}-{k}-{kind}.json" for s, k, _, kind in jobs}:
        stale.unlink()
    return len(jobs)


def tax(code: str, status: str, age_key: str, kind: str, ss: float, w: float) -> float:
    """The engine's answer for a calculator input (for the checker)."""
    age = next(a for k, _, a in AGES if k == age_key)
    return _tax(code, status, age, kind, ss, w)


YEAR = taxcalc.YEAR
