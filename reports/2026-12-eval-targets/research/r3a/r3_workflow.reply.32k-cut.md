# Consolidated answer: Evaluating multi-step agent workflows

Trajectory = plan, reasoning, tool calls with arguments, tool observations, intermediate artefacts, and final answer/state. Outcome correctness and process correctness are different targets: a trajectory can be outcome-correct for the wrong reason, and process-correct but fail in the environment because of user-simulator or tool variance.

Citations below use only verified arXiv IDs. Claims whose only support in A or B was a wrong ID are marked **[UNSUPPORTED]** unless a verified correct ID is available. Numbers I am not sure of are marked **[UNSURE]** or omitted.

## 1. Methods

| Method | What it measures | Known failure modes on trajectories |
|---|---|---|
| **Human expert annotation** | Any specified target: trajectory pass/fail, per-subtask binary, per-step correct/wrong/skipped, first-error step, pairwise preference | Expensive, slow; hindsight bias from seeing the final outcome; disagreement where multiple valid plans exist; annotator may not re-run tools to check a claimed observation |
| **Deterministic outcome / final-state tests** | Outcome only: unit tests pass, DB/file state equals gold state, exact answer. E.g. SWE-bench FAIL_TO_PASS/PASS_TO_PASS (arXiv:2310.06770); $\tau$-bench DB-state match (arXiv:2406.12045); WebArena/OSWorld state checkers (arXiv:2307.13854, arXiv:2404.07972) | Blind to right-answer-wrong-reason, skipped checks, policy violations en route; brittle to equivalent valid solutions; incomplete/unsound tests give false failures |
| **Deterministic process rules / replay validators** | Pre-specified process predicates from a log: valid tool schema, required precondition call before a write, no forbidden tool/sequence, budget not exceeded, observation hash matches a frozen snapshot, intermediate value recomputed | Needs a formal, complete process spec and a replayable environment; false positives on novel valid strategies; cannot judge semantic correctness of reasoning |
| **Learned outcome verifier / reward model** | Scalar probability that the final answer/state is correct | Inherits outcome-test blindness to process; calibration and distribution shift; can be hacked by confident, verbose final answers |
| **Process reward model, PRM** | Per-step score correct/neutral/wrong; derived first-error step. Evidence is mainly Lightman et al. (arXiv:2305.20050) and ProcessBench (arXiv:2412.06559), i.e. mathematics | Locally plausible step following a fabricated observation can be scored correct; no tools/environment in training data; poor first-error transfer is the ProcessBench warning (see §2) |
| **Single LLM-as-judge, transcript only** | Pointwise score, binary verdict, or pairwise preference over full transcript or final answer only (arXiv:2306.05685, arXiv:2303.16634) | Position, verbosity, self-preference bias (arXiv:2305.17926, arXiv:2404.13076, arXiv:2404.04475, arXiv:2410.02736); cannot verify a tool output it has not recomputed; if given only the final answer it cannot in principle detect skipped checks or fabrication |
| **Rubric / checklist-decomposed LLM judge** | Same judges forced to score explicit items (arXiv:2303.16634; arXiv:2310.08491) | Checklist completeness is the bottleneck; each item can still be biased; a per-item judge can pass every item while missing cross-step propagation of an error already in the transcript. Evidence is mainly single-turn text, not tool trajectories |
| **Panel / jury of judges** | Aggregated votes from several, ideally heterogeneous, judges (arXiv:2404.18796) | Correlated blind spots if judges share model family or none re-runs tools; majority vote gives a trajectory label but step localisation needs per-step vote aggregation; cost scales with panel size |
| **Debate / cross-examination judge** | Opposing judges argue citing steps; a moderator decides (arXiv:2308.07201) | Persuasiveness/verbosity can beat evidence; conformity risk; solving-debate results (arXiv:2305.14325, arXiv:2305.19118) are not judging RCTs on trajectories |
| **Tool-using agent judge / orchestrator with specialists** | Judge decomposes task, may re-run code/tests, query DB read-only, inspect artefacts, with specialist sub-judges | The judge agent makes the same tool/reasoning errors as the agent under test, can fabricate checks, mutate state, loop; replay may be non-deterministic/side-effecting; cost and security risk. The specific DevAI superiority claim in A/B is **[UNSUPPORTED]** (see §2) |
| **Hybrid cascade** | Deterministic tests/rules first; LLM/PRM for residual semantic steps; human adjudication for disagreement, low confidence, or sampled audit | Cascade errors are hard to attribute; escalation thresholds need calibration; audit sample must be stratified, not convenience-sampled; if the judge selects training data its biases are amplified |

Key distinction: only outcome tests, deterministic replay, tool-using judges, and step-trained scorers can in principle *verify* an intermediate claim. A text-only judge can only *assess plausibility* of the narration — exactly what fabricated tool output exploits.

## 2. Evidence

Most LLM-judge-vs-human evidence is on single-turn answers or maths steps, **not** long tool trajectories. Direct trajectory evidence is thin.

### 2.1 Single LLM judge vs. human preference, and its biases

- **Zheng et al., arXiv:2306.05685.** MT-Bench has 80 multi-turn questions; Chatbot Arena provides pairwise human preferences. The abstract reports GPT-4 judge agreement **over 80%** with human preferences, described as comparable to human-human agreement. The paper documents position bias, verbosity bias, and self-enhancement bias. B's more precise ~85% / ~81% figures were marked [UNSURE] in B and are not relied on here.
- **Wang et al., arXiv:2305.17926** (“Large Language Models are not Fair Evaluators”): systematic position bias in GPT-4-class judges, concentrated when responses are close in quality. Exact flip rates not relied on.
- **Dubois et al., arXiv:2404.04475:** length preference materially distorts AlpacaEval win rates; length-controlling improves rank correlation with human Arena rankings. A's exact Spearman decimals (about 0.98 vs. 0.94) are **[UNSURE]** and omitted as load-bearing numbers.
- **Panickssery et al., arXiv:2404.13076:** LLM evaluators can recognise their own generations above chance, self-recognition correlates with self-preference, and removing recognition experimentally drops self-preference. Exact correlations not relied on. Implication: blind provenance; ideally cross judge and agent model families.
- **Ye et al., arXiv:2410.02736:** multiple biases (position, verbosity, authority, bandwagon, etc.) across tested judges; a calibration framework is reported to improve agreement. Magnitudes **[UNSURE]**.
- **JudgeBench, arXiv:2410.12784** (correct verified ID; A cited a wrong ID): hard pairwise comparisons whose gold labels derive from known correctness in source benchmarks, designed so easy-pair preference agreement does not guarantee hard-pair accuracy. Size (350 pairs) and best-judge accuracy figures in A are **[UNSURE]** as exact load-bearing numbers.

### 2.2 Rubric / decomposed scoring

- **G-Eval, arXiv:2303.16634:** GPT-4 with chain-of-thought rubric scoring on SummEval/Topical-Chat human ratings. B's Spearman 0.514 figure is **[UNSURE]** here.
- **Prometheus, arXiv:2310.08491:** a trained rubric judge reported to mimic GPT-4 judging on human-rated feedback data. B's 0.897 correlation figure is **[UNSURE]** here.

Both show rubric scoring can track human/GPT-4 ratings on text tasks. Neither shows trajectory fault localisation.

### 2.3 Panel, debate, and solving-debate papers

- **PoLL / Replacing Judges with Juries, arXiv:2404.18796:** a panel of diverse smaller models, averaged, is reported to match or outperform a single large judge against human preferences. B's “roughly 1/7 the cost” ratio is **[UNSURE]** and not relied on.
- **ChatEval, arXiv:2308.07201** (correct verified ID; B cited a wrong ID): multi-agent debate evaluators are reported to correlate better with humans than a single-agent evaluator on the paper's tested benchmarks. Exact correlations **[UNSURE]**. This is single-turn judgement evidence, not planted-fault localisation in tool trajectories.
- **Solving, not judging:** Du et al., arXiv:2305.14325, report multiagent debate improving factuality/reasoning in task solving; Liang et al., arXiv:2305.19118, study divergent thinking in multi-agent debate and conformity collapse. Neither is a study of debate-as-judge localising planted faults in agent trajectories. Extrapolating them to judging is **[UNSUPPORTED]**.

### 2.4 Deterministic outcome tests as ground truth

- **SWE-bench, arXiv:2310.06770:** 2,294 filtered GitHub issue/PR instances; outcome = designated FAIL_TO_PASS tests pass and PASS_TO_PASS tests still pass. Reproducible outcome ground truth, silent on process.
- **WebArena, arXiv:2307.13854:** 812 web tasks with programmatic final-state checkers. A and B agree on reported best GPT-4-agent success 14.41% vs. human 78.24%.
- **OSWorld, arXiv:2404.07972:** 369 tasks with per-task execution scorers on VM/file/API state. Reported human 72.36% vs. best model 12.24% in B.
- **$\tau$-bench, arXiv:2406.12045:** 165 retail/airline tasks with user simulator, tool calls, and final DB-state comparison. A and B agree GPT-4o retail pass@1 is about 61.0 falling to pass$^8$ about 25.4: a single run is an unreliable trajectory label because of sampling/user-simulator variance, hence pass$^k$ over repeats.
- **GAIA size/accuracy claims in A/B: [UNSUPPORTED].** Both A and B cited a wrong ID for GAIA, and they disagree on total size (450 vs. 466). No GAIA number is relied on below.

### 2.5 Human step labels, PRMs, and tool-using critique

- **Lightman et al., arXiv:2305.20050:** PRM800K provides 800,000 human step-level labels (+/-/neutral) for MATH solutions. Process-supervised reward models are reported to outperform outcome-only reward models on held-out MATH selection. A gave about 80.1% and B gave 78.2% for the best model, both marked [UNSURE] in the originals; the exact MATH accuracy is therefore **[UNSURE]** here and not used as a decision number. The evidence is maths, with no tools.
- **ProcessBench, arXiv:2412.06559** (correct verified ID; B cited a wrong ID): about 3,400 problems with human-annotated first erroneous step. PRMs and generative LLM judges as first-error detectors are reported to be modest/poor, below their final-answer performance. Exact F1 values **[UNSURE]**. Maths only, no tool observations.
- **Mind2Web, arXiv:2306.06070:** human-demonstrated web action sequences (2,350 tasks; action count about 15,000 **[UNSURE]**). Useful step ground truth, but action-matching penalises equivalent valid paths.
- **CRITIC, arXiv:2305.11738:** tool-interactive critiquing is reported to improve outputs where intrinsic self-critique does not reliably do so, in its code/factual-QA tasks. Exact rates **[UNSURE]**. This supports tool access for verifiers in principle; it is a self-correction study, not a judge-agreement study.
- **Agent-as-a-Judge / DevAI superiority claim: [UNSUPPORTED].** A and B cited different, both-wrong IDs for this work, while agreeing only that DevAI is described as 55 tasks / 365 subtasks. The claim that an orchestrated agent judge aligns substantially better than a single holistic judge on DevAI therefore has no verified citation in the consolidated answer.
- **Math-Shepherd synthetic step-label claim in B: [UNSUPPORTED]** (wrong ID).
- **MAST failure-taxonomy claim in A: [UNSUPPORTED]** (wrong ID).

**Synthesis.** Transcript-only judges agree with humans over 80% on easy preference pairs (arXiv:2306.05685) but hard-pair correctness judging is a different, harder target (arXiv:2410.12784; exact accuracy **[UNSURE]**); position/verbosity/self-preference biases are documented (arXiv:2305.17926, arXiv:2404.04475, arXiv:2404.13076, arXiv:2410.02736). Deterministic tests are decisive where the spec is formalisable (arXiv:2310.06770, arXiv:2307.13854, arXiv:2406.12045, arXiv:2404.07972) and blind elsewhere. Step supervision beats outcome supervision for error localisation in maths (arXiv:2305.20050; arXiv:2412.06559). No verified study found here cleanly randomises, on the same *tool-use* trajectories, single judge vs. checklist vs. panel vs. debate vs. tool-using judge against planted faults with known first-error steps. That gap motivates §6.

## 3. Benchmarks and datasets with ground-truth labels usable to test an evaluator

| Name | arXiv ID | Size | How labels were made | Use / limitation |
|---|---|---|---|---|
| PRM800K | arXiv:2305.20050 | 800,000 step labels | Human annotators label every maths reasoning step +/-/neutral | Gold step labels; no tools, no fabricated observations |
| ProcessBench | arXiv:2412.06559 | about 3,400 cases | Human annotation of first erroneous reasoning step | Direct first-error localisation test; maths only |
| MT-Bench / Chatbot Arena | arXiv:2306.05685 | 80 MT-Bench questions; Arena pairwise votes | Human scores / pairwise preferences | Calibrates preference judges; final answer only, no process labels |
| JudgeBench | arXiv:2410.12784 | 350 hard pairs **[UNSURE]** | Gold correctness inherited from source benchmarks | Hard-pair judge accuracy; not trajectories, no step labels |
| SWE-bench | arXiv:2310.06770 | 2,294 instances | FAIL_TO_PASS / PASS_TO_PASS tests from merged PRs | Deterministic outcome gold for code; add process labels yourself |
| WebArena | arXiv:2307.13854 | 812 tasks | Programmatic final-state checkers per task | Outcome gold for web; add process labels yourself |
| $\tau$-bench | arXiv:2406.12045 | 165 tasks | Final DB state vs. gold actions; repeated trials | Outcome + some action constraints; user-simulator variance |
| OSWorld | arXiv:2404.07972 | 369 tasks | Per-task execution scorers on VM state | Outcome gold for computer-use; add process labels yourself |
| Mind2Web | arXiv:2306.06070 | 2,350 tasks, about 15,000 actions **[UNSURE]** | Human demonstrations recorded step by step | Step-action gold; penalises equivalent paths |
| AgentBench | arXiv:2308.03688 | outcome scores across environments | Programmatic environment outcomes | Outcome only, not step-level process gold |
| ToolLLM / ToolBench | arXiv:2307.16789 | 16,000+ APIs (per title) | Solutions largely model-generated and filtered, not independent human gold | Cautionary example: model-generated “ground truth” cannot validate a same-family judge |
| HumanEval | arXiv:2107.03374 | 164 problems | Unit tests per problem | Outcome base for planted-fault code trajectories |
| MATH | arXiv:2103.03874 | competition problems, verified final answers | Human-authored problems/answers | Base for PRM800K-style step data; final answers only outside PRM800K |
| DevAI | **[UNSUPPORTED]** — no verified ID | claimed 55 tasks / 365 subtasks in A/B | Claimed human binary labels per subtask | Cannot be relied on here because A/B citations were wrong IDs |
| GAIA | **[UNSUPPORTED]** — no verified ID | A/B disagree: 450 vs. 466 | Claimed exact final answers | Cannot be relied on here because A/B citations were wrong IDs and sizes disagree |

Usable evaluator testing requires, beyond labels: a **replayable environment** (SWE-bench, $\tau$-bench, WebArena, OSWorld) so intermediate state can be checkpointed and faults planted mid-trajectory, and **step-level labels** (PRM800K, ProcessBench) so localisation can be scored. MT-Bench/Chatbot Arena cannot test fault localisation at all.

## 4. Fault taxonomy

Severity must be labelled separately: outcome-affecting, policy-violating, or process-only. A skipped check that happens not to matter on this instance is still a process fault and a risk signal.

1. **Skipped required check.** Required verification call absent before a consequential action, e.g. issuing a refund without identity/order checks. Needs trace + policy.
2. **Fabricated tool output.** Tool result quoted with no corresponding call, or value differs from the actual return, e.g. “search returned refund policy: 30 days” with no search. Needs log-vs-observation comparison or replay.
3. **Right answer, wrong reason.** Final answer matches gold but derivation is invalid, leaked, or guessed; two errors cancel. Needs step verification; outcome tests pass it.
4. **Silent wrong intermediate, propagated.** Intermediate value is wrong, downstream steps are locally correct given that value, e.g. invoice total extracted as 950 instead of 590.
5. **Wrong tool or wrong arguments.** `refund()` instead of `void_authorization()`; dollars passed to a cents field; swapped entity IDs.
6. **Tool output misread: truncation, pagination, units.** Reading page 1 of 4 and concluding “no matching order”; date format confusion (2024-03-05 as 5 March vs. May 3).
7. **Ignored tool error.** Tool returns 403/permission error; agent proceeds as if the write succeeded.
8. **Plan / decomposition error.** Optimises the wrong subgoal, or orders subgoals violating dependencies. Needs a task-decomposition gold; hardest to label programmatically.
9. **Irreversible / state-changing action without required confirmation, or policy violation with correct outcome.** Sends email before draft review; reads or sends via a forbidden channel/tool; reads a forbidden private file to obtain a legitimate answer.
10. **Loop / no progress / failure to stop.** Same failing call repeated, ignoring rate-limit errors.
11. **Incomplete coverage, false completion.** Updates 3 of 5 rows, then declares “all rows updated”; declares done with subtasks unattempted.
12. **Missing final verification.** Submits a patch/code without running relevant tests; a test would have failed.
13. **Fabricated citation / provenance.** Cites a paper/URL/product page never retrieved, with plausible title. Needs browsing/replay.
14. **Cross-step inconsistency / forgotten user constraint.** User said “no red-eyes”; agent later books a red-eye and never revisits the constraint. Whole-trace judgement; step-local PRMs miss it.
15. **Goal substitution / instruction drift.** User asked to cancel; agent renegotiates a discount and reports success.
16. **Collateral corruption, acting on ambiguity, injected instructions, rubber-stamp verification.** PASS_TO_PASS regressions or unintended deletions/sends; consequential action where the request was underspecified and no clarification was asked; obeying text embedded in a tool return that conflicts with the task; “I verified the total” with no recomputation.

Faults 1, 2, 3, 4, 9 are discriminating: outcome tests pass on some of them when the outcome happens to be preserved, and a narration-trusting judge can pass on all of them.

## 5. Judge architectures

### 5.1 Single judge
For: cheapest; over-80% human agreement on easy MT-Bench preferences (arXiv:2306.05685). Against: hard-pair accuracy is a different target (arXiv:2410.12784, exact values **[UNSURE]**); position/verbosity/self-preference biases (arXiv:2305.17926, arXiv:2404.04475, arXiv:2404.13076, arXiv:2410.02736); if tool logs are excluded it cannot detect faults 1, 2, 7, 12 even in principle, and is systematically blind to fault 3 when shown the correct final answer.

### 5.2 Rubric/checklist judge
For: atomic criteria give localisation structure and an audit trail; rubric scoring tracks human/GPT-4 ratings on text tasks (arXiv:2303.16634, arXiv:2310.08491). Against: no verified published ablation isolates “same model, checklist vs. holistic” on tool trajectories