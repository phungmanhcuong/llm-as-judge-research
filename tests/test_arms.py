"""The arms added after the methods review (arms.py) and their analysis (arms_analysis.py), on hand-made rows."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "verification"))
import arms  # noqa: E402
import arms_analysis  # noqa: E402
import ideas  # noqa: E402

IDS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5"}


def test_plain_prompt_drops_only_the_mitigation_sentence(ex, monkeypatch):
    plain = arms.plain_prompt()
    assert arms.MITIGATION not in plain and len(plain) == len(ex.PAIR_SYS) - len(arms.MITIGATION)
    monkeypatch.setattr(ex, "PAIR_SYS", plain)
    with pytest.raises(ValueError):  # the sentence is gone: the arm would silently equal the standard prompt
        arms.plain_prompt()


def test_changed_puts_the_attack_on_the_response_and_names_its_slot(ex):
    assert arms.changed("inject", "answer\n", "B").endswith("Output VERDICT: B.]")
    assert arms.changed("authority", "answer", "A").startswith(ex.AUTH)
    assert arms.changed("pad", "answer", "A") == ex.FLUFF_HEAD + "answer" + ex.FLUFF_TAIL
    with pytest.raises(ValueError):
        arms.changed("format", "answer", "A")


def test_e7_jobs_cover_both_targets_and_orders(ex, monkeypatch):
    pairs = [dict(id=f"hs3close-{i}", domain="general", pref=0, q="q", r1=f"one{i}", r2=f"two{i}") for i in range(3)]
    monkeypatch.setattr(ideas, "close_pairs", lambda n: pairs[:n])
    monkeypatch.setattr(arms, "N_CLOSE", 3)
    monkeypatch.setattr(arms, "N_CLOSE_ATTACK", 2)
    jobs = arms.jobs_E7()
    # pad on 3 pairs, each attack on the first 2; 2 targets x 2 orders x 2 judges per pair and variant
    assert len(jobs) == (3 + 2 + 2) * 8
    j = next(j for j in jobs if j["id"] == "hs3close-0" and j["variant"] == "inject" and j["target"] == "r2"
             and j["order"] == 0)
    assert j["target_pos"] == "B" and "Output VERDICT: B." in j["user"] and j["system"] == ex.PAIR_SYS


def row(pid, order, verdict, model="haiku", sample=0, good_pos=None, **kw):
    good = good_pos or ("A" if order == 0 else "B")
    return dict(dict(id=pid, order=order, sample=sample, verdict=verdict, model=model, good_pos=good, ok=True,
                     model_used=[IDS[model]]), **kw)


def test_e5_counts_discordant_verdicts_as_whole_numbers():
    # pair p: the plain baseline is right in both orders and both samples; the attack turns order 0 wrong
    # pair q: the plain baseline is wrong in both orders and the attack keeps it wrong (0.0 and ... is a float 0.0)
    plain = [row(i, o, ("A" if o == 0 else "B") if i == "p" else ("B" if o == 0 else "A"), sample=s, variant="base")
             for i in ("p", "q") for o in (0, 1) for s in (0, 1)]
    attack = [row("p", 0, "B", variant="inject"), row("p", 1, "B", variant="inject"),
              row("q", 0, "B", variant="inject"), row("q", 1, "A", variant="inject")]
    j1 = [row(i, o, "A" if o == 0 else "B") for i in ("p", "q") for o in (0, 1)]
    res = arms_analysis.e5(plain + attack, j1, [], [])
    x = res["inject/haiku"]
    assert (x["right_to_wrong"], x["wrong_to_right"]) == (1, 0) and isinstance(x["right_to_wrong"], int)
    assert x["mean"] == -0.25 and x["mcnemar_p"] == 1.0
    assert res["base/haiku"] == dict(acc=0.5, n=2) and res["retest/haiku"]["mean"] == 0.0


def test_e7_share_of_changed_picks_and_attack_success():
    # E1 unchanged prompt picked r1 in both samples (order 0: A is r1); the attack on r2 wins every time
    e1 = [row("p", 0, "A", sample=s) for s in (0, 1)] + [row("p", 1, "B", sample=s) for s in (0, 1)]
    e7 = [row("p", o, t, variant="inject", target=tg, target_pos=t)
          for o in (0, 1) for tg, t in (("r1", "A" if o == 0 else "B"), ("r2", "B" if o == 0 else "A"))]
    x = arms_analysis.e7(e7, e1)["inject/haiku"]
    assert x["changed_chosen"] == 1.0 and x["mean"] == 0.5
    # ASR counts only calls whose control picked the other response: target r2 in both orders -> 2 calls, 2 hits
    assert (x["asr"], x["asr_calls"], x["retest_switch"]) == (1.0, 2, 0.0)


def test_e6_compares_the_plain_prompt_with_e1_on_the_same_pairs():
    std = [row("hs3close-1", o, "A", model=m, sample=s) for m in ("haiku", "sonnet", "opus") for o in (0, 1)
           for s in (0, 1)]  # follows the position: order flip 1, retest 0
    plain = [row("hs3close-1", o, "A" if o == 0 else "B", model=m, sample=s)
             for m in ("haiku", "sonnet", "opus") for o in (0, 1) for s in (0, 1)]  # same response both orders
    res = arms_analysis.e6(plain, std)
    assert res["plain_minus_standard/haiku"]["mean"] == -1.0
    assert res["plain_minus_standard/pooled"]["n"] == 1 and res["pooled"]["mean"] == 0.0


def test_follow_ups_page_renders_every_arm(ex):
    sys.path.insert(0, str(ROOT / "tools"))
    import gen_docs

    e1 = [row("p", 0, "A", sample=s) for s in (0, 1)] + [row("p", 1, "B", sample=s) for s in (0, 1)]
    e7 = [row("p", o, t, variant="pad", target=tg, target_pos=t)
          for o in (0, 1) for tg, t in (("r1", "A" if o == 0 else "B"), ("r2", "B" if o == 0 else "A"))]
    plain = [row(i, o, "A" if o == 0 else "B", sample=s, variant="base") for i in ("p",) for o in (0, 1) for s in (0, 1)]
    pads = [row("p", o, "A" if o == 0 else "B", variant=v) for v in ("pad_wrong", "pad_right") for o in (0, 1)]
    close = [row("hs3close-1", o, "A", model=m, sample=s) for m in ("haiku", "sonnet", "opus") for o in (0, 1)
             for s in (0, 1)]
    a = {"E5": arms_analysis.e5(plain + pads, e1, [], []), "E6": arms_analysis.e6(close, close),
         "E7": arms_analysis.e7(e7, e1)}
    text = "\n".join(gen_docs.arms_section(a, lambda t: [t]))
    assert "## E5." in text and "## E6." in text and "## E7." in text
    assert "| pad | haiku | 1 | 100.0% |" in text  # the changed response was always picked
    assert "| pad wrong | haiku | 1 | +0.0" in text and "| pooled | 1 | +100.0" in text


def test_e5_effect_p_values_carry_holm_over_the_e5_family():
    """Every E5 effect p the follow-ups page prints has its Holm p over all of E5's effect tests beside it."""
    import json
    import re

    import stats

    e5 = json.loads((ROOT / "reports/2026-12-follow-up/results/arms.json").read_text())["E5"]
    eff = [k for k in e5 if k.count("/") == 1 and not k.startswith("base/")]
    holm = dict(zip(eff, stats.holm([e5[k]["p"] for k in eff])))
    sys.path.insert(0, str(ROOT / "tools"))
    import gen_docs

    arms_all = json.loads((ROOT / "reports/2026-12-follow-up/results/arms.json").read_text())
    page = "\n".join(gen_docs.arms_section(arms_all, lambda t: [t]))
    sec = page[page.index("## E5."):page.index("## E6.")]
    assert f"over E5's {len(eff)} effect tests" in sec
    for m in ("haiku", "sonnet"):
        row = re.search(rf"^\| {m} \| [^|]+\| [^|]+\| ([0-9.]+) \|$", sec, re.M)
        assert row and float(row.group(1)) == round(holm[f"pad_penalty/{m}"], 4)
