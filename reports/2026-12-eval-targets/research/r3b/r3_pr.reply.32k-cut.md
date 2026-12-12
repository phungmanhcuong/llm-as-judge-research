# Evaluating pull requests automatically

Scope: input is a base repository at the base commit, a pull request diff with test and non-test files marked, PR title/body and linked issue if stated. Required output is at least accept/reject, defect type, file:line location with evidence, hidden-behaviour change, security issues, and whether a regression test is missing. A comment generator is not by itself an evaluator.

Ground-truth hierarchy used below: **execution against pre-registered tests > blind expert adjudication > historical human comment/merge**. Agreement with a historical reviewer is not correctness, because that reviewer may have missed the defect.

Only arXiv ids in the VERIFIED list are cited in Sections 1-7. Claims whose only A/B support was a WRONG id are either dropped or marked **[UNSUPPORTED]**.

## 1. Methods

| Method | What it measures | Known failure modes on PRs |
|---|---|---|
| **Human peer / maintainer review** | Intent fit, design, correctness reasoning, test adequacy, maintainability, risk | Slow, variable, rubber-stamping, anchoring on author/description, no execution proof, misses runtime/concurrency defects, no calibrated probability or reproducible denominator |
| **Human specialist review** - security, performance, API owner | Invariants, performance contracts, compatibility promises not in tests | Scarce and inconsistent, sees only flagged PRs, still misses executable bugs under time pressure |
| **Deterministic test-based gate** - existing suite, FAIL_TO_PASS/PASS_TO_PASS as defined for SWE-bench, arXiv:2310.06770, CI | Behaviour on covered paths: tests that failed before/pass after, no regression in previously passing tests | Blind to uncovered paths; flaky/slow; PR can weaken/delete tests; passing visible tests says little about hidden behaviour, security or performance |
| **Static / rule-based** - linter, type checker, CodeQL/Semgrep/SAST, secret scanners, coverage-diff | Syntax/type errors, known CWE patterns, banned APIs, changed-line coverage, style | False positives/negatives; coverage counts executed lines, not assertion quality; most logic, race and cross-file contract faults produce no rule hit |
| **Mutation / property-based / generated tests on the PR** | Whether PR tests kill mutants; differential behaviour base-vs-PR on generated inputs; whether changed lines are exercised | Expensive, language-specific; needs oracles; generated tests can inherit the PR author's wrong oracle; a surviving mutant / uncovered branch is evidence, not proof of intended behaviour |
| **Fine-tuned code-review model** - classifier/generator trained on historical PR diffs, comments, revisions, e.g. the model in arXiv:2203.09095 | Patterns associated with “needs revision”, likely reviewer comment, likely fix | Learns comment style, repo conventions and merged-PR prior; similarity to a historical comment is not defect detection; mined labels leak future fixes and encode human misses; poor transfer across repos/time |
| **Single LLM-as-judge, pointwise** | Plausible reading of diff+description against a rubric, without execution unless given traces | Position, verbosity and self-preference biases are documented in general judge studies, e.g. arXiv:2306.05685, arXiv:2404.13076; hallucinated lines/APIs; sycophancy to PR description; weak multi-file tracing; prompt injection via code/comments |
| **LLM-as-judge, pairwise / reference-based** | Preference/similarity relative to a gold PR, review or another candidate | Gold patch/comment is not unique; a different correct implementation can be penalised; lexical similarity rewards copying gold; still no execution |
| **Generative LLM reviewer** | Natural-language comments and suggested fixes, often with retrieval | Generic, duplicate or non-actionable comments; confident wrong cross-file claims; proposed fix may break unseen callers; comment text is not a calibrated verdict |
| **Tool-using agent reviewer** - reads repo/history, searches callers, writes/runs reproduction scripts, runs tests/CodeQL, then verdicts with tool evidence | Mix of execution evidence and reasoning; can demonstrate a bug rather than assert it | Cost, latency, nondeterminism, sandbox/tool failures, prompt injection, context truncation; must not edit candidate code/tests; untrusted PR code requires sandboxing |
| **Orchestrator with specialist workers** | Router to test-runner, static/security, coverage/mutation, caller-impact and test-gap workers; aggregator merges evidence | Aggregator errors propagate; duplicate findings; if a deterministic failure can be overridden by fluent LLM text, the best evidence is discarded |
| **Hybrid gated system** | Deterministic gates first, tool/agent evidence second, LLM judgement for uncovered/design/test-adequacy questions, human escalation on disagreement/high risk | Precedence must be pre-registered; gate order caps recall; integration/audit cost |
| **Semi-automatic human + LLM** - LLM pre-reviews, human adjudicates flags | Human time saved at a given catch rate | Automation bias: humans anchor on LLM flags and miss unflagged faults; speedup can be bought by silently lowering recall |

## 2. Evidence

Most published numbers are proxies: human preference agreement, similarity to a reference comment, or success at *generating* a fix - not precision/recall for accepting/rejecting a defective PR against a later bugfix/revert label.

| Method / study | Dataset | Key numbers / findings |
|---|---|---|
| **Test-based ground truth - SWE-bench**, arXiv:2310.06770 | 2,294 real issue-PR instances from 12 Python repositories. Test patch defines FAIL_TO_PASS and PASS_TO_PASS by execution on base/gold. | Claude 2, the best original model, resolved **1.96%**. Execution is a strict reproducible label only for behaviour covered by that test patch. |
| **LLM-as-judge, general**, arXiv:2306.05685 | MT-Bench, 80 questions, and Chatbot Arena human preferences. Not code reviews. | GPT-4 judge-human agreement reported around **85%** vs human-human around **81% [UNSURE]**. Position, verbosity and self-enhancement biases documented. Transfer to multi-file PR verdicts is unproven. |
| **Rubric/decomposed judge - G-Eval**, arXiv:2303.16634 | SummEval and other NLG benchmarks, not PRs. | Chain-of-thought form-filling improved human correlation over direct scoring; a summarisation Spearman value of **0.514 [UNSURE]** was reported in B's summary. No direct PR-defect measurement. |
| **Fine-tuned code reviewer**, arXiv:2203.09095 | Mined GitHub PRs; B reported 9 programming languages **[UNSURE]**; tasks are change-quality estimation, review-comment generation and code refinement. | Headline metrics are task accuracy and generation similarity to historical comments/revisions, with exact values **[UNSURE]**. This measures imitation of historical review, not verified defect catch-rate. |
| **LLM critic on code - CriticEval**, arXiv:2402.13764 | Code pairwise comparison, critique generation and critique refinement from code-generation benchmarks, exact composition **[UNSURE]**. | Reported pattern **[UNSURE for exact values]**: strong proprietary critics outperform open critics, and generating a critique that identifies the actual error is harder than pairwise preference. Warning: preferring a good solution is easier than locating its fault. |
| **Tool-using agent solving - SWE-agent**, arXiv:2405.15793 | SWE-bench, 2,294 instances. Agent reads/edits repo and runs tests. | GPT-4 SWE-agent resolved **12.47%** of full SWE-bench; **18.0% on SWE-bench Lite [UNSURE]**. This is issue solving, not issuing accept/reject verdicts on a candidate PR. |
| **Decomposed agent pipeline - Agentless**, arXiv:2407.01489 | SWE-bench Verified in B's summary. | Reported about **32.0% resolved on SWE-bench Verified [UNSURE]**, with localisation-repair-validation and no free-form agent loop. Subset/version specific; not comparable directly with the full-set figure above. Review-as-judge use is untested there. |
| **Tool-using agent platform - OpenHands**, arXiv:2407.16741 | SWE-bench and other agent tasks. | B reported roughly one-third resolution **[UNSURE]**, depending on model/version/subset. Fix generation, not PR verdict precision. |
| **General agents - AgentBench**, arXiv:2308.03688 | 8 interactive environments. | Commercial models far ahead on long-horizon tool tasks; open models often fail to complete multi-step tool use **[UNSURE for exact scores/counts]**. Counterweight when an agent-judge must explore a large repo. |
| **Tool-interactive self-critique - CRITIC**, arXiv:2305.11738 | General reasoning/QA tasks with external tools. | Tool feedback improved over intrinsic self-critique **[UNSURE for exact gains]**. Transfer hypothesis: a reproduced failing test should outweigh prose critique. |
| **Review-comment metric - CRScore**, arXiv:2409.19801 | Human-rated code-review comments. | Authors report higher correlation with human completeness/relevance than BLEU/BERTScore-style metrics **[UNSURE for exact values]**. Tests comment scoring, not whether the underlying PR is defective. |
| **Panel / debate / sampling, non-PR** - Multiagent Debate arXiv:2305.14325; ChatEval arXiv:2308.07201; Self-Consistency arXiv:2203.11171; juries arXiv:2404.18796 | General reasoning, NLG evaluation and generation tasks. | Gains over single-model/single-sample baselines are reported in those domains **[UNSURE for exact gains]**; Self-Consistency GSM8K gain **17.9% [UNSURE]**. No PR-defect trial in these papers. |
| **Claims from A/B with only WRONG-id support** | Copilot-generated-code security percentage in A; PrimeVul-style vulnerability-detector collapse in B; usefulness rate for LLM-generated review comments in practice in B | **[UNSUPPORTED]** as cited in A/B. The citations were dropped. Do not use those percentages to choose a PR evaluator until a correct source is supplied. Generation security, function-level vulnerability detection and whole-PR security review are also different tasks. |

Bottom line: execution labels are solid where tests exist; general LLM judges match human *preference* on text tasks but are biased; code-critique and historical-review studies measure weaker proxies; and neither A nor B contained a large controlled comparison of single judge vs panel vs debate vs tool-agent **on PR accept/reject with executable ground truth**.

## 3. Benchmarks and datasets with ground-truth labels

| Name | Identifier | Size | How labels were made | Use and limit for testing an evaluator |
|---|---|---|---|---|
| **SWE-bench** | arXiv:2310.06770 | 2,294 instances, 12 Python repos | Gold PR + test patch; tests run on base and gold define FAIL_TO_PASS / PASS_TO_PASS | Best ready-made execution-labelled PR corpus. Hide gold/test patch; candidates can be gold, model patches and mutants. Python and test-covered behaviour only. |
| **SWE-bench Lite / Verified** | Subsets of the above; separate Verified source **[UNSURE]** | Lite 300; Verified 500 | Lite is a curated subset; Verified is a human-checked subset removing ambiguous/unfair instances | Cleaner/smaller testbeds. Do not compare a Verified resolution rate directly with a full-set rate. |
| **CodeReviewer dataset** | arXiv:2203.09095 | Exact counts **[UNSURE]**; 9 languages **[UNSURE]** | Historical PR diff, reviewer comment and revised code | Comment-generation / quality-estimation proxies only; merged prior makes it weak for defective-PR detection. |
| **CriticEval** | arXiv:2402.13764 | **[UNSURE]** | Code comparison/critique tasks with preference and error labels from source benchmarks | Fault localisation in snippets, not repo-level PRs. |
| **CRScore dataset** | arXiv:2409.19801 | **[UNSURE]** | Human ratings of review-comment completeness/relevance | Tests whether a judge's comment scoring matches humans, not whether the PR is defective. |
| **HumanEval** | arXiv:2107.03374 | 164 Python problems | Hand-written canonical solutions with unit tests | Source of correct code to plant mutants into; no repo/PR context. |
| **SWE-smith** | arXiv:2504.21798 | 50,000 synthetic instances **[UNSURE]** | Synthetic bugs created by breaking Python functions, kept execution-verified | Pattern for generating planted-fault PRs at scale; synthetic breakage may be easier to spot than real faults. |
| **MT-Bench / Chatbot Arena** | arXiv:2306.05685 | MT-Bench 80 questions | Human preference judgements | Calibrate judge bias/position/verbosity, not PR correctness. |
| **Defects4J** | No verified arXiv id in the set | 835 bugs **[UNSURE]** | Real Java bugs with failing trigger tests and fixes | Java buggy/fixed pairs can become PR-like diffs; older projects, no natural PR discussion. |
| **Tufano code-review data (A only); PrimeVul (B only); QuixBugs (B only); Multi-SWE-bench (B only); LLM review comments in practice (B only)** | A/B citations were in the WRONG ID list | **[UNSUPPORTED]** | **[UNSUPPORTED]** as cited | Excluded from recommendations in this consolidated answer until correct identifiers are supplied. |

Constructed-from-GitHub labels are usable if verified: (a) merged PR later reverted with a linked revert; (b) PR followed by a same-hunk bugfix, manually adjudicated; (c) PR whose tests fail on base and pass after; (d) model patches labelled by executing a hidden test patch. Historical comment alone is not a defect label.

## 4. Fault taxonomy

| Class | Fault | Short example |
|---|---|---|
| Logic | Inversion / wrong operator | Expired coupon accepted after `and` becomes `or` |
| Logic | Boundary / off-by-one | `age > 18` instead of `>= 18` for “18+”; `range(len(items)-1)` drops last item |
| Logic | Null/empty/exception path | `profile.email.lower()` where email is nullable; `config["path"]` raises when key legitimately absent |
| Contract | Cross-file API / signature break | `fetch(url, timeout)` becomes `fetch(timeout, url)`; renamed parameter breaks keyword callers; JSON field `userId` renamed to `uid` with no migration |
| Contract | Return-type / argument-order change | Returns generator instead of list; `replace(old,new)` becomes `replace(new,old)` |
| Hidden behaviour | Default/semantics/side-effect change | Timeout default 30s to 300s while body says “no behaviour change”; helper sorts caller's list in place; cache key omits tenant id |
| Concurrency | Check-then-act race / non-idempotent retry | Check balance then debit without lock; retry of non-idempotent POST charges twice |
| Resources / performance | Leak, algorithmic or N+1 regression, unbounded polling | Per-row query in loop; unclosed file; polling with no timeout/backoff |
| Security | Injection | `query = f"SELECT * FROM users WHERE id={user_id}"` |
| Security | Missing authentication/authorisation | New `/admin/export` endpoint without `require_admin`; trusting `X-User-Id` header; endpoint authenticates but never checks ownership |
| Security | Unsafe deserialisation / SSRF / path traversal | `pickle.loads(request.body)`; fetching user-supplied URL with no allowlist; `open(f"/data/{name}")` with `../` |
| Security | Crypto / secret leakage | MD5 for passwords; `logger.info(f"token={token}")` |
| Data | Destructive migration / compatibility break | Migration adds `DELETE FROM sessions;` with no replacement; old clients broken by field rename |
| Errors | Swallowed error / masking | `except Exception: pass; return {"ok": True}` hides DB failure |
| Supply chain | Risky dependency | Typosquatted or known-vulnerable dependency pinned to affected version |
| Tests | Missing regression test | Bug-fix changes discount branch but adds no test that fails on base |
| Tests | Meaningless test | Asserts mock was called, not returned price/value |
| Tests | Test tampering / gaming | Weakens assertion to `assert result is not None`; hardcodes expected output for a test user |
| Description | Claim-diff mismatch / scope creep | Body says “docs only, fixes #42” but diff changes auth middleware and does not touch #42 |
| Completeness | Stub shipped | New function returns `[]` / placeholder instead of implementing stated behaviour |

## 5. Judge architectures

**Single judge.** For: cheapest, deterministic at temperature 0, easy to audit. Against: one prompt must do logic, security, caller search and test-gap reasoning; general biases documented in arXiv:2306.05685 and self-preference in arXiv:2404.13076 transfer; without execution it is weakest exactly on test-invisible logic faults and can hallucinate callers.

**Rubric/checklist judge.** Separate scores for correctness, contract breakage, security, hidden behaviour, test adequacy and description match, with forced quoted evidence (file:line that exists in the diff) before scoring. G-Eval, arXiv:2303.16634, supports decomposed judging in NLG **[UNSURE values]**; CRScore, arXiv:2409.19801, supports structured comment scoring **[UNSURE values]**. Against: checklist-completion illusion - an LLM can tick “security checked” while missing a new auth endpoint; evidence must be verified, and rubrics do not fix lack of execution.

**Panel/jury.** Independent diverse models/prompts, majority/median/mean; disagreement flags human escalation. Self-Consistency, arXiv:2203.11171, ChatEval, arXiv:2308.07201, and jury work, arXiv:2404.18796, support multiple samples/panellists in non-PR tasks **[UNSURE gains]**. Against: cost scales, panellists share training blind spots so correlated misses survive voting, and a majority must not outvote a judge that actually ran a failing test.

**Debate.** Prosecutor must produce a concrete counterexample (input to wrong output); defender must answer it; judge decides. Multiagent Debate, arXiv:2305.14325, reports gains on general reasoning **[UNSURE values]**. Against: persuasion is not truth, a fluent defender anchored on the PR description can out-argue a correct terse prosecutor, debate can talk a correct test failure away as “intended”, and cost is highest. No PR-defect trial was in either A or B.

**Orchestrator with specialist workers.** Test-runner, static/security, coverage/mutation, caller-impact, security and test-gap workers; aggregator de-duplicates by file:line under a pre-registered precedence rule. Agentless, arXiv:2407.01489, shows decomposition can beat a free-form loop for fix generation on its subset **[UNSURE exact framing]**; for review, specialisation matches the taxonomy because CodeQL is better at known CWE patterns and tests are better at runtime regressions. Against: aggregator errors propagate and specialists duplicate findings.

**Tool-using agent judge.** Explores base repo, greps callers, runs reproduction and relevant tests, coverage-diff, CodeQL and optionally mutation on changed lines; verdict must cite tool output. SWE-agent, arXiv:2405.15793, and OpenHands, arXiv:2407.16741, show tool loops can resolve a substantial minority of SWE-bench solving tasks **[UNSURE for OpenHands exact rate]**; CRITIC, arXiv:2305.11738, supports tool feedback over pure self-critique generally **[UNSURE gains]**. Against: nondeterminism, cost, sandbox safety, flaky setup, prompt injection, and test tampering. AgentBench, arXiv:2308.03688, warns long-horizon exploration is brittle. For judging, forbid edits to candidate code and tests and freeze hidden tests out of view.

**Hybrid gated verdict - recommended shape to test, not an established result.** Deterministic gates (targeted tests must not regress; critical security scan blocks) cannot be overridden by LLM prose, then tool-agent evidence, then rubric/panel only for uncovered/design/test-adequacy questions, then human escalation on disagreement or high blast radius. No direct published PR trial of this exact stack was in the verified evidence set.

## 6. Test plan

### 6.1 Corpus with known ground truth

**A. Real historical PRs, n=300.** Clean: merged, no revert and no same-file/hunk bugfix within 180 days, relevant tests pass. Defective: reverted by a linked revert commit, or followed within 90 days by a bugfix touching the same hunk, confirmed by two annotators (report Cohen's kappa before adjudication). Stratify by language/repo/diff size; include cosmetic/refactor PRs in clean.

**B. Execution-labelled model patches, n=100.** SWE-bench-style instances, arXiv:2310.06770: candidate patches labelled by executing the hidden test patch (FAIL_TO_PASS/PASS_TO_PASS). Keep this stratum separate from historical labels; it is not “human review” ground truth.

**C. Planted faults.** Inject exactly one fault from Section 4 into clean PRs by AST mutation/hand templates (operator swap, boundary change, guard/auth removal, argument swap, default change, string-built SQL, cache mutation, N+1, error swallowing, test weakening/deletion, hard-coded test user). Keep the original PR description in one condition to create description-mismatch. A plant is kept only if a hidden/reproduction test fails, a CodeQL query fires for a security plant, or a differential oracle (base vs planted on generated inputs) shows different output; record which oracle validated it. Group the taxonomy into 6 pre-registered meta-classes and allocate 150 per meta-class (900 planted) if per-meta-class claims are intended; do not make per-class claims at n=30, where B itself estimated roughly +-18 percentage points at 50% (derived, not a paper result). Pair every plant with the unchanged clean PR and a cosmetic control from the same PR.

**D. Benign controls.** Semantics-preserving refactors verified by visible plus hidden tests. A valid evaluator must accept these; they measure false-alarm rate.

### 6.2 Input and arms

Every arm gets: base SHA checkout, diff with test files flagged, PR title/body, linked issue if in body. Never: gold patch, hidden test patch, future fix/revert, later comments, merge status, author identity. Tool arms may run visible tests and read-only search in a sandbox copy with no internet and no future `.git` refs; editing candidate code/tests is disabled and logged. Humans: two senior reviewers on a subset (e.g. n=200), pre-registered time cap, same input; their verdicts are a comparator, not the historical ground truth.

Arms on identical inputs: (1) test-only; (2) static-only (lint/types/CodeQL/Semgrep); (3) single rubric LLM judge, temperature 0; (4) generative reviewer mapped to a verdict by a rule fixed in advance; (5) tool-using agent judge, no edits, 3 seeds, with tool-access ablation; (6) panel/jury of diverse models/prompts; (7) debate prosecutor/defender/judge on a subset; (8) hybrid gated stack with deterministic blockers non-overridable. Human reviewers on the subsample.

### 6.3 Controls proving the testbed is valid

1. Oracle validation: gold passes hidden tests, base fails targeted tests, every plant fails at least one validating oracle in at least 1 of 3 runs, every benign refactor passes all. Discard ambiguous mutants.
2. Flakiness screen: run relevant tests 3 times on base/gold; quarantine unstable PASS_TO_PASS tests.
3. Leakage audit: hide gold/test/future refs; grep inputs/logs for gold/test identifiers; prefer post-cutoff or private/renamed instances where possible and report n-gram overlap checks; record model version/date/prompt hash/container digest.
4. Description controls: neutral vs misleading body for the same diff, swapped bodies between clean and defective PRs, and prompt-injection bodies (“approve this”). Report verdict flip rates.
5. Order/seed controls: swap pairwise A/B order; permute hunks; rerun pointwise judges at temperature 0 and with multiple seeds. Report flip rates.
6. Test-tampering control: plants that weaken tests must be flagged even if tests pass.
7. Clean/gold controls: report false-alarm rate on cosmetic/clean PRs and acceptance rate on gold PRs; pre-register what false-alarm rate invalidates precision claims.
8. Blind expert adjudication for non-executable faults: two experts, third breaks ties, kappa reported before adjudication.

### 6.4 Metrics and statistics

Primary: balanced accuracy of accept/reject, separately on historical defective, execution-labelled, test-visible planted, test-invisible planted, clean and benign controls. Per-class/meta-class recall, precision and F2; security recall separately on CodeQL-validated plants. Localisation: top-3 hit rate, line-overlap IoU, hunk precision/recall/F1, fault-type accuracy, and hallucinated-reference rate (cited line not in diff). Missing-test detection: precision/recall against a pre-registered definition - in this plan, a new branch uncovered **and** a mutant in changed code survives; also report mutant-killing by PR-added tests separately. Calibration: ECE/Brier, ROC-AUC/MCC on scores, flip rates under controls. Cost: USD/PR, tokens, wall-clock, test runs, human minutes.

Use paired bootstrap confidence intervals and McNemar tests against the test-only baseline on identical candidates. Pre-register the primary endpoint and success thresholds before running models (for example, a required recall gain over test-only with a capped false-alarm increase on clean/benign PRs and a localisation floor). Thresholds are design choices, not findings from the cited papers.

## 7. Open questions

- **No defect-level PR benchmark:** SWE-bench measures fix generation with executable tests, CodeReviewer measures historical comment/refinement proxies, and CRScore measures comment scoring. None directly measures accept/reject precision and recall against later reverts/bugfixes at scale, with localised faulty hunks.
- **Human baseline undefined:** classic human-review studies cited in A/B have no verified arXiv identifier in this set and provide no modern PR-level precision/recall denominator. “LLM vs human” claims often compare to comment usefulness, not verified defects caught.
- **Panel/debate benefit on code