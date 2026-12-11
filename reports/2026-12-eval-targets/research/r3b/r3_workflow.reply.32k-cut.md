# Evaluating multi-step agent workflows: outcome, process, and fault localisation

A trajectory is a plan, reasoning, tool calls with arguments, tool observations, intermediate artefacts, and a final answer or state. Outcome correctness and process correctness are different targets: a trajectory can be outcome-correct for the wrong reason, and process-correct in its steps but fail in the environment. No method measures ``process quality'' in the abstract; every usable method measures specified checkable properties of a logged trajectory against a gold state, gold steps, or a rubric.

Citations below are only to ids in the VERIFIED list. Claims whose only A/B support was a WRONG id, with no verified id supplied, are marked [UNSUPPORTED]. Numbers I am not sure of are marked [UNSURE].

## 1. Methods

| Method | What it measures, at what granularity | Known failure modes on trajectories |
|---|---|---|
| **Deterministic outcome / final-state tests** | Outcome only: unit tests, exact answer, DB/file state equals gold state. E.g. SWE-bench FAIL_TO_PASS/PASS_TO_PASS (arXiv:2310.06770); $\tau$-bench DB-state match (arXiv:2406.12045); WebArena/OSWorld state checkers (arXiv:2307.13854, arXiv:2404.07972) | Blind to right-answer-wrong-reason, skipped checks, fabricated intermediates, policy violations en route, collateral damage outside the checker. Brittle to equivalent valid solutions and to incomplete tests. Spec must be formalised in advance. |
| **Deterministic process rules / replay validators** | Process predicates checkable from a log: schema valid, required precondition before write, no forbidden tool/sequence, budget not exceeded, observation hash matches a frozen snapshot, recomputed intermediate value | Only catches faults someone encoded. False positives on novel valid strategies and reordered independent calls. Cannot judge semantic correctness of reasoning. Needs a replayable environment. |
| **Human expert annotation** | Any defined target: trajectory pass/fail, per-subtask binary, per-step correct/wrong/skipped, first-error step, pairwise preference. PRM800K-style step labels (arXiv:2305.20050) | Expensive, slow, fatigue on long traces; hindsight bias from seeing the final outcome; disagreement where multiple valid plans exist; annotator may not re-run tools. Human-human agreement is the usual ceiling (arXiv:2306.05685). |
| **Learned outcome verifier / reward model** | Scalar probability the final answer/state is correct, from final artefact or whole transcript. Outcome verifiers for maths problems are studied in arXiv:2110.14168 | Inherits outcome-test blindness to process; calibration and distribution shift across agents; hackable by confident, verbose final answers. |
| **Process reward model, PRM** | Per-step correct/neutral/wrong score; derived first-error step (arXiv:2305.20050, arXiv:2412.06559) | Evidence is mostly mathematical reasoning, not tool trajectories. Transfer to tool-argument errors, fabricated observations, pagination errors is unproven. A locally plausible step built on a fabricated earlier observation can be scored correct. No explanation; calibration drift off-domain. |
| **Single LLM-as-judge, transcript only** | Pointwise score, binary verdict, or pairwise preference over full transcript or only final answer (arXiv:2306.05685, arXiv:2303.16634) | Position, verbosity, self-preference/self-recognition bias (arXiv:2305.17926, arXiv:2404.13076, arXiv:2410.02736, arXiv:2404.04475). Prompt/order sensitivity; cannot verify a tool output it has not recomputed; if given only the final answer it cannot in principle detect skipped checks or fabrication; hallucinated rationale; long traces dilute attention. |
| **Rubric / checklist-decomposed LLM judge** | Same, forced to score explicit atomic items, ideally one per required subtask/check/tool call. Trained rubric judges: Prometheus (arXiv:2310.08491); G-Eval scoring (arXiv:2303.16634) | Checklist completeness is the bottleneck: a missing item is a missed fault class. Items judged against wrong intermediates already in the trace can all pass. Evidence is mostly single-turn text, not tool trajectories. Cost $\approx$ items $\times$ judge calls. |
| **Panel / jury of judges** | Aggregated pointwise/pairwise votes from several, ideally heterogeneous, judges (arXiv:2404.18796) | Correlated blind spots if judges share family/training; if all trust a fabricated tool result the vote is unanimous and wrong. Majority vote gives a label, not step localisation, unless judges must cite step ids. Cost multiplies for a same-model panel. |
| **Debate / cross-examination judge** | Two or more judges argue opposing verdicts citing steps; a moderator decides (arXiv:2308.07201) | Persuasiveness and verbosity can beat evidence; conformity/sycophancy can entrench a shared wrong reading. Debate-as-solver results (arXiv:2305.14325, arXiv:2305.19118) are not evidence for debate-as-judge on planted trajectory faults. |
| **Agent-as-a-judge, tool-using** | Judge agent decomposes the task and may re-run code/tests, query a DB read-only, browse sources, inspect diffs; specialist sub-judges under an orchestrator | The A/B claim that this is validated on DevAI subtasks by Zhuge et al. is **[UNSUPPORTED]** here: both A and B gave ids for that paper that failed verification and no verified id was supplied. In principle the judge agent makes the same tool/reasoning errors as the agent under test; replay can be non-deterministic or side-effecting; cost, latency, loop/security risk; orchestrator routing errors propagate. |
| **Hybrid cascade** | Deterministic tests/rules first; LLM/PRM for residual semantic steps; human adjudication for disagreement, low confidence, or sampled audit | Cascade errors are hard to attribute; escalation thresholds need calibration data; if the judge is used to select training data its biases are amplified. Must report coverage-vs-risk, not accuracy only on the routed subset. |

Key distinction: only outcome tests, deterministic replay, tool-using judges, and step-trained scorers can in principle *verify* an intermediate claim. A text-only judge can only *assess plausibility* of the narration, which is exactly what fabricated tool output exploits.

## 2. Evidence

Most LLM-judge-vs-human evidence is on single-turn answers, summaries, or maths steps, not long tool trajectories.

### 2.1 Single LLM judge vs humans, and its biases

* Zheng et al., ``Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena'', arXiv:2306.05685. MT-Bench has 80 multi-turn questions with human scores; Chatbot Arena provides pairwise human preferences. The abstract reports GPT-4 judge agreement with human preferences at over 80%, described as comparable to human-human agreement. The paper documents position bias, verbosity bias, and self-enhancement bias. B's specific ``~85% vs ~81%'' figures were marked [UNSURE] in B and cannot be verified from the supplied verification.
* Wang et al., ``Large Language Models are not Fair Evaluators'', arXiv:2305.17926: systematic position bias in GPT-4-class pairwise judges, concentrated when responses are close in quality; exact flip rates [UNSURE].
* Dubois et al., ``Length-Controlled AlpacaEval'', arXiv:2404.04475: length preference materially distorts win rates; length control improves rank correlation with human Arena rankings, reported around Spearman 0.98 after control vs about 0.94 before [UNSURE exact decimals].
* Panickssery et al., ``LLM Evaluators Recognize and Favor Their Own Generations'', arXiv:2404.13076: evaluators recognise their own generations above chance, self-recognition correlates with self-preference, and removing recognition experimentally reduces preference. Exact correlations [UNSURE]. Implication: blind provenance and cross judge/agent families.
* Ye et al., ``Justice or Prejudice? Quantifying Biases in LLM-as-a-Judge'', arXiv:2410.02736: multiple documented biases across tested judges on MT-Bench and bias probes; a calibration/mitigation framework is reported to improve agreement, magnitude [UNSURE].
* Counterpoint on hard pairs: Tan et al., ``JudgeBench'', arXiv:2410.12784 (verified id; A cited a wrong id). JudgeBench uses hard pairwise comparisons whose gold correctness is inherited from source benchmarks. A reported 350 pairs and best-judge accuracy in the low-80s percent, e.g. GPT-4o about 82.8% [UNSURE]. High easy-preference agreement does not imply high accuracy detecting subtle incorrect reasoning.

### 2.2 Rubric / decomposed scoring

* Liu et al., G-Eval, arXiv:2303.16634, evaluated on SummEval and Topical-Chat human ratings, not trajectories. B reports a SummEval Spearman of about 0.514 [UNSURE].
* Kim et al., Prometheus, arXiv:2310.08491: a trained rubric judge mimics GPT-4 judging on human-rated feedback/FLASK-style data. B reports Prometheus-13B Spearman about 0.897 with a GPT-4 judge [UNSURE]. This shows mimicry of a judge, not verification of tool steps.

### 2.3 Panel and debate

* Verga et al., ``Replacing Judges with Juries'', arXiv:2404.18796 (PoLL): a panel of smaller diverse models, averaged, is reported to match or beat a single large judge at roughly 1/7 the cost [UNSURE exact ratio]. The cost comparison is panel-of-small vs single-large, not panel vs single instance of the same model.
* Chan et al., ChatEval, arXiv:2308.07201 (verified id; B cited a wrong id): multi-agent debate evaluators are reported to correlate better with humans than a single GPT-4 judge on single-turn tasks; exact correlations [UNSURE]. This is not trajectory fault-localisation evidence.
* Debate for *solving*, not judging: Du et al., arXiv:2305.14325, ``Improving Factuality and Reasoning in Language Models through Multiagent Debate''; Liang et al., arXiv:2305.19118, ``Encouraging Divergent Thinking in Large Language Models through Multi-Agent Debate'' (verified titles). A conflated the Du paper with the Liang id. Neither establishes debate-as-judge on planted agent faults, and debate can reward persuasiveness (cf. arXiv:2402.06782 on debating and truthfulness in QA-style settings).

### 2.4 Deterministic outcome tests as ground truth

* Jimenez et al., SWE-bench, arXiv:2310.06770: 2,294 instances from 12 Python repositories; label = FAIL_TO_PASS tests pass and PASS_TO_PASS tests still pass. Reproducible outcome ground truth, silent on process. B's added ``best initial system resolved 1.96%'' was [UNSURE] in B.
* Zhou et al., WebArena, arXiv:2307.13854 (verified id; A cited a wrong id): 812 web tasks with programmatic state-based evaluation. A and B both report best GPT-4-based agent 14.41% vs human 78.24% [UNSURE exact decimals in prose; listed for checking below].
* Xie et al., OSWorld, arXiv:2404.07972 (verified id; A cited a wrong id): 369 tasks, execution-based scoring on VM state. B reports human 72.36% and best model about 12.24% [UNSURE exact decimals in prose].
* Yao et al., $\tau$-bench, arXiv:2406.12045: 165 retail/airline tasks with a user simulator, tool calls, and final DB-state comparison. A reports GPT-4o retail pass@1 about 61.0% falling to pass$^8$ about 25.4% [UNSURE]; B reports the same rounded to about 61% to about 25% [UNSURE]. Single runs are unreliable labels because of simulator and sampling variance.
* Outcome-only suites also include AgentBench, arXiv:2308.03688, and HumanEval, arXiv:2107.03374 (164 problems with unit tests, a number I believe appears verbatim in that paper). GAIA claims in A/B (450 vs 466 questions, human about 92% vs GPT-4-with-plugins about 15%) are **[UNSUPPORTED]** here: both A and B cited a wrong id for GAIA and no verified GAIA id was supplied.

### 2.5 Human step labels and process reward models

* Lightman et al., ``Let's Verify Step by Step'', arXiv:2305.20050: PRM800K, 800,000 step-level human labels over GPT-4 MATH solutions, steps labelled positive/neutral/negative. Process supervision beats outcome supervision for maths. A reports about 80.1% for the best process model [UNSURE]; B reports 78.2% on the MATH test set [UNSURE]. These may be different metrics/splits; neither exact figure is verified by the supplied id check (see Contradictions).
* Zheng et al., ProcessBench, arXiv:2412.06559 (verified id; A had this id, B cited a wrong id): about 3,400 cases, B/A agree on size, with human-labelled first erroneous step in mathematical reasoning. Both PRMs and generative judges are reported to have modest first-error localisation, well below final-answer accuracy. B's ``best F1 below 0.6'' was [UNSURE]; A's exact F1s were [UNSURE]. No tools, no fabricated observations.
* Deng et al., Mind2Web, arXiv:2306.06070: 2,350 tasks from 137 websites, roughly 15,000 human-demonstrated actions [UNSURE exact action count]. Action-sequence gold penalises equivalent valid paths.
* ToolLLM/ToolBench, arXiv:2307.16789, is a cautionary example: solutions are largely model-generated and filtered, not independent human gold, so same-family model ground truth cannot validate a judge.
* B's Math-Shepherd claims, A's MAST failure-taxonomy claims, and the DevAI/agent-as-judge superiority claims are **[UNSUPPORTED]** here for the same reason: wrong ids, no verified id supplied.

**Synthesis.** Transcript-only judges agree with humans often on easy preference pairs (arXiv:2306.05685) but are documented to be position-, verbosity- and self-preference-biased (arXiv:2306.05685, arXiv:2305.17926, arXiv:2404.04475, arXiv:2404.13076, arXiv:2410.02736), and hard-pair correctness judging is weaker (arXiv:2410.12784, exact accuracy [UNSURE]). Deterministic tests are near-exact where the spec is formalisable (arXiv:2310.06770, arXiv:2307.13854, arXiv:2406.12045, arXiv:2404.07972) and blind elsewhere. Step supervision beats outcome supervision for error localisation in maths (arXiv:2305.20050), but first-error localisation remains hard (arXiv:2412.06559). Tool-interactive critique helps self-correction in the CRITIC study (arXiv:2305.11738), which is not a judge-agreement study on trajectories. No verified study found by A or B cleanly randomises, on the same tool-use trajectories, single judge vs checklist vs panel vs debate vs tool-using judge against planted faults with known first-error steps.

## 3. Benchmarks and datasets with ground-truth labels usable to test an evaluator

| Name | arXiv id | Size as reported in A/B | How labels were made | Use / limitation |
|---|---|---|---|---|
| PRM800K (in Let's Verify Step by Step) | arXiv:2305.20050 | 800,000 step labels | Human step labels on MATH solutions | Gold step labels; no tools or fabricated observations |
| ProcessBench | arXiv:2412.06559 | about 3,400 cases | Human first-erroneous-step annotation | Direct first-error test; maths only |
| MT-Bench / Chatbot Arena | arXiv:2306.05685 | 80 MT-Bench questions; Arena pairwise votes, count [UNSURE] in B | Human scores / pairwise preferences | Calibrates preference judges; final answer only, no process labels |
| JudgeBench | arXiv:2410.12784 | 350 pairs [reported in A] | Gold correctness inherited from source benchmarks | Hard-pair judge accuracy; not trajectories, no step labels |
| SWE-bench | arXiv:2310.06770 | 2,294 instances, 12 repositories | FAIL_TO_PASS / PASS_TO_PASS tests from merged PRs | Deterministic outcome gold for code; add process labels yourself |
| WebArena | arXiv:2307.13854 | 812 tasks | Programmatic final-state checkers | Outcome gold for web trajectories; process labels must be added |
| OSWorld | arXiv:2404.07972 | 369 tasks | Per-task execution scorers on VM state | Outcome gold for computer use; process labels must be added |
| $\tau$-bench | arXiv:2406.12045 | 165 tasks | Final DB state vs gold, required actions, user simulator | Outcome plus some action constraints; rerun/user variance |
| Mind2Web | arXiv:2306.06070 | 2,350 tasks, 137 websites; actions about 15,000 [UNSURE] | Human demonstrations step by step | Step-action gold; penalises equivalent paths |
| MATH | arXiv:2103.03874 | 12,500 problems [number believed verbatim] | Competition problems with verified final answers | Final-answer gold; step labels only via PRM800K subset |
| HumanEval | arXiv:2107.03374 | 164 problems | Unit tests per problem | Outcome base for planted-fault code trajectories |
| AgentBench | arXiv:2308.03688 | size not relied on here | Outcome scores across environments | Outcome only, not step gold |
| ToolBench/ToolLLM | arXiv:2307.16789 | 16000+ APIs in the title | Largely GPT-4-generated, filtered solutions | Cautionary: model-generated ``gold'' cannot validate a same-family judge |

Dropped as **[UNSUPPORTED]** in this consolidated version, because no verified id was supplied for them: DevAI/agent-as-judge subtask set (A/B agreement on 55 tasks / 365 subtasks does not verify it), GAIA, Math-Shepherd, and the MAST taxonomy set. Usable evaluator testbeds additionally need a replayable environment (SWE-bench, $\tau$-bench, WebArena, OSWorld) to checkpoint state and plant faults mid-trajectory, and step-level labels (PRM800K, ProcessBench) to score localisation. MT-Bench/Chatbot Arena cannot test fault localisation at all.

## 4. Fault taxonomy

Severity should be labelled separately: outcome-affecting, policy-violating, or process-only. Merged from A and B; numbering here is consolidated.

1. **Wrong plan / decomposition, goal substitution.** Subgoal order violates dependencies, a required subgoal never appears, or the agent optimises a different goal than asked and reports success. Needs task-decomposition gold.
2. **Skipped mandatory check / missing final verification.** *Books a rebooking without checking the fare-change rule; submits a patch without running the relevant test.* Requires knowing required preconditions; final state may look plausible.
3. **Fabricated tool output or provenance.** *``Search returned a 30-day refund policy'' with no search call; balance invented after a failed API call; cited paper/URL never retrieved.* Needs log-vs-observation comparison or replay.
4. **Wrong tool or wrong arguments.** *`refund()` instead of `void_authorization()`; dollars passed to a cents field (100x error); `get