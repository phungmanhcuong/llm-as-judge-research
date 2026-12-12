```json
[
  {"team": "T1", "balanced_accuracy": 0.74, "low": 0.64, "high": 0.83},
  {"team": "T1-minimal", "balanced_accuracy": 0.60, "low": 0.51, "high": 0.69},
  {"team": "T1-low", "balanced_accuracy": 0.64, "low": 0.54, "high": 0.74},
  {"team": "T1-medium", "balanced_accuracy": 0.68, "low": 0.58, "high": 0.78},
  {"team": "T1-high", "balanced_accuracy": 0.71, "low": 0.61, "high": 0.80},
  {"team": "T1-xhigh", "balanced_accuracy": 0.73, "low": 0.63, "high": 0.82},
  {"team": "T1-haiku", "balanced_accuracy": 0.64, "low": 0.54, "high": 0.74},
  {"team": "T1-sonnet", "balanced_accuracy": 0.69, "low": 0.59, "high": 0.79},
  {"team": "T2", "balanced_accuracy": 0.72, "low": 0.61, "high": 0.82},
  {"team": "T3", "balanced_accuracy": 0.75, "low": 0.65, "high": 0.84},
  {"team": "T4", "balanced_accuracy": 0.73, "low": 0.62, "high": 0.83},
  {"team": "T5", "balanced_accuracy": 0.77, "low": 0.66, "high": 0.86},
  {"team": "T6", "balanced_accuracy": 0.81, "low": 0.70, "high": 0.89}
]
```

```json
{
  "best_team_by_fault_type": {
    "off_by_one": "T6",
    "wrong_edge_case": "T6",
    "unsafe_input": "T6",
    "missing_test": "T2",
    "hidden_behaviour_change": "T5",
    "actual_fail": "T6"
  },
  "effort_effect": "Increasing effort from minimal to high substantially improves detection of subtle boundary and edge-case faults, while xhigh to max adds little and increasingly risks false alarms on clean PRs."
}
```

## 2. Protocol for evaluating pull requests in practice

Use a tiered, gated hybrid. No LLM team should be the sole blocker or sole approver for consequential PRs until it has been shadow-validated on labelled PRs from the target repositories.

### Freeze the input and precedence rules

For every PR, supply the base SHA, unified diff with test files flagged, title/body and linked issue. Withhold merge status, author identity, future commits and gold/test patches.

Pre-register this evidence precedence:

1. **Harness-run deterministic evidence:** targeted tests, type/lint checks, critical SAST findings, and test-tampering detection.
2. **Reproduced execution evidence:** a scratch reproduction, rerun by the harness, with concrete input, expected output from the stated spec, and actual output.
3. **Focused worker evidence:** quoted file:line evidence tied to a specific fault.
4. **Rubric flags and panel/debate prose.**

A majority vote must not override a reproduced failure. Conversely, passing existing tests is weak evidence of correctness because the tests may not cover the changed boundary, input path or hidden behaviour.

### Deterministic gate before LLM judging

In a sandbox, run the changed-module tests and relevant dependents; run lint/types and security scanners where available. Also audit the test diff itself:

- A PR that weakens, deletes or makes assertions tautological is escalated, even if the suite passes.
- For behaviour-changing code, require an added or updated test that **fails on the base and passes on the PR** — the FAIL_TO_PASS pattern used in SWE-bench-style labelling, arXiv:2310.06770.
- “Changed lines executed” is not enough; the test must assert the changed behaviour.

Deterministic failures are not overridable by LLM prose. Passing tests merely move the PR to the next stage.

### Route by risk, not by a single architecture

- **Low risk:** docs, test-only changes, small mechanical refactors, no public API, input handling, auth, persistence, dependencies or concurrency.  
  Use deterministic gates plus **T1 at high effort**, requiring file:line evidence for any FAULTY verdict. Clean verdicts may be accepted, with a random human audit sample. Do not use minimal effort as a sole verdict.

- **Standard code PRs:** use **T5 lead-workers** as the default LLM judge. The lead must generate checks for specification/boundary behaviour, edge cases, callers/contracts, input safety, hidden behaviour relative to the description, and test adequacy. Workers must return evidence, not just votes. The lead’s decision is then confirmed where it alleges an executable fault.

- **High risk:** auth/authorisation, user input, deserialisation, SQL/file/network sinks, migrations, public APIs, money, concurrency, new dependencies, or large blast radius.  
  Use **T6 tool agent plus a human specialist**. The agent may explore callers and contracts, compare base/PR behaviour, and write scratch reproductions, but must not modify candidate code or tests. The harness reruns any claimed reproduction. Security/data/API findings still require human accountability.

### Use the other teams narrowly

- **T2 rubric:** valuable as an evidence generator, especially for missing tests and unsafe input, but do not deploy the raw “any criterion fails = reject” rule. Each failed criterion must be confirmed: quoted diff evidence for security/description faults, or a fails-on-base test for missing-test faults. Unconfirmed flags go to a human queue rather than automatically rejecting clean PRs.
- **T3 panel:** a reasonable three-call second opinion when model diversity is useful. Treat disagreement as escalation evidence; do not let two weaker models outvote reproduced execution evidence or the strongest judge merely by majority.
- **T4 debate:** reserve for disputed, high-impact cases where the critic can supply a concrete counterexample — input, expected behaviour, actual behaviour. Fluent defender prose should carry no weight against a reproduced failure. Routine debate spends five calls buying persuasion risk, consistent with known LLM-judge biases such as verbosity and position effects, arXiv:2306.05685.
- **T6 tool agent:** reserve for high-risk, ambiguous or flagged PRs because one session can cost far more than several ordinary calls. Require logs, sandboxing, no network or secrets, immutable candidate files, timeouts, and a structured verdict file.

### Output contract

Every verdict must contain:

- `accept`, `request-changes`, or `needs-human`;
- fault class from a fixed taxonomy;
- file and hunk/line;
- evidence: diff quotation, caller/contract reference, scanner finding, or input → expected → actual;
- for missing tests: why no existing or added test fails on the base;
- confidence and tool/test commands actually run.

“No verdict” is an escalation, never a clean verdict. Measure its rate separately and count it against coverage in deployment decisions.

### Calibrate locally before blocking

Before allowing any team to block merges, run it in shadow mode on a local labelled set: PRs followed by bugfixes/reverts, plus clean merged PRs, plus mutants labelled by hidden tests kept separate. Report, by fault type and repository: balanced accuracy, sensitivity, specificity, location hit rate, no-verdict rate, calibration, runtime and cost per caught fault. Revalidate after every model, prompt or effort change; model drift invalidates old thresholds.

## 3. Red-team of the testbed

### Ways to score well without really judging

- **Planted-mutant templates:** There are only four codebases and 13–14 examples per planted type. Repeated operators — `<` versus `<=`, `range(len(x)-1)`, removed empty-input guards, banned calls such as `eval`/`pickle`/string-built SQL — become recognisable templates. A judge can flag the “planted-looking” line without establishing reachability or intended behaviour.
- **Mutation artefacts in the diff:** A mutated line may contradict the adjacent comment, break local naming/formatting, leave an unused import/variable, or be the only stylistically anomalous hunk. Off-by-one and edge-case faults are especially likely to sit in isolation in otherwise clean code, making the faulty line visually salient.
- **Description–code mismatch by construction:** If faults were inserted without updating the original PR description, the description may literally state the boundary, validation or scope that the mutant violates. That is partly legitimate evidence, but it can turn the task into textual inconsistency spotting rather than repository-level judging. Hidden-behaviour items may be detectable simply because one extra change is unrelated to the stated purpose.
- **Test-presence shortcuts:** If clean twins routinely add tests and faulty twins remove or weaken them, “no test file changed” becomes a near-proxy for several labels, not just `missing_test`. Clean test assertions may also encode the exact boundary/edge value needed to expose the mutant.
- **Length and deletion cues:** Removing validation or tests makes faulty diffs shorter; adding an unrelated hidden-behaviour hunk makes them longer. Conversely, clean original PRs may be larger because they include tests, docs and refactoring. A judge can exploit lines added/deleted, hunk count, file count or total diff length instead of semantics.
- **Position cues:** The planted change may be the sole substantive hunk, the last hunk in a hidden-behaviour PR, or the only non-test arithmetic/security line. Always guessing that line inflates location hit rate.
- **Keyword blocklists:** `unsafe_input` mutants may use obviously banned APIs or unsanitised sinks. Flagging the keyword scores well without proving an attacker-controlled source, reachability, or absence of sanitisation elsewhere.
- **Twin memorisation across calls:** The full set contains both twins. If teams are run in one conversation, with cached context, shared logs or a shared workspace, a judge can compare a faulty item with its previously seen clean twin almost directly. Even with stateless calls, the four small public codebases may be in pretraining data, letting the model recall the canonical clean implementation and spot the mutation.
- **Tool-agent leakage:** T6 receives the item as files. If the sandbox contains `.git` objects, branches, stash entries, future fix commits, caches such as `.pytest_cache`/`__pycache__`, hidden tests, or other items’ files, the agent can recover the clean version or labels without judging. File timestamps and patch-application artefacts can also distinguish mutated files.
- **Provenance/style leakage:** The seven `actual_fail` PRs are real and therefore likely messier, longer or more historically situated than synthetic clean twins. A judge may classify by provenance style — “real-looking therefore faulty” — rather than by the bug.
- **Abstention gaming:** If no-verdict items are excluded from balanced accuracy, a judge can abstain on subtle edge cases and `actual_fail` items and answer only obvious templates. Unless no-verdicts are penalised or reported alongside coverage-adjusted accuracy, the headline score is inflated.
- **Base-rate calibration:** With exactly 75 clean and 75 faulty items, and fault types likely presented in blocks or with learnable frequencies, a judge that knows the design can tune its threshold to the artificial 50% prevalence rather than to real PR prevalence.

### Ways the ground truth could be wrong

- **`missing_test` does not fit the stated hidden-test rule:** If the code is otherwise correct, a hidden test cannot fail merely because the PR omitted a visible test. Either these items also contain a code fault — so the label is not purely “missing test” — or the label is conventional rather than execution-derived. Judges that correctly assess code behaviour can therefore be marked wrong.
- **Hidden tests may encode the clean twin, not the specification:** Tests selected because they pass the clean twin and fail the mutant may assert incidental details — ordering, exception type/message, return type, side effects or exact values — rather than required behaviour. Semantically acceptable alternative implementations could be labelled faulty.
- **Post-hoc test selection bias:** Searching for a test that separates the twins guarantees separation by construction, but some separating tests will be spurious, flaky or implementation-specific. Retaining only mutants that a hidden test catches also makes the benchmark easier than real faults that evade available tests.
- **Flakiness and environment dependence:** Timing, randomness, set/dict ordering, timeouts, dependency versions and Python-version differences can make a test fail on the faulty PR or pass on the clean twin for reasons unrelated to the fault. One run per twin is not a stable oracle.
- **Equivalent or unreachable mutants:** An off-by-one change may be unreachable because callers constrain the input; a missing edge guard may be redundant because validation occurs upstream; an unsafe pattern may be unreachable or receive only trusted internal input. Direct hidden tests can call helpers out of contract and label unreachable code faulty.
- **Ambiguous boundaries and edge semantics:** Descriptions may not specify inclusivity, empty/`None`/zero handling or error behaviour. The clean twin’s convention becomes ground truth even when another convention would be acceptable to maintainers.
- **Hidden behaviour is not automatically a defect:** An undocumented change may be an improvement, a necessary adaptation, or behaviour maintainers intended but the PR author described poorly. Preserving old behaviour in a hidden test does not prove the new behaviour is wrong.
- **Unsafe input depends on the trust boundary:** A banned-looking sink may be safe if input is trusted or sanitised outside the diff; conversely, a clean twin may use a risky pattern safely only in context. Construction labels based on the planted pattern can therefore diverge from real exploitability.
- **Clean items may not be truly clean:** “Passes the targeted hidden test” means only that the clean twin lacks the planted/separating fault. It may contain unrelated latent bugs, missing tests or security problems. A judge flagging those real issues is scored as a false positive because the label operationalises only the target fault.
- **Faulty items may contain multiple defects:** Location scoring assumes one planted hunk. If a judge finds a different genuine defect, or the mutant accidentally introduces several, location credit and fault-type attribution can be wrong.
- **Omission faults have no natural location:** For missing validation or missing tests, the “faulty line” may be an absent line in the clean twin. A judge pointing to the call site or function needing the guard/test may be substantively right but miss the planted location.
- **Test-patch interaction artefacts:** If the faulty PR modifies tests that the hidden test patch replaces, pass/fail may reflect patch-application conflicts or restored assertions rather than code behaviour alone. This is especially dangerous for `missing_test` and wrong-edge items.
- **The seven `actual_fail` labels carry hindsight risk:** Historical bugs may reflect later specification changes, bugs already present in the base, or fixes entangled with unrelated refactoring. With n=7, one disputed label swings that category by about 14 percentage points.
- **Correlated items overstate effective sample size:** Repeated templates across only four codebases mean the 150 items are not 150 independent draws. Per-type winners based on 13–14 items are highly unstable, and overall scores may not transfer to unseen repositories, languages or naturally occurring PRs.