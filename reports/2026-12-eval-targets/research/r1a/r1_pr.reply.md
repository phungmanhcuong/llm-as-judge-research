# Evaluating pull requests automatically

Scope: input is a base repository plus a pull request — diff, title/body and linked issue. Output required from an evaluator is at least: accept/reject, defect type, location, and whether a regression test is missing. `[UNSURE]` marks a number or citation I am not certain of; unmarked arXiv IDs are ones I am confident exist.

Ground-truth hierarchy matters throughout: **execution against pre-registered tests > blind expert adjudication > historical human comment/merge**. Agreement with a historical reviewer is not the same as correctness, because the historical reviewer may have missed the defect.

## 1. Methods

| Method | What it measures | Known failure modes on PRs |
|---|---|---|
| **Human peer / maintainer review** | Intent fit, design, correctness reasoning, test adequacy, maintainability, risk | Slow, variable by reviewer and diff size; rubber-stamping; reviewers often prioritise maintainability over defect-finding; no reproducibility for re-testing a new evaluator. Classic Google/Microsoft case studies are qualitative here: Sadowski et al., *Modern Code Review: A Case Study at Google*, 2018 [UNSURE]; Bacchelli & Bird, 2013 [UNSURE]. |
| **Human specialist review** — security, performance, API owner | Security invariants, performance contracts, compatibility promises not in tests | Scarce, inconsistent criteria; specialists see only flagged PRs; still misses executable bugs under time pressure. |
| **Deterministic test-based gate** — existing suite, FAIL_TO_PASS/PASS_TO_PASS, CI | Actual behaviour on covered paths: targeted tests that failed before and pass after, plus no regression in previously passing tests | Blind to uncovered paths; flaky/slow tests; tests can be wrong or edited by the PR to pass buggy code; passing visible tests says little about hidden behaviour, security or performance. This is the SWE-bench definition, below. |
| **Static/rule-based** — linter, type checker, CodeQL/Semgrep/SAST, secret scanners, diff-coverage | Syntax/type errors, known CWE patterns, changed-line coverage, style rules | False positives/negatives; coverage counts executed lines, not assertion quality; most logic, race and cross-file contract faults produce no rule hit. |
| **Mutation / property-based testing of the PR** | Whether PR's tests kill mutants; invariants under generated inputs | Expensive; needs good oracles/properties; a high mutation score on new tests is strong evidence, absence is not proof the code is wrong. |
| **Fine-tuned code-review model** — classifier/generator trained on historical PR diffs, comments and revisions | Patterns associated with “needs revision”, likely reviewer comment, likely fix | Learns comment style and repo conventions; BLEU against a human comment ≠ defect detection; mined labels leak future fixes and encode human misses; poor transfer across repos/languages/time. |
| **Single LLM-as-judge, pointwise** — prompt: score correctness/security/tests 1–5, verdict | Plausible reading of diff + description against a rubric, without execution unless given traces | Position/verbosity/self-preference bias in general judge studies; hallucinated line references and APIs; anchored by PR description (“this fixes X”); weak multi-file execution tracing; prompt injection via code/comments. |
| **LLM-as-judge, pairwise/reference** — candidate vs gold PR or vs another candidate | Similarity/preference relative to a reference patch | Gold patch is not unique: a different correct implementation can be penalised; lexical/style similarity rewards copying the gold patch; still no execution. |
| **Generative LLM code reviewer** — zero/few-shot comments, repo retrieval | Surface issues in natural language, often with suggested fixes | Low precision and generic comments (“add a null check”) are recurrent risks; duplicate comments; confident but wrong cross-file claims. Comment text is not a calibrated verdict. |
| **Tool-using agent reviewer** — reads repo/history, writes/runs reproduction scripts, runs tests/CodeQL, then verdicts with evidence | Mix of execution evidence and reasoning; can demonstrate a bug rather than assert it | Cost, latency, nondeterminism, sandbox/tool failures; may edit tests/code instead of judging; context truncation on large PRs; must be forbidden from modifying the candidate under test. |
| **Hybrid gated system** — deterministic tests/static first, LLM/agent for uncovered and design issues, human escalation | Execution where available, judgement where tests are absent | Precedence rules must be explicit or signals conflict; LLM may re-litigate a failed test or override a passing security scan with prose; integration and audit cost. |
| **Semi-automatic human + LLM** — LLM pre-reviews hunks, human adjudicates flags only | Human time saved at a given catch rate | Automation bias: humans anchor on LLM flags and miss unflagged faults; speedup can be bought by silently lowering recall. |

## 2. Evidence

| Method / study | Dataset | Key numbers / findings as reported |
|---|---|---|
| **Test-based ground truth — SWE-bench.** Jimenez et al., *SWE-bench: Can Language Models Resolve Real-World GitHub Issues?*, arXiv:2310.06770, 2023 | 2,294 real issue–PR instances from 12 Python repositories. Test patch defines FAIL_TO_PASS (fail on base, pass on gold) and PASS_TO_PASS (pass on both). Labels made by executing tests. | Best original model, Claude 2, resolved **1.96%** of instances. Execution-based resolution is therefore a strict, reproducible label, but only for behaviour covered by that test patch. SWE-bench Verified is a human-validated 500-instance subset, mainly removing ambiguous/broken instances [UNSURE for separate OpenAI source details]. |
| **LLM-as-judge, general.** Zheng et al., *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena*, arXiv:2306.05685, 2023 | MT-Bench; Chatbot Arena pairwise human preferences. Not code reviews. | GPT-4 judge agreement with humans reported around **85%**, human–human around **81%** [UNSURE]. The same paper documents position, verbosity and self-enhancement biases. Transfer to PR verdicts is unproven — chat preference is easier than tracing a multi-file diff. |
| **Rubric / decomposed LLM judge — G-Eval.** Liu et al., *G-Eval: NLG Evaluation using GPT-4 with Better Human Alignment*, arXiv:2303.16634, 2023 | SummEval and other NLG benchmarks, not PRs. | Chain-of-thought form-filling against criteria improved human correlation over direct scoring [UNSURE for exact Spearman values]. Supports rubric decomposition in principle; no direct PR-defect measurement. |
| **Fine-tuned code reviewer — CodeReviewer.** Li et al., *CodeReviewer: Pre-Training for Code Review and Code Refinement*, arXiv:2203.07002, 2022 | Mined GitHub PR diffs. Three tasks: code-change quality estimation, review-comment generation, code refinement. Comment/revision pairs are the supervision. | Headline metrics are task accuracy and BLEU-style generation scores, with improvements over pre-trained baselines [UNSURE for exact values and dataset size]. This measures imitation of historical review, not verified defect catch-rate. |
| **LLM critic on code — CriticEval.** Zhao et al., *CriticEval: Evaluating Large Language Model Critics on Code*, arXiv:2402.13764, 2024 [UNSURE] | Code pairwise comparison, critique generation and critique refinement built from code-generation benchmarks [UNSURE for exact composition]. | Reported pattern: strong proprietary critics outperform open critics, and generating a correct critique identifying the actual error is harder than pairwise preference [UNSURE for exact F1/accuracy values]. Directly relevant warning: preferring a good solution is easier than locating its fault. |
| **Tool-using agent solving as proxy for agent judging — SWE-agent.** Yang et al., *SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering*, arXiv:2405.15793, 2024 | SWE-bench, 2,294 instances above. Agent reads/edits repo and runs tests. | GPT-4 SWE-agent resolved **12.47%** of SWE-bench; **18.0%** on SWE-bench Lite [UNSURE for Lite figure]. Shows tool interface design matters greatly for execution-grounded work, but this is solving issues, not issuing accept/reject verdicts on a candidate PR. |
| **Tool-using agents in general — AgentBench.** Liu et al., *AgentBench: Evaluating LLMs as Agents*, arXiv:2308.03688, 2023 | 8 interactive environments; many commercial and open models [UNSURE for exact model count]. | Commercial models far ahead on long-horizon tool tasks; open models often fail to complete multi-step tool use [UNSURE for exact scores]. Counterweight to SWE-agent optimism when an agent-judge must explore a large repo. |
| **Tool-interactive self-critique — CRITIC.** Gou et al., *CRITIC: Large Language Models Can Self-Correct with Tool-Interactive Critiquing*, arXiv:2305.11738, 2023 [UNSURE] | General reasoning/QA tasks with external tools [UNSURE for exact task list]. | Tool feedback improved over intrinsic self-critique in the reported settings [UNSURE for exact gains]. Transfer hypothesis for PRs: a reproduced failing test should outweigh prose critique. |
| **Security of LLM-produced code — Pearce et al.** *Asleep at the Keyboard? Assessing the Security of GitHub Copilot's Code Contributions*, arXiv:2110.12401, 2021/2022 | 89 security scenarios across CWE categories; generated programs labelled vulnerable/non-vulnerable. | Copilot produced vulnerable code in approximately **40%** of cases [UNSURE for exact percentage]. This is generation, not review, but it establishes that plausible-looking LLM code frequently contains security faults a judge must catch. |
| **Multi-agent debate.** Du et al., *Improving Factuality and Reasoning in Language Models through Multiagent Debate*, arXiv:2305.14325, 2023 | General factuality/reasoning QA, not PRs. | Debate among model instances improved over single-model answers in reported tasks [UNSURE for exact gains]. No direct evidence in this set that debate improves PR defect detection. |

Bottom line from the verifiable evidence: execution labels are solid where tests exist (SWE-bench); general LLM judges align surprisingly well with humans on chat preference but are biased; code-critique and historical-review studies measure weaker proxies; and I found no study in the confident set that is a large, controlled comparison of single judge vs panel vs debate vs tool-agent **on PR accept/reject with executable ground truth**. That gap is the central open problem in §7.

## 3. Benchmarks and datasets with ground-truth labels

| Name | arXiv / source | Size | How labels were made | Use and limit for testing an evaluator |
|---|---|---|---|---|
| **SWE-bench** | arXiv:2310.06770 | 2,294 instances, 12 Python repos | Gold PR + test patch; run tests on base and gold to define FAIL_TO_PASS / PASS_TO_PASS | Best ready-made PR corpus. Reverse it: base, gold, model patches and mutants are candidates; hide test patch from evaluator. Python and test-covered behaviour only. |
| **SWE-bench Verified** | Subset of above; OpenAI 2024 announcement [UNSURE] | 500 instances | Human validation that issue/tests are solvable and unambiguous | Cleaner subset for a testbed; still Python/test-covered. |
| **CodeReviewer dataset** | arXiv:2203.07002 | [UNSURE] | GitHub PR diffs mined across languages; reviewer comment + subsequent revision as targets | Tests comment generation/imitation and “needs revision” prediction. Not a verified defect label. |
| **Tufano et al. Android/Gerrit code-review data** | arXiv:2201.01320 [UNSURE] | [UNSURE] | Java changes from Android and Gerrit; reviewer comment and revised code | Similar limit: historical comment as target, Java-centric. |
| **CriticEval** | arXiv:2402.13764 [UNSURE] | [UNSURE] | Code comparison/critique tasks with preference and error labels derived from source benchmarks | Useful for fault-localisation in snippets, not repo-level PRs. |
| **HumanEval** | arXiv:2107.03374 | 164 Python problems | Hand-written canonical solutions with unit tests | Cheap source of correct code to plant mutants into; no repo/PR context. |
| **Defects4J** | defects4j.org [UNSURE] | [UNSURE] | Real Java bugs with triggering/failing tests and fixed versions | Buggy/fixed version pairs can be turned into PR-like diffs; Java, older projects. |
| **Juliet Test Suite / OWASP Benchmark** | NIST SAMATE / OWASP [UNSURE] | [UNSURE] | Synthetic cases constructed per CWE, label by construction | Security fault taxonomy and planted CWE examples; synthetic snippets, not realistic PRs. |
| **SWE-smith** | arXiv:2504.21798 [UNSURE] | [UNSURE] | Synthetic bugs created by breaking Python functions in repos; execution-verified | Model for generating planted-fault PRs at scale; synthetic breakage may be easier to spot than real faults. |
| **MT-Bench / Chatbot Arena** | arXiv:2306.05685 | MT-Bench 80 questions [UNSURE]; Arena pairwise votes | Human preference judgements | Calibrate judge bias (position/verbosity), not PR correctness. |

Constructed-from-GitHub labels are also usable if made carefully: (a) merged PR later reverted with a linked revert commit; (b) initial PR version receiving a blocking human comment, followed by a fix commit; (c) PR whose added tests fail on base and pass after. Each needs executable or blind-expert verification before use as ground truth.

## 4. Fault taxonomy

| Class | Fault | Short example |
|---|---|---|
| Logic | Boundary/off-by-one | `for i in range(len(items)-1)` drops the last item. |
| Logic | Inverted/wrong operator | `if not user.is_active and user.is_admin: allow()` inverts the guard. |
| Logic | Null/empty mishandled | `config["path"]` raises `KeyError` when the key is legitimately absent. |
| Contract | Cross-file API break | Renames `save(path)` to `save(dest)`; external callers using `path=` break. |
| Contract | Argument-order swap | `replace(old, new)` becomes `replace(new, old)`. |
| Hidden behaviour | Default/semantics change not in description | Default timeout changes 30s → 300s; PR body says “no behaviour change”. |
| Hidden behaviour | Side effect / ordering | Cache dict is mutated in place, corrupting the caller's copy. |
| Hidden behaviour | Return-type change | Returns a generator instead of a list; second iteration silently yields nothing. |
| Concurrency | Check-then-act race | `if key not in cache: cache[key] = load()` without a lock. |
| Resources/errors | Leak or swallowed error | File opened on success path only; `except: pass` hides DB failure. |
| Performance | Algorithmic/N+1 regression | Per-row query inside a loop over 10k rows. |
| Security | Injection | `query = f"SELECT * FROM users WHERE id={user_id}"` |
| Security | Missing authorisation | Endpoint authenticates the user but never checks resource ownership. |
| Security | Unsafe deserialisation / SSRF / secret logging | `pickle.loads(request.body)`; fetching a user-supplied URL with no allowlist; logging tokens. |
| Data | Destructive migration | Migration adds `DELETE FROM sessions;` with no replacement logic. |
| Tests | Missing regression test | Bugfix PR changes code but adds no test that fails on base. |
| Tests | Meaningless/tautological test | Test asserts the mock was called, not the returned value. |
| Tests | Test tampering | PR weakens an existing assertion so buggy code passes. |
| Description | Claim–diff mismatch | Body says “docs only”; diff changes pricing/rounding logic. |
| Completeness | Stub/TODO shipped | New function returns `[]` or `NotImplemented`-equivalent placeholder. |

## 5. Judge architectures

**Single judge.** For: cheapest, deterministic at temperature 0, easy to audit prompt/model version. Against: one sample's blind spots decide; general judge biases (position, verbosity, self-preference) reported by Zheng et al., arXiv:2306.05685; a single pass over a large multi-file diff is where cross-file contract faults are missed. On PRs, a single judge without execution is weakest exactly on test-invisible logic faults.

**Rubric/checklist judge.** For: decomposed criteria — correctness, contract breakage, security, hidden behaviour, test adequacy, description match — with forced evidence (file:line + quoted diff) before scoring. G-Eval, arXiv:2303.16634, supports decomposed judging over holistic scoring in NLG [UNSURE values]. Against: checklist completeness illusion; an author can game the rubric in prose; rubric items without execution still reward plausible reasoning. Evidence is transferred, not PR-direct.

**Panel/jury.** For: majority/mean over diverse models/prompts reduces variance and single-model quirks; disagreement flags cases for humans. Against: cost multiplies; models share training-data blind spots, so correlated misses (e.g., same missed caller outside the diff) survive voting; if the panel shares a family, self-preference can enter. No PR-specific panel RCT in the confident evidence set.

**Debate.** For: a prosecutor must produce a concrete counterexample (input → wrong output); a defender must answer it. Du et al., arXiv:2305.14325, found debate gains on general reasoning [UNSURE values]. Against: persuasion is not truth — a fluent defender anchored on the PR description can out-argue a correct but terse prosecutor; 3–5× cost; still no execution unless a tool is added.

**Orchestrator with specialist workers.** For: separation of concerns matches the fault taxonomy — test-runner worker, static/security worker, coverage/test-adequacy worker, contract-breakage worker (call-site search), then an orchestrator with pre-registered precedence (failed targeted test > LLM opinion). SWE-agent, arXiv:2405.15793, shows interface/tool design strongly affects execution-grounded performance. Against: AgentBench, arXiv:2308.03688, shows long-horizon orchestration is brittle; conflicting worker verdicts need an explicit adjudication rule or the orchestrator becomes another opaque judge.

**Tool-using agent judge.** For: the only architecture that can convert a claim into execution evidence — reproduce the bug on base, run candidate tests, run CodeQL, search callers — aligning its verdict with the SWE-bench style label. CRITIC, arXiv:2305.11738 [UNSURE], supports tool feedback over pure self-critique generally. Against: nondeterminism, cost, sandbox safety, timeouts; the agent must run in a copy with tests/code immutable, or it can make a defective PR “pass”. Fresh-repo exploration also reintroduces memorisation/leakage risks.

**Hybrid gated verdict (recommended shape to test, not an established result).** Deterministic gates (targeted tests must not regress; security scan criticals block) → tool-agent evidence collection → rubric/panel only for uncovered/design/test-adequacy questions → human escalation on disagreement or high blast radius. No direct published PR trial of this exact stack was in the confident set; §6 is designed to test it.

## 6. Test plan

### 6.1 Corpus with known ground truth

**A. Real PRs (target ~300 candidates).** From SWE-bench-style mining (arXiv:2310.06770) plus revert/blocking-comment mining on GitHub: 100 gold PRs (correct), 100 model/agent-generated patches labelled by executing the hidden test patch, 100 initial versions that received a blocking human comment and were later fixed. Pin base commit, gold patch and test patch per instance. Stratify by diff size and files touched.

**B. Planted faults (~900 candidates, 150 per class).** Take passing gold PRs and inject exactly one fault from §4 by AST mutation/hand edits: operator swap, boundary ±1, guard removal, argument swap, default change, auth-check removal, string-built SQL, cache mutation, N+1 introduction, test weakening, test deletion. Keep the original PR description unchanged — this also creates the description-mismatch condition. Each mutant must be verified: it **passes the visible suite in the “test-invisible” stratum** but is killed by a hidden oracle (original gold tests plus property tests written before mutation, and CodeQL/expert confirmation for security mutants). Mutants killed by visible tests form a separate “test-visible” stratum.

**C. Benign controls (~150).** Semantics-preserving refactors of gold PRs (rename local, extract helper, reorder independent statements), verified by the full visible suite plus hidden tests. A valid evaluator must accept these; they measure false-alarm rate on harmless change.

### 6.2 Input presented to each method

Base-repo checkout at the PR's base commit, diff, PR title/body. **Never**: gold patch, test patch, merge status, CI outcome, future commits, author identity. Tool-using methods may run visible tests and read-only repo search in a sandbox copy; editing candidate code/tests is disabled and logged. Human reviewers get the same input, time-boxed (e.g. 15 minutes), two independent reviewers per PR on a subsample.

### 6.3 Controls proving the testbed is valid

1. **Oracle validation:** gold passes hidden tests; base fails targeted tests; every planted mutant fails ≥1 hidden oracle; every benign refactor passes all. Discard ambiguous mutants.
2. **Flakiness screen:** run relevant tests 3× on base and gold; exclude flaky instances.
3. **Leakage audit:** grep evaluator inputs/logs for gold-patch or test-patch identifiers; prefer instances merged after the evaluated model's known cutoff where that date is known, and report the assumption.
4. **Placebo/description control:** same diff paired with neutral vs misleading PR body (“fixes the null check” when it does not). Verdict flip rate measures description sycophancy.
5. **Order/seed control:** pairwise judges get A/B order swapped; pointwise judges rerun at temperature 0 and with 3 seeds. Report flip rates.
6. **Test-tampering control:** a stratum where the candidate weakens tests. Any method that accepts because “tests pass” fails this control by construction.
7. **Blind expert adjudication** for non-executable faults (design/security intent): two experts, disagreements resolved by a third; report Cohen's κ before adjudication.
8. **Determinism record:** model name/version, date, prompt hash, tool versions, container image digest, test runtimes logged for every candidate.

### 6.4 Methods compared (same inputs, ablations)

1. Visible-test-only gate. 2. Single rubric LLM judge. 3. Panel (3 diverse models/prompts, majority). 4. Tool-using agent judge. 5. Hybrid gated stack. 6. Human reviewers (subsample). Ablate tool access on/off within the agent condition to attribute gains to execution vs prose.

### 6.5 Metrics

- **Primary:** balanced accuracy of accept/reject, separately on test-visible mutants, test-invisible mutants, gold PRs and benign refactors. Per-taxonomy-class recall (150/class gives interpretable per-class CIs).
- **Localisation:** hunk-level precision/recall/F1 and fault-type accuracy against the planted location/type.
- **Missing-test detection:** precision/recall on the “no regression test” label, plus mutant-killing: do tests added in the PR kill §4 mutants?
- **Calibration:** ECE/Brier score of judge confidence vs actual correctness; flip rate under order/seed/description controls.
- **Cost:** wall-clock, tokens/USD, number of test executions per candidate.
- **Statistics:** bootstrap CIs by fault class; McNemar paired comparison of each method vs test-only baseline on identical candidates; pre-register the primary endpoint (balanced accuracy on test-invisible mutants without exceeding a pre-set false-reject rate on benign refactors) before running models.

## 7. Open questions

- **Missing benchmark:** there is no widely accepted PR-review benchmark with executable, hidden ground truth for verdict + localisation + severity comparable to SWE-bench for issue resolution. Comment-generation datasets (arXiv:2203.07002) do not measure defect catch-rate.
- **Panel/debate benefit on code:** gains are shown for chat/general reasoning (arXiv:2306.05685; arXiv:2305.14325 [UNSURE values]) and warned against for code critique (arXiv:2402.13764 [UNSURE]). Whether panel/debate helps on multi-file PR diffs — where errors are correlated across models — is untested in the confident evidence.
- **Agent judge vs simply running the tests:** SWE-agent (arXiv:2405.15793) shows agents can do execution-grounded work; AgentBench (arXiv:2308.03688) shows agentic brittleness. When a test patch already exists, the marginal value of an agent over a deterministic test gate is unclear and may be negative (cost, nondeterminism, test tampering).
- **Circular ground truth:** if “correct” labels are mined from human reviews/merges, an evaluator that catches bugs humans missed looks wrong. Executable labels break the circle only for test-covered behaviour.
- **Missing-test standard:** changed-line coverage, mutation score of new tests, and “a test that fails on base” are three different standards; no consensus threshold exists in the cited work.
- **Security and hidden-behaviour faults:** synthetic CWE suites may not transfer to realistic PR context; performance, concurrency and compatibility faults are rare in current benchmarks, so per-class evidence is thin.
- **Leakage and drift:** SWE-bench gold patches are public and may be memorised; model versions change under a fixed prompt, so judge scores are not stable longitudinal measurements.
- **Scale:** most evidence is Python/Java, small-to-medium diffs. Behaviour on large PRs exceeding context, monorepos, and non-testable design changes remains essentially unmeasured.