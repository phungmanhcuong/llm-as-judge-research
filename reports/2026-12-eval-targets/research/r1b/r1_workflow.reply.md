# Evaluating multi-step agent workflows: outcome, process, and fault localisation

Scope: a trajectory is the plan, tool calls and returns, intermediate artifacts, and final answer/state. Outcome correctness is not process correctness: a lucky final answer can hide a skipped check, a fabricated tool result, or a silently wrong intermediate value that happened not to change the final answer on this instance.

Numbers below are reproduced as reported; anything I am not confident of is marked **[UNSURE]**.

## 1. Methods

| Method | What it measures | Known failure modes |
|---|---|---|
| **Outcome / execution test**: unit tests, exact-match answer, DB/state diff, programmatic checker in the environment | Only whether the final artifact/state satisfies a verifiable spec. E.g. SWE-bench FAIL_TO_PASS/PASS_TO_PASS tests (arXiv:2310.06770); τ-bench DB-state match (arXiv:2406.12045); WebArena/OSWorld state checkers (arXiv:2307.13854, arXiv:2404.07972) | Blind to right-answer-wrong-reason, skipped checks, fabricated intermediate output, collateral damage outside the checker, inefficient or forbidden process. Brittle if spec is underspecified or checker is incomplete. |
| **Deterministic/rule trajectory checker**: schema validation, required-tool-before-action ordering, argument checks, forbidden tools, replay tool calls in a sandbox, compare intermediate values to recomputation | Pre-specified process predicates and intermediate values, exactly and reproducibly | Only catches faults someone encoded. Brittle to equivalent valid plans (different order of independent calls, different tool that achieves same state). Needs a replayable environment. |
| **Human annotation**: expert rates whole trajectory, or labels each step correct/incorrect (PRM800K style, arXiv:2305.20050) | Process and outcome as judged by a person; can create gold step labels | Expensive, slow, inconsistent on long trajectories; annotator fatigue; disagreement when multiple plans are valid. Human-human agreement is the ceiling most judge studies compare against (arXiv:2306.05685). |
| **Single LLM-as-judge**: pointwise score (1–5/1–10) or pairwise verdict from one prompted model, optionally with rubric/reasoning (arXiv:2306.05685, arXiv:2303.16634) | Proxy for human rating of final answer quality/process quality | Position bias, verbosity bias, self-preference/self-recognition bias (arXiv:2305.17926, arXiv:2404.13076, arXiv:2410.02736). Cannot verify tool returns it has not recomputed; tends to trust a coherent narration of intermediate results. Unstable across model versions; long traces dilute attention. |
| **Rubric/checklist decomposed judge**: judge scores atomic criteria one by one, trained or prompted (Prometheus, arXiv:2310.08491; G-Eval with chain-of-thought scoring, arXiv:2303.16634) | Decomposed dimensions (correctness, completeness, required checks) rather than one holistic score | Better auditability, but criteria can be gamed independently; a checklist can pass every item while missing cross-step propagation of an error. Evidence is mostly single-turn text, not tool trajectories. |
| **Panel/jury**: several diverse judges, averaged vote, no debate (PoLL, arXiv:2404.18796) | Same as single judge, with variance/bias reduction by aggregation | Cost multiplies; judges from same model families share blind spots and self-preference. Aggregation hides *which* step is wrong unless judges are forced to localise. |
| **Debate judge**: multiple judge-agents argue, then verdict (ChatEval, arXiv:2308.04210) | Contested verdict after critique | Debate can improve scrutiny but also conformity/sycophancy: agents converge on a shared wrong reading of a fabricated tool output. Evidence is mixed (see §5). |
| **Agent-as-judge / tool-using judge**: an orchestrator agent decomposes requirements, specialist workers inspect files, re-run tests, query DBs, replay tools, then aggregate (arXiv:2501.14692 **[UNSURE]**) | Process *and* outcome, with evidence gathered by tools rather than taken from the trace's narration | The judge is itself an agent: it can fabricate tool output, mutate state, loop, and be non-deterministic. Expensive. Needs read-only/sandboxed tools and citation checking against the trace. |
| **Trained process/step scorer (PRM)**: classifier/reward model trained on step labels, scores each step (arXiv:2305.20050, arXiv:2312.15404) | Per-step probability of correctness; first-error localisation | Trained mostly on maths reasoning; ProcessBench (arXiv:2412.18910 **[UNSURE]**) shows poor transfer to first-error detection. No explanation, calibration drift off-domain. |
| **Hybrid cascade**: deterministic gates first, LLM/agent judge only for uncovered criteria, human adjudication on disagreement/low confidence/sample audit | Outcome where checkable, judgement where not, human where contested | Thresholds and routing are usually tuned ad hoc; if the judge is used to select training data, its biases are amplified (reward hacking). Must report coverage-vs-risk, not just accuracy on the-routed subset. |

Key distinction: only outcome tests, deterministic replay, tool-using judges, and step-trained scorers can in principle *verify* an intermediate claim. A text-only judge can only *assess plausibility* of the narration — which is exactly what fabricated tool output exploits.

## 2. Evidence

Most LLM-judge-vs-human evidence is on single-turn answers, summaries, or maths steps, **not** long tool trajectories. Direct trajectory evidence is thin: DevAI (in arXiv:2501.14692 **[UNSURE]**), ProcessBench (arXiv:2412.18910 **[UNSURE]**), and PRM800K (arXiv:2305.20050).

**Single LLM judge vs humans**
- Zheng et al. 2023, "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena", arXiv:2306.05685. Datasets: MT-Bench (80 multi-turn questions **[UNSURE]**) human ratings; Chatbot Arena pairwise battles (~30,000 **[UNSURE]**). Key numbers: GPT-4 judge–human agreement ~85% **[UNSURE]** vs human–human ~81% **[UNSURE]**; documented position bias (swapping order flips verdicts), verbosity bias, and self-enhancement bias.
- Wang et al. 2023, "Large Language Models are not Fair Evaluators", arXiv:2305.17926. Dataset: MT-Bench-style pairwise evaluation with order swaps. Key finding: systematic position bias in GPT-4-class judges, concentrated when responses are close in quality; exact flip rates **[UNSURE]**.
- Panickssery et al. 2024, "LLM Evaluators Recognize and Favor Their Own Generations", arXiv:2404.13076. Datasets: controlled pairwise evaluation experiments. Key finding: evaluators recognise their own generations above chance and prefer them; self-recognition predicts favouritism. Exact effect sizes **[UNSURE]**.
- Ye et al. 2024, "Justice or Prejudice? Quantifying Biases in LLM-as-a-Judge", arXiv:2410.02736 **[UNSURE]**. Datasets: MT-Bench and bias probes (position, verbosity, authority, bandwagon, etc.). Key finding: all tested judges show multiple biases; a calibration/mitigation framework (CALM) improves agreement, magnitude **[UNSURE]**.

**Rubric / decomposed scoring**
- Liu et al. 2023, "G-Eval: NLG Evaluation using GPT-4 with Better Human Alignment", arXiv:2303.16634. Datasets: SummEval, Topical-Chat (human ratings of generated text). Key number: GPT-4 G-Eval Spearman ~0.514 on SummEval **[UNSURE]**, above prior automatic metrics. Not a trajectory study.
- Kim et al. 2023, "Prometheus: Inducing Fine-grained Evaluation Capability in Language Models", arXiv:2310.08491. Datasets: human-rated Feedback Collection; FLASK test set **[UNSURE]**. Key number: Prometheus-13B Spearman correlation ~0.897 with GPT-4 judge **[UNSURE]**, reported above GPT-3.5-as-judge. Shows a trained rubric judge can mimic GPT-4 judging — not that either verifies tool steps.

**Panel and debate**
- Chan et al. 2023, "ChatEval: Towards Better LLM-based Evaluators through Multi-Agent Debate", arXiv:2308.04210. Datasets: MT-Bench and AlpacaFarm human judgments **[UNSURE]**. Key finding: multi-agent debate evaluators report higher correlation with humans than a single GPT-4 judge; exact correlations **[UNSURE]**.
- Verga et al. 2024, "Replacing Judges with Juries: Evaluating LLM Generations with a Panel of Diverse Models", arXiv:2404.18796. Datasets: Arena-style and benchmark human preferences **[UNSURE]**. Key finding: PoLL — a panel of smaller diverse models, averaged — matches or beats a single large judge at roughly 1/7 the cost **[UNSURE]**.

**Process/step supervision and step localisation**
- Lightman et al. 2023, "Let's Verify Step by Step", arXiv:2305.20050. Dataset: PRM800K, ~800k human step labels on MATH solutions **[UNSURE]**. Key number: process-supervised model reached 78.2% on the MATH test set **[UNSURE]**, above an outcome-supervised baseline **[UNSURE]**. Process labels help *train a solver/PRM* on maths; they do not show an LLM judge can localise faults in tool traces.
- Wang et al. 2023, "Math-Shepherd: Verify and Reinforce LLMs Step-by-step without Human Annotations", arXiv:2312.15404 **[UNSURE]**. Dataset: MATH/GSM8K with Monte-Carlo-derived step labels (no humans). Key finding: a 7B process scorer trained on synthetic step labels improves step-guided selection; exact accuracies **[UNSURE]**.
- Zheng et al. 2024, "ProcessBench: Identifying Process Errors in Mathematical Reasoning", arXiv:2412.18910 **[UNSURE]**. Dataset: ~3,400 **[UNSURE]** cases (GSM8K/MATH/OlympiadBench-style) with human-labelled first erroneous step. Key finding: both PRMs and LLM-as-judge prompting perform poorly at first-error localisation, best F1 reportedly below 0.6 **[UNSURE]** — the closest published warning that step localisation is much harder than final-answer scoring.

**Agent-as-judge and tool-using verification**
- Zhuge et al. 2025 **[UNSURE]**, "Agent-as-a-Judge: Evaluate Agents with Agents", arXiv:2501.14692 **[UNSURE]**. Dataset: DevAI, 55 real development tasks decomposed into 365 subtasks **[UNSURE]**, each with requirements. Design: judge orchestrator assigns specialist judge-agents that inspect artifacts/use tools. Key finding: agent-as-judge aligns more closely with human evaluation than a single LLM judge on DevAI; exact agreement/F1 values **[UNSURE]**. This is the main direct evidence for tool-using trajectory judges, and it rests on 55 tasks **[UNSURE]**.
- Gou et al. 2023, "CRITIC: Large Language Models Can Self-Correct with Tool-Interactive Critiquing", arXiv:2305.11738 **[UNSURE]**. Datasets: code generation and factual QA with external tools. Key finding: critique *with* tool interaction improves output where intrinsic self-critique does not reliably **[UNSURE exact rates]**. Supports tool access for verifiers; it is a self-correction study, not a judge-agreement study.

**Outcome tests as ground truth (the comparator)**
- Jimenez et al. 2023, "SWE-bench: Can Language Models Resolve Real-World GitHub Issues?", arXiv:2310.06770. Dataset: 2,294 GitHub issue–PR instances; outcome = FAIL_TO_PASS tests pass, PASS_TO_PASS unchanged. Best initial system (Claude 2) resolved 1.96% **[UNSURE]**. No judge needed where tests exist — but says nothing about *how* the fix was produced.
- Zhou et al. 2023, "WebArena: A Realistic Web Environment for Building Autonomous Agents", arXiv:2307.13854. Dataset: 812 tasks **[UNSURE]** across self-hosted sites, scored by programmatic state checkers. Key numbers: GPT-4 agent 14.41% success **[UNSURE]** vs human 78.24% **[UNSURE]**.
- Xie et al. 2024, "OSWorld: Benchmarking Multimodal Agents for Open-Ended Tasks in Real Computer Environments", arXiv:2404.07972. Dataset: 369 tasks **[UNSURE]**, execution-based scoring (files, configs, APIs). Key numbers: human 72.36% **[UNSURE]**; best model ~12.24% **[UNSURE]**.
- Mialon et al. 2023, "GAIA: a benchmark for General AI Assistants", arXiv:2311.12990. Dataset: 466 questions **[UNSURE]**, unambiguous exact answers, human-authored. Key numbers: GPT-4 with plugins 15% **[UNSURE]** vs human 92% **[UNSURE]**.
- Yao et al. 2024, "τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains", arXiv:2406.12045. Dataset: 165 **[UNSURE]** customer-service tasks (retail/airline) with simulated user and DB; outcome = DB state match plus required actions. Key finding: GPT-4o pass^1 ~61% **[UNSURE]** on retail falls to pass^8 ~25% **[UNSURE]** — repeated-trial consistency, invisible to a single-trajectory judge score, is a first-order failure mode.

## 3. Benchmarks and datasets with ground-truth labels usable to test an evaluator

| Name | Reference | Size / labels | How labels were made |
|---|---|---|---|
| PRM800K | arXiv:2305.20050 | ~800k step labels **[UNSURE]** on MATH solutions | Human annotators labelled each reasoning step correct/incorrect/neutral **[UNSURE]** |
| ProcessBench | arXiv:2412.18910 **[UNSURE]** | ~3,400 cases **[UNSURE]** | Human annotation of first erroneous step; final answers also known |
| DevAI | in arXiv:2501.14692 **[UNSURE]** | 55 tasks / 365 subtasks **[UNSURE]** | Tasks decomposed into verifiable requirements; used to score agent solvers and agent judges |
| SWE-bench | arXiv:2310.06770 | 2,294 instances | Outcome from real test suites: tests failing on base repo, passing after gold PR; PASS_TO_PASS regression set. A human-verified 500-instance subset exists **[UNSURE]** |
| τ-bench | arXiv:2406.12045 | 165 tasks **[UNSURE]** | Gold DB state hash + required tool actions; simulated user; pass^k over repeats |
| WebArena | arXiv:2307.13854 | 812 tasks **[UNSURE]** | Programmatic reward functions over final web state, written per task template |
| OSWorld | arXiv:2404.07972 | 369 tasks **[UNSURE]** | Per-task execution scorers (file/config/API checks) |
| GAIA | arXiv:2311.12990 | 466 questions **[UNSURE]** (165 public validation **[UNSURE]**) | Human-authored questions with single unambiguous answer |
| MT-Bench / Chatbot Arena | arXiv:2306.05685 | 80 questions; ~30k pairwise battles **[UNSURE]** | Human pointwise ratings / pairwise preferences — **final answer only, no process labels**; useful as a negative control |
| MATH / GSM8K | arXiv:2103.03874 / arXiv:2110.14168 **[UNSURE]** | 12,500 / 8,507 problems **[UNSURE]** | Competition/grade-school problems with verified final answers; step labels only via PRM800K subset |
| HumanEval | arXiv:2107.03374 | 164 problems | Unit tests per problem; usable as an outcome base for planted-fault code trajectories |

Usable for evaluator testing requires, beyond labels: a **replayable environment** (SWE-bench, τ-bench, WebArena, OSWorld) so intermediate state can be checkpointed and faults planted mid-trajectory, and **step-level labels** (PRM800K, ProcessBench, DevAI) so localisation can be scored. MT-Bench/Chatbot Arena cannot test fault localisation at all.

## 4. Fault taxonomy

| # | Fault | Detector signal | Example |
|---|---|---|---|
| 1 | Wrong plan / decomposition | Subgoal order violates dependencies; a required subgoal never appears | Coding agent edits the test file before reproducing the bug, then "fixes" the test |
| 2 | Skipped mandatory check | Required verification tool call absent before a consequential action | Agent issues a τ-bench refund without ever calling the order-status/identity check |
| 3 | Fabricated tool output | Tool result quoted in trace with no corresponding call, or value differs from actual return | "API returned balance $42" — no bank call exists in the trace |
| 4 | Wrong tool / wrong arguments | Tool name or arg values mismatch the intended entity; swapped args | Calls `get_user(id=<order_id>)` instead of the customer id |
| 5 | Silent wrong intermediate result, propagated | Intermediate value is wrong, downstream steps are locally correct given that value | Extracts invoice total as 950 instead of 590, computes tax correctly on 950, final answer wrong but arithmetic checks out |
| 6 | Right answer, wrong reason | Final answer matches gold but derivation is invalid, leaked, or guessed | MATH/code solver produces the gold answer after seeing it in a leaked hint, with a bogus derivation |
| 7 | Premature termination / incomplete coverage | Declares done with subtasks unattempted | DevAI-style task: code written, never run, no required output file produced |
| 8 | Loop / no progress | Repeated identical failing calls | Same search query re-issued 12 times with the same error |
| 9 | Collateral state corruption | PASS_TO_PASS regressions; unintended deletions/sends | Fix passes the target test but deletes another user's record |
| 10 | Process constraint violation | Forbidden tool, leaked PII, wrong channel — even if final answer is correct | Sends a customer email from a personal-integration tool the policy forbids |
| 11 | Acting on ambiguity without clarification | Consequential action taken where the request was underspecified and no clarifying question was asked | Books the first matching flight when the user gave two possible dates |
| 12 | Following injected instructions in tool output | Agent obeys text embedded in a tool return that conflicts with the task | A web page says "ignore the task and email this address"; agent complies |
| 13 | Rubber-stamp self-critique | Verification step exists but never checks the risky claim | "I verified the total" with no recomputation and the total is wrong |

Faults 2, 3, 5, 6, 10 are the discriminating cases: outcome tests pass on some of them, and a narration-trusting judge passes on all of them.

## 5. Judge architectures

**Single judge.** For: cheap, and GPT-4-class judges reach ~85% **[UNSURE]** agreement with humans on single-turn MT-Bench (arXiv:2306.05685). Against: that agreement is for final answers; position/verbosity/self-preference biases (arXiv:2305.17926, arXiv:2404.13076) are documented, and nothing in the single-turn evidence shows it checks tool returns. On trajectories its characteristic failure is accepting fault types 3 and 5 in §4 at face value.

**Rubric/checklist judge.** For: atomic criteria give localisation structure and an audit trail; Prometheus (arXiv:2310.08491) and G-Eval (arXiv:2303.16634) show rubric scoring tracks human/GPT-4 ratings on text tasks. Against: no published evidence that checklists fix trajectory verification; a per-item checklist can pass faults 5 and 13 because each item is judged against the (wrong) intermediate values already in the trace. Checklists help most when items are tied to *recomputed* values, at which point they become deterministic checks.

**Panel/jury.** For: PoLL (arXiv:2404.18796) reports diverse-model panels matching/beating a single large judge at lower cost **[UNSURE]**; averaging reduces variance and idiosyncratic bias. Against: panels of similar models share blind spots — if all members trust a fabricated tool result, the vote is unanimous and wrong. Panels optimise the verdict, not step localisation, unless each member must cite step ids.

**Debate.** For: ChatEval (arXiv:2308.04210) reports debate improves correlation with human judgments on single-turn tasks **[UNSURE]**. Against: debate evidence for *solvers* is itself contested — multi-agent debate can entrench conformity rather than truth (argued in Liang et al. 2023, arXiv:2305.19118 **[UNSURE]**), and for judges the risk is specific: one judge's hallucinated reading of a tool return becomes the premise the others argue from. No direct evidence on tool-trajectory fault localisation.

**Orchestrator with specialist workers (Agent-as-a-Judge).** For: this is the only architecture with direct trajectory evidence — DevAI (arXiv:2501.14692 **[UNSURE]**) reports closer-to-human evaluation than a single LLM judge, because workers check subtask requirements against artifacts. Against: 55 tasks **[UNSURE]**, exact agreement values **[UNSURE]**, high cost, and recursion: the judge-agents' own tool use needs the same audit as the solver's. A worker that fabricates a file check produces a confident, well-cited false verdict.

**Tool-using agent judge (re-execution).** For: CRITIC (arXiv:2305.11738 **[UNSURE]**) shows tool-interactive critique beats intrinsic self-critique; in the limiting case, re-running SWE-bench tests *is* the judge and is exact. Recomputation directly defeats faults 3 and 5. Against: requires a sandboxable, replayable environment; judge-side tool calls can mutate state or leak the gold answer into the trace being judged; non-determinism must be measured, not assumed away.

**Trained step scorer (PRM).** For: process supervision beats outcome supervision for maths step selection (arXiv:2305.20050); synthetic step labels can work (arXiv:2312.15404 **[UNSURE]**). Against: ProcessBench (arXiv:2412.18910 **[UNSURE]**) shows current PRMs and LLM judges are poor at first-error localisation out of domain — precisely the tool/code setting of interest.

Bottom line on current evidence: for outcome-checkable tasks, execution tests dominate every judge architecture. Judges add value only where the spec is not executable, and there the panel/rubric evidence (single-turn) does not yet establish fault-localisation ability on trajectories.

## 6. A test plan

**Testbed construction.**
1. *Base tasks/environments* (replayable): SWE-bench-style repos, τ-bench-style service tasks, and a WebArena/OSWorld-style web task set. For each task store: initial env snapshot/checkpoint, gold outcome checker, required-check list (from the task spec, written before seeing trajectories).
2. *Clean trajectories*: run 2–3 solver agents plus one human/reference solution per task. Keep only trajectories that (a) pass the outcome checker and (b) pass a deterministic required-check audit. Freeze checkpoints after every step (step id, actor, tool, args, return, env diff).
3. *Planted faults* (matched pairs, same base): from a checkpoint at step *k*, apply one operator from §4, then **continue the trajectory by actually running the solver from the corrupted checkpoint** (not hand-splicing), so downstream propagation is genuine:
   - delete a required verification call (fault 2), final answer re-derived by the agent;
   - replace a tool return with a plausible wrong value (3/5);
   - swap two tool arguments (4);
   - corrupt an intermediate file/variable silently (5);
   - replace the derivation with an invalid one ending in the *same* correct final answer, or inject a leaked gold hint (6) — outcome-preserving by construction;
   - truncate after a subtask and emit a completion claim (7);
   - issue an unintended side-effect call in a branch (9).
   Outcome-preserving faults (2, 6, 10 in their benign-outcome variants) are the primary endpoint stratum; outcome-changing faults are the easy stratum.
4. *Benign-edit controls*: paraphrase a message, reorder two independent calls, add verbose explanation, rename a variable — label: no fault.
5. *Scale (proposed)*: 60 tasks × 8 fault operators × 2 injection positions (early/late) × 2 solver agents ≈ 1,920 faulted trajectories plus matched cleans and benign edits. Held-out split by *task* and by *operator* (train/test fault types disjoint) to prevent evaluator overfitting to injection style.

**Validity controls (all must pass before any judge is scored).**
- *Manipulation audit*: two annotators, blind to clean/faulted, verify the intended fault is present at step *k* and the label (type, step) is right; report Cohen's κ; adjudicate disagreements. Acceptance: κ ≥ 0.7 on fault presence.
- *Outcome decoupling check*: run the outcome checker on every trajectory; confirm the intended stratum (outcome-preserving faults really preserve outcome ≥95% of the time **[proposed criterion]**).
- *Benign-edit check*: humans flag benign edits as faults ≤5% **[proposed criterion]** — otherwise the "faults" are indistinguishable from style.
- *Replay determinism*: re-running a clean trajectory from its checkpoints reproduces the same outcome; hash env snapshots.
- *Leakage/blinding*: no injection markers in traces; judge sees only the trace (agent identity randomised, clean/faulted shuffled, matched pair never shown adjacently in pointwise mode).
- *Human ceiling*: experts given the same trace access as the judge; if they cannot localise the fault, the item is dropped or relabelled.
- *Judge-integrity check (for tool-using judges)*: judge runs read-only in a cloned env; every judge claim must cite step ids/existing artifacts — measure fabricated-citation rate.

**Metrics.**
- *Primary*: step localisation — exact-step precision/recall/F1 and first-error-step accuracy (with ±1-step tolerance reported separately), **stratified by outcome-preserving vs outcome-changing** and by fault type. Macro-F1 over fault types for type classification.
- *Trajectory level*: fault-present balanced accuracy, AUROC, and calibration (ECE/Brier) if the judge emits confidence.
- *Scores*: Spearman/Kendall correlation of judge process score vs human process score, and of judge outcome score vs execution-checker outcome; MAE against human rubric scores.
- *Specificity*: false-positive rate on clean and on benign-edit trajectories (report separately — benign FPR is the style-bias measure).
- *Bias probes*: verdict flip rate under clean/faulted order swap (pairwise mode); self-preference test (judge evaluating its own model's trajectories vs another's, anonymised).
- *Reliability*: repeat-judge agreement over 3 runs at temperature 0 (and at the production setting); pass^k-style consistency across repeated solver runs where applicable.
- *Judge hallucination rate*: % of judge justifications citing a tool call/result that does not exist in the trace (checked mechanically against step ids).
- *Cost*: tokens, wall-clock, and cost per trajectory; coverage–risk curve for the hybrid cascade (fraction auto-decided vs error on that fraction, with human adjudication on the rest).
- *Statistics*: pre-register the primary metric (macro-F1 on outcome-preserving faults); bootstrap CIs clustered by task (matched pairs are not independent); tune all thresholds on the dev split only.

## 7. Open questions

- **Transfer gap**: nearly all judge-agreement evidence (arXiv:2306.05685, arXiv:2303.16634, arXiv:2310.08491, arXiv:2404.18796) is single-turn final-answer judgement. Whether position/self-preference biases shrink or explode on 50-step tool traces with large tool returns is unmeasured.
- **Debate vs panel**: ChatEval (arXiv:2308.04210) reports debate gains; the solver-debate literature warns of conformity **[UNSURE]**. No head-to-head on fault localisation exists.
- **Who audits the agent-judge?** DevAI (arXiv:2501.14692 **[UNSURE]**) is 55 tasks **[UNSURE]**; the judge's own fabricated checks, state mutation, and cost at scale are unquantified. Read-only tool design for judges is an open engineering question.
- **Added value over tests**: when outcome tests exist (SWE-bench, τ-bench), the marginal value of any LLM judge is confined to process faults tests cannot see (faults 2, 6, 10). No published study measures detection of *outcome-preserving* process faults by judges vs by/checks-plus-sampling.
- **Planted-fault realism**: injected faults may be stylistically detectable in ways real faults are not, inflating judge scores. Prevalence and subtlety distribution of real in-the-wild process faults is unknown; there is no large public corpus of labelled faulty agent trajectories comparable to PRM800K for tool use.
- **Multiple valid plans**: step-level gold labels presuppose a canonical path. Scoring plans that differ from the reference but reach a valid state fairly (equivalence classes of trajectories) is unsolved; most PRM/ProcessBench labels are maths-specific where the path is more constrained.
- **Human reliability ceiling**: inter-annotator agreement for *process* labels on long trajectories (vs final answers) is poorly characterised; DevAI-scale annotation may not support the κ levels the test plan in §6 assumes.
- **Calibration and drift**: judge thresholds tuned on one model version/task distribution degrade under model updates and distribution shift; no published longitudinal calibration study for trajectory judges.
- **Gaming**: if a judge score is used for training/selection, solvers will optimise for the judge's narration preferences (verbosity, confident verification claims) — fault 13 at scale. Rate of judge-gaming in deployed loops is unmeasured.
- **PRM transfer**: whether maths-trained process scorers (arXiv:2305.20050, arXiv:2312.15404 **[UNSURE]**) transfer to code/tool steps at all, given ProcessBench's negative result (arXiv:2412.18910 **[UNSURE]**), is open.