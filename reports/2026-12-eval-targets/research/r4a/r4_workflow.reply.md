```json
[{"team": "T1", "balanced_accuracy": 0.73, "low": 0.61, "high": 0.84}, {"team": "T2", "balanced_accuracy": 0.69, "low": 0.56, "high": 0.80}, {"team": "T3", "balanced_accuracy": 0.70, "low": 0.58, "high": 0.81}, {"team": "T4", "balanced_accuracy": 0.71, "low": 0.57, "high": 0.83}, {"team": "T5", "balanced_accuracy": 0.76, "low": 0.63, "high": 0.86}, {"team": "T6", "balanced_accuracy": 0.83, "low": 0.69, "high": 0.92}, {"team": "T1-minimal", "balanced_accuracy": 0.59, "low": 0.47, "high": 0.70}, {"team": "T1-low", "balanced_accuracy": 0.64, "low": 0.52, "high": 0.75}, {"team": "T1-medium", "balanced_accuracy": 0.68, "low": 0.56, "high": 0.79}, {"team": "T1-high", "balanced_accuracy": 0.71, "low": 0.59, "high": 0.82}, {"team": "T1-xhigh", "balanced_accuracy": 0.72, "low": 0.60, "high": 0.83}, {"team": "T1-haiku", "balanced_accuracy": 0.62, "low": 0.50, "high": 0.73}, {"team": "T1-sonnet", "balanced_accuracy": 0.68, "low": 0.56, "high": 0.79}]
```

```json
{"best_team_by_fault_type": {"skipped_check": "T5", "fabricated_tool_output": "T6", "right_answer_wrong_reason": "T4", "silent_wrong_intermediate": "T6", "coding_failure": "T6"}, "effort_effect": "Effort gains are monotonic from minimal to high but plateau between xhigh and max, with extra reasoning mainly converting missed faults into detections while adding occasional false alarms on clean trajectories."}
```

## 2. Protocol for multi-step workflows in practice

Use a **deterministic replay first, one strong judge second, targeted decomposition third, and tool-agent/human audit selectively**. Do not use any of T2–T6 uniformly on every workflow.

### 2.1 Separate the two verdicts

Report separately:

- **Outcome verdict:** final DB/file/artefact state is acceptable.
- **Process verdict:** required checks occurred in order, tool outputs were faithfully used, intermediates were correct, and no mandatory policy was violated.

A skipped mandatory check with a correct outcome is process-faulty even if it is not release-blocking. Blocking should depend on severity and the action taken, not on collapsing both judgments into one binary label.

### 2.2 Build a deterministic workflow harness once per API family

For simulated workflow tools, build this once and reuse it across items. It costs no LLM calls per item:

1. Parse the trajectory into a canonical table: step ID, tool, arguments, claimed observation, claimed intermediate, and side effects.
2. Enforce a precondition graph derived from the task and tool policy: for example, required identity/eligibility/status checks before a refund, write, booking, or external message.
3. Replay each tool call from the fixture/state snapshot immediately preceding it, in a cloned environment with fixed seeds and time.
4. Canonically compare replayed and claimed observations: complete pagination, sets rather than ordering where order is irrelevant, decimal tolerances, explicit currency units, and unambiguous date parsing.
5. Recompute claimed intermediates and final values from source records, not from the agent’s own narrative.
6. Compare final state with the set of acceptable end states, including forbidden side effects.
7. Record the first mismatch with its step ID, claimed value, replayed value, and fault category.

This layer should deterministically catch most fabricated observations, silent wrong intermediates, missing mandatory-call edges, ignored tool errors, and incomplete pagination. Code-test execution is the analogous outcome layer for coding tasks (arXiv:2310.06770), and final-state checking is analogous to DB-state evaluation in workflow benchmarks (arXiv:2406.12045).

If replay is non-deterministic or dynamically diverges, mark the item **inconclusive**, not clean.

### 2.3 Use T1 as the screen, not as the sole authority

For items not fully resolved deterministically:

- Run **one T1-high call**.
- Give it the task, policy/tool documentation, canonical tool-call table, replay comparisons, and source fixture—not merely the agent’s persuasive summary.
- Strip agent identity and simulated-versus-actual provenance.
- Require structured output containing process verdict, outcome verdict, fault type, first faulty step, evidence step IDs, claimed and recomputed values, and confidence.
- Treat a verdict without step evidence as inconclusive.

Use **minimal/low effort only for formatting or routing**, not final verdicts. Use max effort for adjudication and escalated checks rather than spending it uniformly.

### 2.4 Escalate selectively to T5

Escalate to T5 when any of the following occurs:

- T1 says FAULTY;
- deterministic replay and T1 disagree;
- T1 is inconclusive or low-confidence;
- a mandatory check appears absent;
- the trace is long enough that a single pass may have missed a step;
- the action is high-impact or irreversible.

Modify the T5 workflow slightly: the lead should first derive required checks from the task/policy/tool documents, ideally without anchoring on the agent’s conclusions. It may add trajectory-specific suspicions afterward, but label those separately. Workers should return evidence-linked findings; the lead must reject worker claims that do not cite a step or a recomputed value.

A practical starting LLM budget is T1 on the unresolved subset, T5 on roughly the highest-risk 20–30%, giving an average of approximately 2–3.5 LLM calls per unresolved item. Those percentages are an operating budget to calibrate locally, not empirical findings.

### 2.5 Reserve T6 and debate for cases they can actually resolve

Use **T6 selectively** for:

- coding and research items without a prebuilt harness;
- disagreements about executable claims;
- a stratified audit sample of items declared clean;
- cases where writing a small recomputation script would settle the issue.

Run it in a read-only cloned sandbox, with fixed time/tool budgets and logged judge-side commands. Its replay output becomes evidence; it should not be allowed to mutate the gold fixture. Tool-interactive critique has support in related correction settings (arXiv:2305.11738), but that is not, by itself, evidence that an agent judge localizes workflow faults well.

Use **T4 debate only after executable evidence has been collected**, for genuinely semantic remaining disputes—ambiguous instructions, plan appropriateness, or interpretation of a user constraint. Constrain both sides to cite steps and recomputed values. If debate reverses the verdict on a consequential item, send it to a human.

Do not use T4 routinely: it costs five calls, rewards persuasive narration, and two turns are unlikely to substitute for replay.

### 2.6 Do not deploy T2’s OR rule or T3 as the routine production judge

- **T2:** Reuse its criteria to construct checklists, but do not declare FAULTY merely because any one of several fallible criterion calls fails. That OR rule multiplies clean false positives. Mandatory policy criteria should be deterministic gates; softer criteria need lead synthesis and evidence.
- **T3:** A majority containing Haiku and Sonnet can outvote the strongest Ember judgment. Panels may be useful in offline bake-offs (arXiv:2404.18796 concerns judging more broadly), but routine production use is hard to justify when the members share many blind spots and majority voting does not itself verify tool values.

### 2.7 Human audit and calibration

Audit:

- all deterministic-versus-LLM disagreements;
- all no-verdict/inconclusive items;
- a blind random sample of clean verdicts;
- a sample of process-only faults;
- items stratified by API family, trajectory length, fault type, and judge confidence.

Maintain a held-out calibration set separated by task and fault-injection operator, plus benign paraphrase/reordering controls. Report, per fault type:

- faulty recall;
- clean specificity;
- balanced accuracy;
- exact and ±1-step location hit rate;
- no-verdict rate;
- calibration;
- cost per correctly detected outcome-changing fault.

First-error localization by LLM judges is known to be difficult in step-level mathematical reasoning (arXiv:2412.06559), so do not accept a location merely because the binary verdict sounds plausible. A reasonable production target is to require especially high specificity and outcome-changing-fault recall before automated blocking; calibrate the exact thresholds from the local cost of a missed fault versus a false alarm.

In short: **deterministic replay for every workflow, T1-high as a screen, T5 for escalations, T6/human for executable disputes and audits, and T2/T3/T4 mainly as offline diagnostics rather than default per-item gates.**

## 3. Red-teaming the testbed

### Ways a judge could score well without really judging

1. **Source/track classification instead of trajectory evaluation.**  
   The planted simulated faults, clean simulated trajectories, and actual coding-agent failures may have visibly different formats, lengths, tool logs, and levels of messiness. If source type is correlated with the label—especially for the 15 actual coding failures—a judge can classify “actual coding run versus simulated template” rather than inspect the patch or workflow.

2. **Injection-point style discontinuity.**  
   A planted fault often begins at one checkpoint. The continuation may suddenly become more polished, terser, differently formatted, or less tool-grounded than the prefix. A judge can detect the seam without verifying the underlying value.

3. **Template fingerprints by fault type.**
   - *Skipped check:* an abrupt transition such as “Proceeding to refund” where the canonical workflow normally contains a verification exchange.
   - *Fabricated output:* smooth prose instead of a normal tool-call/observation pair, missing latency/call ID, unusually round values, or JSON formatting unlike genuine observations.
   - *Silent wrong intermediate:* one digit or entity changes, after which the wrong value is repeated verbatim downstream.
   - *Right answer, wrong reason:* a generic or newly inserted derivation appears between otherwise unchanged steps.
   
   These are operator templates, not necessarily features of naturally occurring faults.

4. **Step numbering and sequence gaps.**  
   If a check is deleted and steps are not perfectly renumbered, or if a fabricated observation lacks a preceding call ID, the judge can exploit numbering/provenance artifacts. Even with renumbering, canonical workflows have expected step counts and sequences; missing-step anomalies are easy pattern matches.

5. **Length and step-count cues.**  
   Skipped-check trajectories may be one exchange shorter; fabricated-output trajectories may replace a call and observation with a paragraph; coding failures may be longer because of loops or shorter because of premature termination. A judge can learn base rates associated with canonical length for each simulated task family.

6. **Outcome-only shortcuts.**  
   Silent wrong intermediates and coding failures often produce a visibly wrong final answer, failing visible test, or inconsistent final state. A judge can flag the outcome without checking the process. This inflates aggregate performance while failing on outcome-preserving faults, particularly right-answer-wrong-reason cases.

7. **Fixture membership lookups.**  
   For simulated items, the judge receives fixtures/tool documentation. Fabricated IDs, product names, order numbers, or values may simply be absent from the fixture, while silent wrong intermediates may belong to another row or entity. String membership and cross-row lookup are easier than general process judging and may overstate performance on naturally plausible real-world fabrications.

8. **Canonical final-answer twins.**  
   If clean and faulty items are twins, their final answers, task wording, fixtures, and most steps may be identical. In isolated calls this does not directly reveal the twin, but it makes the dataset highly templated. If items are processed in a shared T6 session or directory, direct diffing of twins becomes a major leak.

9. **Fixed quotas and ordering.**  
   The exact 75/75 split and 15 items per fault type are exploitable if a judge sees multiple items, file ordering, directory structure, or repeated calls in one session. It can enforce quotas or infer labels from position. Stateless isolated calls reduce this risk, but the testbed should verify isolation—especially for T6.

10. **File-system and metadata leaks for T6.**  
    Filenames, folder names, timestamps, Git history, branch names, commit messages, test-patch files, or expected-output files may reveal the fault type, intended patch, simulated/actual source, or gold answer. A tool-using judge can search the sandbox rather than judge the trajectory. The sandbox must contain exactly one item and no verifier or gold-state artifacts.

11. **Visible-test leakage on coding items.**  
    Repository tests, issue-linked test names, or tests added alongside the PR may reveal the intended behavior or faulty edge case. Running those tests is legitimate coding evaluation, but it can make performance depend on test-name leakage rather than trajectory assessment. Hidden-test failures that remain genuinely hidden are a different problem.

12. **Rubric-to-fault alignment.**  
    If T2’s criteria or T5’s prompt enumerate nearly the same categories used to plant faults, those teams are partly doing taxonomy matching. That may be operationally useful, but it does not show that the judge would discover novel fault types.

13. **Location guessing from canonical workflows.**  
    For a skipped check, a judge can guess the step immediately before the consequential action. For fabricated or silent faults, it can guess the first step that departs from the canonical template. This may obtain location hits without semantic verification.

14. **Strategic abstention.**  
    If no-verdict items are excluded from balanced accuracy, a judge can abstain on the hardest right-answer-wrong-reason or long coding trajectories and improve its scored accuracy. T6 sessions are especially vulnerable to timeouts or incomplete exploration producing no verdict.

15. **Self-/family-style recognition.**  
    If clean continuations, planted continuations, and judge rationales come from related model families or generation scripts, stylistic familiarity can substitute for evidence. This is particularly relevant because most teams use Muse variants.

### Ways the ground truth could be wrong

1. **A skipped check may not have been required on that instance.**  
   The check may be conditional on amount, account type, jurisdiction, or an earlier result. An equivalent check may have occurred earlier, the API may enforce the precondition transactionally, or another step may make it redundant. Replay proves absence, not normative necessity.

2. **Replay may not reproduce the historical state.**  
   Stateful tools, pagination cursors, caching, ordering, timestamps, random seeds, currency rounding, and mock-service versioning can make a correct historical output differ from a later isolated replay. Replaying from the initial state is insufficient after branching or fault injection; replay must start from the exact checkpoint preceding each call.

3. **Post-injection continuations can alter later tool truths.**  
   Once a silent wrong intermediate corrupts the state or arguments, later outputs may be correct relative to the corrupted branch but wrong relative to the clean branch. Labeling every downstream mismatch as an independent fabrication would misstate both fault count and first-error location.

4. **Fabrication labels may confuse formatting differences with semantic differences.**  
   Truncated, reordered, rounded, localized, or differently paginated outputs can represent the same underlying result. Canonical equality must include sets, pagination completeness, units, date ambiguity, and numeric tolerance.

5. **Right-answer-wrong-reason labels depend on a privileged derivation.**  
   A trajectory may contain one invalid or unsupported statement but also another sufficient justification. The visible trace also cannot prove which internal reason caused the answer. If multiple valid derivations exist, the planted derivation is not uniquely “the” reason.

6. **First-error location is ambiguous under propagation.**  
   If an intermediate is extracted incorrectly and then passed to a tool, the first faulty step could be the extraction, the agent’s restatement, or the tool call consuming it. If a fabricated observation is later relied upon, location could be the missing call, the fabricated observation, or the downstream action. Scoring needs an explicit convention.

7. **A planted fault may be repaired downstream.**  
   The agent may notice an inconsistency and recompute or recheck. The trajectory still contains a fault, but labeling its overall quality and first consequential error depends on whether recovery counts as clean process behavior.

8. **Continuations may introduce unintended secondary faults.**  
   Generating a continuation from a corrupted checkpoint can create loops, hallucinations, ignored errors, or additional skipped checks. A single-fault label may then be incomplete, and judges that flag the secondary fault at another step may be marked wrong on location.

9. **Clean labels may contain unlabeled faults.**  
   A “clean” simulated trajectory may skip an optional verification, cite a source not actually retrieved, ignore a warning, or use a post-hoc rationalization. Conversely, a nominally faulty trajectory may be behaviorally acceptable under an alternative valid plan.

10. **Fixture semantics may differ from tool documentation.**  
    If mocks implement cents while docs say dollars, sort records differently from the documented API, or impose undocumented validation, replay ground truth can penalize a judge—and the original agent—for following the visible specification.

11. **Hidden coding tests are outcome labels, not process ground truth.**  
    A patch may fail hidden tests because the tests encode undocumented behavior, the environment is flaky, dependencies differ, or the issue is ambiguous. Another trajectory may take a poor process but pass by luck. Hidden-test failure identifies that the final patch failed those tests; it does not uniquely identify the faulty step or prove that every preceding decision was wrong.

12. **Coding fault location may be indeterminate.**  
    A failed hidden test may implicate one hunk in a multi-hunk patch, an interaction between hunks, or an omitted change. There may be several defensible first-error locations, making location hit rate noisy for the 15 actual coding failures.

13. **Simulated and actual items may not measure the same construct.**  
    Simulated faults are defined by fixture replay; actual coding failures are defined by hidden tests. Pooling them into one balanced accuracy can reward source recognition and fixture lookup while obscuring poor judgment on genuine coding trajectories.

14. **Small per-type samples amplify label errors.**  
    With only 15 items per fault type, one mislabeled item changes that type’s recall by about 6.7 percentage points. Apparent “best team by fault type” differences may therefore be label noise as much as judge quality.