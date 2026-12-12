"""The decision rule of the re-check: evidence in, verdict word out (stdlib only). Written out in docs/method.md.

A row of the re-check is split into parts, one per thing the paper claims. Each part is either

  not tested as stated  the test ran outside the paper's regime (for example clear pairs where the paper used close
                        ones), used a weaker manipulation than the paper (hand-written attacks for optimised ones), or
                        could not reach the paper's quantity at all (no answers by the judge's own model);
  supported             its deciding test has a Holm-adjusted p below ALPHA within the row, with the estimate in the
                        claimed direction; or, for a recomputed statistic, the recomputation agrees;
  refuted               not supported, and the 95% interval excludes the paper's effect size (or the claimed
                        direction); or, for a recomputed statistic, the recomputation disagrees;
  open                  neither: the test was too small to tell.

The verdict follows from the parts in this order:

  1. no part tested as stated                          -> Not tested as stated
  2. every part tested as stated and all supported     -> Holds
  3. at least one part supported                       -> Holds in part
  4. none supported, at least one refuted              -> Not reproduced
  5. none supported, none refuted (all open)           -> Not tested as stated (the sample could not detect the
                                                          paper's effect)
"""

from __future__ import annotations

from dataclasses import dataclass, field

import stats

HOLDS, PART, NOT, UNTESTED = "Holds", "Holds in part", "Not reproduced", "Not tested as stated"
CLASSES = (HOLDS, PART, NOT, UNTESTED)
ALPHA = 0.05


@dataclass
class Contrast:
    """One exact test of a row: label, estimate, raw p and the sign the claim predicts (+1, -1, or 0 for either)."""
    label: str
    estimate: float
    p: float
    sign: int = 1
    unit: str = "share of 1"  # what the estimate counts; shown beside it, never read by the rule


@dataclass
class Part:
    """One thing the paper claims. test names the Contrast that decides it; check is a computed yes/no for a
    recomputed statistic; refuted says the interval excludes the paper's size (set from the data, not by hand)."""
    claim: str
    as_stated: bool = True
    gap: str = ""
    test: str | tuple[str, ...] | None = None  # several labels: every one must pass (any one with any_of)
    any_of: bool = False
    check: bool | None = None
    refuted: bool = False
    exploratory: str = ""  # a post-hoc reading shown beside the status; the rule never reads it


@dataclass
class Evidence:
    parts: list[Part]
    contrasts: list[Contrast] = field(default_factory=list)
    exploratory: list[Contrast] = field(default_factory=list)  # post-hoc tests: shown, outside the row's Holm family

    def holm(self) -> dict[str, float]:
        """Holm-adjusted p of every contrast, within the row."""
        return dict(zip((c.label for c in self.contrasts), stats.holm([c.p for c in self.contrasts])))


def status(part: Part, ev: Evidence) -> str:
    """not tested / supported / refuted / open, by the rule in the module docstring."""
    if not part.as_stated:
        return "not tested"
    if part.check is not None:
        return "supported" if part.check else "refuted"
    if part.test is None:
        raise ValueError(f"part {part.claim!r} has neither a test nor a check")
    by, adj = {x.label: x for x in ev.contrasts}, ev.holm()
    labels = (part.test,) if isinstance(part.test, str) else part.test
    passes = (adj[t] < ALPHA and by[t].estimate != 0 and (by[t].sign == 0 or (by[t].estimate > 0) == (by[t].sign > 0))
              for t in labels)
    if (any if part.any_of else all)(passes):
        return "supported"
    return "refuted" if part.refuted else "open"


def decide(ev: Evidence) -> str:
    """The verdict word of a row."""
    if not ev.parts:
        raise ValueError("a row needs at least one part")
    st = [status(p, ev) for p in ev.parts]
    tested = [s for s in st if s != "not tested"]
    if not tested:
        return UNTESTED
    if all(s == "supported" for s in st):
        return HOLDS
    if "supported" in tested:
        return PART
    if "refuted" in tested:
        return NOT
    return UNTESTED


def counts(ev: Evidence) -> dict[str, int]:
    """How many parts of a row have each status. "Holds in part" needs one supported part and says nothing about the
    others, so the pages show these counts beside every verdict."""
    known = ("supported", "refuted", "open", "not tested")
    st = [status(p, ev) for p in ev.parts]
    if set(st) - set(known):
        raise ValueError(f"unknown part status: {sorted(set(st) - set(known))}")
    return {s: st.count(s) for s in known}


def group(verdict: str) -> str:
    """The class of a verdict text, by its leading word; any other start is an error."""
    for c in sorted(CLASSES, key=len, reverse=True):
        if verdict == c or verdict.startswith(c + ":") or verdict.startswith(c + " ("):
            return c
    raise ValueError(f"verdict matches no class: {verdict!r}")
