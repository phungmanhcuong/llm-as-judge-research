## 1. Predictions

```json
[
  {"team": "T1", "balanced_accuracy": 0.78, "low": 0.67, "high": 0.87},
  {"team": "T1-minimal", "balanced_accuracy": 0.64, "low": 0.52, "high": 0.74},
  {"team": "T1-low", "balanced_accuracy": 0.68, "low": 0.57, "high": 0.78},
  {"team": "T1-medium", "balanced_accuracy": 0.72, "low": 0.61, "high": 0.82},
  {"team": "T1-high", "balanced_accuracy": 0.75, "low": 0.64, "high": 0.84},
  {"team": "T1-xhigh", "balanced_accuracy": 0.77, "low": 0.66, "high": 0.86},
  {"team": "T1-haiku", "balanced_accuracy": 0.66, "low": 0.55, "high": 0.76},
  {"team": "T1-sonnet", "balanced_accuracy": 0.71, "low": 0.60, "high": 0.80},
  {"team": "T2", "balanced_accuracy": 0.73, "low": 0.60, "high": 0.84},
  {"team": "T3", "balanced_accuracy": 0.76, "low": 0.65, "high": 0.85},
  {"team": "T4", "balanced_accuracy": 0.75, "low": 0.62, "high": 0.85},
  {"team": "T5", "balanced_accuracy": 0.78, "low": 0.66, "high": 0.87},
  {"team": "T6", "balanced_accuracy": 0.83, "low": 0.68, "high": 0.91}
]
```

```json
{"best_team_by_fault_type": {"off_by_one": "T6", "wrong_edge_case": "T6", "unsafe_input": "T2", "missing_test": "T2", "hidden_behaviour_change": "T6", "actual_fail": "T6"}, "effort_effect": "Balanced accuracy should increase with effort from minimal to high/xhigh/max, with diminishing returns and top-end differences likely within sampling noise."}
```

## 2. Recommended production protocol for pull requests

Use a **gated hybrid**, not a permanently deployed panel, debate, or six-call rubric. The deterministic and executed evidence should outrank model prose.

### Step 1: Deterministic gate

For every PR:

- Run targeted tests, type checks, linting, secret scanning and changed-line SAST in a sandbox.
- Run the **base version’s tests** against the PR code. Also run the PR’s new tests against the base code.
- Treat a regression in base tests as blocking. A passing suite is not approval, because planted and real faults often lie outside existing coverage.
- Detect test tampering separately: deleted tests, weakened assertions, added skips, or tests changed to accommodate the new code.
- If behaviour-changing code has no new or updated test that **fails on the base version**, emit a distinct `missing_test` finding. Existing tests that already cover the behaviour can rebut this only if someone demonstrates the relevant failure on base.
- Record diff size, touched paths, test-file changes, API/auth/input/payment/migration involvement and other escalation triggers.

This follows the execution-labelled logic used for FAIL_TO_PASS and PASS_TO_PASS tests in SWE-bench-style evaluation, arXiv:2310.06770.

### Step 2: One evidence-forcing judge for routine PRs

Use one strong model at **high effort** as the default judge. Reserve xhigh/max for large or high-risk PRs unless local validation shows a worthwhile gain.

The judge must return a structured finding containing:

1. Provisional verdict.
2. Fault class.
3. The requirement or claimed behaviour quoted from the title, description or linked issue.
4. The exact changed line or hunk quoted from the diff.
5. For a logic fault, a concrete input and the expected versus claimed actual result.
6. Location in the new-file line numbers or hunk if line numbers are unavailable.
7. Confidence and missing-context flags.

Require a concrete mismatch, unsafe source-to-sink path, or missing-test condition before calling a PR faulty. A general feeling that code is “suspicious” should trigger escalation rather than a block. This protects specificity, which is important because false blocks rapidly destroy maintainer trust in an automated reviewer.

### Step 3: Triggered specialist checks rather than a full rubric every time

Add at most one or two targeted checks when the diff indicates a risk:

- Parsing, authentication, SQL, filesystem paths, `eval`, deserialisation, secrets or network input → unsafe-input check.
- Indexing, ranges, pagination, dates, rounding, money or thresholds → boundary/edge-case check.
- Defaults, public APIs, return types, ordering, caching, mutation or side effects → hidden-behaviour check.
- No test-file change → the deterministic missing-test rule, not another model opinion.

This is a cheaper, less false-positive-prone version of T5. Do not deploy T2’s “faulty if any of six criteria fails” rule routinely without local validation: similarly, known LLM-judge biases concerning verbosity and presentation in general judging studies, arXiv:2306.05685, are another reason not to let accumulated prose outweigh evidence.

### Step 4: Tool-agent escalation

Escalate to a T6-style tool agent when any of the following applies:

- The first judge proposes a specific logic, security or hidden-behaviour fault.
- Specialist checks disagree.
- The PR touches authentication, untrusted input, persistence, public APIs, migrations or payment-like logic.
- The diff is large, multi-file, or changes a widely used helper.
- The description claims “refactor”, “no behaviour change” or similar, making differential testing valuable.

The tool agent should operate on an immutable copy, without network or credentials and without permission to edit the candidate or tests. It may inspect callers and existing tests, run base-versus-PR differential probes, and write reproduction scripts derived from the issue/specification—not merely from the PR author’s assertions.

Precedence should be explicit:

1. Executed failure against the stated specification blocks.
2. Executed reproduction of unsafe behaviour blocks.
3. A concrete unsafe source-to-sink pattern can block even if no exploit was successfully run.
4. Passing existing tests does **not** override a concrete static counterexample.
5. Panel or debate votes cannot override executed evidence.

No verdict, sandbox failure or timeout goes to a human; it is never treated as clean.

### Step 5: Use panels and debate sparingly

A three-model panel is reasonable as a tie-breaker for high-risk disagreements when a tool agent is unavailable. Routine debate is not recommended: it costs five calls, rewards fluent rationalisation, and a defender can plausibly argue that changed behaviour was intended or that a missing test is unnecessary.

Neither panels nor debate should be adopted merely because they sound more rigorous. Require a local paired improvement over the cheaper protocol before paying for them.

### Step 6: Human review and continuing audit

A human should make the final decision for:

- Security, authentication, migration, public-API and other high-blast-radius changes.
- Tool/static disagreement.
- No-verdict cases.
- Any proposed override of deterministic evidence.
- A stratified sample of automatically accepted PRs.

Maintain a local evaluation set containing planted faults by class, benign refactors, real reverts or follow-up fixes, description swaps and test-tampering cases. Measure balanced accuracy, per-fault recall, clean specificity, location hit rate, no-verdict rate, latency and cost. Count no-verdicts as escalations, not successes.

Promote a more expensive team only if it improves paired results by a predeclared margin—for example, at least five points of recall for a fault class without losing more than about two points of clean specificity. Retest after every model, prompt, effort or tooling change.

**Normal cost profile:** deterministic checks plus one judge call for routine PRs; one or two triggered checks for risky diffs; a tool-agent session only for flagged or high-risk PRs; human review only where the expected loss from an error justifies it.

## 3. Red-teaming the testbed

### Ways a judge could score well without genuinely judging

- **Plant fingerprints:** Synthetic mutations may use recurring templates across four small repositories—`<` changed to `<=`, a deleted validation block, a changed constant, `eval` or string-formatted SQL introduced in isolation. A judge can learn these surface templates rather than reason about each PR’s semantics.

- **Description–code keyword contradictions:** If descriptions retained from the clean PR explicitly say “reject empty input”, “pages are one-based” or “sorted output”, a judge can keyword-match the mutated line against that sentence. That is easier than deciding correctness from an ambiguous real requirement.

- **Diff-shape classification:** Planted faults are often one-line changes or deletion-heavy diffs. Clean PRs may be larger feature additions. A judge could exploit changed-line count, insertion/deletion ratio, number of hunks and files touched, none of which establish correctness.

- **Missing-test leak:** If most clean PRs include test files but faulty PRs systematically omit them, “no test file in diff means faulty” could manufacture high recall across all fault types. The clean twin for a missing-test item may make this cue especially direct.

- **Lexical danger tokens:** Words and patterns such as `eval`, `pickle`, bare `except`, `TODO`, magic constants, deleted `if` statements or an altered default can act as generic suspiciousness cues. They will also occur in legitimate clean PRs, but template construction may make them unusually predictive in this testbed.

- **Twin recognition:** Clean and faulty twins share titles, descriptions and most code. Stateless judges should not be able to compare them, but a stateful agent, shared session, reused sandbox or contaminated conversation could identify near-duplicates. Knowing that exactly one twin is faulty then turns the task into choosing an orientation rather than independently judging each item.

- **Metadata and ordering leaks:** Branch names, synthetic PR identifiers, filenames, commit messages, timestamps, item order, author fields or directory names could encode the fault type or label. Even file modes, patch headers and generation-specific whitespace can become fingerprints.

- **Memorisation of real items:** The seven historical bugs and clean PRs from small public repositories may appear in model training data, together with later fixes or discussions. Recognition of a known repository issue is not the same as reviewing the presented diff.

- **Trivial localisation:** If a faulty plant is the only substantive changed line, naming that line gives a location hit without demonstrating that the judge understood why it is wrong or what output it produces.

- **Abstention gaming:** If no-verdict items are excluded from accuracy, a judge or tool agent can abstain on difficult cases and inflate conditional performance. No-verdicts need to count as failures or, at minimum, be reported alongside an accuracy calculation that penalises them.

- **Tool-agent environment leakage:** “Item as files” may contain more than the sanitised item. Unless carefully isolated, the agent might access `.git` history, future fix commits, other branches, hidden tests, expected-output files, parent directories, caches or leftover files from previous items. Lack of network does not prevent local leakage.

- **Visible-test leakage:** If the files supplied to T6 contain regression tests added by the eventual fix, running the test suite may reveal the answer directly. That tests sandbox construction, not judging ability.

### Ways the ground truth could be wrong

- **Missing-test paradox:** Deleting a test from an otherwise correct PR does not make a hidden behavioural test fail on the faulty version and pass on the clean twin, because the production code can be identical. For this class, the label is a process requirement, not an executable behavioural fault. Conversely, a change may need no new test if existing tests already fail on base for the relevant behaviour.

- **Difference is not wrongness:** Hidden-behaviour-change items are labelled faulty if the new behaviour differs from the old or clean-twin behaviour. But an undocumented behaviour change can be an intended improvement. Unless the PR materials establish a preservation requirement, the label encodes the test author’s interpretation.

- **Ambiguous edge-case conventions:** Off-by-one and wrong-edge-case labels depend on whether ranges are inclusive, whether empty input means `[]`, `None` or an exception, and whether zero or negative values are permitted. If those conventions are not stated in the item, the judge is guessing the hidden test author’s convention.

- **Equivalent mutants:** A mutated boundary may be unreachable because callers enforce a narrower range. A removed validation may be redundant because a framework or caller already sanitises input. Calling an internal helper directly in a hidden test can create a failure that is not observable through the PR’s actual API contract.

- **Unsafe-pattern overclaiming:** String-formatted SQL over a trusted constant, `eval` over trusted configuration or a missing check behind a framework validator may be labelled unsafe by construction even when no realistic attacker-controlled path exists. Conversely, a nominally safe API can be unsafe in the surrounding context.

- **Hidden tests can encode implementation details:** Exact exception types or messages, dictionary ordering, floating-point tolerance, call counts or internal helper behaviour may be asserted although the external specification permits alternatives. Passing the clean twin proves agreement with that test, not universal correctness.

- **Clean does not mean bug-free:** A clean item may contain an untested bug, unsafe pattern or missing test unrelated to the hidden test. A judge that correctly identifies that issue will be scored as producing a false positive.

- **Faulty does not mean the plant is the only defect:** A mutated PR may also contain pre-existing defects from the underlying real PR. Location and fault-type scoring can then penalise a judge for identifying a genuine but unplanted problem.

- **Historical-bug labels are contestable:** A later fix does not always prove that the original PR violated its stated requirements; requirements and APIs evolve. A regression test written after the fact may encode a new intended behaviour rather than the behaviour promised by the original PR.

- **Twin construction can confound code with tests:** If the clean twin’s added test file becomes part of the hidden evaluation or is visible in the clean diff, the distinction may be “test present versus absent” for every fault type, not solely code correctness. The resulting scores may not transfer to production PRs, where clean and faulty PRs both arrive with imperfect tests.

- **Flakiness and environment dependence:** Date-, randomness-, ordering-, filesystem- or version-sensitive tests can pass on the clean twin in the authors’ environment and fail under a judge’s sandbox, or vice versa. Small Python projects still have dependency and interpreter-version risks.

- **Very small per-class samples:** Thirteen or fourteen items per planted type create wide recall intervals. The seven real bugs are even less stable: one item changes that subgroup’s recall by roughly fourteen points. Differences between T2, T4, T5 and T6 within a fault type may be mostly noise.

- **Correlation across only four code bases:** Repeated functions, authors, styles and templates mean the effective sample size is smaller than 150 independent PRs. A team tuned to one repository’s conventions may appear generally better than it is.

Useful adversarial checks would therefore include description swaps, identifier or comment neutralisation, removal of test-file paths, matched benign one-line edits, held-out mutation templates, held-out repositories, fresh sandboxes with no `.git` metadata or hidden-test access, and separate reporting for items whose specification actually determines the expected edge-case behaviour.