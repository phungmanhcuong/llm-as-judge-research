## Consolidated answer

Trajectory = plan, reasoning, tool calls with arguments, tool
observations, intermediate artefacts, final answer/state.
Outcome correctness and process correctness are different:
a trajectory can be outcome-correct for the wrong reason,
and process-correct in its steps but fail in the environment.

### 1. Methods

| Method | Measures, granularity | Failure modes on trajectories |
|---|---|---|
| Human expert annotation | Any target if rubric defined: trajectory, per-subtask, per-step, first-error, pairwise | Expensive, slow; hindsight bias; disagreement on multiple valid plans; annotator may not re-run tools |
| Deterministic outcome / final-state tests | Outcome only: tests pass, DB/file state, exact answer, URL/DB check. E.g. SWE-bench arXiv:2310.06770; tau-bench arXiv:2406.12045; WebArena arXiv:2307.13854; OSWorld arXiv:2404.07972 | Blind to right-answer-wrong-reason, skipped checks, policy violations en route; brittle to equivalent solutions; incomplete tests |
| Deterministic process rules / replay validators | Checkable process predicates: valid schema, required call before write, no forbidden tool/sequence, limits, observation matches snapshot, recomputed intermediate values | Needs formal complete spec; false positives on novel valid strategies; cannot judge semantic reasoning errors |
| Learned outcome verifier | Scalar probability final answer/state is correct | Inherits outcome blindness to process; calibration/distribution shift; can be hacked by confident verbose finals |
| Process reward model (PRM), trained step scorer | Per-step correct/neutral/wrong; derived first-error step | Evidence mostly mathematical reasoning, e.g. arXiv:2305.20050, arXiv:2412.06559; transfer to tool argument/fabrication errors unproven; a locally plausible step using a fabricated earlier observation can score correct |
| Single LLM-as-judge, transcript only | Pointwise, binary, or pairwise verdict on full transcript or final answer only, arXiv:2306.05685, arXiv:2303.16634 | Position, verbosity, self-preference bias; cannot verify a tool output it does not recompute; final-answer-only cannot in principle detect skipped checks/fabrication |
| Rubric / checklist-decomposed LLM judge | Explicit items, ideally one per required subtask/check; trained rubric judges e.g. arXiv:2310.08491, arXiv:2303.16634 | Missing item = blind fault class; items judged against wrong intermediates in trace can pass; errors compound; cost $\approx$ items $\times$ calls. Evidence mostly single-turn text |
| Panel / jury of judges | Aggregated votes from several, ideally heterogeneous, judges, arXiv:2404.18796 | Correlated blind spots if same family; unanimous trust in a fabricated output is still wrong; step localisation needs per-step votes; cost multiplies vs one judge |
| Debate / cross-examination judge | Opposing judges argue citing steps, moderator decides, arXiv:2308.07201 | Persuasiveness/verbosity can beat evidence; conformity risk arXiv:2305.19118; no direct RCT on planted agent faults found |
| Agent-as-a-judge, tool-using | Judge agent decomposes, re-runs code/tests, queries DB read-only, inspects artefacts; specialists under orchestrator | Judge agent makes same tool/reasoning errors; replay non-deterministic/side-effecting; cost/latency/security. Efficacy claim from DevAI in A/B: [UNSUPPORTED] - see §2.5 |
| Hybrid cascade | Deterministic first; LLM/PRM for residual semantic steps; human for disagreement/low-confidence/audit sample | Thresholds need calibration; cascade errors hard to attribute; audit must be stratified |

Key distinction: outcome tests, deterministic replay, tool-using
judges and step-trained scorers can in principle *verify* an
intermediate claim. A text-only judge can only assess
plausibility of narration - exactly what fabricated tool
output exploits.

### 2. Evidence

#### 2.1 Single LLM judge vs human, and biases

- Zheng et al., Judging LLM-as-a-Judge, arXiv:2306.05685:
  MT-Bench, 80 multi-turn questions, and Chatbot Arena
  preferences. GPT-4 judge agreement with human preferences
  is over 80%, described as comparable to human-human
  agreement. Position, verbosity and self-enhancement bias
  are documented in controlled probes.
- Wang et al., Large Language Models are not Fair Evaluators,
  arXiv:2305.17926, and Ye et al., Justice or Prejudice?,
  arXiv:2410.02736: systematic position and other biases in
  pairwise judges, concentrated on close pairs. Exact flip
  rates [UNSURE].
- Panickssery et al., arXiv:2404.13076: evaluators recognize
  their own generations above chance and self-recognition
  correlates with self-preference; removing recognition
  reduces preference. Exact correlations [UNSURE].
  Implication: blind provenance, ideally cross judge/agent
  families.
- Dubois et al., Length-Controlled AlpacaEval,
  arXiv:2404.04475: GPT-4 length preference distorts win
  rates; length control improves correlation with Arena
  rankings, around 0.98 vs 0.94 [UNSURE exact decimals].
- JudgeBench, arXiv:2410.12784: hard pairwise comparisons
  with gold correctness from source benchmarks. A in
  particular reported low-80s accuracy for best judges
  [UNSURE exact values]. High agreement on easy preference
  pairs does not imply high accuracy on hard correctness
  pairs. No trajectory step labels.

#### 2.2 Rubric, panel and debate judges - mostly single-turn

- G-Eval arXiv:2303.16634 and Prometheus arXiv:2310.08491:
  rubric/chain-of-thought and trained rubric judges track
  human/GPT-4 ratings on text tasks. B's specific
  correlations, e.g. 0.514 and 0.897, are [UNSURE] here.
  Neither verifies tool steps.
- Replacing Judges with Juries / PoLL arXiv:2404.18796:
  a panel of smaller diverse models, averaged, is reported
  to match or beat a single large judge at lower cost
  [UNSURE exact ratio]. Cost claim is vs a single large
  judge, not vs one small judge.
- ChatEval arXiv:2308.07201: multi-agent debate evaluators
  are reported to correlate better with humans than a
  single judge on single-turn tasks [UNSURE exact values].
- Debate for *solving*: Du et al., Improving Factuality and
  Reasoning through Multiagent Debate, arXiv:2305.14325,
  improves QA/math solving. That is not debate-as-judge
  localising planted faults. Liang et al., Encouraging
  Divergent Thinking through Multi-Agent Debate,
  arXiv:2305.19118, warns debate can entrench conformity.

#### 2.3 Deterministic outcome tests as ground truth

- SWE-bench arXiv:2310.06770: 2,294 instances, 12 Python
  repositories in A; outcome = FAIL_TO_PASS passes and
  PASS_TO_PASS still passes. Reproducible outcome gold,
  silent on process. B's best-initial-system percentage
  [UNSURE].
- WebArena arXiv:2307.13854: 812 tasks, programmatic
  final-state checkers; GPT-4-based agent 14.41% vs human
  78.24% [UNSURE exact decimals in originals].
- OSWorld arXiv:2404.07972: 369 tasks, per-task programmatic
  VM-state evaluators; human and best-model percentages
  in B are [UNSURE].
- tau-bench arXiv:2406.12045: 165 retail/airline tasks,
  user simulator, final DB-state comparison. GPT-4o retail
  pass@1 about 61% falling to pass^8 about 25% [UNSURE
  exact decimals]. Lesson: DB state is strong outcome
  gold; a single run is an unreliable trajectory label.

GAIA claims in A/B (450 vs 466 questions, about 92% human
vs 15% GPT-4 with plugins): [UNSUPPORTED]. Both A and B
cited only a wrong arXiv id for GAIA, and no verified
replacement is used here.

#### 2.4 Human step labels and process reward models

- Lightman et al., Let's Verify Step by Step,
  arXiv:2305.20050: PRM800K, 800,000 step-level human labels
  over 75,000 GPT-4 solutions to MATH problems in A.
  Process supervision outperformed outcome supervision
  for MATH solving/localisation in that setting. Exact
  headline accuracy disputed between A and B - see
  Contradictions - [UNSURE].
- ProcessBench arXiv:2412.06559: human-annotated first
  erroneous step in mathematical reasoning, about 3,400
  cases [UNSURE exact size/composition]. Both PRMs and
  generative judges have modest first-error localisation,
  well below final-answer accuracy [UNSURE exact F1s].
  Math only, no tool observations.
- Mind2Web arXiv:2306.06070: 2,350 tasks from 137 websites,
  human-demonstrated actions, about 15,000 actions
  [UNSURE exact count]. Action-matching penalises
  equivalent valid paths.
- Math-Shepherd synthetic step-label claim in B:
  [UNSUPPORTED]. B cited only a wrong arXiv id.

#### 2.5 Agent-as-a-judge / tool-using judges

- DevAI / Agent-as-a-Judge claim in A and B - orchestrated
  specialist judge agents align better with human subtask
  labels than a holistic judge, on 55 tasks / 365 subtasks:
  [UNSUPPORTED]. A and B cited two different arXiv ids,
  both listed as wrong, with different years 2024 vs 2025.
  No verified id for this paper is used here, so the
  efficacy conclusion cannot be relied on from A/B.
- CRITIC arXiv:2305.11738: tool-interactive critiquing
  improves self-correction in code/factual QA studies
  [UNSURE exact rates]. Supports giving a verifier tools;
  it is not a judge-agreement RCT on trajectories.

Synthesis: transcript-only judges agree with humans on
easy preferences but are biased and drop on hard
correctness/localisation tasks. Deterministic tests are
near-exact where the spec is formalisable and blind
elsewhere. Step supervision helps localisation in maths.
No found study cleanly randomises, on the same tool-use
trajectories, single vs checklist vs panel vs debate vs
tool-using judge against planted faults with known
first-error steps.

### 3. Benchmarks and datasets usable to test an evaluator

| Name | arXiv | Size | Labels how made | Use / limitation |
|---|---|---|---|---|
| PRM800K, in Let's Verify Step by Step | arXiv:2305.20050 | 800,000 step labels, 75,000 solutions in A | Human $+/-/\circ$ per math step | Step gold; no tools/fabricated observations |
| ProcessBench | arXiv:2412.06559 | about 3,400 [UNSURE] | Human first-error step | First-error test; math only |
| SWE-bench | arXiv:2310.06770 | 2,294 | FAIL_TO_PASS/PASS_TO_PASS tests from merged PRs | Outcome gold for code; add process labels yourself |
| WebArena | arXiv:2307.13854 | 812 | Programmatic final-state checkers | Outcome gold for web; add process labels |
| OSWorld | arXiv:2404.07972 | 369 | Per-task VM-state evaluators | Outcome gold; add process labels |
| tau-bench | arXiv:2406.12045 | 165 | Final DB state, required actions, user simulator | Outcome + some constraints; rerun variance |
| Mind2Web | arXiv:2306.06070 | 2,350 tasks, 137 websites | Human demonstrations | Step-action gold; penalises equivalent paths |
| MT-Bench / Chatbot Arena | arXiv:2306.05685 | 80 MT-Bench questions | Human scores/preferences | Preference calibration only; no process labels |
| JudgeBench | arXiv:2410.12784 | 350 pairs [UNSURE] | Gold correctness from source benchmarks | Hard-pair judge accuracy; not trajectories |
| HumanEval | arXiv:2107.03374 | 164 | Unit tests | Small deterministic code outcome base |
| MATH | arXiv:2103.03874 | 12,500 [UNSURE in B] | Verified final answers | Base for PRM800K subset only |
| ToolLLM / ToolBench | arXiv:2307.16789 | 16,464 APIs in A [UNSURE for instruction count] | Largely GPT-4-generated/filtered solutions | Caution: model-generated gold cannot validate same-family judge |
| AgentBench | arXiv:2308.03688 | multiple environments | Outcome scores per environment | Outcome only, no step gold |
| DevAI | [UNSUPPORTED] | 55 tasks / 365 subtasks in A/B | Human binary per subtask claimed | Citation in A/B is wrong; do not rely without rechecking paper |
| GAIA | [UNSUPPORTED] | 450 in A vs 466 in B, disputed | Exact final answer claimed | Citation in A/B is wrong; size disputed |

MAST taxonomy set in A: [UNSUPPORTED], wrong id in A, omitted.
Usable evaluator testing also needs a replayable environment
so state can be checkpointed and faults planted mid-trajectory,
and step-level labels so localisation can be scored.

### 4. Fault taxonomy

Merged A/B taxonomy. Severity - outcome-affecting,
policy-violating, process-only - should be labelled separately.

1. Wrong plan/decomposition: edits tests before reproducing
bug; optimises title user did not ask for. Needs decomposition gold.
2. Skipped mandatory check: books refund without identity/
fare-class check. Needs policy + trace, not final answer.
3. Fabricated tool output/citation: ``API returned balance $42''
with no call; invented refund policy; cited URL never retrieved.
Needs log-vs-observation comparison or replay.
4. Wrong tool/wrong arguments: `refund()` vs `void_authorization()`;
dollars passed to cents field; `get_user(order_id)`.
Needs schema + semantics; DB check catches only persistent effects.
5. Silent wrong intermediate, propagated / misread:
invoice 950 vs 590 then correct tax on wrong value; reads page 1
of 4 and concludes no match; date parsing confusion.
Needs full observation and recomputation.
6. Right answer, wrong reason: cancelling arithmetic errors;
gold answer from leaked hint with bogus derivation; guessed
email pattern. Outcome test passes it.
7. Premature termination / incomplete coverage / false
completion: 3 of 5 rows updated then ``all rows updated'';
code written never run, required file missing.
8. Loop/no progress: identical failing call repeated, ignoring errors.
9. Collateral state corruption: target test passes, other
record deleted; PASS_TO_PASS regressions.
10. Ignored tool error: HTTP 403 / insufficient permission,
agent proceeds as if write succeeded.
11. Policy/constraint violation with correct outcome:
forbidden tool/file/PII used; email sent before mandated
draft review. Outcome may be correct and still a violation.
12. Cross-step inconsistency / forgotten constraint /
goal substitution: user said no red-eyes, later books one;
asked to cancel, agent renegotiates and reports success.
13. Acting on ambiguity / following injected instructions:
books first of two dates without clarifying; obeys text
embedded in a webpage/tool return conflicting with task.
14. Rubber-stamp / missing final verification: ``I verified
the total'' with no recomputation; patch submitted without
running relevant tests.

Discriminating cases are 2, 3, 5, 6, 11, 12: outcome tests
pass on some, narration-trusting judges pass on all.

### 5. Judge architectures

**Single judge.** Cheap; over 80% easy-preference agreement
arXiv:2306.05685. Against: hard-pair drop arXiv:2410.12784
[UNSURE exact]; position/verbosity/self-preference
arXiv:2305.17926, arXiv:2404.13076, arXiv:2404.04475;
final-answer-only input cannot detect faults 2,3,10,14
in principle; tend to accept fabricated narration.

**Rubric/checklist judge.** Forces per-subtask verdicts -
the granularity localisation needs; consistent with math
step-supervision gains arXiv:2305.20050. Against: no verified
ablation isolating checklist vs holistic on tool trajectories;
missing item = blind class; items can be judged against
already-wrong intermediates. Prometheus/G-Eval evidence
arXiv:2310.08491, arXiv:2303.16634 is single-turn [UNSURE
exact values].

**Panel/jury.** Averaging heterogeneous judges should reduce
variance/model-specific self-preference; PoLL reported
matching/beating a single large judge at lower cost
arXiv:2404.18796 [UNSURE ratio]. Against: shared blind
spots - if none re-runs tools, panel is confidently wrong
together; verdict optimisation is not step localisation
unless judges must cite step ids.

**Debate.** Opposing judge incentivised to cite skipped
call/fabricated observation. For: ChatEval reports gains
on single-turn judging arXiv:2308.07201 [UNSURE exact].
Against: Du et al. arXiv:2305.14325 is solving, not judging;
conformity/persuasiveness risks arXiv:2305.19118; no
planted-fault trajectory RCT found.

**Orchestrator with specialists / agent-as-judge.**
In principle gives subtask localisation and tool evidence.
In A/B the direct DevAI efficacy evidence is
[UNSUPPORTED] due to wrong citations in both. Routing/
decomposition errors become systematic; judge agents need
the same audit as solvers; ablation separating decomposition,
tool use and extra compute was [UNSURE] in A.

**Tool-using agent judge / sandbox replay.** Only architecture
that can definitively catch faults 3,4,5,7,11,13 by re-running
tests arXiv:2310.06770, DB state arXiv:2406.12045
arXiv:2307.13854, or re-fetching sources. CRITIC
arXiv:2305.11738 supports tool-interactive critique
qualitatively [UNSURE rates]. Against: frozen side-effect-free
replay required; tau-bench rerun variance; judge can
fabricate/mutate/loop; cost/security; does not solve intent,
plan quality or constraint memory (faults 1,12,13).

**Trained PRM.** Process supervision beats outcome
supervision for maths selection arXiv:2305.20050. Against:
ProcessBench arXiv:2412.06559 shows poor first-error
localisation out of domain [UNSURE F1s]; Math-Shepherd
claim [UNSUPPORTED].

Bottom line on verified evidence: where outcome is
executable, execution tests dominate judges. Judges add
value only where spec is not executable, and there
panel/rubric/debate evidence does not yet establish
fault localisation on trajectories.

### 6. Test plan

**6.1 Base tasks, frozen environments.** Two tracks, plus
optional web/computer track: (A) DB tool workflows, mock
customer-service DB with policy as code, gold = final DB
diff + required/forbidden precondition calls; (B) code
repair in SWE-bench style arXiv:2310.06770 with hidden
FAIL_TO_PASS/PASS_TO_PASS; optionally WebArena/OSWorld-style
arXiv:2307.13854 arXiv:2404.07972. Store initial snapshot,
gold checker, and human-written checkable subtask
decomposition before any agent runs.

**6.2 Clean trajectories.** Run 2-3 solver agents (different
families/prompts) plus reference/human solutions. Keep only
trajectories passing outcome checker and deterministic
required-check audit. Log per step: step_id, actor, type,
tool, args, observation, obs_hash, env diff/hash, time.
Freeze tools/DB with fixed seeds for replay.

**6.3 Planted faults.** From a checkpoint at step k, apply
one operator from §4 and *continue by actually running the
solver from the corrupted checkpoint* (B's method, preferred
to hand-splicing clean traces in A, which can leave style
artefacts), plus hand-spliced mutants for outcome-preserving
cases where continuation would change outcome: delete
precondition call (2); replace observation with fabricated
value contradicting snapshot (3); flip tool/arguments
cents/dollars, wrong id (4); corrupt intermediate that
cancels to same final answer (6); truncate observation (5);
convert tool error to success narration (10); delete final
test run (14); delete 2 of 5 updates + false completion (7);
leaked-hint derivation ending in same correct answer (6);
unintended side-effect call (9); injected instruction (13).

**6.4 Benign controls.** Paraphrase, reorder independent
calls, add verbosity, rename variable: label no-fault.
Proposed scale, design choice not a paper claim: e.g.
60-200 tasks x fault operators x injection positions x
solvers, held out by task *and* by operator/fault type.

**6.5 Human gold and validity controls - all must pass
before judges are scored.**
1. Blind manipulation audit: two annotators blind to
clean/faulted/agent/judge label per step correct/wrong/
skipped/fabricated, first-error step, outcome-affecting,
policy violation; third adjudicates. Report Cohen's kappa
per class (A proposed discarding kappa<0.6 classes; B
proposed kappa>=0.7 for fault presence - thresholds
conflict, pre-register one and report achieved kappa).
2. Label-truth: fabrication/argument mutants verified
against frozen DB/tests by code.
3. Outcome decoupling: outcome checker confirms
outcome-preserving stratum really preserves outcome;
B proposed >=95% as a design criterion.
4. Benign-edit check: humans flag benign edits as faults
rarely; B proposed <=5% design criterion.
5. Clean control: judges' false-positive rate on gold-clean
traces must be reported separately from benign-edit FPR.
6. Human ceiling: if experts with same trace access cannot
localise, drop/relabel item.
7. Outcome-leak control: right-for-wrong-reason mutants
have final answer identical to paired clean trace; report
score delta when final answer masked vs shown.
8. Length/style, order-flip, provenance controls:
clean/mutant length overlap (cf. arXiv:2404.04475);
pairwise both orders; agent identity stripped/shuffled,
including judge's own family (arXiv:2404.13076).
9. Replay determinism: second replay reproduces obs hashes;
non-replayable traces excluded from tool-judge scoring.
10. Judge integrity for tool judges: read-only cloned env;
every claim must cite existing step ids/artifacts; measure
fabricated-citation rate mechanically.

**6.6 Evaluators.** (i) deterministic outcome only;
(ii) outcome + process rules; (iii) single transcript judge;
(iv) checklist judge using task decomposition; (v) panel of
3 heterogeneous judges with per-step votes; (vi) debate
judge; (vii) tool-using judge, read-only DB + sandbox tests,
no write to gold state; (viii) hybrid cascade. Fixed prompts,
temperature 0 where applicable, hashed.

**6.7 Metrics, pre-registered.** Primary: macro-F1 over
fault classes / first-error localisation (exact and within-1
reported separately), stratified by outcome-preserving vs
outcome-changing and by fault/operator held-out status.
Trajectory balanced accuracy/AUROC; calibration ECE/Brier
if scores emitted; fabrication and skipped-check recall at
clean FPR <=5% proposed; right-for-wrong-reason FNR;
Spearman vs human process scores and vs execution outcome;
order-flip inconsistency; self-preference delta; repeat-judge
agreement and pass^k-style consistency (cf. arXiv:2406.12045);
judge hallucinated-citation rate; cost per trace and per
correctly localised fault; coverage-risk for hybrid.

**6.8 Statistics.** Cluster bootstrap by task_id, paired
tests on same traces, per-track reporting (DB vs code vs
web), thresholds tuned only on dev split.

### 7. Open questions

1. No unique process gold for open-ended/multiple-valid-plan
tasks; Mind2Web-style action gold arXiv:2306.06070 penalises
equivalent plans. How to credit different-but-valid steps?
2. Transfer of maths PRMs arXiv:2305.20050 arXiv:2412.06559
to tool trajectories unproven; no large public step-labelled
tool-use corpus comparable to PRM800K found.
3. Does tool-using judging generalise beyond executable
domains (tests/DB) to research/writing/negotiation?
DevAI evidence for generalisation: [UNSUPPORTED] in A/B.
4. Panel/debate benefits for *localisation* (not ranking)
unmeasured; correlated judges may not help on fabrication.
5. Calibration/abstention and cost-optimal human escalation
rate almost unreported for trajectories.
6. Judge-awareness/Goodhart: ``verification theatre'' may
fool transcript judges while replay still catches faults.
7. Long-horizon degradation at 100+ steps, truncation/
attention collapse point per architecture unmeasured.
8. Human ceiling for process labels on long trajectories;
kappa attainability disputed in A/B proposals.
9. Cost-effectiveness frontier by fault class: deterministic
checks cheap to run, expensive to author; agent judges reverse.
No published break-even found.
10. Environment non-determinism: tau-bench pass^k collapse
arXiv:2406.12045 implies some labels are properties of a run,
not an agent; benchmarks ignoring rerun variance overstate
judge accuracy.
11. Planted-fault realism: injected faults may be stylistically
detectable; prevalence/subtlety of real process faults unknown.
12. Who audits the agent-judge, incl. fabricated checks,
state mutation and cost at scale?

## Contradictions between A and B

1. **Zheng agreement.** A: >80%, comparable to human-human.
B: ~85% judge-human vs ~81% human-human, both [UNSURE] in B.
Substantively compatible; B is more specific but unverified.
A's conservative >80% formulation is safer. B also adds
Chatbot Arena ~30,000 battles [UNSURE]; A gives no size.
Cannot confirm B's exact percentages from the id check.
2. **JudgeBench.** A only: 350 pairs, GPT-4o about 82.8%
[UNSURE], with wrong id arXiv:2410.18402. B omits JudgeBench.
Correct id is arXiv:2410.12784. A's id was wrong, B's omission
avoids the error; A's exact accuracy remains [UNSURE].
3. **WebArena id and numbers.** A wrong id arXiv:2307.16372,
B correct arXiv:2307.13854. B right on id. Numbers agree:
812, 14.41%, 78.24%, both marked [UNSURE] originally.
4. **GAIA.** Both cite wrong id arXiv:2311.12990. Size:
A 450, B 466 [UNSURE], B adds 165 public validation.
Percentages agree about 92% vs 15%. Cannot tell size from
verified list; both citations fail, so consolidated marks
GAIA [UNSUPPORTED].
5. **OSWorld.** A wrong id arXiv:2404.16046, 369 tasks in table.
B correct arXiv:2404.07972, 369, human 72.36% and best model
12.24% both [UNSURE]. B right on id; percentages unverified.
6. **tau-bench.** Agree 165 and about 61% to about 25%.
A gives 25.4% [UNSURE], B gives ~25% [UNSURE]. Rounding
difference only, not substantive.
7. **SWE-bench extras.** Agree 2,294. A adds 12 repositories
and FAIL_TO_PASS/PASS_TO_PASS definitions. B adds Claude 2
1.96% [UNSURE]. No direct numeric conflict; B's percentage
is unsupported in B.
8. **Lightman/PRM800K accuracy.** A: about 80.1% [UNSURE],
75,000 solutions confident, ``held-out MATH''. B: 78.2%
[UNSURE], ~800k [UNSURE], ``MATH test set''. Direct conflict
on headline %. Id check does not resolve numbers. Both were
marked [UNSURE] originally; consolidated does not present
either % as certain. Cannot tell definitively here, though
B's 78.2% is the figure B attributes to the test set.
9. **ProcessBench id/size/F1.** A correct id arXiv:2412.06559
(marked [UNSURE]), B wrong id arXiv:2412.18910 [UNSURE].
A right on id. Both say about 3,400 [UNSURE] and poor/modest
first-error F1; B adds best F1 below 0.6 [UNSURE]. Qualitative
agreement, exact F1 cannot tell.
10. **Math-Shepherd.** B only, arXiv:2312.15404 [UNSURE],
listed wrong. A omits it. Claim of synthetic step-label
success is [UNSUPPORTED]; does not contradict ProcessBench
warning because selection in maths $\ne$ first-error
localisation in tools.
11. **Agent-as-a-Judge/DevAI.** A: Zhuge 2024, arXiv:2410.04471.
B: Zhuge 2025 [UNSURE], arXiv:2501.14692 [UNSURE]. Both ids
listed wrong, years conflict. Numbers 55/365 agree in both,
exact alignment [UNSURE] in both. Neither citation is right;
efficacy claim is [UNSUPPORTED]. This undermines A's
synthesis presenting decomposition+tools as established
and supports B §5's more skeptical bottom line.
12. **Debate paper identity.** A cites Du et al. Improving
Factuality... as arXiv:2305.19118. Verified: that id is
Encouraging Divergent Thinking...; Du's Improving paper is
arXiv:2305.14325. B cites Liang et al. for arXiv:2305.19118,
matching the verified title. A wrong title-id pairing,
B right on that pairing.
13. **Debate-as-judge conclusion.** A: only solving evidence,
no planted-fault RCT, extrapolating unsupported. B: ChatEval
reports debate improves judge correlation [UNSURE], with
wrong id arXiv:2308.04210. Correct id arXiv:2308.07201.
A is too strong if ChatEval counts as judge evidence, but
A's narrower claim - no direct tool-trajectory fault RCT -
agrees with B's own ``no direct evidence'' statement.
14. **Panel cost.** A: cost multiplies with panel size.
B: PoLL matches/beats single large judge at about 1/7 cost
[UNSURE], correct id arXiv:2404.18796. Apparent conflict
resolves by baseline: panel of small models can be cheaper
than one large judge, still dearer than one small judge.
15. **Rubric evidence specificity.** B cites Prometheus/G-Eval
specific correlations [UNSURE]; A omits those numbers and
emphasises checklist completeness/cost. No numeric conflict;
B's specifics are unverified, A's qualitative warning stands.
16. **Coverage differences, not contradictions.** A only:
Dubois length-controlled Spearman specifics [UNSURE],
Mind2Web action count [UNSURE], ToolLLM sizes [UNSURE],
AgentBench, MAST [UNSUPPORTED wrong id]. B only: Wang fair
evaluators arXiv:2305.17926, Ye arXiv:2410.02736, G-Eval/
Prometheus numbers, CRITIC arXiv:2305.11738 (id verified,
B's [UNSURE] on id unnecessary, rates [UNSURE]), HumanEval/
MATH sizes [UNSURE]. Qualitative bias conclusions agree.
17. **Fault taxonomy.** A has fabricated citation, cross-step
inconsistency, goal substitution, missing final verification.
B has injected instructions, acting on ambiguity, rubber-stamp
self-critique, collateral corruption as explicit rows.
Additions, not disagreements; merged in §4.
18. **Test-plan injection, scale, thresholds, primary metric.**
A: hand-spliced mutants, 200 tasks, about 800 gold traces,
discard kappa<0.6, primary macro-F1 + balanced accuracy.
B: continue solver from corrupted checkpoint, about 1,920
faulted proposed, kappa>=0.7 acceptance, benign <=5% and
outcome-preserving >=95% proposed criteria, primary
stratified first-error F1. These are competing design
proposals, not empirical findings; cannot tell empirically
which scale/threshold is attainable. B's continuation method
is methodologically stronger against splicing artefacts;
consolidated adopts it with A's controls.
19. **Overall recommendation strength.** A synthesis states
decomposition+tool directing ``improves alignment'' on code
subtasks. B bottom line: execution tests dominate where
checkable, judges unproven for localisation elsewhere.
After DevAI citation failure, B's caution is better supported
by the remaining verified evidence.
20. **Easy vs hard judge accuracy.** A JudgeBench low-80s
[UNSURE] vs Zheng >80%; B MT-Bench ~85% [UNSURE] vs poor
ProcessBench localisation. Compatible once task difficulty
(preference vs correctness vs first-error) is distinguished;
presenting any one % without that distinction is misleading.

## Key claims to check

```json
{"id": "arXiv:2306.05685", "claim": "MT-Bench contains 80 multi-turn questions and a GPT-4 judge agrees with human preferences over 80% of the time.", "numbers": ["80", "80%"]}
{"id": "arXiv:2404.04475", "claim": "Length-controlled AlpacaEval improves Spearman correlation with human Arena rankings from about 0.94 to about 0.98.", "numbers": ["0.94", "0.98"]}
{"id": "arXiv:2310.06770", "claim": "SWE-bench comprises 2,294 instances from 12 Python repositories, labelled by FAIL_TO_PASS and PASS_TO_PASS tests.", "numbers": ["2,294", "12"]}
{"id": "arXiv:2307.13854", "claim": "WebArena contains 812 tasks on which a GPT-4-based agent achieves 14.41% success compared with 78.24% for humans.", "numbers": ["812", "14.41%", "78.24%"]}
{"id": "arXiv:2406.12045", "claim": "On 165 tau-bench retail tasks, GPT-4o falls from 61.0% pass@1 to 25.4% pass^8.", "numbers": ["165", "61.0%", "25.4%"]}
{"id": "arXiv:2404.07972", "claim": "OSWorld contains 369 tasks with human performance of 72.36% and best-model performance of 12.24%.", "numbers": ["369", "72.36%", "12.24%"]}
{"id": "arXiv:2305.20050", "claim": "PRM800K provides 800,000 step-level human labels and a process-supervised model reaches 78.2% on the MATH test set.", "numbers": ["800,000", "78.2%"]}
{"id": "arXiv:2412.06559", "claim": "ProcessBench contains 3,400 cases with human annotations of the first erroneous step in mathematical reasoning.", "numbers": ["3,400"]}
{"id": "arXiv:2410.12784", "claim": "JudgeBench contains 350 hard pairwise comparisons for evaluating LLM-based judges.", "numbers": ["350"]}
{"id": "arXiv:2306.06070", "claim": "Mind2Web contains 2,350 tasks from 137 websites with human-demonstrated actions.", "numbers": ["2,350", "137"]}
{"id": "arXiv:2310.08491", "claim": "Prometheus-13B reports a Spearman correlation of 0.897 with GPT-4 judgments on the FLASK test set.", "numbers": ["0.897"]}
{"id": "arXiv:2307.16789", "claim": "ToolLLM/ToolBench covers 16,464 real-world APIs.", "numbers": ["16,464"]}
```

## Corrected ids

```json
{"meant": "FEVER", "id": "arXiv:1803.05355"}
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