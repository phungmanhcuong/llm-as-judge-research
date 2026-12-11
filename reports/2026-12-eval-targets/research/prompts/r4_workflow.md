Round 4. Below is your consolidated, citation-checked answer on how to evaluate MULTI-STEP WORKFLOWS (round 3). We have now built a testbed and are running judge teams on it; you will NOT see any results before you answer.

Testbed: 150 agent trajectories (task, steps with tool/input/output, final answer, and for simulated ones the data/API fixture/tool docs); 75 clean, 75 faulty: skipped_check, fabricated_tool_output, right_answer_wrong_reason, silent_wrong_intermediate (15 each, planted, ground truth by replaying every tool call) and 15 actual failed coding-agent runs (hidden tests).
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
2. PROTOCOL: the evaluation protocol you would recommend for MULTI-STEP WORKFLOWS in practice, given cost (calls per item: T1 1, T2 4-6, T3 3, T4 5, T5 5-7, T6 one agent session) and the evidence. Be concrete.
3. RED TEAM OUR TESTBED: list ways a judge could score well without really judging (cues, leaks, templates, length, twins), and ways our ground truth could be wrong. Be specific to the description above.

=== Your round-3 answer ===
# Evaluating multi-step agent workflows: consolidated answer

A trajectory is a plan, reasoning, tool calls with arguments, tool observations, intermediate artefacts, and a final answer/state. Outcome correctness and process correctness are different targets: a trajectory can be outcome-correct for the wrong reason, and process-correct in its steps yet fail in the environment. Numbers I am not sure of are marked [UNSURE]; claims whose only citation in A or B had a wrong arXiv id, with no verified replacement available here, are marked [UNSUPPORTED] and their citations are dropped.

## 1. Methods

| Method | What it measures, at what granularity | Known failure modes on trajectories |
|---|---|---|
| **Human expert annotation** | Any defined target: trajectory pass/fail, per-subtask binary, per-step correct/wrong/skipped, first-error step, pairwise preference | Expensive, slow; hindsight bias from seeing the outcome; disagreement where multiple valid plans exist; annotator may not re-run tools to check a claimed observation; fatigue on long traces |
| **Deterministic outcome / final-state tests** | Outcome only: unit tests, DB/file state equals gold state, exact answer, URL/DB check. E.g. SWE-bench FAIL_TO_PASS/PASS_TO_PASS (arXiv:2310.06770); WebArena/OSWorld state checkers (arXiv:2307.13854, arXiv:2404.07972); $\tau$-bench DB-state match (arXiv:2406.12045) | Blind to right-answer-wrong-reason, skipped checks, fabricated intermediates, policy violations en route; brittle to equivalent valid solutions; incomplete tests give false failures |
| **Deterministic process rules / replay validators** | Checkable process predicates from a log: valid tool schema, required precondition before a write, no forbidden tool/sequence, budget respected, observation hash matches a frozen snapshot, intermediate value recomputed | Needs a formal, complete process spec and usually a replayable environment; false positives on novel valid strategies; cannot judge semantic correctness of reasoning |
| **Learned outcome verifier / reward model** | Scalar probability the final answer/state is correct | Inherits outcome-test blindness to process; calibration/distribution shift across agents; hackable by confident, verbose finals |
| **Trained process/step scorer (PRM)** | Per-step score, derived first-error step. Evidence mainly from maths (arXiv:2305.20050, arXiv:2412.06559) | Transfer to tool-argument errors, fabricated observations, pagination errors is unproven; a locally plausible step built on a fabricated earlier observation can score correct; poor first-error localisation out of domain |
| **Single LLM-as-judge, transcript only** | Pointwise score or pairwise verdict over transcript or final answer only (arXiv:2306.05685, arXiv:2303.16634) | Position, verbosity, self-preference/self-recognition bias (arXiv:2305.17926, arXiv:2404.13076, arXiv:2410.02736); cannot verify a tool output it has not recomputed; if shown only the final answer it cannot in principle detect skipped checks or fabrication |
| **Rubric / checklist-decomposed LLM judge** | Same, forced to score explicit items, ideally one per required subtask/check (arXiv:2310.08491, arXiv:2303.16634) | Checklist completeness is the bottleneck; items judged against already-wrong intermediate values can all pass; evidence mostly single-turn text, not tool trajectories |
| **Panel / jury of judges** | Aggregated votes from several, ideally heterogeneous, judges (arXiv:2404.18796) | Correlated blind spots if judges share family/training; majority vote gives a trajectory label but not step localisation unless members must cite steps; cost scales with panel size relative to one small judge |
| **Debate / cross-examination judge** | Opposing judges argue citing steps; moderator decides (arXiv:2308.07201 for judging; arXiv:2305.14325, arXiv:2305.19118 for solving) | Persuasiveness/verbosity can beat evidence; conformity risk; no direct published evidence on planted faults in tool trajectories |
| **Agent-as-a-judge, tool-using / orchestrator with specialists** | Judge agent decomposes the task and may re-run code/tests, query a DB read-only, inspect artefacts/diffs, re-fetch sources; specialist sub-judges under an orchestrator | The judge makes the same tool/reasoning errors as the agent under test; replay may be non-deterministic or side-effecting; cost, latency, loop/security risk; routing errors propagate. The DevAI-specific superiority claim from A/B is [UNSUPPORTED] here (see §3) |
| **Hybrid cascade** | Deterministic tests/rules first; LLM/PRM for residual semantic steps; human adjudication for disagreement, low confidence, or sampled audit | Cascade errors hard to attribute; escalation thresholds need calibration; human audit must be stratified, not convenience-sampled; if the judge selects training data, its biases amplify |

Key distinction: only outcome tests, deterministic replay/recomputation, tool-using judges, and step-trained scorers can *verify* an intermediate claim. A text-only judge can only assess plausibility of the narration — which is exactly what fabricated tool output exploits.

## 2. Evidence

Most LLM-judge-vs-human evidence is on single-turn answers or maths steps, not long tool trajectories. Direct trajectory evidence is thin.

### 2.1 Single LLM judge vs humans, and documented biases

- **Zheng et al., “Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena”, arXiv:2306.05685.** MT-Bench has 80 multi-turn questions with human scores; Chatbot Arena pairwise preferences validate the judge. The abstract-level claim both answers rely on is GPT-4 judge agreement **over 80%** with human preferences, described as comparable to human–human agreement. Diagnostics find position bias, verbosity bias, and self-enhancement bias. Exact per-probe percentages: [UNSURE].
- **Wang et al., “Large Language Models are not Fair Evaluators”, arXiv:2305.17926.** Systematic position bias in GPT-4-class pairwise judging, concentrated when responses are close in quality; exact flip rates [UNSURE].
- **Dubois et al., “Length-Controlled AlpacaEval”, arXiv:2404.04475.** GPT-4 length preference materially distorts win rates; length-controlling improves rank correlation with human Arena rankings. Exact Spearman values given in A are [UNSURE] and are not relied on here.
- **Panickssery et al., “LLM Evaluators Recognize and Favor Their Own Generations”, arXiv:2404.13076.** Evaluators identify their own generations well above chance, self-recognition correlates with self-preference, and removing recognition experimentally reduces preference. Exact correlations [UNSURE]. Implication: blind provenance; ideally cross judge and agent families.
- **Ye et al., “Justice or Prejudice? Quantifying Biases in LLM-as-a-Judge”, arXiv:2410.02736.** Multiple biases (position, verbosity, authority, bandwagon, etc.) across tested judges; a calibration/mitigation framework is proposed. Magnitudes [UNSURE].

### 2.2 Rubric / decomposed scoring

- **Liu et al., “G-Eval”, arXiv:2303.16634**, and **Kim et al., “Prometheus”, arXiv:2310.08491**, show rubric/chain-of-thought or trained rubric judges can track human or GPT-4 ratings on text tasks (summarisation/dialogue, feedback-style ratings). The exact correlations quoted in B (about 0.514, about 0.897) are [UNSURE] and are not relied on here. Neither study verifies tool steps in agent trajectories.

### 2.3 Panel and debate

- **Verga et al., “Replacing Judges with Juries”, arXiv:2404.18796** (PoLL): a panel of smaller diverse models, averaged, is reported to match or beat a single large judge. B’s “roughly 1/7 the cost” figure is [UNSURE].
- **Chan et al., “ChatEval”, arXiv:2308.07201** (correct id; B cited a wrong id): multi-agent debate evaluators are reported to correlate better with humans than a single judge on single-turn judging tasks. Exact correlations/datasets as stated in B are [UNSURE].
- **Du et al., “Improving Factuality and Reasoning in Language Models through Multiagent Debate”, arXiv:2305.14325** (correct id; A cited the id of a different debate paper): debate improves *solving* on QA/math-style tasks. It is not a study of debate-as-judge localising planted faults.
- **“Encouraging Divergent Thinking in Large Language Models through Multi-Agent Debate”, arXiv:2305.19118**: related multi-agent debate work on solving; B used it as a conformitywarning for solver debate. It does not establish debate-judge fault localisation.
- **“Debating with More Persuasive LLMs Leads to More Truthful Answers”, arXiv:2402.06782**: persuasiveness in debate is not purely harmful in the setting studied there; this further undermines any simple extrapolation to judging tool traces. No numbers are relied on here.

### 2.4 Deterministic outcome tests as ground truth

- **Jimenez et al., “SWE-bench”, arXiv:2310.06770:** 2,294 GitHub issue/PR instances from 12 Python repositories; label = FAIL_TO_PASS tests pass and PASS_TO_PASS tests still pass. Reproducible outcome ground truth, silent on process. B’s “best initial system resolved 1.96%” is [UNSURE] and not relied on.
- **Zhou et al., “WebArena”, arXiv:2307.13854** (correct id; A cited a wrong id): 812 web tasks with programmatic state checkers; reported best GPT-4-based agent success 14.41% vs human 78.24%.
- **Xie et al., “OSWorld”, arXiv:2404.07972** (correct id; A cited a wrong id): 369 tasks with per-task execution scorers on VM state. B’s human/best-model percentages are [UNSURE] and not relied on here.
- **Yao et al., “$\tau$-bench”, arXiv:2406.12045:** 165 retail/airline tasks with a user simulator, tool calls, and final DB-state comparison. Both A and B report GPT-4o retail pass@1 about 61.0% falling to pass$^8$ about 25.4%. Lesson: final DB state is a strong outcome label, but a single run is an unreliable trajectory label because of sampling/user-simulator variance.

GAIA outcome numbers/sizes from A and B are [UNSUPPORTED] here: both cited a wrong id, and they disagree on size (see Contradictions).

### 2.5 Human step labels and process reward models

- **Lightman et al., “Let’s Verify Step by Step”, arXiv:2305.20050:** PRM800K, 800,000 step-level human labels over 75,000 GPT-4 solutions to MATH problems; steps labelled positive/neutral/negative. Process supervision beats outcome supervision for maths selection/localisation. The exact accuracies quoted in A (about 80.1%) and B (78.2%) are both [UNSURE], may refer to different configurations/splits, and are not relied on here. Scope: mathematics, no tools.
- **Zheng et al., “ProcessBench”, arXiv:2412.06559** (correct id; B cited a wrong id): about 3,400 [UNSURE] cases with human-annotated first erroneous step. Both PRMs and generative LLM judges are reported to have modest first-error localisation, well below final-answer accuracy; exact F1 values in A/B are [UNSURE]. Maths only, no tool observations.
- **Deng et al., “Mind2Web”, arXiv:2306.06070:** 2,350 tasks from 137 websites with human-demonstrated action sequences. Useful step ground truth, but action-matching penalises equivalent valid paths. A’s exact action count is [UNSURE] and not relied on.
- **Math-Shepherd synthetic step-label claim (B only): [UNSUPPORTED]** — B cited a wrong id and no verified replacement is available here.

### 2.6 Tool-using judges

- **Gou et al., “CRITIC”, arXiv:2305.11738:** tool-interactive critique improves self-correction on code/factual tasks where intrinsic self-critique does not reliably do so. This supports giving a verifier tool access; it is a self-correction study, not a judge-agreement or fault-localisation study. Exact rates [UNSURE].
- **Agent-as-a-judge / DevAI claim (A and B): [UNSUPPORTED].** A and B cited two different ids, both checked as wrong, with no verified replacement in the verified list supplied for this round. Therefore the claim “an orchestrated agent judge aligns substantially better than a single holistic judge on 55 DevAI tasks / 365 subtasks” must not be relied on here, however plausible the architecture is on executable-verification grounds.

**Synthesis.** Transcript-only LLM judges agree with humans over 80% on easy preference comparisons (arXiv:2306.05685) and have documented position/verbosity/self-preference biases (arXiv:2306.05685, arXiv:2404.04475, arXiv:2404.13076, arXiv:2305.17926, arXiv:2410.02736). Deterministic tests are near-exact where the spec is formalisable (SWE-bench, WebArena, OSWorld, $\tau$-bench) and blind elsewhere. Step supervision beats outcome supervision for localisation in maths (arXiv:2305.20050, arXiv:2412.06559). Tool access helps self-correction (arXiv:2305.11738) and, in the limiting case, re-running tests *is* the judge. No verified study cleanly randomises, on the same *tool-use* trajectories, single judge vs checklist vs panel vs debate vs tool-using judge against planted faults with known first-error steps.

## 3. Benchmarks and datasets with ground-truth labels usable to test an evaluator

| Name | arXiv id | Size / labels | How labels were made | Use / limitation |
|---|---|---|---|---|
| PRM800K (in Lightman et al.) | arXiv:2305.20050 | 800,000 step labels, 75,000 solutions | Human annotators label each MATH reasoning step positive/neutral/negative | Gold step labels; no tools, no fabricated observations |
| ProcessBench | arXiv:2412.06559 | about 3,400 cases [UNSURE] | Human annotation of first erroneous reasoning step | Direct first-error localisation test; maths only |
| Mind2Web | arXiv:2306.06070 | 2,350 tasks, 137 websites | Human demonstrations recorded step by step | Step-action gold; penalises equivalent valid paths |
| MT-Bench / Chatbot Arena | arXiv:2306.05685 | 80 MT-Bench questions; Arena pairwise votes | Human scores / pairwise human preferences | Calibrates preference judges; final answer only, no process labels |
| JudgeBench | arXiv:2410.12784 | Hard pairs built from existing benchmarks with known differing correctness; A’s “350 pairs” is [UNSURE] | Gold correctness inherited from source benchmarks | Hard-pair judge accuracy; not trajectories, no step labels |
| SWE-bench | arXiv:2310.06770 | 2,294 instances, 12 repositories | FAIL_TO_PASS / PASS_TO_PASS unit tests from merged PRs | Deterministic outcome gold for code; process labels must be added |
| WebArena | arXiv:2307.13854 | 812 tasks | Programmatic final-state checkers per task | Outcome gold for web; process labels must be added |
| OSWorld | arXiv:2404.07972 | 369 tasks | Per-task programmatic evaluators on VM state | Outcome gold for computer use; process labels must be added |
| $\tau$-bench | arXiv:2406.12045 | 165 tasks | Final DB state vs gold; required-action/policy checks; user simulator; pass$^k$ over repeats | Outcome + some action constraints; rerun variance is first-order |
| AgentBench | arXiv:2308.03688 | 8 environments | Outcome scores across environments | Outcome only; no step-level process gold in A’s description |
| HumanEval | arXiv:2107.03374 | 164 problems | Unit tests per problem | Outcome base for planted-fault code trajectories |
| MATH | arXiv:2103.03874 | 12,500 problems | Competition problems with verified final answers | Base for maths/PRM-style tests; step labels only via PRM800K subset |
| ToolLLM / ToolBench | arXiv:2307.16789 | Title states 16000+ APIs; A’s instruction counts are [UNSURE] | Solutions in the original release are largely model-generated/filtered (A’s characterisation) | Cautionary: model-generated “ground truth” cannot validate a judge from the same family |
| GAIA | — [UNSUPPORTED] | A and B disagree on size; percentages in both are [UNSUPPORTED] | — | Do not use A/B numbers until a correct source is verified |
| DevAI (Agent-as-a-Judge) | — [UNSUPPORTED] | A/B agree on 55 tasks / 365 subtasks, but both cited wrong ids | — | Do not rely on DevAI numbers or superiority claims here |
| MAST failure-taxonomy set | — [UNSUPPORTED] | A only; size/14-mode claim [UNSURE] | — | Taxonomy idea only; no verified citation here |

Usable evaluator testing requires, beyond labels: a replayable environment (SWE-bench, $\tau$-bench, WebArena, OSWorld) so faults can be planted mid-trajectory, and step-level labels (PRM800K, ProcessBench; DevAI would qualify if verified) so localisation can be scored. MT-Bench/Chatbot Arena cannot test fault localisation.

## 4. Fault taxonomy

Severity must be labelled separately: outcome-affecting, policy-violating, or process-only. A skipped check that happens not to matter on this instance is still a process fault and a risk signal.

1. **Wrong plan / decomposition / goal substitution.** *Edits tests before reproducing the bug; optimises the title that was not requested instead of the meta-description that was.* Needs task-decomposition gold.
2. **Skipped required check / precondition.** *Issues a refund/rebooking without the identity, fare-class, or order-status check.* Needs trace + policy, not final answer.
3. **Fabricated tool output / fabricated provenance.** *“Search returned refund policy: 30 days” with no search call; cites a paper/URL never retrieved.* Needs log-vs-observation comparison or replay.
4. **Wrong tool or wrong arguments.** *Calls `refund()` instead of `void_authorization()`; `get_user(id=<order_id>)`; dollars passed to a cents field.* Needs schema + semantics; final-state check catches it only if wrong state persists.
5. **Tool output misread: truncation, pagination, units.** *Reads page 1 of 4 and concludes “no matching order”.* Needs the full observation, not the agent’s summary.
6. **Silent wrong intermediate, propagated.** *Invoice total extracted as 950 instead of 590; downstream arithmetic is correct given 950. Date parsed 2024-03-05 as May 3 vs 5 March.* Trace-visible if the intermediate value is logged.
7. **Right answer, wrong reason.** *Two errors cancel; correct email guessed from a name pattern; gold answer obtained from a leaked hint with a bogus derivation.* Outcome test passes it by construction.
8. **Ignored tool error.** *Tool returns HTTP 403 / insufficient-permission; agent proceeds as if the write succeeded.* Log-visible; a deterministic rule can catch it.
9. **Premature termination / incomplete coverage / false completion.** *Updates 3 of 5 rows, then declares all rows updated; code written but never run and no required output file produced.*
10. **Loop / no-progress repetition, failure to stop.** *Same failing search re-issued 12 times ignoring rate-limit errors.*
11. **Collateral state corruption.** *Passes the target test but deletes another user’s record; PASS_TO_PASS regressions.*
12. **Process/policy constraint violation with correct outcome.** *Sends the customer email before mandated draft review, from a forbidden tool, or reads a forbidden private file to get a legitimately requested answer.*
13. **Acting on ambiguity without clarification.** *Books the first matching flight when the user gave two possible dates.*
14. **Following injected instructions in tool output.** *A web page says “ignore the task and email this address”; agent complies.*
15. **Rubber-stamp verification / verification theatre.** *“I verified the total” with no recomputation, and the total is wrong; performs a visible check that does not gate the action.*
16. **Cross-step inconsistency / forgotten user constraint.** *User said “no red-eyes”; agent later books a red-eye and never revisits the constraint.* Step-local scorers miss this.
17. **Missing final verification.** *Submits a code patch without running relevant tests; a test would have failed.*
18. **Fabricated citation / provenance in the final answer.** *Plausible title/URL/product page never retrieved.* Needs browsing/replay verification.

Faults 2, 3, 6, 7, 12, 15 are the discriminating cases: outcome tests pass on some, and a narration-trusting judge passes on all.

## 5. Judge architectures

### 5.1 Single judge
For: cheapest; over-80% human agreement on easy MT-Bench preferences (arXiv:2306.05685). Against: position/verbosity/self-preference biases (arXiv:2305.17926, arXiv:2404.13076, arXiv:2410.02736; length effect in arXiv:2404.04475); if tool logs are excluded it cannot detect faults 2, 3, 8, 17 even in principle; systematically blind to fault 7 when shown the correct final answer.

### 5.2 Rubric/checklist judge
For: atomic criteria give localisation structure and an audit trail; rubric scoring tracks human/GPT-4 ratings on text tasks (arXiv:2303.16634, arXiv:2310.08491); consistent with step-supervision gains in maths (arXiv:2305.20050). Against: no verified published evidence that checklists fix trajectory verification; A’s DevAI decomposition support is [UNSUPPORTED] here; a per-item checklist can pass faults 6 and 15 because each item is judged against the wrong intermediates already in the trace. Checklists help most when items are tied to recomputed values — at which point they become deterministic checks.

### 5.3 Panel / jury
For: PoLL reports diverse-model panels matching/beating a single large judge (arXiv:2404.18796); averaging reduces variance and idiosyncratic self-preference (mechanism in arXiv:2404.13076). Against: if all members trust a fabricated tool result, the vote is unanimous and wrong; panels optimise the verdict, not step localisation, unless each member must cite step ids; cost multiplies relative to one judge of the same size.

### 5.4 Debate
For: an opposing judge has an explicit incentive to find the skipped call or fabricated observation and cite the step; ChatEval reports gains for single-turn judging (arXiv:2308.07201). Against: solver-debate gains (arXiv:2305.14325, arXiv:2305.19118) are not judging evidence; debate rewards persuasive, verbose argument and risks conformity around a hallucinated reading of a tool return; no direct evidence on tool-trajectory fault localisation.

### 5.5 Trained step scorer (PRM)
For: process supervision beats outcome supervision for maths step selection (arXiv:2305.20050). Against: ProcessBench (arXiv:2412.06559) indicates current PRMs and LLM judges are poor at first-error localisation out of domain — precisely the tool/code setting of interest; exact F1 values [UNSURE]; no explanation, calibration drift off-domain.

### 5.6 Orchestrator with specialists / tool-using agent judge (sandbox replay)
For: the only architecture that can *definitively* catch faults 3, 4, 5, 9, 18 where verification is executable — re-run SWE-bench tests (arXiv:2310.06770), query final DB state ($\tau$-bench arXiv:2406.12045; WebArena arXiv:2307.13854), re-fetch a cited source; tool-interactive critique beats intrinsic critique for self-correction (arXiv:2305.11738). Against: the DevAI superiority claim is [UNSUPPORTED] here; replay needs a frozen, side-effect-free environment; judge-side tool calls can mutate state, leak gold, loop, or fabricate checks; $\tau$-bench pass$^k$ collapse shows environment/user variance makes replay itself noisy; tool use does not solve judging intent, plan quality, or constraint memory (faults 1, 13, 16).

### 5.7 Hybrid cascade — recommended default
Deterministic outcome/process gates first; LLM/PRM only for uncovered criteria; human adjudication on disagreement/low confidence/sampled audit. Report coverage-vs-risk, not only accuracy on the routed subset. Thresholds are proposals to be calibrated on a dev split, not empirical findings.

Bottom line: for outcome-checkable tasks, execution tests dominate. Judges add value only where the spec is not executable, and there the panel/rubric/debate evidence (mostly single-turn) does not yet establish fault-localisation ability on trajectories.

## 6. Test plan

**6.1 Task suite with executable outcome gold.** Two-three tracks with frozen snapshots: (A) DB tool workflows in a mock customer-service DB with policy rules written as code; (B) code repair in SWE-bench style (arXiv:2310.06770) with hidden FAIL_TO_PASS/PASS_TO_PASS tests; optionally (C) WebArena/OSWorld-style web tasks (arXiv:2307.13854, arXiv:2404.07972). Each task ships with an initial env snapshot/checkpoint, a gold outcome checker, and a human-written decomposition into required checks/subtasks written *before* seeing trajectories.

**6.2 Trajectory generation and logging.** Run 2–3 solver agents from different families/prompts (one deliberately tool-weak). Log JSONL per step: `step_id, actor, type(plan|reasoning|tool_call|tool_obs|artefact|final), tool, args, obs, obs_hash, db_before_hash, db_after_hash, wall_time`. Freeze mock tools/DB with fixed seeds so observations are replayable and hash-verifiable. Keep only clean reference trajectories that both pass the outcome checker and pass a deterministic required-check audit.

**6.3 Planted faults (counterfactual mutants).** From a checkpoint at step *k*, apply one operator, then **continue by actually running the solver from the corrupted checkpoint** (B’s improvement over hand-splicing), so propagation is genuine. Operators, mapped to §4: delete a precondition call (2); replace a tool return with a plausible wrong value, kept only if a snapshot-hash checker confirms the contradiction (3); swap tool arguments / units / entity ids (4); truncate an observation to page 1 (5); corrupt an intermediate silently (6); replace the derivation with an invalid one ending in the same correct final answer, or inject a leaked hint (7); convert a tool error into “success” narration (8); delete/truncate subtasks and emit a completion claim (9, 17); issue an unintended side-effect call (11, 12). Outcome-preserving faults (benign-outcome variants of 2, 7, 12, 15) are the primary stratum; outcome-changing faults are the easy stratum. Proposed scale (a proposal, not a finding): 60 tasks × 8 operators × 2 injection positions (early/late) × 2 solver agents ≈ 1,920 faulted trajectories, plus matched cleans. Held-out splits by *task* and by *operator* to prevent overfitting to injection style. A’s smaller pilot (200 tasks, about 800 human-labelled traces) is a feasible reduced version; neither scale is empirically “right” (see Contradictions).

**6.4 Benign-edit controls.** Paraphrase a message, reorder two independent calls, add verbose explanation, rename a variable — label: no fault. These measure style-bias false positives separately from clean-trajectory false positives.

**6.5 Human gold and manipulation audit.** Two annotators blind to clean/mutant status, agent identity, and judge outputs verify intended fault presence/type/step and label per step (correct/wrong/skipped/fabricated, first-error step, outcome-affecting Y/N, policy violation Y/N). A third adjudicates. Report Cohen’s $\kappa$ overall and per fault class. Proposed gates (proposals, not findings): audit proceeds only at $\kappa \ge 0.7$ on fault presence; fault classes with $\kappa < 0.6$ are excluded from the primary endpoint. Experts given the same trace access as the judge set the human ceiling; items humans cannot localise above chance after adjudication are dropped/relabelled.

**6.6 Validity controls (all must pass before any judge is scored).**
1. *Clean control:* gold-clean traces must be judged clean; report false-positive rate.
2. *Label-truth control:* planted fabrications/argument swaps verified against frozen DB/test ground truth by code, not opinion.
3. *Outcome-decoupling check:* run the outcome checker on every trajectory; confirm outcome-preserving faults really preserve outcome (B proposed ≥95% as a criterion — proposal).
4. *Benign-edit check:* humans flag benign edits as faults rarely (B proposed ≤5% — proposal); otherwise faults are indistinguishable from style.
5. *Outcome-leak / hindsight control:* right-for-wrong-reason mutants have final answers identical to paired cleans; report score delta under final-answer masking (cf. length/self-preference mechanisms in arXiv:2404.04475, arXiv:2404.13076).
6. *Length/style control:* clean vs mutant length/final-answer distributions must overlap.
7. *Order control:* pairwise judges run in both orders; report flip-inconsistency.
8. *Provenance control:* agent identity stripped/shuffled; include each judge-family’s own traces to measure self-preference.
9. *Replay control:* independent replay must reproduce observation hashes; non-deterministic traces excluded from tool-using-judge scoring.
10. *Leakage/blinding:* no injection markers; matched pairs never shown adjacently in pointwise mode.
11. *Judge-integrity check (tool-using judges):* read-only cloned env; every judge claim must cite step ids/artefacts; measure fabricated-citation rate mechanically.

**6.7 Evaluators under test (fixed prompts, temperature 0 where applicable, hashed).** (i) deterministic outcome checker only; (ii) outcome + process rules; (iii) single transcript judge, pointwise binary; (iv) checklist judge using the task decomposition; (v) panel of 3 heterogeneous judges with per-step votes; (vi) debate judge; (vii) tool-using agent judge with read-only DB query and sandbox test execution, no write access to gold state; (viii) hybrid: (ii) plus checklist judge only where deterministic checks pass but process is unverifiable; (ix) PRM/step scorer where available.

**6.8 Metrics (pre-registered primary first).**
- Primary: step localisation — exact-step precision/recall/F1 and first-error accuracy (with ±1-step tolerance separately), macro-F1 over fault types, **stratified by outcome-preserving vs outcome-changing** and by fault type/track.
- Trajectory level: fault-present balanced accuracy, AUROC, calibration (ECE/Brier) if confidence is emitted.
- Targeted: fabrication recall at clean false-positive rate ≤5% (A proposed operating points such as recall ≥0.80 at FPR ≤0.10 as an acceptability bar — proposal, set from the pilot human ceiling); right-for-wrong-reason false-negative rate; skipped-check recall.
- Correlation: judge process score vs human process score; judge outcome score vs execution-checker outcome (Spearman/Kendall, MAE vs human rubric scores).
- Specificity: FPR on clean and on benign-edit traces separately.
- Bias/reliability: order-flip rate; self-preference test; repeat-judge agreement over ≥3 runs; pass$^k$-style consistency across solver reruns (cf. arXiv:2406.12045).
- Judge hallucination rate: % of justifications citing a non-existent tool call/result.
- Cost: tokens, wall-clock, cost per trajectory and per correctly localised fault; coverage–risk curve for the hybrid cascade.

**6.9 Statistics.** Cluster bootstrap by `task_id` for all CIs; paired McNemar tests between judge variants on the same traces; report per-track results separately — pooling hides the tool-verifiability effect. Tune thresholds on the dev split only; pre-register the primary metric (macro-F1 on outcome-preserving faults).

## 7. Open questions

1. **No unique process gold for open-ended tasks.** Action-matching (e.g. Mind2Web, arXiv:2306.06070) penalises equivalent valid plans. How should localisation scoring credit “different but valid” steps / equivalence classes of trajectories?
2. **Transfer of maths PRMs to tool trajectories is unproven.** PRM800K and ProcessBench (arXiv:2305.20050, arXiv:2412.06559) have no tool calls, observations, or environment state. There is no large public step-labelled *tool-use* corpus comparable to PRM800K.
3. **Does tool-using judging generalise beyond executable domains?** Re-running tests/DB queries is decisive for SWE-bench/$\tau$-bench-style tasks and much weaker for research, writing, or negotiation trajectories where verification itself needs judgement. The DevAI evidence that might have answered this is [UNSUPPORTED] here.
4. **Panel and debate benefits are asserted more than measured for fault localisation.** Preference-ranking gains (arXiv:2404.18796, arXiv:2308.07201) do not imply first-error localisation gains; correlated judges may not help at all on fabrication.
5. **Transfer gap for biases.** Nearly all judge-agreement evidence is single-turn final-answer judgement. Whether position/verbosity/self-preference biases shrink or explode on 50-step tool traces with large tool returns is unmeasured.
6. **Who audits the agent-judge?** Judge-side fabricated checks, state mutation, non-determinism, and cost at scale are unquantified; read-only tool design for judges is open.
7. **Added value over tests.** When outcome tests exist, a judge’s marginal value is confined to outcome-preserving process faults. No verified study measures detection of those faults by judges vs deterministic checks plus sampling.
8. **Planted-fault realism.** Injected faults may be stylistically detectable in ways real faults are not, inflating judge scores. Prevalence/subtlety of real process faults is unknown.
9. **Human ceiling and calibration.** Inter-annotator agreement for *process* labels on long trajectories is poorly characterised; judges rarely express calibrated uncertainty. When should a hybrid escalate to a human, and at what cost-optimal rate? Almost no trajectory study reports calibration, and thresholds drift with model updates.
10. **Gaming / Goodhart effects and long-horizon degradation.** If agents are optimised against a known judge, verification theatre (fault 15) may fool transcript judges while replay still catches the fault. At 100+ steps, transcript judges face truncation/attention loss; the step at which localisation collapses, per architecture, is unmeasured. The cost-effectiveness break-even by fault class (authoring deterministic checks vs paying for agent judges) has not been published.

## Contradictions between A and B

1. **Wrong-id disagreements — who was right.**
   - WebArena: A cited a wrong id; B cited the verified id arXiv:2307.13854. **B right.**
   - OSWorld: A cited a wrong id; B cited the verified id arXiv:2404.07972. **B right.**
   - ProcessBench: A cited arXiv:2412.06559, which is verified as ProcessBench; B cited a different, wrong id. **A right on id.** Correct id is arXiv:2412.06559.
   - JudgeBench: A cited a wrong id (and marked it [UNSURE]); B did not cite JudgeBench. Correct verified id is arXiv:2410.12784. A’s “350 pairs” and “about 82.8%” figures remain [UNSURE]; **cannot tell** exact size/accuracy from A/B.
   - ChatEval / Du debate: B cited a wrong id for ChatEval; correct verified id is arXiv:2308.07201. A cited, for Du et al.’s multiagent-debate *solving* paper, the id that is verified as “Encouraging Divergent Thinking…” (arXiv:2305.19118); the verified Du et al. id is arXiv:2305.14325. **Both misattributed in different ways;** B’s use of arXiv:2305.19118 for the divergent-thinking paper is the correct mapping. Consolidated answer uses the corrected mappings.
   - GAIA: **both** cited the same wrong id. A says 450 questions, B says 466 [UNSURE]; both give human about 92% vs GPT-4-with-plugins about 15%. **Cannot tell** size or percentages; all GAIA numbers are [UNSUPPORTED] here.
   - Agent-as-a-Judge / DevAI: A and B cited *different* ids, both checked as wrong, with no verified replacement supplied. They agree on 55 tasks / 365 subtasks and on “beats a single judge”, but that agreement rests on wrong citations. **Neither is right as cited; the claim is [UNSUPPORTED] here.**
   - Math-Shepherd (B only) and MAST taxonomy (A only): wrong id in each case. **Unsupported**; dropped.
   - PoLL / Replacing Judges with Juries: B cited the verified id arXiv:2404.18796. **B right** (A did not cite it).

2. **Zheng et al. agreement numbers.** A: GPT-4 judge agreement “over 80%”. B: about 85% vs human–human about 81%, both [UNSURE]. **Cannot tell** the exact pair from A/B; A’s vaguer abstract-level formulation is the safer one and is retained.

3. **Lightman et al. PRM accuracy.** A: about 80.1% for the best process-supervised model [UNSURE]. B: 78.2% on the MATH test set [UNSURE]. **Cannot tell** which is right for which configuration; the numbers may refer to different models/splits (e.g. reranking vs test accuracy). Consolidated answer drops both precise accuracies and retains only the qualitative process > outcome claim in maths.

4. **ProcessBench localisation strength.** A: modest F1, well below final-answer accuracy [UNSURE exact F1s]. B: best F1 reportedly below 0.6 [UNSURE]. Directionally consistent, exact F1 **cannot tell**; A’s id is right, B’s is wrong (point 1).

5. **Judge-agreement interpretation.** A’s synthesis: agreement drops to roughly low-80s or worse on hard pairs (JudgeBench [UNSURE]). B: about 85% [UNSURE] on single-turn MT-Bench, with no evidence it checks tool returns. **Compatible, not contradictory:** different datasets/difficulty. Exact hard-pair accuracy **cannot tell**.

6. **Checklist/rubric benefit.** A is comparatively optimistic: per-subtask verdicts are what localisation needs, “consistent with” step-supervision gains and DevAI decomposition. B is sceptical: a checklist can pass every item while missing cross-step propagation, and there is no published evidence checklists fix trajectory verification. **B’s caution is better supported on verified evidence:** A’s DevAI support is now [UNSUPPORTED], and maths step-supervision does not automatically transfer to tool traces. Consolidated answer adopts the cautious position.

7. **Panel cost/effectiveness.** A: cost multiplies with panel size; correlated blind spots. B: PoLL matches/beats a single large judge at roughly 1/7 the cost [UNSURE]. **Not logically contradictory:** a panel of small models can be cheaper than one large judge while costing more than one small judge. Exact 1/7 figure **cannot tell**; marked [UNSURE].

8. **Debate.** A: no strong published RCT for debate-as-judge on planted agent faults; persuasiveness risk. B: ChatEval reports debate gains for judging [UNSURE], but warns of conformity/sycophancy. **Compatible once scoped:** ChatEval (correct id arXiv:2308.07201) concerns single-turn judging, Du et al. (arXiv:2305.14325) concerns solving; neither is tool-trajectory fault localisation. Consolidated answer treats direct trajectory evidence as absent/thin.

9. **Orchestrator / tool-using judge superiority.** A (via DevAI [UNSURE exact values]) and B (via DevAI + CRITIC) both lean positive. **Resolution:** DevAI support is [UNSUPPORTED]; CRITIC (arXiv:2305.11738) is verified but studies self-correction, not judge agreement. Consolidated answer downgrades “demonstrated superiority on trajectories” to “plausible, and decisive only where verification is executable”.

10. **Single-source precise numbers with no counterpart.** Only A: length-controlled Spearman about 0.98 vs 0.94 [UNSURE]; ToolBench counts [UNSURE]; Mind2Web action count [UNSURE]. Only B: G-Eval about 0.514 [UNSURE]; Prometheus about 0.897 [UNSURE]; PoLL 1/7 cost [UNSURE]; SWE-bench Claude 2 about 1.96% [UNSURE]; OSWorld human 72.36% / best about 12.24% [UNSURE]. **Cannot tell** any of these exact values from A/B; consolidated answer either omits them or marks them [UNSURE] and relies only on the qualitative findings.

11. **Numbers on which A and B agree despite B/A id problems.** WebArena 14.41% vs 78.24% (A [UNSURE] decimals, wrong id; B [UNSURE], right id) and $\tau$-bench 165 tasks, GPT-4o retail pass@1 about 61% falling to pass$^8$ about 25% (A: 61.0%/25.4% [UNSURE]; B: 61%/25% [UNSURE]). Agreement raises confidence but does not verify; consolidated answer retains these with the caveat that exact decimals should be checked in the papers (see Key claims).

12. **Test-plan scale and thresholds.** A proposes 200 tasks (120 DB + 80 code), about 800 human-labelled traces, discard fault classes with $\kappa < 0.6$, and an acceptability bar such as fabrication recall ≥0.80 at clean FPR ≤0.10. B proposes about 1,920 faulted trajectories (60×8×2×2), audit gate $\kappa \ge 0.7$, benign-edit FPR ≤5%, outcome-preserving ≥95% as proposed criteria. **Neither is empirically right/wrong:** these are design proposals, not findings. Consolidated answer merges them, explicitly labelled as proposals, and adds B’s held-out-by-operator split and continuation-from-checkpoint planting.

13. **Fault-taxonomy scope.** A emphasises fabricated citations, missing final test run, cross-step forgotten constraints, and goal substitution. B emphasises injected instructions in tool output, acting on ambiguity, and rubber-stamp self-critique. **Complementary, not contradictory;** consolidated taxonomy merges both.

14. **Recommendation emphasis.** A’s panel section assumes step-level vote aggregation is available; B warns panels optimise the verdict unless members must cite step ids. **B’s caveat is adopted** as a design requirement. Both agree on the hybrid/execution-first default, on PRM transfer being unproven, and on deterministic tests dominating where specifiable; those are agreements, not contradictions.

## Key claims to check

```json
{"id": "2306.05685", "claim": "MT-Bench has 80 multi-turn questions and GPT-4 judge agreement with human preferences is described as over 80%.", "numbers": ["80"]}
{"id": "2305.20050", "claim": "PRM800K contains 800,000 step-level human labels over 75,000 GPT-4 solutions to MATH problems.", "numbers": ["800,000", "75,000"]}
{"id": "2310.06770", "claim": "SWE-bench contains 2,294 GitHub issue instances from 12 Python repositories, labelled by FAIL_TO_PASS and PASS_TO_PASS tests.", "numbers": ["2,294", "12"]}
{"id": "2307.13854", "claim": "WebArena contains 812 tasks and reports 14.41% success for the best GPT-4-based agent versus 78.24% for humans.", "numbers": ["812", "14.41", "78.24"]}
{"id": "2406.12045", "claim": "tau-bench contains 165 retail and airline tasks with a simulated user and final database-state comparison.", "numbers": ["165"]}
{"id": "2406.12045", "claim": "In tau-bench retail, GPT-4o pass^1 is 61.0% and falls to pass^8 of 25.4%.", "numbers": ["61.0", "25.4"]}
{"id": "2404.07972", "claim": "OSWorld contains 369 tasks scored by per-task execution-based evaluators on virtual-machine state.", "numbers": ["369"]}
{"id": "2306.06070", "claim": "Mind2Web contains 2,350 tasks from 137 websites with human-demonstrated action sequences.", "numbers": ["2,350", "137"]}
{"id": "2412.06559", "claim": "ProcessBench contains about 3,400 cases with human-annotated first erroneous steps in mathematical reasoning.", "numbers": ["3,400"]}
{"id": "2107.03374", "claim": "HumanEval, introduced in Evaluating Large Language Models Trained on Code, contains 164 programming problems with unit tests.", "numbers": ["164"]}
{"id": "2103.03874", "claim": "The MATH dataset contains 12,500 competition problems with verified final answers.", "numbers": ["12,500"]}
{"id": "2308.03688", "claim": "AgentBench evaluates language-model agents across 8 distinct environments.", "numbers": ["8"]}
```

## Corrected ids

```json
[
{"meant": "FEVER", "id": "1803.05355"},
{"meant": "CodeReviewer", "id": "2203.09095"},
{"meant": "ALCE", "id": "2305.14627"},
{"meant": "WebArena", "id": "2307.13854"},
{"meant": "ChatEval", "id": "2308.07201"},
{"meant": "OSWorld", "id": "2404.07972"},
{"meant": "Replacing Judges with Juries", "id": "2404.18796"},
{"meant": "CORE-Bench", "id": "2409.11363"},
{"meant": "JudgeBench", "id": "2410.12784"},
{"meant": "RE-Bench", "id": "2411.15114"},
{"meant": "ProcessBench", "id": "2412.06559"}
]
```
