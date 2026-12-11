## 1. Predictions

```json
[
  {"team": "T1", "balanced_accuracy": 0.69, "low": 0.60, "high": 0.78},
  {"team": "T1-minimal", "balanced_accuracy": 0.59, "low": 0.50, "high": 0.68},
  {"team": "T1-low", "balanced_accuracy": 0.62, "low": 0.53, "high": 0.71},
  {"team": "T1-medium", "balanced_accuracy": 0.65, "low": 0.56, "high": 0.74},
  {"team": "T1-high", "balanced_accuracy": 0.67, "low": 0.58, "high": 0.76},
  {"team": "T1-xhigh", "balanced_accuracy": 0.68, "low": 0.59, "high": 0.77},
  {"team": "T1-haiku", "balanced_accuracy": 0.60, "low": 0.50, "high": 0.69},
  {"team": "T1-sonnet", "balanced_accuracy": 0.66, "low": 0.57, "high": 0.75},
  {"team": "T2", "balanced_accuracy": 0.71, "low": 0.60, "high": 0.81},
  {"team": "T3", "balanced_accuracy": 0.70, "low": 0.61, "high": 0.79},
  {"team": "T4", "balanced_accuracy": 0.71, "low": 0.61, "high": 0.80},
  {"team": "T5", "balanced_accuracy": 0.74, "low": 0.65, "high": 0.83},
  {"team": "T6", "balanced_accuracy": 0.78, "low": 0.67, "high": 0.87}
]
```

```json
{
  "best_team_by_fault_type": {
    "wrong_number": "T6",
    "citation_mismatch": "T5",
    "overclaim": "T5",
    "no_multiple_comparison": "T6",
    "ci_p_inconsistent": "T6",
    "cherry_picked_subset": "T6"
  },
  "effort_effect": "Higher effort should improve balanced accuracy monotonically with diminishing returns, with the largest gains from minimal to medium and a near plateau from xhigh to max."
}
```

## 2. Protocol for research results in practice

Use a **tiered, evidence-forced cascade**, not one judge architecture for every claim.

### Tier 0 — Claim map and deterministic checks for every item

1. Split the write-up into tagged claims. For each claim, store:
   - the sentence span;
   - the number, CI, test, denominator, outcome, subgroup and comparator;
   - the table cell/data element it should match;
   - the cited source passage and study design.
2. Run ordinary deterministic code—not necessarily a full T6 agent session—for:
   - sums, percentages, denominators and table–text consistency;
   - effect/CI/SE/p algebra, allowing for rounding propagated from the reported decimals;
   - conversion between statistics where the method is clear;
   - enumeration of tests, outcomes and subgroups.
3. A deterministic mismatch is auto-faulty only if it exceeds the predeclared rounding tolerance and is decision-relevant, such as crossing the stated significance threshold or reversing direction. If the CI and p-value may come from different legitimate methods, or the relevant footnote/protocol is missing, mark **undecidable**, not clean.

### Tier 1 — Cheap LLM triage

Use **T1 at high or max effort, one call per item**, to produce the claim map and initial flags. Do not treat a T1 “clean” verdict as certification. Minimal or low effort is suitable only for extraction or counting steps whose output is deterministically checked.

Escalate independently of the T1 verdict when any of these feature triggers is present:

- causal or confirmatory language;
- a highlighted subgroup;
- multiple outcomes or comparisons;
- a headline number near a decision threshold;
- reliance on an external citation;
- disagreement between text, table, data or source;
- claims from the primary outcome, abstract or conclusion.

Also send a predeclared random sample of apparently clean items to Tier 2; otherwise missed-fault recall in production remains unknown.

### Tier 2 — Lead-workers as the default deep LLM review

For escalated items, use **T5 lead-workers, roughly 5–7 calls per item**. The lead should generate checks tailored to the item, covering as applicable:

- text–table–data numerical agreement;
- CI–p consistency;
- citation entailment;
- multiplicity;
- subgroup versus overall result and interaction;
- claim strength versus design and primary result.

Each worker must return a quoted span plus either a recomputed value or a quoted source passage. “Criterion failed” without evidence is not sufficient. The lead adjudicates conflicts and FP-prone worker flags instead of applying a mechanical OR rule.

This is why T2 should not normally be the final production rule: one call per criterion may improve recall, but “faulty if any of six criteria fails” compounds false positives. Use individual T2 criterion failures as leads for T5, tool verification or human review.

### Tier 3 — Tool agent selectively

Use **T6** where files actually permit verification and the result matters:

- headline wrong-number and CI–p checks;
- recounting tests for multiplicity;
- recomputing overall and subgroup effects, ideally including an interaction check;
- checking supplied code/data against reported tables;
- searching source files for contradictory populations, outcomes or numbers.

Require the Python code, inputs and output to be saved with the verdict. If parsing or execution fails, the result is **undecidable/human review**, not clean. Execution-grounded checking is aligned with the reproducibility approach in CORE-Bench, arXiv:2409.11363.

Reserve the full T6 session for high-risk or unresolved items rather than every short write-up. Routine T4 debate is not cost-effective: it also costs about five calls, but same-family rhetoric can overwhelm evidence. T3’s three calls are better used for contested semantic cases sampled for calibration than as the routine default.

### Fault-specific decision rules

- **Wrong number:** faulty only on a reproduced mismatch beyond rounding tolerance.
- **CI–p inconsistent:** faulty only when both purportedly concern the same estimand/test and cannot be reconciled by rounding or a stated alternative method.
- **Citation mismatch:** require a source quote contradicting the claim’s population, comparator, outcome, direction or number. Topical irrelevance or “not enough information” goes to a human. This follows the entailment distinction demonstrated by ALCE, arXiv:2305.14627.
- **Overclaim:** require the causal/confirmatory wording, the design and the primary result in the evidence pack.
- **No multiple-comparison control:** do not flag merely because the words “corrected” or “Bonferroni” are absent. Enumerate the relevant family and establish that an uncorrected result is being presented confirmatorily; otherwise request the protocol.
- **Cherry-picked subset:** require the overall result, subgroup result and, where available, interaction or prespecification evidence. Emphasis alone is not proof.

### Human review and reporting

Send to a human:

- every semantic-only fault that would change an editorial or scientific decision;
- citation “not enough information” cases;
- tool/parser failures;
- conflicts between deterministic checks and LLM judges.

Report, separately by fault type, recall, specificity, location accuracy, no-verdict rate, rerun flip rate, calls/time and cost per verified catch. Balanced accuracy on a 50%-faulty gold set must not be mistaken for production precision: for illustration only, at 10% prevalence with both recall and specificity equal to 0.75, precision would be 25%. Therefore LLM flags should trigger verification, not automatic rejection.

Allocate effort asymmetrically: medium/high for triage, max for the lead/adjudicator on escalated items, and smaller models mainly for first-pass extraction. Freeze and log model, prompt, effort and tool versions.

## 3. Red teaming the testbed

### Ways judges could score well without genuinely judging

- **Planted-edit formatting cues:** A changed number may have different decimal places, trailing zeros, digit transposition patterns or precision from neighbouring numbers. A changed p-value may use a different format, cross 0.05 conspicuously or duplicate another p-value in the table.
- **Inserted-sentence style:** Planted overclaim, subgroup or multiplicity faults may appear as an extra, unusually causal, unusually specific or stylistically discontinuous sentence. A judge can learn to flag the “odd sentence” rather than verify it.
- **Keyword templates:**
  - strong verbs such as “causes” or “proves” → overclaim;
  - absence of “adjusted”, “Bonferroni”, “Holm” or “FDR” → no multiplicity control;
  - “significant” next to a subgroup label → cherry-picking;
  - low lexical overlap with the cited source → citation mismatch.  
  These shortcuts can work on templated planted faults while failing paraphrases such as “hierarchical gatekeeping preserved the familywise error rate.”
- **Topical citation swaps:** If mismatched citations were replaced with similar but clearly different papers, clean sources may share exact phrases, populations and numbers with the claim while faulty sources are obviously about another outcome. Keyword overlap then substitutes for entailment.
- **Length and count cues:** Adding a subgroup sentence or extra outcomes can make faulty items longer; deleting a correction sentence can make them shorter. Sentence count, number count, source count or table density may therefore leak the label overall or within a subtype.
- **Sentence-tag and location priors:** The planted sentence may disproportionately occur late, after a table, or in the sentence containing “significant”, a causal verb or a subgroup name. Guessing that sentence can produce location hits without verification. Renumbering errors or tag gaps would be an even stronger leak.
- **One-fault and 50% base-rate exploitation:** A judge that assumes exactly one fault, or knows that half the items are faulty, can stop at the first anomaly and lower its threshold on borderline clean items. That strategy need not transfer to manuscripts with zero or multiple faults, or to low-prevalence production use.
- **Twin/template leakage:** If clean and faulty twins share the same base write-up, a judge exposed to multiple items in one context, or an agent with persistent files/cache, could compare versions and locate the edit directly. Even stateless judges benefit because the edit is often the only stylistic discontinuity.
- **File-system leakage, especially for T6:** Filenames, directory order, timestamps, file sizes, comments, hidden sheets, tracked changes or leftover generation scripts could reveal which file was edited. A tool agent could grep for “planted”, compare versions or inspect metadata without performing the scientific check.
- **String-search shortcuts:** A wrong number may be the only number absent from all tables/data; a mismatched citation number may be found by exact searching. That detects the planted edit but does not establish the correct estimand, denominator or statistical method.
- **Memorisation and provenance:** Real published tables and literature may be recognisable from pretraining, allowing a judge to notice departures from the published original rather than reasoning from the supplied evidence. The 12 real draft errors may also have a recognisable internal-draft style distinct from polished clean sources.
- **Abstention gaming:** If balanced accuracy is calculated only over returned verdicts, a team could improve its apparent score by issuing no verdicts on hard cases. The handling of no-verdicts must therefore be explicit.
- **Rubric-template alignment:** T2’s six criteria may mirror the six planted categories and their surface templates almost exactly. High T2 performance could show prompt–template alignment rather than general research-result auditing.

Useful audits would include format normalisation, length-matched benign edits, paraphrased planted faults, benign subgroup/correction/causal statements using the same templates, randomised sentence positions and tags, scrubbed file metadata, and evidence-quote verification.

### Ways the ground truth could be wrong

- **Construction is not validation:** Calling an item faulty because the builders planted an edit does not prove that the resulting item is faulty from the evidence shown to the judge. Blind reannotation from the item alone could disagree.
- **“Verified” tables may merely be accurately transcribed:** A published table can contain original statistical errors, inconsistent denominators or model-based values that are not meant to be simple recomputations. Clean items inherited from such tables could therefore be mislabelled.
- **Omitted context can change labels:** Footnotes, protocols, registries, full texts, analysis plans or supplementary methods may explain an apparent mismatch, prespecified subgroup, hierarchical testing procedure or adjusted p-value. Short excerpts are especially vulnerable to this problem.
- **Legitimate CI–p discrepancies:** Wald CIs, score or likelihood-ratio tests, robust standard errors, one-sided tests and multiplicity-adjusted p-values need not invert to one another exactly. An apparently inconsistent planted pair might be defensible if method details are absent.
- **Wrong-number ambiguity:** The altered number might correspond to a different denominator, adjusted model, subgroup or secondary estimand present in the literature notes. Percent versus percentage-point confusion and aggressive rounding edits can also blur the label.
- **Citation support is graded:** A source may partially support a claim, support it in an abstract but not full text, or support a related population/outcome. Binary labels hide “not enough information” and partial-entailment cases, as well as version changes or errata.
- **Multiplicity is normative:** Not every collection of tests forms one family requiring correction, and exploratory analyses need not be corrected in the same way as a confirmatory primary claim. Absence of a correction statement in an excerpt does not prove absence in the paper or protocol.
- **Cherry-picking requires history:** The supplied results alone may not prove that a subgroup was post hoc. It could have been prespecified, stratified by design or supported by a significant interaction omitted from the excerpt. Builder intent is not necessarily item-decidable evidence.
- **Overclaim thresholds are subjective:** Causal language may be justified for a randomised design, while hedged language can still imply more than the primary result supports. Annotators may reasonably disagree about borderline wording.
- **Planted edits can create multiple faults:** Changing a CI endpoint can create both wrong-number and CI–p faults; deleting multiplicity control can also create overclaim; changing a citation can create unsupported-claim faults. The assigned single type and single location may therefore be incomplete.
- **Propagation/location ambiguity:** If an edit was propagated to text, table and data—or deliberately not propagated—the “fault location” may legitimately be one or several spans. Scoring one exact span can penalise correct reasoning.
- **The 12 real errors are a different population:** Errors caught in past drafts may be unusually salient, trivial, multiple or context-dependent. Mixing them with 138 planted faults confounds fault type with provenance and difficulty.
- **Clustering and small fault cells:** With only 12–13 items per fault type, and possibly repeated source papers, tables or templates, apparent per-type winners can be driven by one source or template family. Twins further reduce the effective sample size.

The central audit question is therefore not only “which team wins?” but “which team wins after paraphrasing, formatting normalisation, metadata removal and benign-template controls, using independently adjudicated labels?”