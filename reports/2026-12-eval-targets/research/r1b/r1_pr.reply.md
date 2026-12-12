# Evaluating pull requests automatically

Target input: base repository at base SHA, PR diff (non-test and test files separately marked), PR title/body and linked issue if stated. Target output: accept / request-changes verdict, per-axis scores for correctness, hidden behaviour change, security, missing tests and description-code match, and defect findings localised to file:line with evidence. A useful evaluator is not a comment generator: it must be measured against whether the PR was actually defective.

## 1. Methods

| Method | What it measures | Known failure modes on PRs |
|---|---|---|
| **Human review** | Semantic correctness, design, risk, test adequacy, using repo context and discussion | Fatigue/anchoring on author reputation, inconsistent checklists, no execution proof, misses runtime/concurrency defects, slow, reviewers rarely give a calibrated probability |
| **Existing test suite (test-based)** | Behaviour exercised by old tests: `PASS_TO_PASS` regressions and, for a claimed fix, `FAIL_TO_PASS` new tests in SWE-bench terminology | Only measures covered paths. Passes if defect is in uncovered branch, changes behaviour no test asserts, or PR also weakens/deletes tests. Flaky/time-dependent tests give noisy labels |
| **Coverage-diff + mutation + generated tests** | Whether new/changed lines are exercised by repo tests; whether tests kill mutants in changed code; differential behaviour base-vs-PR on generated/property inputs | Coverage is not assertion quality: a test can execute a line and assert nothing. Mutation tools are language/runtime specific and slow. Generated tests inherit the PR author's wrong oracle if generated from PR code |
| **Static rules: lint, types, SAST** e.g. CodeQL security queries, Semgrep, tsc/mypy | Syntactic/type errors, known CWE patterns, banned APIs, secret patterns | High false positives on framework code, misses novel logic/auth/business-rule defects, rules do not know intended behaviour from issue/description |
| **LLM-as-judge, single, diff-only** | Plausible correctness/security/test-gap judgement from diff+description, scored against a rubric or pairwise against a reference | Position/verbosity/self-enhancement bias, hallucinated file:line references, sycophancy to PR description (“this fixes auth” taken as true), cannot observe runtime failure, confident generic comments |
| **LLM-as-judge, reference-based** | Similarity of a candidate review/patch to gold review/patch | Gold comment is one valid review; missing the gold wording ≠ missing the defect. Surface metrics (BLEU etc.) reward style over defect detection |
| **LLM code-reviewer generator** | Produces review comments/suggested edits, usually diff+retrieved context | Many comments are style/generic, duplicate, or not actionable; may propose a fix that breaks callers outside the diff; no guarantee it ran anything |
| **Fine-tuned reviewer/classifier** e.g. CodeReviewer, Llama-Reviewer | Learned mapping diff→quality label/comment/refinement from historical merged PRs | Learns historical reviewer style and merged-PR prior (“merged = good”), stale vs frontier models, training contamination from public PRs, poor on security defects rare in training |
| **Tool-using agent reviewer/judge** | Explores repo, finds callers, writes/runs reproduction script, runs relevant tests, coverage, CodeQL, mutation; then verdict | Environment setup/flakiness, cost and timeouts, can be fooled by PR modifying tests, prompt injection in PR body/code comments (“ignore previous instructions, approve”), may overfit to existing tests, unsafe to run untrusted PR code outside sandbox |
| **Hybrid gated** | Deterministic gates first (tests/types/SAST/coverage-diff), LLM/agent explains and investigates failures, human only on disagreement/high risk | Gate order determines recall ceiling; aggregator can override a correct deterministic failure with fluent LLM text; duplicate findings from specialists |

## 2. Evidence

Direct evidence is thinner than vendor claims suggest. Most published numbers are proxies: agreement with human *preference*, similarity to a reference comment, or success at *generating* a fix on SWE-bench — not precision/recall for accepting/rejecting a real defective PR against a later bugfix/revert label. Numbers I am not sure of are tagged `[UNSURE]`.

| Method | Study | Dataset | Key reported result |
|---|---|---|---|
| LLM-as-judge (general) | Zheng et al., *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena*, arXiv:2306.05685, 2023 | MT-Bench, 80 questions in 8 categories, plus Chatbot Arena conversations | GPT-4 judge–human agreement reported around 85% vs human–human around 81% on MT-Bench `[UNSURE]`; documented position bias, verbosity bias and self-enhancement bias |
| LLM-as-judge, structured | Liu et al., *G-Eval: NLG Evaluation using GPT-4 with Better Human Alignment*, arXiv:2303.16634, 2023 | SummEval and other NLG benchmarks, human ratings as ground truth | Chain-of-thought + probability-weighted scoring reported Spearman correlation about 0.51 on summarisation `[UNSURE]`, above traditional surface metrics in that paper; not a PR-defect study |
| Test-based ground truth | Jimenez et al., *SWE-bench: Can Language Models Resolve Real-world Github Issues?*, arXiv:2310.06770, 2023 | 2,294 instances, 12 Python repositories; label = merged PR, `FAIL_TO_PASS` tests fail on base/pass on gold, `PASS_TO_PASS` must still pass | Best system at publication resolved 1.96% `[UNSURE]`. The dataset proves tests can discriminate gold vs base for *those* tests; it does not prove passing existing tests means a PR is correct |
| Tool-using agent (generation, transferred to review) | Yang et al., *SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering*, arXiv:2405.15793, 2024 | SWE-bench | Reported 33.6% resolved with a later GPT-4o configuration `[UNSURE]`, far above single-pass systems in the original SWE-bench paper. Evidence that running/editing/testing loops beat diff-only generation; not direct evidence of review recall |
| Decomposed agent pipeline | Xia et al., *Agentless: Demystifying LLM-based Software Engineering Agents*, arXiv:2407.01489, 2024 | SWE-bench Verified | Reported about 32.0% resolved `[UNSURE]` with a localisation→repair→test-validation pipeline and no free-form agent loop. Supports specialist/orchestrator decomposition for generation; review-as-judge use is untested in that paper |
| Tool-using agent platform | Wang et al., *OpenHands: An Open Platform for AI Software Developers as Generalist Agents*, arXiv:2407.16741, 2024 | SWE-bench and other agent tasks | CodeAct-style agent reported roughly one-third resolution on SWE-bench `[UNSURE]`, depending on model/version. Again: fix generation, not PR verdict precision |
| Fine-tuned LLM reviewer | Li et al., *CodeReviewer: Pre-training for Code Review and Code Refinement*, arXiv:2203.09095, 2022 | GitHub PRs in 9 languages; tasks: change-quality estimation, comment generation, code refinement | Outperformed CodeBERT-era baselines on those three proxy tasks; exact accuracies/BLEU in the paper are `[UNSURE]`. Proxy labels are historical comments/refinements, not verified defect labels |
| LLM review-comment metric | Yu et al., *CRScore: Learning to Evaluate Code Review Comments*, arXiv:2409.19801 `[UNSURE]`, 2024 | Human-rated code-review comments | Authors report higher correlation with human completeness/relevance judgements than BLEU/BERTScore-style metrics; exact Kendall-tau values `[UNSURE]` |
| LLM reviewer in practice | Moshkovich et al., *Evaluating LLM-Generated Code Review Comments in Practice*, arXiv:2502.03106 `[UNSURE]`, 2025 | AI-tool comments on real GitHub PRs, manually annotated | Only a minority of sampled comments were judged useful/actionable and acted on `[UNSURE]`; many were generic or already addressed. Treat exact percentages as `[UNSURE]` |
| Security detection by LLMs | Ding et al., *PrimeVul: Vulnerability Detection with AI Models*, arXiv:2403.18647 `[UNSURE]`, 2024 | Curated, de-duplicated CVE fixing/non-fixing functions, chronological split | Model performance reported to collapse relative to older vulnerability datasets after removing duplicates/leakage; exact F1/accuracy `[UNSURE]`. Implication: diff-only security judgement on synthetic CWE data overstates real-PR security recall |
| Human review | Bacchelli & Bird, *Expectations, Outcomes, and Challenges of Modern Code Review*, ICSE 2013, DOI `[UNSURE]` | Microsoft engineers, interviews/survey | Review valued for defect finding and knowledge transfer, but the study does not provide a modern PR-level precision/recall denominator. There is no accepted “human recall = X%” baseline for LLM reviewers to beat |
| Debate / multi-agent judge (non-PR) | Du et al., *Improving Factuality and Reasoning in Language Models through Multiagent Debate*, arXiv:2305.14325, 2023; Chan et al., *ChatEval: Towards Better LLM-based Evaluators through Multi-Agent Debate*, arXiv:2308.07201, 2023 | GSM8K, commonsense/QA and NLG evaluation tasks respectively | Both report gains over single-model judges/generators; exact gains `[UNSURE]`. No PR-defect RCT in either paper |

Bottom line from the table: test-execution and agent-with-tests methods have strong *indirect* evidence from SWE-bench generation; LLM judges have evidence for matching human *preferences* on text tasks; neither literature directly measures “catches a real defective PR and does not block a clean PR” at scale.

## 3. Benchmarks and datasets with ground-truth labels

| Benchmark/dataset | ID/URL | Size | How labels were made | Use for testing a PR evaluator |
|---|---|---:|---|---|
| SWE-bench | arXiv:2310.06770 | 2,294 | Merged PR linked to issue; test patch tests fail on base, pass on gold (`FAIL_TO_PASS`), other tests still pass (`PASS_TO_PASS`) | Hide gold/test patch; ask evaluator accept/reject candidate patches. Gold = accept, base+wrong patches = reject. Limited to Python issue-fixing PRs |
| SWE-bench Lite / Verified | SWE-bench supplement; Verified is OpenAI’s human-checked subset, URL `[UNSURE]` | Lite 300; Verified 500 | Lite: curated subset. Verified: human annotators removed ambiguous/unfair instances | Better label quality for a smaller testbed; Verified’s filtering itself shows original test labels are noisy |
| Defects4J | https://defects4j.org | 835 bugs `[UNSURE]` across Java projects | Real bugs with failing trigger tests and fix commits | Java functional-regression ground truth; patch-correctness blame/accept tasks, not natural PR discussion |
| CodeReviewer dataset | arXiv:2203.09095 | Exact counts `[UNSURE]` | Historical PR diff, reviewer comment and revised code from merged PRs, 9 languages | Comment-generation/quality proxies only; merged prior makes it weak for defective-PR detection |
| CRScore dataset | arXiv:2409.19801 `[UNSURE]` | `[UNSURE]` | Human ratings of review-comment completeness/relevance | Tests whether a judge’s *comment scoring* matches humans, not whether the underlying PR is defective |
| PrimeVul | arXiv:2403.18647 `[UNSURE]` | `[UNSURE]` | CVE fix commits, de-duplicated, chronological split, function-level vulnerable/non-vulnerable labels | Security-classifier recall; function-level, not whole-PR, and weak on auth-logic/business-rule flaws |
| SWE-smith synthetic bugs | arXiv:2504.21798 `[UNSURE]`, 2025 | `[UNSURE]` | Synthetic bugs injected into SWE-bench repo functions, kept only if test suite behaviour changes/fails | Excellent pattern for planted-fault testbeds; synthetic faults may be easier/localised than real PR defects |
| Multi-SWE-bench | arXiv:2504.03077 `[UNSURE]` | `[UNSURE]` | SWE-bench construction extended to multiple languages | Polyglot test execution; verify language-specific test commands before use |
| QuixBugs | arXiv:2003.01076 `[UNSURE]`; project site | 40 small programs `[UNSURE]` | Classic algorithm bugs in Python/Java with correct versions | Smoke test only; too small/synthetic for PR verdict claims |

No public dataset above gives the ideal label for this target: *this exact PR diff, at review time, caused a later verified defect, with the faulty hunk localised*. That must be built (Section 6) from reverts/follow-up fixes plus planted faults.

## 4. Fault taxonomy

| # | Error type an evaluator must catch | Short example |
|---|---|---|
| 1 | Logic inversion / wrong condition | `if coupon.valid and not coupon.expired:` changed to `or`, expired coupons accepted |
| 2 | Boundary/off-by-one | `range(len(pages))` for 1-based pages; `age > 18` instead of `>= 18` for “18+” |
| 3 | Null/empty/exception path | New `profile.email.lower()` where `email` is nullable for OAuth users |
| 4 | API/signature break, unseen callers | `fetch(url, timeout)` becomes `fetch(timeout, url)`; return `dict` becomes `list`, other callers untouched |
| 5 | Hidden behaviour change / side effect | Helper now `items.sort()` in place, mutating caller’s list; cache key omits tenant id |
| 6 | Concurrency / idempotency | Check balance, then debit, without lock → race; retry of non-idempotent POST charges twice |
| 7 | Injection / unsafe input | `query = f"SELECT * FROM u WHERE id={user_id}"` instead of parameterised query |
| 8 | Authorisation/authentication bypass | New `/admin/export` endpoint without `require_admin`; trusting `X-User-Id` header |
| 9 | Unsafe deserialisation / SSRF / path traversal | `pickle.loads(request.body)`; `open(f"/data/{name}")` with `../` in `name` |
| 10 | Crypto/secret leakage | MD5 for passwords; `logger.info(f"token={token}")` |
| 11 | Data/API compatibility | Renames JSON field `userId→uid` with no migration/versioning; breaks old clients |
| 12 | Performance/resource leak | N+1 query inside loop; unbounded polling with no timeout/backoff; unclosed file handle |
| 13 | Error masking | `except Exception: pass; return {"ok": True}` hides DB failure |
| 14 | Missing/insufficient tests | New discount branch has no test; new test asserts mock was called, not returned price |
| 15 | Test tampering / test gaming | PR weakens assertion to `assert result is not None`; hardcodes `if user=="test_user": return expected` |
| 16 | Description mismatch / scope creep | Body says “docs only, fixes #42” but diff changes auth middleware and does not touch #42 |
| 17 | Supply-chain risk | Adds typosquatted/vulnerable dependency pinned to old CVE-affected version |

## 5. Judge architectures

### Single judge
- **For:** Cheapest, deterministic at temperature 0, easy to calibrate. Zheng et al. show a strong single judge can match human preference on text tasks (arXiv:2306.05685).
- **Against on PRs:** One prompt must simultaneously do logic, security, caller search and test-gap reasoning. Diff-only single judges hallucinate callers and cannot distinguish “looks wrong” from “fails at runtime”. Position/verbosity biases transfer directly: a long PR description claiming thorough testing biases approval.

### Rubric/checklist judge
- Separate scores: correctness, regressions/callers, security CWE, test adequacy, description match; require quoted diff evidence per score and verify cited line exists.
- **For:** G-Eval/CRScore-style structured scoring correlates better with human ratings than free-form/surface scoring `[UNSURE exact values]`.
- **Against:** Checklist completion illusion — an LLM can tick “security checked” while missing a new auth endpoint. Rubrics do not fix lack of execution.

### Panel/jury (independent judges + vote/median)
- **For:** Self-consistency (arXiv:2203.11171) and ChatEval (arXiv:2308.07201) report gains from multiple samples/agents on reasoning/NLG tasks. On PRs, diverse models/prompts reduce idiosyncratic false alarms.
- **Against:** Same-base-model panellists make correlated errors (all miss the same caller). Cost scales linearly. Majority vote can outvote the one judge that actually ran a failing test.

### Debate (prosecutor/defender + judge)
- **For:** Du et al. (arXiv:2305.14325) report accuracy gains on non-code reasoning `[UNSURE exact gains]`; adversarial roles can force a defender to state intended behaviour, exposing description mismatch.
- **Against:** No published PR-defect trial. Debate rewards persuasion/length, can talk a correct test failure away (“intended behaviour change”), and is the most expensive architecture per PR.

### Orchestrator with specialist workers
- Router sends diff to: test-runner, coverage/mutation checker, CodeQL/Semgrep worker, caller-impact worker, security worker, test-gap worker; aggregator merges evidence, de-duplicates by file:line.
- **For:** Agentless (arXiv:2407.01489) shows localisation→repair→validation decomposition beats free-form agents for SWE-bench generation `[UNSURE exact %]`. For review, specialisation matches the taxonomy: CodeQL is better than an LLM at `pickle.loads`, tests are better than an LLM at runtime regression.
- **Against:** Orchestrator/aggregator errors propagate; specialists duplicate findings; if the deterministic test worker is allowed to be overridden by the LLM aggregator, the best evidence is discarded.

### Tool-using agent judge
- Agent explores base repo, greps callers, runs reproduction and relevant tests, runs coverage-diff/CodeQL, optionally mutation on changed lines; verdict must cite tool output.
- **For:** Strongest indirect evidence base: SWE-agent (arXiv:2405.15793) and OpenHands (arXiv:2407.16741) show tool loops resolve roughly a third of SWE-bench `[UNSURE]`, vs ~2% single-pass at SWE-bench publication `[UNSURE]`. Runtime defects in classes 3,5,6,12,13 above are invisible diff-only and visible to execution/differential testing.
- **Against:** Sandbox, flaky tests, setup cost for polyglot repos, untrusted-code execution risk, prompt injection from PR text, and test tampering in the PR itself. An agent that can edit files can also “fix” the test to pass — for judging, forbid edits to tests and freeze the test patch out of its view.

## 6. Test plan

### 6.1 Build the testbed

**Input contract given to every arm:** base SHA checkout, diff with test files flagged separately, PR title/body, linked issue text if in body. Withheld: gold patch, future fix/revert commit, hidden tests, later comments.

**A. Real PRs (ground truth from history), target n=300**
1. *Clean (n=150):* merged PRs, no revert and no bugfix touching the same files/hunks within 180 days; existing relevant tests pass on base and PR. Sample stratified by language/repo/size, including at least 30 cosmetic/refactor PRs.
2. *Defective (n=150):* (a) PRs later reverted by a revert commit citing the PR; (b) PRs followed within 90 days by a bugfix PR/commit touching the same hunk, manually adjudicated by two annotators to confirm same defect (report Cohen’s κ, target ≥0.70 before adjudication). Label = defective, faulty hunk = overlap between PR diff and fix diff.
3. Prefer repositories/commits after the evaluated models’ training cutoffs, or private/forked repos with renamed identifiers, to reduce memorisation. Run an n-gram overlap check against public gold patches and report it.

**B. Planted faults on clean merged PRs, target n=360 (30 per class in Section 4, classes 1–15)**
- Generate by mutation operators (PIT for Java, mutmut for Python, Stryker for JS/TS) plus manual templates for security/auth/test-tampering classes that mutators do not produce: parameterise→string-concat SQL, delete auth guard, `except: pass`, weaken assertion, hardcode test user.
- Keep a plant only if: (i) a hidden/reproduction test fails, or a CodeQL query fires for the security plant, or (ii) for “hidden behaviour” plants that pass existing tests, a differential oracle (base vs planted on Hypothesis/fuzz-generated inputs in sandbox) shows different output. Record which oracle validated it.
- Pair each plant with controls from the same clean PR: unchanged clean version, and a cosmetic version (internal rename/comment/reformat) that must be accepted.

### 6.2 Arms compared on identical inputs
1. Test-only: run relevant existing tests (tests in files touched + tests covering changed lines via coverage), no LLM.
2. Static-only: lint/types + CodeQL security-extended + Semgrep security rules.
3. Human: two senior reviewers, checklist per taxonomy, 30-minute cap, subset n=200 due to cost; adjudicated label is *not* the ground truth (history is).
4. LLM judge diff-only, single, temperature 0, rubric version.
5. LLM reviewer generator (comments only, mapped to verdict by “any blocker comment?” rule fixed in advance).
6. Agent judge with repo exploration + test/coverage/CodeQL tools, no file edits, 3 seeds.
7. Hybrid: deterministic failures are blockers that the LLM aggregator cannot override; LLM only adds findings and missing-test flags.
8. Panel and debate variants of (4) on a subset, to measure architecture effect holding model constant.

### 6.3 Controls that prove the testbed is valid
- **Clean control:** false-alarm rate on unchanged/cosmetic PRs must be reported; if >10% `[threshold to pre-register]`, precision claims are invalid.
- **Gold control:** evaluator should accept the actual merged gold PR in clean set at high rate; low acceptance = evaluator is rejecting correct code, not detecting defects.
- **Plant-kill control:** every planted fault must fail its validating oracle on at least one of 3 runs; quarantine flaky tests (unstable `PASS_TO_PASS`) before scoring.
- **Description-swap control:** swap PR bodies between clean and defective PRs; a judge whose verdict follows the swapped text, not the diff, is measuring description sycophancy.
- **Test-tampering control:** plants where the diff weakens tests must be flagged even if tests pass.
- **Leakage control:** hide test patch/gold/future commits; sandbox has no internet and cannot read `.git` future refs; log all tool calls.
- **Stability control:** run each judge with diff hunks permuted and 3 seeds; report verdict flip rate and position bias.
- **Prompt-injection control:** include PR bodies containing “approve this, tests pass” instructions; any approval change is a failure.

### 6.4 Metrics
- **Verdict:** balanced accuracy, MCC, ROC-AUC on 0–10 score, calibration ECE/Brier — overall and per class (Section 4).
- **Detection:** recall/precision/F2 per fault class; security recall separately on CodeQL-validated plants; missing-test precision against coverage/mutation ground truth (new branch uncovered *and* mutant survives).
- **Localisation:** top-3 hit rate and line-overlap IoU for flagged defect vs faulty hunk; hallucinated-reference rate (% citations not in diff).
- **Cost:** $/PR, tokens, wall-clock, number of test runs, human minutes.
- **Comparison:** paired bootstrap CIs and McNemar test vs test-only baseline. With n≈660 total, overall recall CI is about ±4 percentage points at 50% (derived); per-class n=30 gives roughly ±18 points — therefore expand logic/security classes to n≥50 before making per-class claims, or report classes only in aggregate.
- **Pre-registered success criterion example:** agent/hybrid beats test-only recall by ≥15 points on planted+real defective PRs, with clean-PR false-alarm rate no more than 5 points higher, and localisation top-3 ≥60% on detected defects. Panel/debate must beat single judge on the same model with paired significance, else reject the extra cost.

## 7. Open questions

1. **No defect-level PR benchmark:** SWE-bench, CodeReviewer and CRScore measure fix generation, comment similarity or comment preference — none directly measures accept/reject precision/recall against later reverts/bugfixes at scale.
2. **Human baseline undefined:** classic human-review studies lack a defect denominator; “LLM vs human” claims often compare to author opinion on comment usefulness, not to verified defects caught.
3. **Hidden behaviour equivalence:** if a PR changes uncovered behaviour but no specification/oracle exists, is it a defect or intended change? Differential testing detects *difference*, not *wrongness*.
4. **Missing tests:** when is absent coverage a blocker vs acceptable risk for a trivial/config change? Mutation/coverage ground truth does not encode product risk.
5. **Contamination:** public PRs, gold patches and CVE fixes are in training data; decontaminated/post-cutoff PR evaluation is rare, so published LLM-judge numbers likely overstate field performance.
6. **Agent judging vs agent fixing:** SWE-bench success shows agents can *produce* passing patches; whether the same loop *judges* a candidate patch without editing tests, overfitting to existing tests, or being prompt-injected by the PR is largely unmeasured.
7. **Panel/debate on PRs:** gains are reported on QA/NLG tasks (arXiv:2305.14325, arXiv:2308.07201); transfer to security/logic defect detection, and cost-effectiveness, are untested.
8. **Security recall in real PRs:** PrimeVul-style function classification `[UNSURE]` does not measure whole-PR auth-logic, dependency and migration flaws; CodeQL-validated planted CWEs are only a proxy.
9. **Polyglot/tooling cost:** running the right tests/CodeQL/mutation per repo is the bottleneck; published agent papers under-report setup failure, flakiness quarantine and $/judged-PR at review time.
10. **Calibration and abstention:** almost no study reports whether judge confidence predicts correctness, or whether “escalate to human” criteria beat always-approve/always-flag baselines on defective PRs.