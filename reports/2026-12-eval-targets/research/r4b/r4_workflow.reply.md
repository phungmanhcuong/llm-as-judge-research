## 1. Predictions

```json
[
  {"team": "T1", "balanced_accuracy": 0.74, "low": 0.64, "high": 0.84},
  {"team": "T2", "balanced_accuracy": 0.72, "low": 0.60, "high": 0.82},
  {"team": "T3", "balanced_accuracy": 0.73, "low": 0.62, "high": 0.83},
  {"team": "T4", "balanced_accuracy": 0.76, "low": 0.65, "high": 0.85},
  {"team": "T5", "balanced_accuracy": 0.79, "low": 0.68, "high": 0.87},
  {"team": "T6", "balanced_accuracy": 0.83, "low": 0.73, "high": 0.90},
  {"team": "T1-minimal", "balanced_accuracy": 0.57, "low": 0.47, "high": 0.67},
  {"team": "T1-low", "balanced_accuracy": 0.62, "low": 0.52, "high": 0.72},
  {"team": "T1-medium", "balanced_accuracy": 0.67, "low": 0.57, "high": 0.77},
  {"team": "T1-high", "balanced_accuracy": 0.71, "low": 0.61, "high": 0.81},
  {"team": "T1-xhigh", "balanced_accuracy": 0.73, "low": 0.63, "high": 0.83},
  {"team": "T1-haiku", "balanced_accuracy": 0.62, "low": 0.51, "high": 0.73},
  {"team": "T1-sonnet", "balanced_accuracy": 0.70, "low": 0.59, "high": 0.80}
]
```

```json
{"best_team_by_fault_type": {"skipped_check": "T5", "fabricated_tool_output": "T6", "right_answer_wrong_reason": "T5", "silent_wrong_intermediate": "T6", "actual_failed_coding_agent_runs": "T6"}, "effort_effect": "Balanced accuracy should rise from minimal through high/xhigh with diminishing returns and a plateau near max, because extra reasoning mainly helps fixture checking and absence detection rather than creating proportionally more false flags on clean items."}
```

## 2. Protocol for multi-step workflows in practice

Use a cascade, not a blanket judge team.

1. **Deterministic process and replay checks first, for every item.**  
   Require structured logs with step ids, tool names, arguments, observations, hashes, fixture/snapshot version, and a machine-readable precondition graph from the workflow policy. Check mechanically:
   - every write is preceded by its required checks, on matching entity ids;
   - every claimed observation exists in the log and matches the fixture/replay;
   - forbidden tools, wrong-entity arguments, ignored tool errors, incomplete coverage;
   - recomputation of every intermediate value that feeds a write or the final answer;
   - final-state equality where a gold state is defined.  
   This is the workflow analogue of executable tests in SWE-bench-style evaluation (arXiv:2310.06770) and final DB-state comparison in $\tau$-bench (arXiv:2406.12045). A deterministic failure is **FAULTY** and stops; a deterministic pass does **not** prove clean, because reasoning and omitted-but-redundant checks may still be wrong.

2. **One strong transcript judge for everything not already decided.**  
   Use T1 at high/max effort, one call per item. Force an evidence table before the verdict: required checks from policy, then per step `claim → evidence in fixture/log → verdict`, with separate answers for *outcome correct?* and *process faulty?*, plus first-fault step and fault type. Instruct it to derive expected intermediates from the fixture **before** comparing with the agent’s final answer; this reduces outcome anchoring on right-answer-wrong-reason and silent-wrong-intermediate cases. A verdict with no existing step citation, or a no-verdict, is escalated — never counted as clean. Transcript-only judging still has documented position/verbosity/self-preference biases (arXiv:2306.05685), so strip agent identity and provenance.

3. **Escalate only disagreements, uncertainty, and high-risk writes** — roughly the deterministic-vs-LLM disagreements, invalid citations, low-confidence items, and consequential writes. Route by failure mode:
   - **Missing check, questionable derivation, coverage/policy ambiguity → T5 lead-workers.** The lead writes item-specific checks (including “was required check X called before write Y, on this entity?”), workers answer one check each, lead decides. Reserve the expensive T6 session for cases that are actually executable.
   - **Numeric mismatch, fabricated observation, tool replay, code/test question → T6 tool agent**, but preferably by promoting its discovery into a reusable deterministic validator. Tool-interactive checking can succeed where intrinsic critique does not (arXiv:2305.11738). Run it in a cloned, read-only, time-boxed sandbox with no network and no gold state writable.
   - **T4 debate only as a further adjudicator** for T5/deterministic conflicts, with the adjudicator required to cite log/fixture evidence over rhetoric. Do not use debate routinely: five calls, persuasion and conformity risks, all-Muse correlation.
   - **Do not use T3 routinely.** A majority containing weaker Haiku/Sonnet voters can outvote the strongest judge on exactly the subtle items; reserve equal-strength panels for high-stakes variance reduction after local calibration.
   - **Do not use T2’s raw any-criterion-fails rule.** Four to six any-fail criteria multiply clean false positives. Use the workflow criteria as evidence elicitation, or calibrate the aggregation on a dev split: severe criteria (fabricated output, missing mandatory precondition, wrong entity) may trigger FAULTY alone; soft criteria may not.

4. **Human audit and calibration.** Human-review a stratified random sample plus all escalated disagreements. Tune thresholds/effort on a held-out dev set split by task template, not by trajectory twin. Report, per workflow and fault type: faulty recall, clean specificity, balanced accuracy, location hit rate, no-verdict rate, and cost per correctly localised fault. Remember that a 50%-faulty testbed overstates production prevalence; choose the operating point for the real base rate and the cost of false flags on clean runs.

Expected cost: deterministic checks on 100%, one LLM call on the remainder, and a 5–7-call T5 or one T6 session only on the escalated minority — rather than paying T2/T4/T5/T6 costs on every item.

## 3. Red team

### Ways to score well without really judging

- **Editing artifacts from planted faults.** Faulty items are edits of clean twins, so they may differ in formatting, timestamps, step numbering, observation envelope/hash fields, tense, verbosity, or the smoothness of one inserted step. A judge can learn “edited-looking step” rather than the fault.
- **Length and step-count cues.** `skipped_check` items are shorter and may have a step-id gap; fabricated-output items may be longer; silent-intermediate items may differ in one digit’s format; failed coding runs are usually longer, messier, and full of retries/errors. Length, retry count, and presence of error strings are cheap classifiers.
- **Final-answer/outcome leaks.** For `silent_wrong_intermediate` and failed coding runs, a wrong/implausible final answer or failing visible tests can drive FAULTY without locating the intermediate or bug. Clean items presumably narrate success; failed runs may literally contain failing test output or an agent admitting failure.
- **Source mismatch in the coding stratum.** All 15 real coding items are failures. If there are no equally messy real *successful* coding runs among the cleans, “looks like a real coding-agent trajectory” alone identifies that fault type, inflating recall without judging the diff.
- **Fixture string-matching shortcuts.** For simulated items, the fabricated value may simply be the one value absent from the fixture, and the silent wrong intermediate may be the one number inconsistent with every repeated fixture field. Grep/diff finds it without understanding propagation. Tool docs may also spell out the required check sequence, reducing policy judging to checklist matching.
- **Template/twin structure.** Fifteen items per fault type likely come from a small set of workflow templates. Repeated task/fixture/final-answer patterns across the 150 items let a judge exploit template familiarity; right-answer-wrong-reason items especially have final answers identical to their clean twins.
- **Metadata and identifier leaks if present.** Item ids, file names in the T6 sandbox, file timestamps, `.git` history, branches, gold patches, hidden test files, or expected-output files would be decisive leaks for T6 in particular. Persistent judge sessions across items would likewise leak twin comparisons.
- **Aggregation gaming.** T2 can gain recall by failing one vague criterion on any messy item. For location hit rate, listing many candidate steps/types, or always naming the final step, may score hits if precision is not penalised. If no-verdicts are excluded from balanced accuracy, abstaining on likely-subtle faults (e.g. right-answer-wrong-reason) inflates the headline score.
- **Narration cues.** Fabricated steps often assert provenance in prose (“the search returned…”) without a corresponding call, and planted wrong derivations may be unusually hand-wavy. Detecting the *style* of an assertion is easier than verifying it, and may not transfer to real faults written by the agent itself.

Checks/length distributions, step counts, source (real vs simulated), timestamps/ids/file metadata, and per-template fault prevalence should be audited before interpreting any team’s score.

### Ways the ground truth could be wrong

- **`skipped_check` may be conditional or substitutable.** The deleted call might be required only on some branches, redundant given an earlier equivalent check, or performed via another tool. Replay verifies the outcome, not that the check was truly mandatory on that instance.
- **`fabricated_tool_output` replay can drift.** Stateful, time-dependent, paginated, ranked, or authenticated tools may return the claimed value on replay even if the original narration invented it; conversely a semantically equivalent paraphrase/rounding/unit conversion can be labelled fabricated though substantively correct. If a real call later obtained the same information, provenance is ambiguous.
- **`silent_wrong_intermediate` has representation ambiguity.** Rounding mode, cents-vs-dollars, timezone/date parsing, tolerances, and ambiguous source cells can make the “wrong” value defensible. If the agent later corrects it or the value never affects an action, binary faulty labelling overstates severity.
- **`right_answer_wrong_reason` is judgement, not replay.** Replay proves the answer, not that the derivation is invalid. A different-but-valid derivation, a benign approximation, or a hint legitimately present in the task can be labelled wrong-reason by construction while a careful judge reasonably calls it clean.
- **Location labels are ambiguous for deletions and propagation.** A skipped check has no step to cite — judge conventions (preceding vs following step) can be marked wrong. For a planted intermediate, downstream steps are correct-given-wrong-input; the “first error” may reasonably be cited at the output read, the computation, or the downstream use.
- **Continuation artifacts.** If faults are spliced into otherwise-clean continuations, downstream incoherence may be an artifact of the splice rather than a labelled fault; if continuations are regenerated, new unlabelled errors can enter.
- **Coding labels mix outcome with process.** The planted strata are labelled by process fault even when the outcome is fine, but the coding stratum is labelled by hidden-test failure even if the process was sound. Hidden tests can be flaky, brittle, wrong, or dependent on gold-patch idiosyncrasies and environment versions; a correct patch can fail them and a lucky patch can pass.
- **Clean labels may be contaminated.** Cleans selected by final outcome can contain latent skipped checks, wrong reasoning with a correct answer, or ignored errors that recovered — precisely the planted fault types. Such items penalise judges that are right for the stated process definition.
- **Replay is not always a stable oracle.** Re-running writes, reservations, or mutating tools changes state; mock fixtures may omit original auth, timestamps, external state, or randomness. “Ground truth by replaying every tool call” is strongest for fabricated/silent values and weakest for policy, intent, and reasoning labels.

The most serious risks are the real-vs-simulated source confound for coding items, template/editing artifacts shared across the 15-item fault strata, and the inconsistent label semantics between planted process faults and hidden-test outcome failures.