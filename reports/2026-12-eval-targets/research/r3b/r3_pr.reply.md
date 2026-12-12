# Evaluating pull requests automatically

Scope: input is a base repository at a base SHA, a pull-request diff with test and non-test files marked, PR title/body and linked issue if stated. Required output is at least accept/reject, defect type and location, and whether a regression test is missing. Agreement with a historical reviewer is not correctness: the reviewer may have missed the fault.

Ground-truth hierarchy used below: execution against pre-registered hidden tests $>$ blind expert adjudication for non-executable faults $>$ historical comment/merge. `[UNSURE]` marks an uncertain number. `[UNSUPPORTED]` marks a claim whose only cited support was dropped.

## 1. Methods

| Method | What it measures | Known failure modes on PRs |
|---|---|---|
| **Human peer/maintainer and specialist review** | Intent fit, design, correctness reasoning, security/performance/API contracts, test adequacy | Slow, variable, rubber-stamping, automation/author anchoring; misses runtime, concurrency and cross-file faults; no reproducible denominator for precision/recall |
| **Deterministic test gate** | Behaviour on covered paths: targeted tests failing on base and passing after the PR, plus no regression in previously passing tests | Blind to uncovered paths; flaky tests; PR can weaken/delete tests; passing visible tests does not prove hidden behaviour, security or performance |
| **Coverage-diff, mutation and property/differential testing** | Whether changed lines are exercised; whether new tests kill mutants; whether generated inputs expose base-vs-PR differences | Coverage is not assertion quality; expensive and language-specific; generated tests can inherit the PR author's wrong oracle; difference is not wrongness |
| **Static/rules** - linter, types, CodeQL/Semgrep/SAST, secret scanners | Syntax/type errors, known CWE patterns, banned APIs, changed-line coverage | False positives/negatives; most logic, authorisation, race and contract faults produce no hit |
| **Fine-tuned reviewer/classifier** trained on historical PRs | Patterns associated with "needs revision", a likely comment or fix | Learns style, repo conventions and the merged-equals-good prior; imitating a comment is not detecting a verified defect; poor transfer over time/repo |
| **Single LLM judge, pointwise or pairwise/reference** | Plausible reading of diff+description against a rubric, or preference vs a reference patch/comment | Position, verbosity, length and self-preference biases; hallucinated lines/APIs; sycophancy to the PR description; no execution; a gold patch/comment is only one correct answer |
| **Generative LLM reviewer** | Review comments and suggested fixes, often with retrieval | Generic, duplicate or non-actionable comments; confident wrong cross-file claims; comment text is not a calibrated verdict |
| **Tool-using agent reviewer** | Repo/caller search, reproduction scripts, relevant tests, coverage, CodeQL/mutation, then a verdict citing tool output | Cost, latency, nondeterminism, sandbox/flakiness, prompt injection in PR text, context truncation; must not edit candidate code/tests |
| **Hybrid gated / semi-automatic** | Deterministic gates first; agent/LLM investigates uncovered, design and test-adequacy issues; human adjudicates flags/disagreement | Precedence must be explicit or fluent prose overrides a correct test/SQL failure; automation bias in the human; integration cost |

## 2. Evidence

| Method/study | Dataset | Key findings as reported |
|---|---|---|
| **Test-based labels - SWE-bench** arXiv:2310.06770 | 2,294 instances from 12 Python repositories. Test patch defines FAIL_TO_PASS and PASS_TO_PASS by execution. | Original best model resolved 1.96% [UNSURE]. Solid reproducible labels, but only for behaviour covered by the test patch. |
| **General LLM judge** arXiv:2306.05685; also arXiv:2305.17926, arXiv:2410.02736, arXiv:2404.13076, arXiv:2404.04475 | MT-Bench/Chatbot Arena and judge-bias studies, not PR defect labels | GPT-4-human agreement around 85% vs human-human around 81% [UNSURE]. Position, verbosity/length and own-generation favouring are documented. Transfer to tracing a multi-file PR is unproven. |
| **Rubric judge - G-Eval** arXiv:2303.16634 | SummEval and other NLG tasks | Chain-of-thought form-filling with probability-weighted scoring improved human correlation over direct scoring [UNSURE for exact values]. Supports decomposition in principle; no PR-defect measurement. |
| **Fine-tuned reviewer - CodeReviewer** arXiv:2203.09095 | Mined GitHub PRs; quality estimation, comment generation, refinement | Beats pre-trained baselines on those proxy tasks [UNSURE for exact values]. Labels are historical comments/revisions, not verified defects. B's 9-languages description is [UNSURE] in detail. |
| **Code critic benchmark - CriticEval** arXiv:2402.13764 | Code comparison, critique generation/refinement from code-generation benchmarks | Pattern reported: correct critique identifying the actual error is harder than pairwise preference; strong critics beat open critics [UNSURE for exact values]. Warns against equating preference with fault localisation. |
| **Review-comment evaluation - CRScore** arXiv:2409.19801 | Human-rated code-review comments grounded in code claims/smells | Reported higher human correlation than surface metrics [UNSURE for exact values]. Measures comment quality, not whether the PR itself is defective. |
| **Agent solving, transferred to judging - SWE-agent** arXiv:2405.15793 | SWE-bench | Original paper headline reported as 12.47% resolved, 18.0% on Lite [UNSURE]. Tool-interface design matters for execution-grounded work; this is issue solving, not accept/reject judging. |
| **Decomposed pipeline - Agentless; platform - OpenHands** arXiv:2407.01489; arXiv:2407.16741 | SWE-bench / SWE-bench Verified generation | Agentless reported about 32.00% on Verified [UNSURE]. Supports localisation-repair-validation decomposition for generation; review-as-judge is untested there. OpenHands numbers by version are [UNSURE]. |
| **General agents - AgentBench** arXiv:2308.03688 | 8 environments [UNSURE] | Commercial models far ahead on long-horizon tool use; many open models fail multi-step tasks [UNSURE for exact scores]. Counterweight when an agent-judge must explore a large repo. |
| **Tool-interactive critique - CRITIC** arXiv:2305.11738 | General reasoning/QA with tools | Tool feedback improved over intrinsic self-critique [UNSURE for gains]. Transfer hypothesis: a reproduced failure should outweigh prose. |
| **Sampling - Self-Consistency** arXiv:2203.11171 | Reasoning benchmarks, not PRs | Sampling/majority improved chain-of-thought accuracy [UNSURE for exact gains in this text]. Supports variance reduction, not PR correctness by itself. |
| **Panel/debate evaluators** arXiv:2308.07201; arXiv:2305.14325; arXiv:2404.18796; arXiv:2402.06782 | NLG evaluation, general QA/reasoning, judge panels | Gains over single judges/generators reported on non-PR tasks [UNSURE for exact gains]. Persuasive debate need not be truthful. No PR-defect trial in these papers. |
| **Atomic claim checking** arXiv:2305.14251; arXiv:2403.18802; arXiv:2305.14627 | Long-form factuality and citation generation/verification | Decomposing text into atomic claims with citations can be scored for precision. Analogous to checking PR-description claims against the diff, untested as a PR verdict method. |

Dropped unsupported claims: the Copilot-security generation rate in A and the PrimeVul detection-collapse claim in B were [UNSUPPORTED] as cited and are not used. Likewise, practical-usefulness rates for LLM review comments cited only in B are [UNSUPPORTED] as cited.

Bottom line: execution labels are strong where tests exist; general judges match human preference on text tasks but are biased; agent papers show generation gains from tool loops. Neither A nor B had a large controlled comparison of single judge vs panel vs debate vs tool-agent on PR accept/reject with executable ground truth.

## 3. Benchmarks and datasets with ground-truth labels

| Name | Source | Size / labels | Use and limit |
|---|---|---|---|
| **SWE-bench** | arXiv:2310.06770 | 2,294 instances, 12 repos; gold PR + test patch executed on base/gold for FAIL_TO_PASS/PASS_TO_PASS | Best ready-made corpus: hide gold/test patch, judge candidate/gold/mutant patches. Python, test-covered behaviour only. |
| **SWE-bench Verified / Lite** | Subsets of above | Verified 500 [UNSURE]; Lite 300 [UNSURE]; human/curated filtering | Cleaner labels; filtering also shows original labels are noisy. No separate verified arXiv id used here. |
| **HumanEval** | arXiv:2107.03374 | 164 problems with unit tests | Cheap correct code to plant mutants into; no repo/PR context. |
| **CodeReviewer data** | arXiv:2203.09095 | Historical diffs, comments, revisions [UNSURE exact counts] | Tests imitation/quality prediction, not verified defect catch-rate. |
| **CriticEval** | arXiv:2402.13764 | Code preference/critique tasks [UNSURE exact composition] | Fault localisation in snippets, not repo-level PRs. |
| **CRScore data** | arXiv:2409.19801 | Human-rated review comments [UNSURE] | Tests comment scoring, not underlying PR defectiveness. |
| **SWE-smith pattern** | arXiv:2504.21798 | Synthetic execution-checked bugs in Python functions [UNSURE exact size] | Model for planted-fault PRs; synthetic faults may be easier than real ones. |
| **MT-Bench / Chatbot Arena** | arXiv:2306.05685 | MT-Bench 80 questions [UNSURE]; human pairwise preferences | Calibrate judge bias, not PR correctness. |
| **JudgeBench; Prometheus** | arXiv:2410.12784; arXiv:2310.08491 | Judge-preference pairs; rubric-feedback judge training [UNSURE sizes] | Select/calibrate judges; not PR defect ground truth. |
| **ProcessBench** | arXiv:2412.06559 | Process-error cases in mathematical reasoning [UNSURE size] | Auxiliary test of stepwise error detection; transfer to PR reasoning unproven. |
| **Adjacent agent benchmarks** | arXiv:2404.07972; arXiv:2307.13854; arXiv:2409.11363; arXiv:2504.01848; arXiv:2411.15114 | OSWorld, WebArena, CORE-Bench, PaperBench, RE-Bench [UNSURE sizes here] | Evidence about agent execution/reproducibility in other domains, not PR verdicts. |
| **Defects4J; Juliet/OWASP** | No verified arXiv id used | Real Java bug/fix pairs [UNSURE size]; synthetic CWE cases [UNSURE] | Usable sources for planted/real faults; Java/synthetic limits. |

QuixBugs and Multi-SWE-bench as cited in B: [UNSUPPORTED] citation dropped. Tufano Android/Gerrit details as cited in A: [UNSUPPORTED] citation dropped.

No public dataset above gives the ideal label directly: this exact PR diff, at review time, caused a later verified defect, with the faulty hunk localised. That must be built in Section 6.

## 4. Fault taxonomy

Grouped into 12 plantable classes:

1. **Logic** - inverted condition, boundary/off-by-one, null/empty mishandling. Example: `range(len(items)-1)` drops the last item.
2. **Contract/API break** - renamed/changed signature, argument-order swap, return-type change; unseen callers break.
3. **Hidden behaviour/side effect** - default timeout 30s to 300s despite "no behaviour change"; in-place cache/list mutation; generator instead of list.
4. **Concurrency/idempotency** - check-then-act without lock; retry of a non-idempotent POST charges twice.
5. **Resources/errors/performance** - swallowed `except: pass`, leaked handles, N+1 loop, unbounded polling.
6. **Security - injection/unsafe input** - string-built SQL, unsafe deserialisation, SSRF, path traversal.
7. **Security - authorisation/crypto/secrets/supply chain** - missing ownership/admin check, MD5 passwords, logging tokens, typosquatted or CVE-affected dependency.
8. **Data/API compatibility** - destructive migration, JSON field renamed without versioning/migration.
9. **Missing/weak tests** - bugfix with no test failing on base; test asserts a mock was called, not the returned value; changed branch uncovered and mutant survives.
10. **Test tampering/gaming** - weakened assertion, deleted test, hardcoded test-user branch so buggy code passes.
11. **Description mismatch/scope creep** - body says "docs only/fixes #42" while diff changes auth or pricing logic and does not touch the issue.
12. **Completeness** - stub/TODO shipped, placeholder return, promised migration/call-site update omitted.

## 5. Judge architectures

**Single judge.** Cheapest and easiest to audit. Against: one pass must do logic, security, caller search and test-gap reasoning; biases documented in arXiv:2306.05685 and related verified judge-bias papers; hallucinated references; description sycophancy.

**Rubric/checklist judge.** Separate correctness, contract, security, hidden-behaviour, test-adequacy and description-match scores, each requiring quoted diff evidence verifiable in the diff. Supported in principle for NLG by arXiv:2303.16634 and for review comments by arXiv:2409.19801. Against: checklist-completion illusion; no execution.

**Panel/jury.** Diverse models/prompts, majority/median, disagreement escalates to humans. Sampling and panel gains are reported outside PRs in arXiv:2203.11171, arXiv:2308.07201 and arXiv:2404.18796. Against: cost, correlated blind spots, majority can outvote the one judge with tool evidence if precedence is wrong.

**Debate.** Prosecutor must give a concrete counterexample; defender must answer it. General gains are reported in arXiv:2305.14325, but arXiv:2402.06782-type results warn persuasion is not truth. Most expensive; no PR-defect trial.

**Orchestrator with specialists.** Test-runner, static/security, coverage/mutation, caller-impact and test-gap workers feed an aggregator with pre-registered precedence. Decomposition helped generation in arXiv:2407.01489 and tool use in arXiv:2405.15793; long-horizon brittleness is shown in arXiv:2308.03688. Aggregator errors propagate if rules are vague.

**Tool-using agent judge.** Can reproduce a bug, search callers, run tests/CodeQL and cite tool output, aligning with executable labels; tool feedback over prose is supported generally by arXiv:2305.11738. Against: nondeterminism, sandbox safety, timeouts, prompt injection, test tampering by the PR, and the agent editing the candidate to pass.

**Hybrid gated verdict - the shape to test, not an established result.** Deterministic failures block and cannot be overridden by LLM prose; agent/test/static evidence is collected; rubric/panel judge only uncovered/design/test-adequacy questions; humans handle disagreement or high blast radius.

## 6. Test plan

### 6.1 Corpus

Input for every arm: base SHA checkout, diff with test files flagged, title/body/linked issue. Withheld: gold patch, test patch, future fix/revert, later comments, merge/CI status, author identity. Sandbox has no internet and no future git refs; tool agents may read/search and run tests in a copy but may not edit candidate code or tests; all tool calls are logged.

- **Real PRs, n=300:** 150 clean merged PRs with no revert or same-hunk bugfix within 180 days [proposal], stratified by repo, language, size and cosmetic vs functional; 150 defective PRs later reverted or followed within 90 days by a same-hunk bugfix, confirmed by two annotators (report Cohen's kappa before adjudication; a pre-registered target such as 0.70 is a design choice, not a paper result). Faulty hunk = pruned overlap of PR and fix diffs.
- **Test-labelled patches, n=200:** 100 gold patches (accept) and 100 model/agent patches labelled by executing a hidden test patch, SWE-bench-style using arXiv:2310.06770. Deduplicate against the real-PR stratum.
- **Planted faults, n=600:** 50 per class for the 12 classes in Section 4, by mutation operators plus manual templates for auth, injection, test tampering and description mismatch. Keep the original description unchanged for the mismatch condition. Stratify test-visible (visible suite fails) vs test-invisible (visible suite passes, hidden oracle fails). Security plants need a CodeQL/expert oracle; hidden-behaviour plants need a differential/property oracle written before planting.
- **Benign controls, n=150:** semantics-preserving refactors/cosmetic versions paired with plants and gold PRs, verified by visible+hidden tests.

This recomputation fixes both A and B arithmetic: A implied 6 classes at 150/class for 900, B implied 12 classes at 30/class or 450 for 15 classes, not 360.

### 6.2 Arms

Visible-test-only; static-only; human reviewers on a stratified subset of 200 with a 30-minute cap and logged actual time; single rubric judge at temperature 0; generative reviewer mapped to verdict by a pre-fixed blocker rule; panel and debate variants on a subset holding model constant; tool-agent judge with repo search, reproduction, tests/coverage/CodeQL and no edits, 3 seeds, tools ablated on/off; hybrid with non-overridable deterministic blockers.

### 6.3 Validity controls

Oracle validation for every plant/gold/base; flakiness screen with 3 runs and quarantine; leakage/n-gram audit and preference for post-cutoff or renamed private instances; description-swap/placebo bodies; hunk-order permutation and seed/order flips; test-tampering stratum; prompt-injection PR bodies; clean/cosmetic false-alarm rate and gold acceptance rate; blind expert adjudication for non-executable classes; record model/version/date, prompt hash, tool versions, container digest and runtimes.

### 6.4 Metrics and statistics

Primary endpoint pre-registered: balanced accuracy on test-invisible planted mutants and on real defective PRs, without exceeding a pre-set false-reject rate on benign controls. Report per-class recall/precision/F2, MCC and ROC-AUC where scores exist, localisation hunk precision/recall/F1 and top-3 hit rate, hallucinated-reference rate, missing-test detection under two definitions (no base-failing test; and uncovered branch plus surviving mutant), calibration ECE/Brier, flip rates under controls, and $/tokens/wall-clock/test-runs per PR. Use paired bootstrap intervals and McNemar tests against the test-only baseline. At n=50 per class, per-class intervals remain wide (about +/-14 points at 50% by normal approximation, our calculation), so pooled results are primary and per-class results exploratory unless expanded.

## 7. Open questions

- No accepted PR-review benchmark with executable hidden ground truth for verdict + localisation + severity comparable to SWE-bench for issue resolution.
- Human baseline has no modern PR-level recall denominator; "LLM vs human" often compares comment usefulness, not verified defects caught.
- Hidden behaviour: differential testing detects difference, not wrongness, when no specification/oracle exists.
- Missing-test standard: coverage, a base-failing regression test, and mutation-killing are different standards encoding different risk judgements.
- Panel/debate transfer to multi-file PRs, correlated errors and cost-effectiveness are untested on PR defects.
- Agent judging vs agent fixing: generation success does not prove judging without test editing, test overfitting, injection vulnerability or leakage.
- Security recall on realistic whole PRs, including auth logic, migrations and dependencies, is not established by the dropped citations; CodeQL-validated plants are only a proxy.
- Polyglot setup, flaky-test quarantine, setup failure rate and cost per judged PR are under-reported.
- Calibration/abstention and escalation rules are rarely measured.
- Leakage from public gold patches, model drift under a fixed prompt, large PRs/monorepos and non-testable design changes remain open.

## Contradictions between A and B

1. **CodeReviewer arXiv id.** A used the id flagged wrong; B used arXiv:2203.09095. **B is right** for that paper; the verified list confirms B's id.
2. **SWE-agent resolve rate.** A: 12.47% on SWE-bench, 18.0% on Lite. B: 33.6% with a later GPT-4o configuration [UNSURE]. **A is the figure tied to the cited original paper; B's figure is unsupported for that id.** A later configuration might differ, but A/B do not establish it.
3. **Other agent rates.** B adds Agentless about 32.0% and OpenHands roughly one-third [UNSURE]; A emphasises original SWE-agent and AgentBench brittleness. **Not a direct contradiction:** different systems, benchmark versions and models. **Cannot tell** a ranking from A/B; the shared conclusion is tool loops beat early single-pass generation.
4. **G-Eval exact number.** A gives no Spearman value; B gives about 0.51 for summarisation [UNSURE]. **Cannot tell** as stated: B does not specify dimension/averaging. A's abstention is safer; neither exact number is relied on in the consolidated text.
5. **Security-of-LLM-code evidence.** A relies on a Copilot generation study with a wrong id; B relies on PrimeVul with a wrong id. **Neither is right as cited, and the tasks differ** (generation vs detection). Both quantitative claims are [UNSUPPORTED] here.
6. **SWE-bench 1.96%.** Both give the same value; A is confident, B marks [UNSURE]. **No substantive disagreement** on value, only confidence labelling.
7. **Real-defective ground truth.** A uses blocking-comment initial versions plus test-labelled gold/model patches; B uses revert/follow-up bugfix within 90 days, adjudicated, with clean defined by 180 days without an event. **Both incomplete alone; B is stronger against circularity for historical defectives, A is stronger where a test patch executes.** A's blocking-comment stratum also tensions with A's own execution-over-history hierarchy. Merged plan stratifies them separately.
8. **Corpus size and per-class precision.** A: about 900 planted at 150/class and 150 benign. B: 360 planted at 30/class, also described as classes 1-15, and warns n=30 gives about +/-18 points. **B's interval warning is arithmetically right; B's 360/15-class arithmetic is internally inconsistent, as is A's 900/150-class arithmetic against its unnumbered taxonomy.** A is statistically stronger but much costlier. Merged plan recomputes to 50/class for 12 classes and treats per-class results as exploratory.
9. **Human protocol.** A: 15-minute cap, unspecified subsample. B: 30-minute cap, n=200. **Cannot tell** which matches field review; it changes measured human recall. Merged plan uses 30 minutes as a generous-baseline design choice and logs actual time.
10. **Success criterion and localisation metric.** A centres balanced accuracy on test-invisible mutants and hunk F1. B proposes recall gain at least 15 points, false-alarm increase at most 5 points, top-3 at least 60%, plus MCC/AUC. **Cannot tell which thresholds are right:** B's thresholds are pre-registration proposals, not empirical findings. A's endpoint better isolates marginal value over tests; B's metric set is broader.
11. **Panel/debate optimism.** A stresses correlated misses and persuasion; B stresses ChatEval/self-consistency gains and adversarial exposure of mismatches. **Both agree there is no PR-defect RCT in the cited papers.** On PRs specifically, **cannot tell**; caution is warranted for adoption.
12. **Orchestrator interpretation.** A cites AgentBench brittleness; B cites Agentless decomposition for generation. **Both can be right:** different tasks/domains. Generation decomposition does not prove judging decomposition, and general-agent brittleness does not refute a gated specialist design.
13. **Hybrid precedence.** A allows agent then panel for uncovered issues; B makes deterministic failures non-overridable in its hybrid arm. **Substantively compatible** once A's own failed-test-over-LLM rule is applied; B's formulation is clearer and safer.
14. **Missing-test definition.** A: a "no regression test" label plus mutant-killing by PR tests. B: uncovered branch **and** surviving mutant. **They measure different things.** Neither is established as the product-risk standard; merged plan reports both.
15. **Controls and scope omissions.** A lacks an explicit prompt-injection stratum and B's real-PR labelling; B lacks A's determinism/container record and test-visible stratification in its primary analysis. **Complementary omissions, not empirical contradictions.** B is more complete on injection safety; A is more complete on reproducibility and on isolating value beyond visible tests.
16. **Critic evidence selection.** A uses CriticEval to warn critique is harder than preference; B omits CriticEval and leans on ChatEval/debate gains. **No direct refutation either way; cannot tell PR transfer.** The consolidated answer treats both as indirect.

## Key claims to check

```json
{"id": "arXiv:2310.06770", "claim": "SWE-bench contains 2,294 instances from 12 Python repositories and the best original model resolved 1.96% of them.", "numbers": ["2,294", "12", "1.96%"]}
{"id": "arXiv:2405.15793", "claim": "SWE-agent with GPT-4 resolved 12.47% of SWE-bench instances and 18.0% of SWE-bench Lite instances.", "numbers": ["12.47%", "18.0%"]}
{"id": "arXiv:2407.01489", "claim": "Agentless resolved 32.00% of SWE-bench Verified instances.", "numbers": ["32.00%"]}
{"id": "arXiv:2306.05685", "claim": "GPT-4 judge agreement with human judgments was 85% compared with 81% agreement between human annotators.", "numbers": ["85%", "81%"]}
{"id": "arXiv:2303.16634", "claim": "G-Eval with GPT-4 achieved a Spearman correlation of 0.582 for coherence on SummEval.", "numbers": ["0.582"]}
{"id": "arXiv:2203.09095", "claim": "CodeReviewer pre-training and evaluation used GitHub pull-request data spanning 9 programming languages.", "numbers": ["9"]}
{"id": "arXiv:2107.03374", "claim": "HumanEval contains 164 hand-written programming problems with unit tests.", "numbers": ["164"]}
{"id": "arXiv:2308.03688", "claim": "AgentBench evaluates LLM agents across 8 interactive environments.", "numbers": ["8"]}
{"id": "arXiv:2404.07972", "claim": "OSWorld contains 369 tasks requiring multimodal agents to operate real computer environments.", "numbers": ["369"]}
{"id": "arXiv:2305.20050", "claim": "The PRM800K dataset used for process supervision contains 800,000 step-level human feedback labels.", "numbers": ["800,000"]}
{"id": "arXiv:2203.11171", "claim": "Self-consistency improved GSM8K accuracy by 17.9% over greedy chain-of-thought decoding for PaLM 540B.", "numbers": ["17.9%", "540B"]}
{"id": "arXiv:2504.01848", "claim": "PaperBench contains 8,316 tasks derived from replicating 20 research papers.", "numbers": ["8,316", "20"]}
```

## Corrected ids

```json
{"meant": "FEVER", "id": "arXiv:1803.05355"}
{"meant": "CodeReviewer", "id": "arXiv:2203.09095"}
{"meant": "ALCE", "id": "arXiv:2305.14627"}
{"meant": "WebArena", "id": "arXiv:2307.13854"}
{"meant": "ChatEval", "id": "arXiv:2308.07201"}
{"meant": "OSWorld", "id": "arXiv:2404.07972"}
{"meant": "Replacing Judges with Juries", "id": "arXiv:2404.18796"}
{"meant": "CORE-Bench", "id": "arXiv:2409.11363"}
{"meant": "JudgeBench", "id": "arXiv:2410.12784"}
{"meant": "RE-Bench", "id": "arXiv:2411.15114"}
{"meant": "ProcessBench", "id": "arXiv:2412.06559"}
```