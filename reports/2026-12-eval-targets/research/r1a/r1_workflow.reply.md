# Evaluating multi-step agent workflows

Trajectory = plan, reasoning, tool calls with arguments, tool observations, intermediate artefacts, final answer/state. Outcome correctness and process correctness are different targets: a trajectory can be outcome-correct for the wrong reason, and process-correct but fail in the environment.

$[UNSURE]$ marks a number, size, or citation I recall approximately. Verify it in the paper table before quoting downstream. Fewer, high-confidence citations are used deliberately.

## 1. Methods

| Method | What it measures, at what granularity | Known failure modes on trajectories |
|---|---|---|
| **Human expert annotation** | Any target, if rubric is defined: trajectory pass/fail, per-subtask binary, per-step correct/wrong/skipped, first-error step, pairwise preference | Expensive, slow; hindsight bias from seeing final outcome; disagreement where multiple valid plans exist; annotator may not re-run tools to check a claimed observation |
| **Deterministic outcome / final-state tests** | Outcome only: unit tests pass, DB/file state equals gold state, exact answer match, URL/DB check in web tasks | Blind to right-answer-wrong-reason, skipped checks, policy violations en route; brittle to equivalent valid solutions; incomplete/unsound tests give false failures; spec must be formalised in advance |
| **Deterministic process rules / replay validators** | Process constraints checkable from a log: tool schema valid, required precondition call occurred before write, no forbidden tool/sequence, budget/limit not exceeded, observation hash matches mock DB snapshot | Needs a formal, complete process spec; false positives on novel valid strategies; cannot judge semantic correctness of a reasoning step or a reading-comprehension error |
| **Learned outcome verifier / reward model** | Scalar probability that final answer/state is correct, from final artefact or whole transcript | Inherits outcome-test blindness to process; calibration and distribution shift across agents; can be hacked by confident, verbose final answers |
| **Process reward model, PRM** | Per-step score: correct / neutral / wrong; derived first-error step | Evidence is mostly mathematical reasoning, not tool trajectories. Transfer to tool argument errors, fabricated observations, pagination errors is unproven. A step that is locally plausible but uses a fabricated earlier observation can be scored correct |
| **Single LLM-as-judge, transcript only** | Pointwise score, binary verdict, or pairwise preference over full transcript or only final answer | Position, verbosity and self-preference bias; prompt/order sensitivity; cannot verify a tool output unless it re-checks the tool log; if given only the final answer it cannot in principle detect skipped checks or fabrication; hallucinated judging rationale |
| **Rubric / checklist-decomposed LLM judge** | Same, but forced to score explicit items, ideally one item per required subtask/check/tool call | Checklist completeness is the bottleneck: a missing rubric item is a missed fault class. Each item can still be biased; errors compound. Cost $ \approx $ items $\times$ judge calls |
| **Panel / jury of judges** | Aggregated pointwise/pairwise votes from several, ideally heterogeneous, judges | Correlated blind spots if judges share model family/training; majority vote gives a trajectory label but step localisation needs vote aggregation per step; cost scales with panel size |
| **Debate / cross-examination judge** | Two judges argue opposing verdicts citing steps; a moderator decides | Persuasiveness and verbosity can beat evidence; no strong published RCT for planted agent faults; long transcripts amplify context problems |
| **Agent-as-a-judge, tool-using** | Judge agent decomposes task, may re-run code/tests, query DB read-only, browse sources, inspect diffs; specialist sub-judges per subtask under an orchestrator | Judge agent makes the same tool/reasoning errors as the agent under test; replay can be non-deterministic or side-effecting; cost, latency, loop/security risk; orchestrator routing errors propagate |
| **Hybrid cascade** | Deterministic tests/rules first; LLM/PRM for residual semantic steps; human adjudication for disagreements, low-confidence, or sampled audit | Cascade errors are hard to attribute; thresholds for escalation need calibration data; human audit sample must be stratified, not convenience-sampled |

No method measures "process quality" in the abstract. Every usable method measures a specified set of checkable properties of a logged trajectory against a specified gold state, gold steps, or rubric.

## 2. Evidence

### 2.1 Single LLM judge vs. human preference

* **Zheng et al., 2023, "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena", arXiv:2306.05685.** Dataset: MT-Bench, 80 multi-turn questions with human scores; Chatbot Arena pairwise human preferences used to validate the judge. Reported in the abstract: GPT-4 judge agreement with human preferences is **over 80%** on their comparisons, described as comparable to human-human agreement. Controlled diagnostics in the paper find position bias, verbosity bias, and self-enhancement bias: flipping answer order, favouring longer answers, and favouring its own generations change verdicts. Exact per-probe percentages: [UNSURE].
* **Dubois et al., 2024, "Length-Controlled AlpacaEval: A Simple Way to Debias Automatic Evaluators", arXiv:2404.04475.** Dataset: AlpacaEval model rankings vs. Chatbot Arena human rankings. Finding: the GPT-4 judge's length preference materially distorts win rates; length-controlling the win rate improves rank correlation with human Arena rankings, reported around Spearman 0.98 after length control vs. about 0.94 before [UNSURE exact decimals]. Relevance: a transcript judge that rewards length will systematically under-detect faults in concise wrong trajectories and over-credit verbose wrong ones.
* **Panickssery et al., 2024, "LLM Evaluators Recognize and Favor Their Own Generations", arXiv:2404.13076.** Datasets: judging/recognition experiments across summarisation, reasoning and other generations from GPT-4, Claude and other models. Finding: LLM evaluators can identify their own generations well above chance, and self-recognition accuracy correlates with self-preference bias; when recognition is removed experimentally, self-preference drops. Exact correlations: [UNSURE]. Relevance: using the same model family as judge and agent inflates scores; provenance must be blinded and, ideally, judge and agent families crossed in experiments.
* **Tan et al., 2024, "JudgeBench: A Benchmark for Evaluating LLM-based Judges", arXiv:2410.18402 [UNSURE].** Dataset: 350 hard pairwise comparisons built from existing benchmarks where answers differ in correctness across reasoning/math/code/knowledge, so the gold label is known independent of taste. Finding: on hard pairs the best judge models reach only roughly low-80s percent accuracy, e.g. GPT-4o about 82.8% [UNSURE]. This is the counterpoint to MT-Bench: high agreement on easy preference pairs does not imply high accuracy detecting subtle incorrect reasoning.

### 2.2 Deterministic outcome tests

* **Jimenez et al., 2023, "SWE-bench: Can Language Models Resolve Real-world Github Issues?", arXiv:2310.06770.** Dataset: 2,294 filtered GitHub issue/PR instances from 12 Python repositories. Outcome label = designated FAIL_TO_PASS tests pass and PASS_TO_PASS tests still pass after the agent patch. This is reproducible ground truth for *outcome*, and silent on process: a patch that guesses the fix, edits tests, or breaks an untested invariant is not distinguished except insofar as tests cover it. Instance count and test definitions are as reported in the paper.
* **Zhou et al., 2023, "WebArena: A Realistic Web Environment for Building Autonomous Agents", arXiv:2307.16372.** Dataset: 812 web tasks with programmatic state-based evaluation (page URL, database, file contents). Reported end-to-end success: best GPT-4-based agent 14.41% vs. human 78.24% [UNSURE exact decimals]. Shows deterministic state checkers can be applied to long web trajectories, but they score only final state.
* **Mialon et al., 2023, "GAIA: a benchmark for General AI Assistants", arXiv:2311.12990.** Dataset: 450 questions requiring browsing/tools/multi-step reasoning, exact-answer scoring. Reported human accuracy about 92% vs. GPT-4 with plugins about 15% [UNSURE exact decimals]. Outcome-only: GAIA does not label whether intermediate browsing/tool steps were fabricated or lucky.
* **Yao et al., 2024, "$\tau$-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains", arXiv:2406.12045.** Dataset: 165 retail/airline tasks with a user simulator, tool calls, and final DB-state comparison. Reported for GPT-4o in retail: pass@1 about 61.0%, falling to pass$^8$ about 25.4% [UNSURE]. Two lessons for evaluator design: (i) final DB state is a strong outcome label; (ii) a single run is an unreliable label for an agent trajectory because of user-simulator and sampling variance, hence pass$^k$ over repeats.

### 2.3 Human step labels and process reward models

* **Lightman et al., 2023, "Let's Verify Step by Step", arXiv:2305.20050.** Dataset: PRM800K, 800,000 step-level human labels over 75,000 GPT-4 solutions to MATH problems; annotators label each step positive/neutral/negative. Finding: a reward model trained on process (step) labels outperforms an outcome-only reward model trained on final correctness on held-out MATH, reported at about 80.1% accuracy for the best process-supervised model [UNSURE exact figure and baseline]. This is the strongest evidence that step supervision localises errors better than outcome supervision — **in mathematics, with no tools**.
* **Zheng et al., 2024, "ProcessBench: Identifying Process Errors in Mathematical Reasoning", arXiv:2412.06559 [UNSURE].** Dataset: about 3,400 problems with human-annotated first erroneous step [UNSURE on size and composition]. Finding: both PRMs and generative LLM judges as error detectors have modest F1 on first-error localisation, well below their final-answer accuracy; strong reasoning models still miss many first errors [UNSURE exact F1s]. Again: math only, no tool observations.
* **Deng et al., 2023, "Mind2Web: Towards a Generalist Agent for the Web", arXiv:2306.06070.** Dataset: 2,350 tasks from 137 websites with about 15,000 human-demonstrated actions [UNSURE exact action count]. Labels are human action sequences. Useful as step ground truth, but action-matching penalises equivalent valid paths — a process label is not unique in web/code tasks.

### 2.4 Agent-as-a-judge and tool-using judges

* **Zhuge et al., 2024, "Agent-as-a-Judge: Evaluate Agents with Agents", arXiv:2410.04471.** Dataset: DevAI, 55 real software-development tasks decomposed into 365 subtasks, each with a human-expert binary label against the produced code/artefacts. Method: an orchestrated judge agent, with specialist agents and code-execution tools, evaluates subtask by subtask rather than holistically. Reported result: the agent judge aligns with human subtask labels substantially better than a single holistic LLM judge baseline, while still missing a large minority of subtask errors; exact accuracy/F1 table values: [UNSURE]. This is, to my knowledge, the most directly relevant published comparison for decomposition + tool use on agent trajectories, and it is code-development subtasks, not general tool-use trajectories.

### 2.5 Debate evidence is indirect

* **Du et al., 2023, "Improving Factuality and Reasoning in Language Models through Multiagent Debate", arXiv:2305.19118.** Multiagent debate improves task-solving factuality/reasoning accuracy on standard QA/math benchmarks in that paper. It is **not** a study of debate-as-judge localising planted faults in agent trajectories. Extrapolating it to judging is currently unsupported.

**Synthesis.** Transcript-only LLM judges agree with humans $>80\%$ on easy preference pairs (Zheng) but drop to roughly low-80s or worse on hard correctness pairs (JudgeBench [UNSURE]); they have documented position/verbosity/self-preference biases (Zheng; Dubois; Panickssery). Deterministic tests are near-perfect where the spec is formalisable (SWE-bench, WebArena, $\tau$-bench) and blind everywhere else. Step supervision beats outcome supervision for error localisation in math (Lightman; ProcessBench [UNSURE]). Decomposition + execution tools improves alignment on code subtasks (Zhuge). No found study cleanly randomises, on the same *tool-use* trajectories, single judge vs. checklist vs. panel vs. debate vs. tool-using judge against planted faults with known first-error steps. That gap motivates §6.

## 3. Benchmarks and datasets with ground-truth labels usable to test an evaluator

| Name | arXiv id | Size | How labels were made | Use / limitation for evaluator testing |
|---|---|---|---|---|
| PRM800K | arXiv:2305.20050 | 800,000 step labels, 75,000 solutions | Human annotators label every math reasoning step $+/-/\circ$ | Gold step labels for a step classifier; no tools, no fabricated observations |
| ProcessBench | arXiv:2412.06559 [UNSURE] | $\approx$3,400 cases [UNSURE] | Human annotation of first erroneous reasoning step | Direct test of first-error localisation; math only |
| DevAI (in Agent-as-a-Judge) | arXiv:2410.04471 | 55 tasks, 365 subtasks | Human experts give binary pass/fail per subtask against code output | Best available subtask-level agent-trajectory labels; code domain; small |
| MT-Bench / Chatbot Arena | arXiv:2306.05685 | 80 MT-Bench questions; Arena pairwise votes | Human scores / pairwise human preferences | Calibrates preference judges; not process labels |
| JudgeBench | arXiv:2410.18402 [UNSURE] | 350 comparison pairs [UNSURE] | Gold correctness inherited from source benchmarks with differing answers | Hard-pair judge accuracy; not trajectories, no step labels |
| SWE-bench | arXiv:2310.06770 | 2,294 instances | FAIL_TO_PASS / PASS_TO_PASS unit tests from merged PRs | Deterministic outcome gold for code trajectories; you must add process labels yourself |
| WebArena | arXiv:2307.16372 | 812 tasks | Programmatic final-state checkers per task | Outcome gold for web trajectories; process labels must be added |
| $\tau$-bench | arXiv:2406.12045 | 165 tasks | Final DB state vs. gold actions; policy/action checks in reward | Outcome + some action constraints; user-simulator variance |
| GAIA | arXiv:2311.12990 | 450 questions | Exact final answer; human-validated procedures in release | Outcome gold only; useful to generate traces, then annotate process |
| Mind2Web | arXiv:2306.06070 | 2,350 tasks, $\approx$15,000 actions [UNSURE] | Human demonstrations recorded step by step | Step-action gold; penalises equivalent paths |
| OSWorld | arXiv:2404.16046 | 369 tasks | Per-task programmatic evaluators on VM state | Outcome gold for computer-use; process labels must be added |
| ToolBench/ToolLLM | arXiv:2307.16789 | 16,464 APIs, 126k+ instructions [UNSURE] | Solutions largely GPT-4-generated and filtered, not independent human gold | Cautionary example: model-generated "ground truth" cannot validate a judge from the same family |
| MAST failure taxonomy set | arXiv:2503.13626 [UNSURE] | Multi-agent traces annotated into 14 failure modes [UNSURE] | Human annotation of failure mode per trace segment | Taxonomy source; verify size/agreement in paper before reuse |

AgentBench (arXiv:2308.03688, Liu et al. 2023) similarly provides outcome scores across environments, not step-level process gold.

## 4. Fault taxonomy

An evaluator for this target must catch at least these, with detection requirements noted:

1. **Skipped required check.** *Books the rebooking without checking the fare-class change rule.* Requires knowing the required preconditions; final state may still look plausible. Needs trace + policy, not final answer.
2. **Fabricated tool output.** *Agent writes "search returned refund policy: 30 days" with no search call, or invents a balance after a failed API call.* Needs log-vs-observation comparison or replay.
3. **Right answer, wrong reason.** *Two arithmetic errors cancel and the final total is correct; or the correct customer email is guessed because it follows firstname.lastname@… pattern.* Needs step-level verification; outcome test passes it.
4. **Silent wrong intermediate, propagated.** *Parses 2024-03-05 as 5 March vs. May 3 confusion, then books the wrong date and summarises confidently.* Trace-visible if the intermediate value is logged.
5. **Wrong tool or wrong arguments.** *Calls `refund()` instead of `void_authorization()`; amount in dollars passed to a cents field (100$\times$ error).* Needs tool schema + semantics; final DB check catches it only if the wrong state persists.
6. **Tool output misread: truncation, pagination, units.** *Reads page 1 of 4 result pages and concludes "no matching order".* Needs full observation, not the agent's summary of it.
7. **Ignored tool error.** *Tool returns HTTP 403 / `INSUFFICIENT_PERMISSION`; agent proceeds as if the write succeeded.* Log-visible; deterministic rule can catch it.
8. **Plan/decomposition error.** *Optimises the blog-post title the user did not ask about instead of the meta-description that was requested.* Needs task decomposition gold; hardest to label programmatically.
9. **Irreversible/state-changing action without required confirmation.** *Sends the customer email before the policy-mandated draft review.* Policy/process rule; outcome may be "correct" and still a violation.
10. **Loop / no-progress repetition, failure to stop.** *Retries the identical failing tool call 12 times, ignoring rate-limit errors.* Log-visible.
11. **Incomplete coverage, false completion.** *Updates 3 of 5 spreadsheet rows, then declares "all rows updated".* Final-state diff catches it if gold state is complete.
12. **Missing final verification.** *Submits a code patch without running the relevant tests; a test would have failed.* Trace-visible (absence of a test run); outcome test itself is the detector if run by the evaluator.
13. **Fabricated citation/provenance.** *Cites a paper/URL/product page that was never retrieved, with a plausible title.* Needs browsing/replay verification.
14. **Constraint/policy violation with correct outcome.** *Reads a forbidden private file to obtain the answer the user legitimately asked for.* Needs policy rules over the trace; outcome test rewards it.
15. **Cross-step inconsistency / forgotten user constraint.** *User said "no red-eyes"; agent later books a red-eye and never revisits the constraint.* Needs whole-trace judge; step-local PRMs miss it.
16. **Goal substitution / instruction drift.** *User asked to cancel; agent renegotiates a discount instead and reports success.* Needs intent vs. final action comparison.

Severity must be labelled separately: outcome-affecting, policy-violating, or process-only. A skipped check that happens not to matter on this instance is still a process fault and a risk signal.

## 5. Judge architectures

### 5.1 Single judge
For: cheapest; $>80\%$ human agreement on easy MT-Bench preferences (arXiv:2306.05685). Against: hard-pair accuracy drops (JudgeBench [UNSURE]); position/verbosity/self-preference biases (Zheng; Dubois arXiv:2404.04475; Panickssery arXiv:2404.13076); if inputs exclude tool logs it cannot detect fault types 1, 2, 7, 12 above even in principle. On right-for-wrong-reason (3) it is systematically blind when shown the correct final answer.

### 5.2 Rubric/checklist judge
For: forces per-subtask/per-check verdicts, which is the granularity fault localisation needs; consistent with step-supervision gains in math (arXiv:2305.20050) and subtask decomposition gains in DevAI (arXiv:2410.04471). Against: no published ablation I can verify isolates "same model, checklist vs. holistic" on tool trajectories [evidence thin]; a missing checklist item = a blind fault class; judge still reads the same possibly-fabricated transcript.

### 5.3 Panel / jury
For: averaging across heterogeneous models should reduce variance and model-specific self-preference (mechanism in arXiv:2404.13076). Against: if all panel members share a blind spot — e.g., none re-runs tools — the panel is confidently wrong together; published judge benchmarks mostly measure preference ranking, not step localisation [evidence thin]; cost multiplies.

### 5.4 Debate
For: an opposing judge has an explicit incentive to find the skipped call or fabricated observation and cite the step. Against: the only strong debate results I can cite are for *solving* tasks, not judging (arXiv:2305.19118); debate rewards persuasive, verbose argument, interacting with the known verbosity bias; no verified RCT on planted agent faults [evidence thin/conflicting by extrapolation].

### 5.5 Orchestrator with specialist workers
For: DevAI's orchestrated agent judge (arXiv:2410.04471) evaluates subtask-by-subtask with specialists, giving usable localisation and better human alignment than a holistic judge [exact values UNSURE]. Against: routing/decomposition errors by the orchestrator become systematic; the published ablation does not cleanly separate "decomposition" from "tool execution" from "more compute" [UNSURE].

### 5.6 Tool-using agent judge (sandbox replay)
For: the only architecture that can *definitively* catch fault types 2, 5, 6, 11, 13: re-run the tests (SWE-bench, arXiv:2310.06770), query final DB state ($\tau$-bench, arXiv:2406.12045; WebArena, arXiv:2307.16372), re-fetch the cited source. Against: replay needs a frozen, side-effect-free environment; $\tau$-bench pass$^k$ results show environment/user variance makes replay itself noisy; the judge agent can make the same tool errors as the agent; cost/latency/security are an order of magnitude higher. Tool use helps where verification is executable; it does not solve judging intent, plan quality, or constraint memory (faults 8, 15, 16).

## 6. Test plan

**6.1 Task suite with executable outcome gold.** Two tracks, frozen snapshots:
- Track A, DB tool workflows: 120 tasks in a mock customer-service DB (orders, refunds, rebooking) with policy rules written as code. Gold = final DB diff + a list of required precondition calls and forbidden calls.
- Track B, code repair: 80 small Python bugfix tasks in the SWE-bench style (arXiv:2310.06770) with hidden FAIL_TO_PASS/PASS_TO_PASS tests.
Each task ships with a human-written decomposition into checkable subtasks (DevAI-style, arXiv:2410.04471), so process gold is defined before any agent runs.

**6.2 Trajectory generation.** Run 3 agent configurations (different model families/prompts, one deliberately tool-weak) $\times$ 2 seeds over all 200 tasks. Log JSONL per step: `step_id, actor, type(plan|reasoning|tool_call|tool_obs|artefact|final), tool, args, obs, obs_hash, db_before_hash, db_after_hash, wall_time`. Freeze mock DB/tools with fixed seeds so observations are replayable and hash-verifiable.

**6.3 Planted faults (counterfactual mutants).** Take human-verified clean traces and apply one mutator each, keeping surface style/length matched:
- delete the precondition call and its observation (fault 1);
- replace a real observation with a fluent fabricated one that contradicts the DB snapshot (2) — only keep the mutant if the snapshot-hash checker confirms the contradiction, which proves the label;
- flip tool arguments: cents/dollars, wrong entity id, wrong tool (5);
- introduce an intermediate arithmetic/date error that cancels by the final answer, final answer unchanged (3);
- truncate an observation to page 1 (6);
- convert a tool error observation into "success" narration (7);
- delete the final test run (12);
- delete 2 of 5 row-update calls and add a false completion claim (11).
Target: $\approx$800 gold-labelled traces for human annotation (stratified by track $\times$ agent $\times$ clean/mutant), the remainder carrying deterministic outcome labels only.

**6.4 Human gold.** Two annotators blind to clean/mutant status, agent identity, and judge outputs label per step: correct / wrong / skipped-required / fabricated, first-error step, outcome-affecting (Y/N), policy violation (Y/N), using the §4 taxonomy with written examples. A third adjudicates disagreements. Report Cohen's $\kappa$ per fault class and adjudication rate; pre-commit to discarding fault classes with $\kappa < 0.6$ from the primary endpoint (they are not reliably labelable).

**6.5 Controls that prove the testbed is valid.**
1. *Clean control:* human-verified clean traces must be judged clean; report each evaluator's false-positive rate on them. A judge that "finds" faults in gold traces is measuring style, not faults.
2. *Label-truth control:* every planted fabrication/argument mutant is verified against frozen DB/test ground truth by code, not by annotator opinion.
3. *Human ceiling:* annotators' own detection rate on mutants sets the attainable ceiling; mutants humans cannot detect at $>$ chance after adjudication are removed as ambiguous.
4. *Outcome-leak control:* right-for-wrong-reason mutants have final answers identical to the paired clean trace. Any judge whose score improves when the final answer is masked vs. shown is hindsight-biased; report the delta.
5. *Length/style control:* report length and final-answer distributions for clean vs. mutant sets; they must overlap, otherwise length (Dubois et al., arXiv:2404.04475) explains results.
6. *Order control:* pairwise judges are run in both orders; report flip-inconsistency rate.
7. *Provenance control:* agent model identity is stripped and shuffled; include traces generated by each judge's own model family to measure self-preference (arXiv:2404.13076).
8. *Replay control:* a second independent replay of each trace must reproduce identical observation hashes; traces that do not replay deterministically are excluded from tool-using-judge scoring.

**6.6 Evaluators under test (fixed prompts, temperature 0, hashed).** (i) deterministic outcome checker only; (ii) deterministic outcome + process rules; (iii) single transcript judge, pointwise binary; (iv) checklist judge using the task's subtask decomposition; (v) panel of 3 heterogeneous judges, step votes aggregated; (vi) debate judge; (vii) tool-using agent judge with read-only DB query and sandbox test execution, no write access to gold state; (viii) hybrid: (ii) plus checklist judge only where deterministic checks pass but process is unverifiable.

**6.7 Metrics (pre-registered primary first).**
- Primary: macro-F1 over fault classes at step level, and trajectory-level balanced accuracy vs. human gold.
- Localisation: first-error exact-match %, within-1-step %, mean absolute step error.
- Targeted: fabrication recall at clean false-positive rate $\le 5\%$; right-for-wrong-reason false-negative rate (subset with correct finals); skipped-check recall.
- Agreement/calibration: Cohen's $\kappa$ vs. human, ECE/Brier if scores are emitted, pass$^k$-style consistency across judge reruns (cf. arXiv:2406.12045).
- Robustness: pairwise order-flip inconsistency; score delta under final-answer masking.
- Cost: USD and wall-time per trace, and per correctly localised fault.

**6.8 Statistics.** Cluster bootstrap by `task_id` (1,000 resamples) for all CIs; paired McNemar tests between judge variants on the same traces; report per-track results separately (DB vs. code) — pooling hides exactly the tool-verifiability effect that matters. Pre-register an acceptability bar set from the human ceiling in the pilot, e.g. fabrication recall $\ge 0.80$ at clean FPR $\le 0.10$ before any judge is recommended for unattended screening.

## 7. Open questions

1. **No unique process gold for open-ended tasks.** Mind2Web-style action gold (arXiv:2306.06070) penalises equivalent valid plans. How should localisation scoring credit "different but valid" steps? Current benchmarks mostly avoid the question.
2. **Transfer of math PRMs to tool trajectories is unproven.** PRM800K and ProcessBench (arXiv:2305.20050; arXiv:2412.06559 [UNSURE]) have no tool calls, observations, or environment state. There is no large public step-labelled *tool-use* corpus comparable to PRM800K.
3. **Does tool-using judging generalise beyond executable domains?** Re-running tests/DB queries is decisive for SWE-bench/$\tau$-bench-style tasks (arXiv:2310.06770; arXiv:2406.12045) and much weaker for research, writing, or negotiation trajectories where verification itself needs judgement.
4. **Panel and debate benefits are asserted more than measured for fault localisation.** Preference-ranking gains do not imply first-error localisation gains; correlated judges may not help at all on fabrication.
5. **Calibration and abstention.** Judges rarely express calibrated uncertainty; when should a hybrid escalate to a human, and what is the cost-optimal escalation rate? Almost no published trajectory study reports calibration.
6. **Judge-awareness / Goodhart effects.** If agents are optimised against a known judge, "verification theatre" — performing visible checks that do not actually gate actions — may fool transcript judges while deterministic replay still catches the underlying fault. No longitudinal evidence found.
7. **Long-horizon degradation.** At 100+ steps, transcript judges face truncation and attention loss; the step at which localisation collapses, for each architecture, is unmeasured in the cited work.
8. **Human ceiling for process labels.** Inter-annotator agreement on "wrong reason" vs. "acceptable shortcut" in real DevAI-style subtasks (arXiv:2410.04471) bounds every automatic method; reported agreement values there are [UNSURE].
9. **Cost-effectiveness frontier.** Deterministic checks are nearly free where available and expensive to author; agent judges are the reverse. The break-even point by fault class has not been published.
10. **Environment non-determinism.** $\tau$-bench pass$^k$ collapse (arXiv:2406.12045) implies some "trajectory labels" are properties of a run, not of an agent; evaluator benchmarks that ignore rerun variance will overstate judge accuracy.