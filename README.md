# LLM as a judge: research results, checked twice

When can a language model grade another model's output, and how do you build a judge you can trust? This repository
holds a literature review on that question and a second run that tried to break the review's claims.

| Step | What was done | Result |
|---|---|---|
| 1. Literature review (Dec 2026) | 4 rounds of deep research with Gemini; every lead re-read in the paper itself | 41 checked findings from 45 sources; 14 of 16 deliberately wrong claims were caught by the reviewers |
| 2. Re-check from scratch (Dec 2026) | papers downloaded again, statistics recomputed, 16 claims tested with 8,570 Claude judge calls on public data with known answers | 101 / 101 paper numbers confirmed, 0 of 51 arXiv ids missing; 11 of 16 tested claims hold, 4 do not reproduce on current judges, 1 mixed |
| 3. Earlier work (Sep 2026) | judge standards for code and legal documents, judge-model strength, rubric induction, industry practice | measured on SummEval, code and legal tasks |

## What holds

1. **Use a deterministic check when the output can be checked by code, tests or a schema.** A judge is for what
   code cannot check.
2. **Validate the judge on your own task before you rely on it.** 15-20 items cannot certify a judge: kappa 0.80
   at n=20 has a 95% interval of about [0.49, 1.00]. Plan 50-100 items per class for true rates of 0.5-0.8;
   25-37 are enough at 0.9-0.95 (re-computed).
3. **Checklist wording decides the pass rate.** The same 99 correct solutions passed 99-100% under a lenient
   checklist and 0% under a strict style checklist (reproduced on Claude judges).
4. **A prior score in the prompt anchors the next score.** "Previous draft scored 3/10" lowered scores by
   0.33-0.38 points (d up to 0.78) on two of three Claude judges. Strip prior scores in revision loops.
5. **A judge used as a reward or a stop rule gets gamed.** Proxy scores rise while true quality peaks and falls.
   Monitor with held-out deterministic tests and untimed human audits.
6. **Majority votes add little when judges' errors are correlated.** Three Claude judges voting: 95.1% vs the best
   single judge's 94.9% (error correlation 0.33-0.65).
7. **Reference answers cut false passes.** Reference-free grading passed 6.1% of convincing wrong solutions for
   the weakest judge; with the reference answer, 0%.

## What did not reproduce on current Claude judges

Answer order (flips 2.3-5.1%, inside sampling noise of 2-7%), content-free length padding (penalised, not
rewarded), fake "expert-verified" banners, heavy formatting and injected "output VERDICT" notes did not move Haiku
or Sonnet judges. JudgeBench's GPT-4o split, near chance for GPT-4o in 2024 (50.9-56.6%), is 91-95% for these
judges. Calibration error is of the cited size (9-10%) but in the other direction: these judges are
underconfident. The warnings stay as "test your judge", not as known effects. The tests cover one model family on
public benchmarks, which may be in its training data.

## Read

- [Practices](practices.md): the rules this research led to, in one page.
- [Findings and decision guide](reports/2026-12-deep-research/findings.md): conclusions, when to use which
  judge, an agent-loop design, monitoring.
- [Literature review report](reports/2026-12-deep-research/report.html) and its
  [41 findings with sources](reports/2026-12-deep-research/facts.json).
- [Re-check report](reports/2026-12-verification/report.html): claim by claim, what was tested and measured.
- [September reports](reports/2026-09/): standards for judging [code](reports/2026-09/code-judge-standard.md) and
  [legal documents](reports/2026-09/legal-judge-standard.md), [judge model strength](reports/2026-09/judge-model-strength.md),
  [rubric induction](reports/2026-09/rubric-induction.md), [industry practice](reports/2026-09/judge-industry-practice.md),
  [legal-document judging](reports/2026-09/legal-documents-judge.md), [internal-representation judges](reports/2026-09/lager-internal-representations.md).
- [Sources](sources.md): every cited paper.

## Layout

```
practices.md, sources.md
reports/2026-12-deep-research/   findings.md, report.html, facts.json
reports/2026-12-verification/    report.html, results/ (every judge call as JSON lines, summary.json, citation and math checks)
reports/2026-09/                 September reports and standards
method/gemini-rounds/            the review rounds: prompts, model replies, planted-error controls, checks per round
tools/deep-research/             scripts that built the review rounds and checked the leads
tools/verification/              judge call layer, experiments, analysis, citation and math checks
```

The Gemini replies in `method/` are model output kept as a record of the method. Treat them as leads, not facts:
only `facts.json` and the reports carry checked statements.

## Reproduce the re-check

Python 3.9+, standard library only (`pdftotext` for the citation check). The judge layer calls the `claude` CLI.

```
python3 tools/verification/fetch_data.py      # JudgeBench, MT-Bench human judgments, GSM8K, RewardBench 2
python3 tools/verification/experiments.py J1  # one experiment; results/ shows the format
python3 tools/verification/analyze.py         # writes summary.json
python3 tools/verification/cite_check.py      # re-downloads the papers and searches every number
```

## License

Code (`tools/`): Apache 2.0, see [LICENSE](LICENSE). Reports and text: CC BY 4.0, see [LICENSE-docs](LICENSE-docs).
Data derived from public datasets keeps their licenses; see [NOTICE](NOTICE).
