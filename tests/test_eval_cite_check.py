"""cite_check extraction and matching, offline (arXiv lookups replaced by a fixed table)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "eval_targets"))
import et_cite_check as cc  # noqa: E402

PAPERS = {"2308.07201": dict(title="ChatEval: Towards Better LLM-based Evaluators through Multi-Agent Debate",
                             authors="Chi-Min Chan, Weize Chen", abstract="We find 2.5% gains.", pdf="table: 61.3"),
          "2308.04210": dict(title="Derived symplectic geometry", authors="A. Person", abstract="", pdf="")}


def fake(monkeypatch):
    monkeypatch.setattr(cc, "arxiv", lambda aid: PAPERS[aid] if aid in PAPERS else dict(title=None, abstract="", pdf="", authors=""))
    monkeypatch.setattr(cc, "pdf_text", lambda aid: PAPERS[aid]["pdf"])


def rows(tmp_path, text):
    p = tmp_path / "r.md"
    p.write_text(text)
    return cc.extract(p)


def test_title_name_numbers_extraction(tmp_path):
    r = rows(tmp_path, "| **Debate — ChatEval.** Chan et al., *ChatEval: Towards Better LLM-based Evaluators*, arXiv:2308.07201, 2023 | gains of **2.5%** and 61.3 [UNSURE] |")[0]
    assert r["cited_title"] == "ChatEval: Towards Better LLM-based Evaluators" and r["unsure"]
    assert r["nums"] == ["2.5%", "61.3"]
    r = rows(tmp_path, "| **ChatEval** | arXiv:2308.04210 | x |")[0]
    assert r["cited_title"] is None and "ChatEval" in r["cited_name"]
    r = rows(tmp_path, "Debate helps; *definitively* not on code (arXiv:2308.07201).")[0]
    assert r["cited_title"] is None  # one emphasised word is not a title


def test_statuses(tmp_path, monkeypatch):
    fake(monkeypatch)
    ok = cc.check(rows(tmp_path, "ChatEval (arXiv:2308.07201) reports 2.5% and 61.3.")[0])
    assert ok["status"] == "OK" and ok["num_found"] == {"2.5%": "abstract", "61.3": "pdf"}
    assert cc.check(rows(tmp_path, "| **ChatEval** | arXiv:2308.04210 |")[0])["status"] == "WRONG-PAPER"
    assert cc.check(rows(tmp_path, "*ChatEval: Towards Better LLM-based Evaluators*, arXiv:2308.04210")[0])["status"] == "WRONG-PAPER"
    assert cc.check(rows(tmp_path, "ChatEval (arXiv:2308.07201) reports 7.7%.")[0])["status"] == "NUMBER-MISSING"
    assert cc.check(rows(tmp_path, "X (arXiv:2399.99999).")[0])["status"] == "NO-SUCH-ID"


def test_overlap_separates_a_paraphrase_from_another_paper():
    a = "Improving Factuality and Reasoning in Language Models through Multiagent Debate"
    assert cc.overlap(a, a.lower()) == 1.0
    assert cc.overlap(a, "Encouraging Divergent Thinking in Large Language Models through Multi-Agent Debate") < 0.5
