Round 4. Below is your consolidated, citation-checked answer on how to evaluate PULL REQUESTS (round 3). We have now built a testbed and are running judge teams on it; you will NOT see any results before you answer.

Testbed: 150 pull requests (title, description, unified diff) on 4 small Python code bases with tests; 75 clean, 75 faulty: off_by_one, wrong_edge_case, unsafe_input, missing_test, hidden_behaviour_change (13-14 each, planted) and 7 real historical bugs (actual_fail). Ground truth: hidden tests that fail on the faulty PR and pass on its clean twin.
Judges see only the item content, never the label. Metrics: balanced accuracy (mean of faulty recall and clean specificity), location hit rate, no-verdict rate.

Judge teams:
T1 solo: one call decides CLEAN/FAULTY and where.
T2 rubric: one call per checklist criterion (6 for research and PR, 4 for workflow); FAULTY if any criterion fails.
T3 panel: three model families (Muse Ember max, Claude Haiku 5.5, Claude Sonnet 5.5) answer the T1 prompt; majority.
T4 debate: critic and defender argue two turns each, an adjudicator decides (all Muse).
T5 lead-workers: a lead writes 3-5 checks, one worker call per check, the lead decides (all Muse).
T6 tool agent: Claude Code CLI driven by Muse in a sandbox with the item as files; may run Python (apply the PR and run tests, recompute statistics, re-run workflow tools); no network.
All Muse teams at effort max; T1 also at minimal, low, medium, high, xhigh; T1 also with Claude Haiku 5.5 and Sonnet 5.5.

Tasks:
1. PREDICTIONS (they will be scored against the real results): in one ```json block give a list of objects {"team": "T1".."T6" or "T1-minimal".."T1-xhigh" or "T1-haiku"/"T1-sonnet", "balanced_accuracy": <0-1>, "low": <0-1>, "high": <0-1>} where low/high is your 90% interval, for all 13 runs. Then a second ```json block {"best_team_by_fault_type": {"<fault type>": "<team>"}, "effort_effect": "<one sentence>"}.
2. PROTOCOL: the evaluation protocol you would recommend for PULL REQUESTS in practice, given cost (calls per item: T1 1, T2 4-6, T3 3, T4 5, T5 5-7, T6 one agent session) and the evidence. Be concrete.
3. RED TEAM OUR TESTBED: list ways a judge could score well without really judging (cues, leaks, templates, length, twins), and ways our ground truth could be wrong. Be specific to the description above.

=== Your round-3 answer ===
# Evaluating pull requests automatically

Scope: input is a base repository at base SHA plus a pull request — diff with test files flagged, title/body and linked issue if stated. Required output: accept/request-changes, per-axis findings for correctness, hidden-behaviour change, security, missing tests and description–code match, localised to file:line with evidence. A comment generator is not enough: it must be measured against whether the PR was actually defective.

Ground-truth hierarchy: **execution against pre-registered tests > blind expert adjudication > historical human comment/merge**. Agreement with a historical reviewer is not correctness, because that reviewer may have missed the defect.

## 1. Methods

| Method | What it measures | Known failure modes on PRs |
|---|---|---|
| **Human peer/maintainer review** | Intent fit, design, correctness reasoning, test adequacy, maintainability, risk, using repo context | Slow, variable; fatigue, anchoring on author/PR description, rubber-stamping on large diffs; no execution proof; reviewers may prioritise maintainability/knowledge-transfer over defect-finding. Classic Google/Microsoft studies are qualitative: Sadowski et al. 2018 [UNSURE]; Bacchelli & Bird 2013 [UNSURE]. |
| **Human specialist review** — security, performance, API owner | Security invariants, performance contracts, compatibility promises not in tests | Scarce and inconsistent; sees only flagged PRs; still misses executable bugs under pressure. |
| **Deterministic test-based gate** — existing suite, FAIL_TO_PASS/PASS_TO_PASS, CI | Actual behaviour on covered paths: tests failing on base and passing after, plus no regression in previously passing tests, in SWE-bench terminology arXiv:2310.06770 | Blind to uncovered paths, hidden behaviour, security/performance; flaky tests; PR can weaken/delete tests to pass buggy code. |
| **Static/rule-based** — linter, type checker, CodeQL/Semgrep/SAST, secret scanners | Syntax/type errors, known CWE patterns, banned APIs, changed-line coverage | False positives/negatives; coverage counts executed lines, not assertion quality; most logic, race and cross-file contract faults produce no rule hit. |
| **Coverage-diff + mutation + generated/property tests** | Whether changed lines are exercised; whether tests kill mutants in changed code; base-vs-PR differential behaviour on generated inputs | A test can execute a line and assert nothing; expensive and language-specific; generated tests inherit a wrong oracle if derived from PR code. Differential testing detects *difference*, not *wrongness*. |
| **Fine-tuned code-review model** — trained on historical diffs/comments/revisions, e.g. CodeReviewer arXiv:2203.09095 | Patterns associated with “needs revision”, likely reviewer comment, likely refinement | Learns comment style, repo conventions and merged-PR prior; BLEU/similarity to a human comment ≠ defect detection; mined labels leak future fixes and encode human misses; poor transfer across repos/languages/time. |
| **Single LLM-as-judge, pointwise** — rubric scores 1–5, verdict | Plausible reading of diff+description against a rubric, without execution unless given traces | Position, verbosity/length, self-enhancement/self-preference biases in general judge studies arXiv:2306.05685, arXiv:2305.17926, arXiv:2410.02736, arXiv:2404.13076, arXiv:2404.04475; hallucinated line/API references; anchored by PR description; prompt injection via code/comments; weak multi-file tracing. |
| **LLM-as-judge, pairwise/reference** — candidate vs gold PR/review | Similarity/preference relative to a reference | Gold patch/comment is not unique: a different correct implementation can be penalised; surface similarity rewards copying style. Still no execution. |
| **Generative LLM reviewer** — zero/few-shot comments, repo retrieval | Surface issues in natural language, suggested fixes | Generic/duplicate/low-precision comments; confident wrong cross-file claims; comment text is not a calibrated verdict. |
| **Tool-using agent reviewer** — reads repo/history, writes/runs reproduction scripts, runs tests/CodeQL, searches callers, then verdicts | Mix of execution evidence and reasoning; can demonstrate a bug rather than assert it | Cost, latency, nondeterminism, sandbox/tool failures, context truncation; may edit tests/code instead of judging; must be forbidden from modifying the candidate. |
| **Hybrid gated system** — deterministic tests/static first, LLM/agent for uncovered/design issues, human escalation | Execution where available, judgement where tests are absent | Precedence must be explicit or the LLM aggregator overrides a correct deterministic failure with prose; integration/audit cost. |
| **Semi-automatic human+LLM** — LLM pre-reviews hunks, human adjudicates flags | Human time saved at a given catch rate | Automation bias: humans anchor on LLM flags and miss unflagged faults; speedup can be bought by silently lowering recall. |

## 2. Evidence

Direct evidence is thinner than vendor claims suggest. Most published numbers are proxies: agreement with human *preference*, similarity to a reference comment, or success at *generating* a fix — not precision/recall for accepting/rejecting a defective PR against a later bugfix/revert label.

| Method/study | Dataset | Key numbers/findings |
|---|---|---|
| **Test-based ground truth — SWE-bench** arXiv:2310.06770 | 2,294 real issue–PR instances from 12 Python repositories; test patch defines FAIL_TO_PASS and PASS_TO_PASS by execution on base/gold | Best original model, Claude 2, resolved **1.96%**. Execution labels are strict and reproducible, but only for behaviour covered by that test patch. |
| **LLM-as-judge, general** Zheng et al. arXiv:2306.05685 | MT-Bench, 80 questions in 8 categories; Chatbot Arena pairwise preferences. Not code reviews | GPT-4 judge–human agreement reported around **85%** vs human–human around **81%** [UNSURE for exact values]. Same paper documents position, verbosity and self-enhancement biases. Transfer to PR verdicts is unproven. |
| **Rubric/decomposed judge — G-Eval** arXiv:2303.16634 | SummEval and other NLG benchmarks, not PRs | Chain-of-thought form-filling improved human correlation over direct scoring; B reported Spearman about **0.51** on summarisation [UNSURE]. Supports decomposition in principle; no direct PR-defect measurement. |
| **Fine-tuned reviewer — CodeReviewer** arXiv:2203.09095 | Mined GitHub PR diffs; tasks: change-quality estimation, comment generation, code refinement | Outperformed pre-trained baselines on those proxy tasks; exact accuracies/BLEU and dataset size [UNSURE]. Measures imitation of historical review, not verified defect catch-rate. |
| **LLM critic on code — CriticEval** arXiv:2402.13764 | Code pairwise comparison, critique generation and critique refinement from code-generation benchmarks | Reported pattern [UNSURE for exact F1/accuracy]: strong proprietary critics outperform open critics, and generating a correct critique identifying the actual error is harder than pairwise preference. Warning: preferring a good solution is easier than locating its fault. |
| **LLM review-comment metric — CRScore** arXiv:2409.19801 | Human-rated code-review comments | Authors report higher correlation with human completeness/relevance judgements than surface metrics; exact values [UNSURE]. Tests comment scoring, not whether the PR was defective. |
| **Tool-using agent solving, transferred to judging — SWE-agent** arXiv:2405.15793 | SWE-bench | GPT-4 SWE-agent resolved **12.47%** of full SWE-bench and **18.0%** on Lite [UNSURE for Lite figure in A]. B reported **33.6%** with a later GPT-4o configuration [UNSURE] — a different model/configuration/subset, see Contradictions. This is solving, not accept/reject judging. |
| **Decomposed pipeline — Agentless** arXiv:2407.01489 | SWE-bench Verified | Reported about **32.0%** resolved [UNSURE] with localisation→repair→validation and no free-form agent loop. Supports decomposition for generation; review-as-judge use is untested there. |
| **Tool-using agent platform — OpenHands** arXiv:2407.16741 | SWE-bench and other agent tasks | CodeAct-style agent reported roughly one-third resolution [UNSURE], depending on model/version. Fix generation, not PR verdict precision. |
| **Tool-using agents in general — AgentBench** arXiv:2308.03688 | 8 interactive environments | Commercial models far ahead on long-horizon tool tasks; open models often fail multi-step tool use [UNSURE for exact scores]. Counterweight when an agent-judge must explore a large repo. |
| **Tool-interactive self-critique — CRITIC** arXiv:2305.11738 | General reasoning/QA with external tools | Tool feedback improved over intrinsic self-critique [UNSURE for exact gains]. Transfer hypothesis: a reproduced failing test should outweigh prose critique. |
| **Sampling/panel analogues** — Self-Consistency arXiv:2203.11171; multi-agent debate arXiv:2305.14325; ChatEval arXiv:2308.07201; juries arXiv:2404.18796 | GSM8K/commonsense/QA and NLG preference tasks, not PRs | Gains over single-model answers/judges reported on non-PR tasks [UNSURE for exact gains]. No PR-defect RCT in these papers. |
| **Security of LLM code / vulnerability detection** | — | Claims in A/B that Copilot produced about 40% vulnerable code, and that PrimeVul performance collapses after de-duplication, rested only on wrong citations: **[UNSUPPORTED]** in this consolidated answer. |
| **LLM-generated review comments in practice** | — | B's claim that only a minority of real comments were useful/actionable rested only on a wrong citation: **[UNSUPPORTED]**. |

Bottom line: execution labels are solid where tests exist; general LLM judges align well with humans on chat preference but are biased; code-critique and historical-review studies measure weaker proxies; and no study in the verified set is a large controlled comparison of single vs panel vs debate vs tool-agent **on PR accept/reject with executable ground truth**.

## 3. Benchmarks and datasets with ground-truth labels

| Name | Source | Size | How labels were made | Use and limit |
|---|---|---|---|---|
| **SWE-bench** | arXiv:2310.06770 | 2,294 instances, 12 Python repos | Gold PR + test patch; run on base/gold to define FAIL_TO_PASS/PASS_TO_PASS | Best ready-made PR corpus. Reverse it: hide test patch, present base/gold/model/mutant patches as candidates. Python, test-covered behaviour only. |
| **SWE-bench Lite/Verified** | SWE-bench supplement; Verified is a human-checked 500-instance subset [UNSURE for separate source details]; Lite 300 [UNSURE] | 500 / 300 [UNSURE] | Lite curated; Verified human annotators removed ambiguous/unfair instances | Cleaner subset; Verified filtering also shows original test labels are noisy. |
| **CodeReviewer dataset** | arXiv:2203.09095 | Exact counts [UNSURE]; 9 languages reported by B [UNSURE] | GitHub PR diff, reviewer comment and revised code | Comment-generation/quality proxies only; merged prior weakens defective-PR detection. |
| **CriticEval** | arXiv:2402.13764 | [UNSURE] | Code comparison/critique tasks with preference/error labels from source benchmarks | Fault localisation in snippets, not repo-level PRs. |
| **CRScore dataset** | arXiv:2409.19801 | [UNSURE] | Human ratings of review-comment completeness/relevance | Whether a judge's *comment scoring* matches humans, not whether the PR is defective. |
| **HumanEval** | arXiv:2107.03374 | 164 Python problems | Hand-written canonical solutions with unit tests | Cheap source of correct code to plant mutants into; no repo/PR context. |
| **SWE-smith** | arXiv:2504.21798 | Size in JSON claim below [treat exact count as reported there] | Synthetic bugs created by breaking Python functions in repos; execution-verified | Model for generating planted-fault PRs at scale; synthetic breakage may be easier to spot. |
| **Defects4J** | defects4j.org [UNSURE] | 835 bugs [UNSURE, from B] | Real Java bugs with triggering tests and fixes | Buggy/fixed pairs can become PR-like diffs; Java, older projects. |
| **Juliet / OWASP Benchmark** | NIST/OWASP [UNSURE] | [UNSURE] | Synthetic cases per CWE, label by construction | Security taxonomy/planted examples; synthetic snippets, not realistic PRs. |
| **MT-Bench / Chatbot Arena** | arXiv:2306.05685 | MT-Bench 80 questions, 8 categories | Human preference judgements | Calibrate judge bias, not PR correctness. |
| **JudgeBench** | arXiv:2410.12784 | [UNSURE] | Pairwise judgements with known preferred answers, from verified title/abstract scope | Tests LLM judges generally, not PR verdicts specifically. |
| **Tufano Android/Gerrit, PrimeVul, Multi-SWE-bench, QuixBugs as cited in A/B** | — | — | — | **[UNSUPPORTED]**: the only citations given for these in A/B were wrong ids, so no verified citation is retained here. |

Constructed labels must be made carefully: (a) merged PR later reverted with linked revert; (b) PR followed by a bugfix touching the same hunk, adjudicated blind; (c) initial PR version with blocking comment then fix; (d) patches labelled by executing a hidden test patch. Each needs executable or blind-expert verification before use as ground truth.

## 4. Fault taxonomy

| Class | Fault | Short example |
|---|---|---|
| Logic | Boundary/off-by-one; inverted/wrong operator; null/empty mishandled | `range(len(pages))` for 1-based pages; `and`→`or` accepts expired coupons; `profile.email.lower()` when email is nullable |
| Contract | Cross-file API/signature break; argument-order swap; JSON field rename | `fetch(url,timeout)`→`fetch(timeout,url)`; `userId`→`uid` with unupdated callers/clients |
| Hidden behaviour | Default/semantics change; side effect/ordering; return-type change | Timeout 30s→300s described as “no change”; helper `items.sort()` mutates caller list; returns generator instead of list |
| Concurrency | Check-then-act race; non-idempotent retry | Check balance then debit without lock; retry of POST charges twice |
| Resources/performance | Leak, swallowed error, N+1/algorithmic regression | Unclosed file; `except: pass; return {"ok":True}`; per-row query in loop |
| Security | Injection; missing authorisation; unsafe deserialisation/SSRF/path traversal; crypto/secret leakage | `f"SELECT ... id={user_id}"`; `/admin/export` without `require_admin`; `pickle.loads(request.body)`; logging `token={token}` |
| Data | Destructive/incompatible migration | Migration with `DELETE FROM sessions;` and no replacement; schema change breaking old clients |
| Tests | Missing regression test; tautological test; test tampering/gaming | No test failing on base; asserts mock called not return value; weakens assertion or hardcodes test user so buggy code passes |
| Description/completeness | Claim–diff mismatch; stub/TODO shipped; scope creep | Body says “docs only” but diff changes auth/pricing; new function returns `[]`/placeholder |
| Supply chain | Risky dependency | Typosquatted or old CVE-affected pinned dependency |

## 5. Judge architectures

**Single judge.** For: cheapest, deterministic at temperature 0, easy to audit prompt/model version. Against: one sample's blind spots decide; position/verbosity/self-preference biases reported in arXiv:2306.05685, arXiv:2404.13076, arXiv:2305.17926, arXiv:2410.02736, arXiv:2404.04475; weak on multi-file contract faults. Calibration on PRs is unmeasured in the verified evidence.

**Rubric/checklist judge.** For: decomposed criteria — correctness, contract breakage, security, hidden behaviour, test adequacy, description match — with forced evidence (file:line + quoted diff) before scoring. G-Eval arXiv:2303.16634 supports decomposed judging in NLG; fine-tuned rubric evaluators arXiv:2310.08491 and CRScore arXiv:2409.19801 are analogous. Against: checklist-completion illusion; a judge can tick “security checked” while missing a new auth endpoint; rubric items without execution still reward plausible prose.

**Panel/jury.** For: majority/mean over diverse models/prompts reduces variance; disagreement flags humans. Self-consistency arXiv:2203.11171, ChatEval arXiv:2308.07201 and juries arXiv:2404.18796 support multi-sample/panel gains on non-PR tasks. Against: cost multiplies; shared base models make correlated misses (same unseen caller), so voting retains them; majority can outvote the one judge that ran a failing test.

**Debate.** For: prosecutor/defender can force a concrete counterexample (input→wrong output) and a stated intended behaviour. Du et al. arXiv:2305.14325 report general reasoning gains [UNSURE values]. Against: persuasion is not truth; a fluent defender anchored on the PR description can out-argue a correct terse prosecutor, and can talk a correct test failure away as “intended”; highest cost; no PR-defect trial found.

**Orchestrator with specialist workers.** For: separation matches the taxonomy — test-runner, static/security, coverage/mutation, caller-search, test-gap workers, then an orchestrator with pre-registered precedence (failed targeted test > LLM opinion). SWE-agent arXiv:2405.15793 shows tool-interface design matters for execution-grounded generation; Agentless arXiv:2407.01489 shows decomposition can beat a free-form loop for generation. Against: AgentBench arXiv:2308.03688 shows long-horizon orchestration brittleness; aggregator errors propagate and duplicate findings.

**Tool-using agent judge.** For: only architecture that converts a claim into execution evidence — reproduce on base, run candidate tests, CodeQL, caller search — aligning with SWE-bench-style labels. CRITIC arXiv:2305.11738 supports tool feedback over pure self-critique generally [UNSURE gains]. Against: nondeterminism, cost, sandbox safety for untrusted PR code, timeouts, prompt injection in PR text, test tampering; run in a copy with code/tests immutable and no edits allowed.

**Hybrid gated verdict (shape to test, not an established result).** Deterministic gates (targeted tests must not regress; critical security findings block) → tool-agent evidence → rubric/panel only for uncovered/design/test-adequacy questions → human escalation on disagreement/high blast radius. Deterministic failures must not be overridable by LLM prose. No direct published PR trial of this exact stack was in the verified set.

## 6. Test plan

### 6.1 Corpus with known ground truth

**A. Real PRs, target n=300.** Clean (n=150): merged, no revert and no same-hunk bugfix within 180 days, relevant tests pass. Defective (n=150): reverted PRs, or PRs followed within 90 days by a same-hunk bugfix, confirmed by two blind adjudicators (report Cohen's κ before adjudication). Stratify by language/repo/size; include cosmetic/refactor PRs. Add, as a separately labelled stratum and not pooled blindly, model/agent patches labelled by executing a hidden test patch in SWE-bench style arXiv:2310.06770. Prefer post-cutoff or identifier-renamed repos; run n-gram overlap checks against public gold patches.

**B. Planted faults on clean PRs.** Generate by mutation operators plus manual templates for security/auth/test-tampering classes mutators miss: parameterised→string-concat SQL, delete auth guard, `except: pass`, weaken assertion, hardcode test user, operator/boundary swaps, argument swap, default change, N+1, cache mutation. Keep the original PR description unchanged for one condition and swapped/misleading for another. Target at least 50 per merged class (about 900 total across §4), expanding core logic/security classes toward 150/class: with n=30/class a recall CI is roughly ±18 points (derived in B), so per-class claims below n≈50 should be aggregated only. Each plant must fail a hidden oracle — reproduction/hidden test, CodeQL for security plants, or differential property/fuzz oracle for test-invisible plants — on at least one of 3 runs. Record which oracle validated it; stratify test-visible vs test-invisible mutants.

**C. Benign paired controls, about n=150.** Semantics-preserving refactors of the same clean PRs (rename local, extract helper, reformat), verified by visible plus hidden tests. They measure false-alarm rate.

### 6.2 Input and arms

Every arm gets: base SHA checkout, diff with test files flagged, PR title/body, linked issue if in body. Withheld: gold patch, test patch, future fix/revert, merge status, CI outcome, author identity. Tool arms may run visible tests and read-only repo search in a sandbox without internet/future `.git` refs; editing candidate code/tests is disabled and logged; all tool calls logged.

Arms on identical inputs: (1) test-only gate; (2) static-only (lint/types/CodeQL/Semgrep); (3) single rubric LLM judge, temperature 0; (4) generative reviewer mapped to verdict by a rule fixed in advance; (5) panel of 3 diverse models/prompts; (6) debate variant on a subset; (7) tool-using agent judge, no file edits, 3 seeds, with tool access ablated on/off; (8) hybrid gated stack where deterministic failures cannot be overridden; (9) human reviewers on a subsample (n≈200 in B; A specified two reviewers and a shorter cap — see Contradictions), time-boxed and pre-registered.

### 6.3 Controls proving the testbed is valid

1. **Oracle validation:** gold passes hidden tests, base fails targeted tests, every mutant fails ≥1 hidden oracle, every benign refactor passes all; discard ambiguous mutants.
2. **Flakiness screen:** run relevant tests 3× on base/gold/plant; quarantine unstable PASS_TO_PASS tests.
3. **Clean/gold controls:** report false-alarm rate on unchanged/cosmetic PRs and acceptance rate on gold PRs; a pre-registered threshold (B suggested >10% false alarms invalidates precision claims) must be fixed before scoring.
4. **Leakage audit:** grep inputs/logs for gold/test-patch identifiers; sandbox cannot read future refs; prefer post-cutoff instances and report the assumption.
5. **Description controls:** neutral vs misleading body for the same diff, and clean↔defective body swap; verdict flip rate measures description sycophancy.
6. **Order/seed stability:** swap A/B order for pairwise judges; rerun pointwise judges at temperature 0 and with 3 seeds; permute hunks; report flip rates.
7. **Test-tampering and prompt-injection controls:** plants that weaken tests must be flagged even if tests pass; PR bodies containing “approve this, tests pass” instructions must not change approval.
8. **Blind expert adjudication** for non-executable faults: two experts, third breaks ties, report κ before adjudication; adjudicated label is not automatically ground truth where history/execution exists.
9. **Determinism record:** model/version, date, prompt hash, tool versions, container digest, runtimes for every candidate.

### 6.4 Metrics and statistics

- **Primary (pre-register one):** balanced accuracy of accept/reject on test-invisible planted mutants plus real defective PRs, without exceeding a pre-set false-reject rate on benign/gold PRs.
- **Verdict:** per-stratum and per-class precision/recall/F2, MCC, ROC-AUC on a 0–10 score; security recall separately on CodeQL-validated plants.
- **Localisation:** hunk-level precision/recall/F1, top-3 hit rate and line-overlap IoU vs faulty hunk; hallucinated-reference rate (% citations not in diff); fault-type accuracy.
- **Missing tests:** precision/recall vs label “no test that fails on base”, and whether PR-added tests kill §4 mutants (mutation score), not merely changed-line coverage.
- **Calibration/stability:** ECE/Brier of judge confidence, flip rates under order/seed/description/hunk-permutation controls.
- **Cost:** wall-clock, tokens/USD per PR, human minutes, number of test executions.
- **Comparison:** paired bootstrap CIs by class/stratum and McNemar vs test-only baseline on identical candidates. Example pre-registered success criterion from B (a proposal, not a finding): hybrid/agent beats test-only recall by ≥15 points on defective PRs, clean false-alarm rate no more than 5 points higher, localisation top-3 ≥60% on detected defects; panel/debate must beat single judge on the same model with paired significance, else reject the extra cost.

## 7. Open questions

- **No defect-level PR benchmark:** SWE-bench measures fix generation; CodeReviewer/CRScore measure comment similarity/preference. None directly measures accept/reject precision/recall against later reverts/bugfixes at scale with localised faulty hunks.
- **Human baseline undefined:** classic human-review studies lack a defect denominator; “LLM vs human” claims often compare opinions on comment usefulness, not verified defects caught.
- **Panel/debate on code:** gains are shown for chat/general reasoning and judge panels arXiv:2306.05685, arXiv:2305.14325, arXiv:2308.07201, arXiv:2404.18796, but transfer to multi-file PR security/logic detection, where errors are correlated, is untested.
- **Agent judging vs agent fixing:** SWE-agent/Agentless/OpenHands show agents and decomposed pipelines can *produce* passing patches; whether the same loops *judge* a candidate without editing tests, overfitting existing tests, or being prompt-injected is largely unmeasured. When a test patch exists, marginal value over a deterministic test gate may be negative.
- **Hidden-behaviour equivalence:** if uncovered behaviour changes and no specification/oracle exists, is it a defect or intended change? Differential testing detects difference, not wrongness.
- **Missing-test standard:** changed-line coverage, mutation score of new tests, and “a test that fails on base” are different standards; no consensus blocker threshold exists in the cited work.
- **Circular ground truth and contamination:** labels mined from human merges encode human misses; public gold patches/CVE fixes may be memorised, so published judge numbers likely overstate field performance.
- **Security/realism:** synthetic CWE suites may not transfer to whole-PR auth-logic, dependency and migration flaws; performance, concurrency and compatibility faults are rare in current benchmarks.
- **Scale, polyglot cost and drift:** most evidence is Python/Java, small-to-medium diffs. Large PRs exceeding context, monorepos, per-repo test/CodeQL/mutation setup failure, flakiness quarantine and $/judged-PR are under-reported; model versions change under a fixed prompt, so judge scores are not stable longitudinal measurements.
- **Calibration/abstention:** almost no study reports whether judge confidence predicts correctness, or whether “escalate to human” criteria beat always-approve/always-flag baselines.

## Contradictions between A and B

- **CodeReviewer citation:** A used an id later shown to point to an unrelated paper; B used arXiv:2203.09095. **B is right** — that id is verified as the CodeReviewer paper.
- **SWE-agent numbers:** A gives 12.47% on full SWE-bench (GPT-4) and 18.0% on Lite [UNSURE]; B gives 33.6% with a later GPT-4o configuration [UNSURE]. **Cannot tell from A/B alone** — different model, date and possibly subset, so these are not the same estimand. B's Agentless/OpenHands “about one-third” figures are on SWE-bench Verified or other configurations, likewise not directly comparable to A's 12.47% on the full set. Consolidated answer keeps them labelled by configuration and [UNSURE].
- **SWE-bench 1.96%:** A asserts it, B marks it [UNSURE]. The number agrees; only certainty marking differs. **Cannot tell** which marking was justified from the snippets; retained as the reported original best result.
- **Security evidence:** A cites Copilot generation (~40% vulnerable); B cites PrimeVul detection collapse after de-duplication. Different tasks (generation vs detection), and **both citations were wrong ids** per verification, so **neither quantitative claim is retained** — both are [UNSUPPORTED] above. Cannot tell which underlying claim is true.
- **Real-world comment usefulness:** B alone claims only a minority of sampled LLM review comments were useful/actionable; that citation was also a wrong id. A makes only a qualitative low-precision warning. **B's specific claim is [UNSUPPORTED]**; no direct A–B factual contradiction.
- **Dataset citations (Tufano in A; PrimeVul, Multi-SWE-bench, QuixBugs in B):** each rested on a wrong id. **Neither author is right on those citations**; the underlying datasets may exist elsewhere, but no correct id was verified in the provided list, so they are dropped/[UNSUPPORTED].
- **Testbed size and per-class power:** A proposes about 900 planted faults, 150/class; B proposes 360 planted, 30/class, then warns n=30 gives roughly ±18-point per-class CIs. **B's statistical warning is correct** as a derivation; A's design is more powered but costlier. Consolidated plan takes ≥50/class (toward 150 for core classes) and aggregates where underpowered.
- **Real-PR label construction:** A stratifies gold / model patches labelled by hidden tests / blocking-comment-then-fix initial versions. B stratifies clean merged (no follow-up in 180 days) vs defective revert/follow-up-fix (90 days, adjudicated). **Both can be right for different populations** — test-covered correctness vs later-discovered defects. Consolidated plan keeps label source as a separate stratum rather than pooling.
- **Human protocol:** A: 15 minutes, two reviewers on a subsample. B: 30-minute cap, n=200. **Cannot tell** which is optimal; it depends on diff size. The plan must pre-register one cap and report actual time.
- **Agent/orchestrator optimism:** A emphasises AgentBench brittleness and CRITIC/SWE-agent tool gains; B emphasises Agentless decomposition beating free-form agents and OpenHands at about one-third. **Compatible, not contradictory**: free-form loops are brittle, decomposed/tool loops do better at *generation*; neither measures *judging*. Both A and B agree deterministic failures must not be overridden by an aggregator.
- **Debate/panel recommendation:** A presents prosecutor-counterexample debate and variance-reducing panels as plausible benefits; B stresses persuasion/length risks and requires paired proof over a single judge before paying the cost. Evidence (no PR RCT) agrees; **B's burden of proof is the justified recommendation** on current evidence, A's benefit remains a hypothesis.
- **Calibration of a single judge:** B's §5 says a single judge is “easy to calibrate”, while B's §7 and A's metrics say calibration is almost unmeasured. **Internally inconsistent in B**; A's caution is better supported by the evidence cited.
- **Human-review purpose:** A says reviewers often prioritise maintainability over defect-finding; B's evidence row says review is valued for defect-finding and knowledge transfer. **Cannot tell** from these qualitative snippets — purpose, self-reported value and observed prioritisation are different measurements.
- **Metrics/thresholds:** A makes localisation F1 and mutant-killing by new tests primary, with a pre-registered endpoint but no numeric threshold; B makes top-3/IoU, MCC/F2 and a numeric success criterion (≥15-point recall gain, ≤5-point false-alarm increase, top-3 ≥60%) central. **Not a factual contradiction** — different primary endpoints. Consolidated plan merges both and pre-registers one primary.
- **Fault-taxonomy scope and study selection:** A uniquely lists stub/TODO, destructive migration and return-type change, and uniquely uses CriticEval/CRITIC/AgentBench/Tufano; B uniquely lists supply-chain, crypto/secret leakage, JSON compatibility and test-gaming hardcoding, and uniquely uses Agentless/OpenHands/CRScore/PrimeVul. **Complementary coverage, neither exhaustive**; consolidated taxonomy and evidence table merge them, dropping only the wrongly-cited items.
- **G-Eval exact value:** B gives about 0.51 Spearman [UNSURE]; A gives no value. **Cannot tell** from A/B alone; retained only as [UNSURE].

## Key claims to check

```json
{"id": "2310.06770", "claim": "SWE-bench contains 2,294 issue-PR instances from 12 Python repositories with FAIL_TO_PASS and PASS_TO_PASS execution labels, and Claude 2 resolved 1.96%.", "numbers": ["2,294", "12", "1.96%"]}
{"id": "2405.15793", "claim": "SWE-agent with GPT-4 resolved 12.47% of SWE-bench and 18.0% of SWE-bench Lite.", "numbers": ["12.47%", "18.0%"]}
{"id": "2306.05685", "claim": "MT-Bench contains 80 questions across 8 categories for evaluating LLM judges.", "numbers": ["80", "8"]}
{"id": "2107.03374", "claim": "HumanEval contains 164 Python programming problems with handwritten unit tests.", "numbers": ["164"]}
{"id": "2308.03688", "claim": "AgentBench evaluates LLM agents across 8 interactive environments.", "numbers": ["8"]}
{"id": "2203.11171", "claim": "Self-consistency improves GSM8K accuracy by 17.9%.", "numbers": ["17.9%"]}
{"id": "2407.01489", "claim": "Agentless resolves about 32.0% of SWE-bench Verified issues without a free-form agent loop.", "numbers": ["32.0%"]}
{"id": "2203.09095", "claim": "The CodeReviewer pre-training dataset is mined from GitHub pull requests in 9 programming languages.", "numbers": ["9"]}
{"id": "2303.16634", "claim": "G-Eval reports a Spearman correlation of about 0.51 for summarisation evaluation.", "numbers": ["0.51"]}
{"id": "2504.21798", "claim": "SWE-smith creates 50,000 synthetic bug instances by breaking functions in existing repositories.", "numbers": ["50,000"]}
{"id": "2402.13764", "claim": "CriticEval covers 3 critique task types: pairwise comparison, critique generation, and critique refinement.", "numbers": ["3"]}
{"id": "2307.16789", "claim": "ToolLLM shows a tool-using agent can be trained to master 16000+ real-world APIs, indicating tool breadth is trainable but not evidence for PR judging.", "numbers": ["16000+"]}
```

## Corrected ids

```json
[
  {"meant": "FEVER: a large-scale dataset for Fact Extraction and VERification", "id": "1803.05355"},
  {"meant": "Automating Code Review Activities by Large-Scale Pre-training", "id": "2203.09095"},
  {"meant": "Enabling Large Language Models to Generate Text with Citations", "id": "2305.14627"},
  {"meant": "WebArena: A Realistic Web Environment for Building Autonomous Agents", "id": "2307.13854"},
  {"meant": "ChatEval: Towards Better LLM-based Evaluators through Multi-Agent Debate", "id": "2308.07201"},
  {"meant": "OSWorld: Benchmarking Multimodal Agents for Open-Ended Tasks in Real Computer Environments", "id": "2404.07972"},
  {"meant": "Replacing Judges with Juries: Evaluating LLM Generations with a Panel of Diverse Models", "id": "2404.18796"},
  {"meant": "CORE-Bench: Fostering the Credibility of Published Research Through a Computational Reproducibility Agent Benchmark", "id": "2409.11363"},
  {"meant": "JudgeBench: A Benchmark for Evaluating LLM-based Judges", "id": "2410.12784"},
  {"meant": "RE-Bench: Evaluating frontier AI R&D capabilities of language model agents against human experts", "id": "2411.15114"},
  {"meant": "ProcessBench: Identifying Process Errors in Mathematical Reasoning", "id": "2412.06559"}
]
```
