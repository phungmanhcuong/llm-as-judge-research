## 1. Predictions

```json
[
  {"team": "T1", "balanced_accuracy": 0.73, "low": 0.62, "high": 0.83},
  {"team": "T1-minimal", "balanced_accuracy": 0.56, "low": 0.48, "high": 0.66},
  {"team": "T1-low", "balanced_accuracy": 0.63, "low": 0.53, "high": 0.74},
  {"team": "T1-medium", "balanced_accuracy": 0.69, "low": 0.59, "high": 0.80},
  {"team": "T1-high", "balanced_accuracy": 0.72, "low": 0.62, "high": 0.83},
  {"team": "T1-xhigh", "balanced_accuracy": 0.73, "low": 0.62, "high": 0.84},
  {"team": "T1-haiku", "balanced_accuracy": 0.62, "low": 0.52, "high": 0.73},
  {"team": "T1-sonnet", "balanced_accuracy": 0.69, "low": 0.59, "high": 0.80},
  {"team": "T2", "balanced_accuracy": 0.71, "low": 0.56, "high": 0.85},
  {"team": "T3", "balanced_accuracy": 0.75, "low": 0.64, "high": 0.85},
  {"team": "T4", "balanced_accuracy": 0.74, "low": 0.62, "high": 0.85},
  {"team": "T5", "balanced_accuracy": 0.77, "low": 0.66, "high": 0.88},
  {"team": "T6", "balanced_accuracy": 0.83, "low": 0.70, "high": 0.92}
]
```

```json
{
  "best_team_by_fault_type": {
    "wrong_number": "T6",
    "citation_mismatch": "T2",
    "overclaim": "T2",
    "no_multiple_comparison": "T6",
    "ci_p_inconsistent": "T6",
    "cherry_picked_subset": "T6"
  },
  "effort_effect": "Balanced accuracy rises sharply from minimal to medium/high effort and then plateaus, with xhigh and max differing by no more than noise."
}
```

## 2. Protocol for research results in practice

Use a claim-level, evidence-verifying cascade rather than any single team as a standalone judge. The testbed’s 50% fault prevalence is useful for comparing recall, but deployment prevalence will usually be much lower, so clean-item specificity and precision at realistic prevalence matter more than testbed balanced accuracy alone.

### Recommended default flow

1. **Inventory the claims and artifacts**
   - Split the item into claims attached to sentence tags.
   - For every claim, identify its supporting table, dataset, source text, or protocol passage.
   - If the decisive artifact is absent, return **INSUFFICIENT EVIDENCE**, not CLEAN. This applies especially to cherry-picking and outcome switching, which may not be decidable from the write-up alone.

2. **Run deterministic numeric checks before LLM judgment**
   - Use a script, not mental arithmetic, to check:
     - reported statistics against recomputed statistics;
     - CI–SE–p relationships;
     - table sums, percentages, denominators and subgroup totals;
     - the number of reported comparisons where multiplicity is claimed.
   - Predeclare rounding tolerances and distinguish:
     - cosmetic discrepancies;
     - discrepancies crossing a significance threshold;
     - direction-changing or otherwise decision-changing discrepancies.
   - Displays an LLM-computed number is not evidence; the executed calculation and its output are.

3. **Use T5-style adaptive checks as the default LLM layer**
   - A lead model inventories the claims and creates only applicable checks—typically two to five.
   - Skip irrelevant checks instead of recording them as passes: for example, no citation check when there is no citation, and no multiplicity check for one clearly prespecified primary test.
   - Each worker must return:
     - claim verdict;
     - fault type;
     - sentence tag;
     - a quoted span from the item;
     - either a recomputed value or a quoted supporting source passage.
   - A worker’s unsupported impression should not by itself produce a FAULTY verdict.

4. **Escalate numeric and data-dependent claims to T6**
   - Use the tool agent selectively where it has a real advantage:
     - wrong numbers;
     - CI–p inconsistency;
     - overall-versus-subgroup calculations;
     - enumerating comparisons across tables and source files.
   - Require the agent to preserve its script, inputs and output.
   - If the sandbox session fails, extraction fails, or the supplied files do not permit recomputation, escalate rather than treating the result as clean. Execution-grounded checking is the attraction of this design, but agent execution is not automatic merely because code can be run (arXiv:2409.11363).

5. **Check citations by entailment, not topical similarity**
   - For each citation-dependent claim, extract the required population, intervention or exposure, comparator, outcome, direction and effect from both the claim and the source.
   - Require a source quotation and verify that the quotation actually appears in the supplied source.
   - Distinguish:
     - source supports claim;
     - source contradicts claim;
     - source is only topically related;
     - supplied source is insufficient to decide.
   - Citation existence and topical relevance are not support; sentence-level entailment against the cited passage is the relevant test (arXiv:2305.14627).

### Fault-specific decision rules

- **Wrong number:** FAULTY only when the recomputed value lies outside a rounding interval compatible with the report, or when the text and table cannot both be correct under the stated denominator/model.
- **CI–p inconsistent:** Recompute under the stated test/model. If the item does not identify whether the interval and p-value came from adjusted, robust or one-sided analyses, mark INSUFFICIENT rather than automatically FAULTY.
- **No multiple-comparison control:** Require all three elements: a family of comparisons, a confirmatory interpretation of the highlighted result, and no stated correction, hierarchy or prespecified testing policy in the item or protocol.
- **Cherry-picked subset:** Compare the highlighted subgroup with the overall/primary result and check for a prespecified subgroup rationale and interaction result. Without protocol information, many such items should be INSUFFICIENT EVIDENCE rather than definitively FAULTY.
- **Overclaim:** Compare the exact claim span with the design and primary result in the source. Upgrade from association to causation, or from a null primary result to an efficacy claim based on secondary findings, is the core fault—not merely confident wording.

### Role of the other teams

- **T1:** Use only as a one-call, low-stakes triage screen at high/max effort. Do not use minimal/low effort for numerical auditing, and do not let T1’s recall become the ceiling for high-stakes review.
- **T2:** Use its per-criterion outputs diagnostically, especially for citations and overclaiming. Do **not** deploy the raw “any criterion fails” rule as the final verdict without calibration: if each of six criteria has even a modest clean-item false-flag rate, their union can destroy specificity.
- **T3:** Use the cross-family panel as a disagreement detector or tie-breaker. Majority vote is useful for variance reduction, but two weaker models should not automatically outvote the strongest model on a subtle arithmetic question.
- **T4:** Reserve debate for contested interpretive cases such as overclaiming or cherry-picking, and require both sides to cite spans or computations. It is too expensive and rhetoric-sensitive to be the default for every item.
- **T6:** Use targeted escalation, not necessarily for every item. Its session cost is justified for primary, decision-changing or numerically checkable claims.

### Human review and quality control

Send to a human:

1. every proposed external allegation of fault, including tool-verified ones;
2. every rubric-only overclaim or cherry-picking flag;
3. every INSUFFICIENT EVIDENCE case;
4. a random sample of items judged CLEAN to estimate missed faults and rerun flips.

Report, separately by fault type:

- faulty recall;
- clean specificity;
- precision at plausible deployment prevalence;
- exact location-hit rate;
- no-verdict rate, counted as a failure in the headline result rather than excluded;
- rerun/order flip rate;
- cost per correct decision-changing catch.

Freeze prompt, model and effort during a deployment evaluation, and separately report performance on planted faults and naturally occurring errors.

## 3. Red-team review of the testbed

### Ways a judge could score well without really judging

- **Fault-template vocabulary:** Overclaims may be signalled mainly by words such as “causes”, “demonstrates” or “proves”; cherry-picked items by conspicuous subgroup language; multiplicity items by several p-values and no correction boilerplate. A keyword heuristic could detect the planted template without checking the design or data.

- **Deletion and insertion artifacts:** Removing a multiplicity sentence or interaction sentence makes an item shorter; adding a subgroup sentence makes it longer. Sentence count, token count and the number of p-values may therefore leak the label.

- **Sentence-tag and position leaks:** If planted faults are disproportionately in the first, last or longest tagged sentence, a judge can exploit location priors. Edited sentences may also differ in spacing, punctuation, tense, hedging or formatting from the surrounding authentic text.

- **Rounding fingerprints:** A planted wrong number may use an unnaturally round value, break the source table’s rounding convention, or produce percentages that conspicuously sum to 112% rather than a plausible rounding total. Detecting the edit fingerprint is easier than auditing realistic errors near a rounding boundary.

- **Citation-topic shortcut:** If citation mismatches were created by substituting a clearly different paper, simple keyword overlap on population, intervention and outcome may suffice. That does not test the harder real-world case: same topic and population, but a different result or effect direction.

- **Source-note leakage:** Literature notes written for the testbed may phrase the mismatch almost explicitly—for example, by neatly listing the claim population beside a different source population. T2 and T5 workers could pattern-match those notes without reading an actual source.

- **Clean-versus-edited style:** Clean items are built from verified real material, whereas faulty items contain an inserted or rewritten sentence. Differences in fluency, certainty, connective phrases or authorial voice may identify the edited sentence before the judge checks its truth.

- **Memorization of real sources:** Because 138 items derive from real tables and literature, a model may recognize the original published result from pretraining and notice that a planted number differs. That is not necessarily evidence-based judging from the supplied item.

- **Twin and duplicate structure:** If the same base result appears in clean and faulty versions, the effective sample size is below 150. Within a stateless per-item call, the judge cannot directly compare twins, but pretraining familiarity and correlated items can still inflate scores and make confidence intervals too narrow.

- **50% prevalence and exactly one fault:** A judge that knows the testbed design can tune its threshold to flag roughly half the items and always choose the single most suspicious sentence. That calibration may look strong here while producing unacceptable false alarms at ordinary deployment prevalence.

- **Sandbox leakage for T6:** Unless the sandbox is rigorously isolated, the agent may exploit file names, timestamps, edit history, hidden folders, leftover outputs or other items. A recently modified table file, for instance, could reveal where a fault was planted.

- **State leakage across items:** If T6 sessions, caches or agent context are reused, information from earlier items could leak into later judgments. Fresh-session isolation and shuffled item order need to be demonstrated, not assumed.

- **Location shotgun:** If a team can list several locations, naming many sentence tags can inflate location-hit rate. Location scoring should reward one precise span and penalize indiscriminate lists.

- **No-verdict gaming:** If no-verdict cases are excluded from balanced accuracy, a team can improve its apparent score by abstaining on hard items. No-verdicts must be included as errors in the headline metric.

### Ways the ground truth could be wrong

- **“Clean” may only mean “no fault was planted.”** Real published result text can still contain spin, partial citation support, rounding inconsistencies or ambiguous multiplicity practices. A judge flagging a genuine pre-existing problem would be counted as a false positive.

- **Adjusted and unadjusted analyses may be conflated.** A CI and p-value can look inconsistent because they came from different models, robust standard errors, one-sided tests or rounding. Unless the item specifies the model, the planted CI–p label may not be uniquely decidable.

- **Wrong-number edits may be cosmetic or ambiguous.** A changed digit may not alter interpretation, may correspond to another denominator or analysis population, or may be compatible with the table under rounding. Severity and decidability need item-level verification.

- **Multiplicity is partly normative.** Reporting unadjusted p-values is not automatically a fault if the analyses are exploratory, hierarchical or prespecified for separate questions. The item must establish that the highlighted result is being treated as confirmatory.

- **Cherry-picking depends on intent and prespecification.** A subgroup may have been planned even when the write-up omits the interaction result. Without the protocol, designer intent may make the label clear to the testbed creator but not decidable from the judge’s evidence.

- **Overclaim labels may be contestable.** Causal language may be supported by an RCT or by other passages in the source; conversely, the clean version may already contain mild spin. Annotator disagreement should form an ambiguous set rather than being forced into a binary label.

- **Citation labels may depend on material outside the supplied notes.** A claim apparently unsupported by an abstract or literature note may be supported in the source’s full text, table or later version. Verification of retrieved tables does not by itself verify entailment.

- **One planted edit can create several faults.** Changing a number can simultaneously create a CI–p inconsistency; replacing a citation can create both non-entailment and an unsupported conclusion; deleting a correction can create both multiplicity and overclaim faults. Single-label scoring may therefore misclassify the fault type and location.

- **The edit may not be propagated everywhere.** If a number is changed in one sentence but the table, abstract-like summary or another sentence retains the original value, there may be several defensible locations. Conversely, if the editor also changes the supplied data, the item may become internally consistent even though it differs from the real publication.

- **Literature notes may introduce their own errors.** If judges are given notes rather than the underlying papers, a mismatch between claim and note could be a note-taking error rather than a citation fault in the original result write-up.

- **The 12 natural errors are not distributionally comparable.** Items caught in past drafts were caught precisely because someone noticed them; they may be easier, messier, more severe or multiply faulty. Pooling them with 138 planted items can distort per-type rankings.

- **Planted faults may be unrealistically obvious.** Large edits that cross significance thresholds by a wide margin may be easy to detect, whereas real errors often sit near rounding boundaries. High testbed recall would then overstate field performance.

### Diagnostics worth running

- Score simple baselines using only length, sentence count, number of p-values, causal verbs, subgroup mentions and citation-keyword overlap.
- Re-run teams after paraphrasing, shuffling sentence order, removing tags, and making sham edits to clean items.
- Create length- and style-matched clean/faulty twins and report planted and natural items separately.
- Audit T6 sandboxes for defensively isolated files, randomized order, fresh sessions and absence of metadata or hidden labels.
- Have blinded experts re-adjudicate a stratum of clean, overclaim, cherry-pick and citation items, retaining disagreed items as an explicit ambiguous category.