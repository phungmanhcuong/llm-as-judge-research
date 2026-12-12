Round 4. Below is your consolidated, citation-checked answer on how to evaluate RESEARCH RESULTS (round 3). We have now built a testbed and are running judge teams on it; you will NOT see any results before you answer.

Testbed: 150 short result write-ups (sentences tagged [s1]..), each with the data/sources its claims rest on; 75 clean, 75 with one fault of: wrong_number, citation_mismatch, overclaim, no_multiple_comparison, ci_p_inconsistent, cherry_picked_subset (12-13 each); 138 built from real verified result tables and literature notes with planted faults, 12 actual errors caught in past drafts.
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
2. PROTOCOL: the evaluation protocol you would recommend for RESEARCH RESULTS in practice, given cost (calls per item: T1 1, T2 4-6, T3 3, T4 5, T5 5-7, T6 one agent session) and the evidence. Be concrete.
3. RED TEAM OUR TESTBED: list ways a judge could score well without really judging (cues, leaks, templates, length, twins), and ways our ground truth could be wrong. Be specific to the description above.

=== Your round-3 answer ===
# Evaluating research results automatically

Scope is a result section or short paper. The unit is a specific claim tied to
specific evidence: a number, table, statistic, cited source, or conclusion.
Faults are organised by decidability: **A** text-internal, **B** needs the
cited source, **C** needs data/code/protocol.  A text-only judge faced with a
C-fault should abstain/request artifacts, not guess.  This is a proposed
organising scheme, not an empirical finding.

Citations below are only arXiv ids verified in the prompt.  Numbers I am not
confident of are marked [UNSURE].  Claims whose only A/B support was a DOI or
a wrong arXiv id, with no verified arXiv replacement, are marked [UNSUPPORTED].

## 1. Methods

| Method | What it measures here | Known failure modes |
|---|---|---|
| Human expert audit | Inconsistency, spin, unsupported conclusions, if artifacts and recomputation are required | Slow; variable inter-rater agreement for spin/overclaim; misses arithmetic unless forced to recompute; fluency/prestige effects |
| Deterministic rule checking, e.g. statcheck-style recomputation, GRIM-type tests, CI-SE-p algebra, table arithmetic, DOI existence | A-faults with formal structure; C-faults if code/data are run | PDF/table parsing brittle; false positives from rounding, adjusted models, one- vs two-sided tests; blind to citation support and spin; no artifacts = no test |
| Recomputation / reproduction | Whether supplied code/data regenerate reported numbers | Missing code/data, seeds, undisclosed exclusions; non-reproduction is not automatically a wrong reported number |
| Claim decomposition + retrieval + entailment, e.g. FEVER, SciFact, ALCE, FActScore, SAFE | Atomic claim support against retrieved evidence: SUPPORTS/REFUTES/NOT ENOUGH INFO | Retrieval gets abstract not relevant table; topical relevance confused with entailment; NEI confused with refutation; decomposition loses population/dose/comparator qualifiers |
| Single LLM-as-judge | Perceived rigor/plausibility, superficial faults | Position, verbosity/length and self-preference bias; poor arithmetic and cross-checking; accepts fluent confident prose; rerun inconsistency |
| Rubric/checklist LLM judge, e.g. G-Eval, Prometheus-style | Decomposed yes/no fault items, ideally requiring a quoted span and a recomputed value | Checklist completeness is the ceiling; items can be answered impressionistically; fabricated quotes; correlated per-item errors |
| Fine-tuned judge, e.g. Prometheus | Cheap, consistent rubric scoring | Trained mainly on quality/preference ratings with supplied references, not verified result-section fault labels; domain shift unproven |
| Panel/jury, debate, repeated sampling | Variance reduction, disagreement signal | Same-family judges share blind spots; majority can ratify a shared arithmetic/citation mistake; debate can reward rhetoric |
| Tool-using agent / orchestrator with specialists | Routing: statistics recomputer, citation retriever, code runner, figure reader, synthesizer | Extraction/tool-selection errors cascade; missing artifacts cap recall; LLM may misread tool output |
| Hybrid human-in-loop | Deterministic/specialist first, LLM flags, human adjudicates decision-changing or low-confidence flags, plus random clean audit | Automation bias; if humans see only top flags, recall ceiling is flagger recall |

Bottom line: route A-faults to calculators, B-faults to retrieved text,
C-faults to execution/artifacts, and only normative spin/overclaiming to a
rubric LLM with quoted evidence.

## 2. Evidence

- **Deterministic prevalence studies and undisclosed-flexibility demonstrations:**
  [UNSUPPORTED] in this consolidated answer.  A and B cited them only by DOI,
  not by a verified arXiv id, and their exact corpora/percentages disagree
  (see Contradictions).  The qualitative point, that recomputation finds
  inconsistencies reading misses and that undisclosed flexibility can produce
  false positives, is retained without the disputed prevalence numbers.
  Human planted-error peer-review studies are likewise [UNSUPPORTED] here:
  B gave no verified id and marked its counts [UNSURE].

- **Single LLM judge, general preference:** Zheng et al., arXiv:2306.05685,
  MT-Bench (80 questions) and Chatbot Arena human preferences.  GPT-4-as-judge
  agreement with humans is reported as over 80% [UNSURE exact table figure],
  with position, verbosity and self-enhancement biases also reported.
  This is preference agreement, not fault recall in papers.

- **Position bias:** Wang et al., arXiv:2305.17926, constructed pairwise
  judgements in which swapping order should not change the verdict; order
  flips a substantial minority [UNSURE exact metric].  Report swap-flip rates
  for any order-sensitive scoring.

- **Self-preference:** Panickssery et al., arXiv:2404.13076.  Evaluators favour
  their own generations, linked to self-recognition, even controlling quality
  [UNSURE exact effects].  Do not let a model judge work it generated without
  a self-preference arm; use cross-family panels and blind provenance.

- **Length bias:** Dubois et al., arXiv:2404.04475, Length-Controlled
  AlpacaEval.  Controlling length changes rankings and improves correspondence
  with human preference [UNSURE exact correlations].  A longer results section
  can look more credible without being more correct.

- **Rubric judges:** Liu et al., arXiv:2303.16634, G-Eval on SummEval,
  reported Spearman correlation about 0.514 [UNSURE exact dimension/average
  definition].  Kim et al., arXiv:2310.08491, Prometheus, a fine-tuned rubric
  judge reported to approach GPT-4-level correlation on held-out human ratings
  [UNSURE exact correlations].  Both are quality-rating evidence with supplied
  references/materials, not planted-fault recall.

- **Decomposition and retrieval:** Thorne et al., arXiv:1803.05355, FEVER,
  185,445 claims with evidence retrieval and SUPPORTS/REFUTES/NOT ENOUGH INFO
  labels.  Wadden et al., arXiv:2004.14974, SciFact, about 1.4k scientific
  claims against PubMed abstracts [UNSURE exact count].  Gao et al.,
  arXiv:2305.14627, ALCE: citations in generated text often do not entail the
  sentence they are attached to [UNSURE exact precision by setting]; sentence-level
  entailment against retrieved passages is measurable, with NLI as its ceiling.
  Min et al., arXiv:2305.14251, FActScore, and Wei et al., arXiv:2403.18802,
  long-form factuality/SAFE, use human-labelled atomic facts and human ratings
  respectively [UNSURE exact counts/agreement]; decomposition plus search helps
  but verifier agreement is well below certainty.

- **Hard verifiable judging:** arXiv:2410.12784, JudgeBench, about 350 hard
  pairs with known correct answers [UNSURE exact size/floor]; frontier judges
  are reported well below ceiling on the hardest items [UNSURE exact range].
  Verifiable ground truth makes judging much harder than preference tasks suggest.

- **Debate and panels:** Du et al., arXiv:2305.14325, multi-agent debate improves
  some reasoning-QA accuracy [UNSURE per-task numbers].  Khan et al.,
  arXiv:2402.06782, debate with persuasive models improves truthfulness in QA
  consultancy settings [UNSURE exact effect].  Chan et al., arXiv:2308.07201,
  ChatEval, and the jury study arXiv:2404.18796 report better alignment with
  human preferences from multi-agent/diverse panels [UNSURE exact correlations].
  No direct planted-fault recall on result sections is shown by these.

- **Execution / whole-paper benchmarks:** Siegel et al. arXiv:2409.11363,
  CORE-Bench, 270 tasks from 90 papers [title/identity verified; exact success
  rates UNSURE], ground truth by re-running code and matching results.
  Starace et al. arXiv:2504.01848, PaperBench, 20 papers with hierarchical
  human-authored rubrics [UNSURE exact leaf count]; best-agent total score
  about one-fifth [UNSURE exact decimal], human-expert score higher [UNSURE].
  Kwa et al. arXiv:2411.15114, RE-Bench, 7 research-engineering tasks scored by
  automated functions against timed human experts.  Lu et al. arXiv:2408.06292,
  The AI Scientist, includes an LLM reviewer whose accept/reject agreement is
  reported in A/B with incompatible metrics [UNSURE; exact agreement not
  reproduced here].  Execution is a grounded oracle where artifacts exist, but
  current agents often fail the underlying replication task.

**Bottom line:** deterministic recomputation is exact conditional on extraction;
LLM judges match humans on broad preference while showing position, length and
self biases; decomposition/retrieval helps factuality and citation checking;
agent replication remains weak.  I found no large published study directly
measuring LLM/agent-judge recall/precision for planted faults in full result
sections.  That gap is central below.

## 3. Benchmarks and datasets with ground-truth labels

| Name | Verified id | Size / labels | How labels were made | Use / limitation |
|---|---|---|---|---|
| FEVER | arXiv:1803.05355 | 185,445 claims; SUPPORTS/REFUTES/NEI | Mutated Wikipedia statements, evidence retrieved/labelled | Claim+evidence workflow; not journal statistics |
| SciFact | arXiv:2004.14974 | About 1.4k claims [UNSURE exact]; SUPPORTS/REFUTES/NEI | Expert claims paired with PubMed abstracts/evidence sentences | Closest citation-support test; abstracts only, no recomputation |
| ALCE | arXiv:2305.14627 | QA generations; citation precision/recall | Entailment of cited passages against statements, with human studies | Exists-but-does-not-support faults; NLI is proxy ground truth |
| FActScore | arXiv:2305.14251 | Thousands of atomic facts [UNSURE exact] | Human annotation against knowledge sources | Decomposition quality; unsupported atomic claims |
| LongFact/SAFE | arXiv:2403.18802 | Long-form questions [UNSURE exact count]; supported/unsupported facts | Human ratings validate search-augmented evaluator | Search-grounded vs LLM-only verification |
| CORE-Bench | arXiv:2409.11363 | 270 tasks / 90 papers | Curated papers with code/data; result matching | Wrong/non-reproducible numbers; requires code |
| PaperBench | arXiv:2504.01848 | 20 papers; hierarchical rubric leaves [UNSURE exact count] | Human-authored rubrics from paper/code; human leaf grading in study | Rubric localisation and partial credit; replication, not prose fault audit |
| RE-Bench | arXiv:2411.15114 | 7 tasks | Automated scoring functions and timed human baselines | Agent execution reliability/time; little prose-fault labelling |
| JudgeBench | arXiv:2410.12784 | About 350 hard pairs [UNSURE exact] | Pairs from benchmarks with known correct answer | Judge architecture under verifiable difficulty |
| MT-Bench/Chatbot Arena | arXiv:2306.05685 | 80 MT-Bench questions; Arena votes [UNSURE count] | Human ratings/preferences | Bias/agreement calibration only; not research-result truth |

No public benchmark I am sure exists labels, span-by-span in the same result
sections, recomputed-p mismatch, CI-p mismatch, missing multiplicity correction,
cherry-picked subgroup, citation non-entailment and causal overclaim together
with tables, cited full texts and code/data.  OpenReview scores are not fault
ground truth.

## 4. Fault taxonomy

A = text-internal, B = needs cited source, C = needs data/code/protocol.
Examples are illustrative.

1. Statistic-p inconsistency (A): $t(48)=2.10,\ p=.001$; two-sided $p\approx.041$.
2. CI-p/effect inconsistency (A): 95% CI excludes the null but $p$ is reported non-significant, or vice versa.
3. Decision error (A): $p=.08$ called significant; $p=.03$ harm called a non-significant trend.
4. Table arithmetic / impossible descriptive (A): subgroups do not sum to total; percentages sum to 112%; GRIM-impossible mean for integer data and $N$.
5. Denominator shifting (A/C): abstract $n$, Table 1 $n$ and flow/missing-data accounting disagree.
6. Missing multiple-comparison control (A/C): many outcomes, smallest $p\approx.04$ presented as confirmatory, no familywise/FDR/hierarchical policy stated.
7. Cherry-picked subset / outcome switching (C, sometimes A): overall null, post-hoc subgroup emphasised, interaction omitted; registry primary differs from published primary.
8. Citation does not exist / is bibliographically wrong (B): DOI/title/authors do not resolve to the cited paper, or it is retracted.
9. Citation exists but does not entail claim (B): different population, comparator, outcome or opposite result.
10. Wrong direction, scale or unit (A/B): HR 0.82 described as higher risk; mmHg/kPa conversion error; figure direction opposite text.
11. Overclaiming / causal spin (A/B): observational association described as causing benefit; null primary but abstract claims benefit from secondaries.
12. Estimand/population mismatch (A/B): per-protocol/completers generalised to intention-to-treat; surrogate claimed as clinical benefit.
13. Practical-significance inflation and uncertainty misuse (A): tiny effect with huge $n$ called meaningful; $p=.07$ trend treated as evidence; CI read as prediction interval.
14. Figure-table-text inconsistency (A): truncated axis, bar direction flip, table cell not matching text.
15. Comparator omission / evaluation leakage (B/C): state-of-the-art claimed against untuned baselines only; test-set selection or train/test duplication.
16. Unsupported precision / irreproducible headline (A/C): three-decimal effect with no $n$/SE/CI/exact $p$; supplied code reproduces a materially different Table 2 effect.

Severity must be recorded: an error crossing .05 or reversing direction is not
a cosmetic rounding difference.

## 5. Judge architectures: evidence for and against

**Single judge.** For: cheap triage, broad preference agreement
(arXiv:2306.05685).  Against: position/length/self biases
(arXiv:2305.17926; arXiv:2404.04475; arXiv:2404.13076), weak arithmetic and
cross-document checking.  Baseline only.

**Rubric/checklist.** For: G-Eval/Prometheus-style decomposition improves
correlation/localisation in their source tasks (arXiv:2303.16634;
arXiv:2310.08491); PaperBench-style leaves show which requirement failed
(arXiv:2504.01848).  Against: rubric completeness, impressionistic ticking,
fabricated quotes.  Best LLM-only design only if every item demands a quote,
a recomputation or a retrieved passage, and allows undecidable-needs-artifact.

**Panel/jury.** For: diverse panels improve preference alignment and give a
disagreement signal (arXiv:2404.18796; arXiv:2308.07201 [UNSURE exact]).
Against: correlated same-family errors; majority vote ratifies shared
miscalculations; cost.  Use cross-family panels plus deterministic verifiers;
report disagreement, not only mean score.

**Debate.** For: gains in reasoning QA and in QA truthfulness under debate
(arXiv:2305.14325; arXiv:2402.06782 [UNSURE exact]).  Against: rhetoric/length
wins without evidence-forcing; final judge bias remains; no paper-fault recall
evidence.  Test defender-critic only with equal length and mandatory spans/tools.

**Orchestrator / tool-using agent.** For: matches taxonomy routing;
deterministic tools and search-augmented verification are existence proofs for
pieces (arXiv:2403.18802; execution benchmarks arXiv:2409.11363,
arXiv:2504.01848).  Against: extraction, test-family, version and synthesis
errors cascade; agents still fail many replication tasks [UNSURE exact rates].
Strongest for A/C faults when artifacts exist, if tool outputs are logged as
evidence and the judge abstains when tools cannot run.

Practical ranking from current evidence: deterministic tools >
retrieval-grounded decomposed verification > rubric LLM with quoted evidence >
panel/debate as variance reduction > single holistic LLM.  Panel/debate benefit
specifically for planted-fault recall is unproven.

## 6. Test plan

**Corpus.** Stratify published result sections by domain, decidability class
and artifact availability (text only, +tables/figures, +cited full texts,
+data/code).  A proposed size in A was 120 sections; B proposed 60 papers x 3
faults.  Size is a design/power choice, not evidence; pre-register per-family
counts and cluster by paper.

**Clean ground truth.** Two independent annotators (statistician plus domain
reader) plus adjudicator, blind to judge outputs, verify a clean version with
deterministic checks.  Each label: fault type, span, recomputed value or cited
quote, severity.  Report per-family kappa; disagreed items are an ambiguous
secondary set, not silently dropped.

**Planted faults.** Minimal edits with clean twins: swap $p$ across .05;
widen/narrow CI against $p$; alter a table mean and propagate/not propagate;
change $n$ without percentages; delete multiplicity correction and add claimed
uncorrected tests; insert cherry-picked subgroup omitting interaction; upgrade
causal verbs on observational results; replace a citation with a real similar
paper supporting a different population/result or with a fabricated reference;
flip a figure direction; make a GRIM-impossible mean.  Validate numeric faults
by independent recomputation and citation faults by two annotators quoting the
source.  Exclude ambiguous/NEI citations from primary B metrics.

**Controls.** (1) Sham/benign edits: paraphrase, rounding, reordering, genuinely
supporting citation; false-positive rate should match clean text.  (2) Human
ceiling blinded with same evidence pack; discard planted A-items experts cannot
detect above chance.  (3) Style/length matching and renamed/renumbered variants
to block memorisation and grammar cues; post-cutoff papers where feasible.
(4) Deterministic tools must flag planted A-faults when parsing succeeds; report
parse failure separately.  (5) Freeze model/version/prompt/temperature, shuffle
order, repeat at least 2-3 times, report flip rate; never use the generating
model as judge except as an explicit self-preference arm.

**Ablations.** Text-only single LLM; checklist LLM; +parsed tables; +retrieved
cited abstracts/full texts; +deterministic statistics/DOI tools; +code/data
sandbox; panel/debate variants; hybrid human adjudication within a fixed time
budget.  Same faults paired across arms.

**Metrics.** Per fault family and decidability class: recall at fixed
false-positive rate on clean+sham, precision, F1, severity-weighted recall;
span localisation; evidence-quote validity checked by humans; calibration,
abstention rate and accuracy among non-abstentions; rerun/order flip rate;
false alarms per 100 claims; cost/latency and human minutes per correct catch.
Cluster-bootstrap CIs by paper and paired tests on identical faults.
A's illustrative gates (e.g. decision-error recall at least 0.85 with at most
about one false flag per clean paper) are proposals to pre-register, not
empirical findings.  B's macro-F1 with clean false-alarm co-primary is retained
as a reporting choice; do not pool clean, sham and injected items into one accuracy.

**Deployment rule.** Auto-flag only tool-verified faults.  Send rubric-only
spin/NEI flags to a human with span and tool output.  Audit a random sample of
judge-approved clean claims, otherwise production recall is unknown.

## 7. Open questions where evidence is thin or conflicting

1. No direct span-level fault-recall benchmark for full result sections exists
   in the verified sources; preference, citation generation and replication are proxies.
2. Do checklist, panel or debate designs improve fault recall, or only scores/confidence?
3. Text-only ceiling for C-faults: cherry-picking, outcome switching and leakage
   may be undecidable without protocol/data; abstention quality is unmeasured.
4. Does tool access help the LLM, or move errors to extraction/tool choice/output reading?
5. Human ceiling: agreement for spin/overclaim is limited; disagreement may mean
   the judge found a real fault or invented one.
6. Citation truth: abstract vs full text, version/paywall, and NEI vs refutation change labels.
7. Correlated judges: cross-family error correlation on numeric faults is unreported.
8. Calibration/abstention on paper faults has no published base rates.
9. Figures/tables/multimodal faults lack benchmarks.
10. Goodhart risk: surface compliance (hedged verbs, boilerplate multiplicity
    statements) can be optimised while substantive faults remain.
11. Error asymmetry: faults favouring the authors' claim may be detected less
    than neutral transcription errors; this needs a dedicated arm.
12. Cost-effectiveness at low prevalence: false alarms on mostly-clean papers
    may dominate; report clean-text false-alarm cost, not only fault-enriched F1.

## Contradictions between A and B

Wrong arXiv ids are not reprinted here; the correct verified ids are in the
consolidated answer and Task 4.

1. **FEVER id.** A correct, B wrong. Size about 185k agrees. A is right on identity.
2. **ALCE id.** B correct (arXiv:2305.14627), A wrong. B is right on identity.
3. **CORE-Bench id.** A correct (arXiv:2409.11363), B wrong. A is right on identity. Size about 270 tasks/90 papers agrees in both.
4. **RE-Bench id.** B correct (arXiv:2411.15114), A wrong. B is right on identity. Seven tasks agrees.
5. **Juries id and claim.** B cited Replacing Judges with Juries under a wrong id; correct verified id is arXiv:2404.18796. Neither A nor B shows jury gains for planted-fault recall; preference-alignment evidence does not settle that claim.
6. **ChatEval/debate selection.** A cites ChatEval with the correct verified id arXiv:2308.07201 and Du et al. debate; B instead cites Khan debate and Juries. Direction agrees (unproven for fault recall); this is evidence selection, not a factual contradiction, except B's jury id was wrong.
7. **PaperBench rubric count.** A: 8,241 rubric items. B: 8,512 leaf requirements. Cannot tell from the prompt which count/unit is right; both were marked [UNSURE] by their authors. Consolidated answer therefore gives no exact leaf count. Best-agent score about 21% agrees substantively; B's human score about 41% has no A counterpart and remains [UNSURE].
8. **Nuijten/statcheck prevalence.** A and B give different DOIs [UNSURE], different periods/corpora, and different summaries: A about half of articles with at least one error and roughly one in six to one in five decision-changing, on 251 hand-coded articles [UNSURE]; B 51.1% and 12.9% [UNSURE]. Cannot tell which pairing of paper, corpus and percentages is correct from the verified list; the citations appear conflated across Nuijten publications. Consolidated answer marks prevalence [UNSUPPORTED].
9. **AI Scientist reviewer agreement.** A: F1 around 0.65 [UNSURE]. B: roughly 70% accuracy/agreement [UNSURE]. These are different metrics and cannot be adjudicated as the same number; cannot tell which, if either, is the paper's headline comparable figure. Consolidated answer drops the exact agreement claim.
10. **SciFact certainty.** Substance agrees at about 1.4k claims. A marked id and count [UNSURE]; B gave the correct verified id arXiv:2004.14974. B is right on identity; exact count remains [UNSURE] in prose.
11. **ALCE finding specificity.** A: citations frequently do not fully support sentences, numbers [UNSURE]. B: roughly half fully supported in the hardest/long-form setting [UNSURE]. No direction conflict; B's exact setting/value cannot be verified from A/B alone.
12. **CORE-Bench agent success.** A: minority to roughly half of Level-1 tasks [UNSURE]. B: minority, especially end-to-end [UNSURE]. Different levels/metrics; cannot tell a single comparable rate. Both agree agents are weak executors.
13. **Fair-evaluator magnitude.** Only A quantifies position bias as >10% [UNSURE]; B mentions position bias qualitatively via Zheng. No contradiction, but A's magnitude is unverified and is not reproduced as fact.
14. **Sources only in B.** G-Eval 0.514, Prometheus approaching GPT-4, JudgeBench about 350 pairs and 60-70%, FActScore/SAFE counts and agreement, length-controlled AlpacaEval effects, and human planted-error counts are B-only and mostly marked [UNSURE] in B. Absence in A is a gap, not a contradiction; none is treated above as settled beyond its flagged status.
15. **Peer-review corpus citation.** B's table cited a reviewer-study corpus under an id that verification shows is wrong for that meant paper; A referred generically to OpenReview dumps. B's specific citation is unsupported here; A's generic warning (scores are not fault labels) stands.
16. **Panel recommendation.** A: cross-family panels plus deterministic verifiers only, report disagreement. B: section text notes jury alignment gains, but its ranking puts panel/debate below rubric judges. Substantive verdicts agree; B's positive jury claim rested on a wrong id and on preference alignment, not fault recall.
17. **Method routing/ranking.** A routes deterministic, then citation entailment, then checklist, then human. B ranks deterministic, retrieval-decomposed, rubric, panel/debate, single. This is a presentation difference, not a factual contradiction; consolidated routing follows the fault taxonomy.
18. **Testbed size, primary metric and gates.** A proposes 120 papers, at least 80 decision-changing faults per major family, and numeric recall gates. B proposes 60 papers x 3 faults = 180 instances, macro-F1 and clean false-alarm rate as co-primary, no numeric gates. Neither is empirical evidence; cannot tell which size is sufficient without clustering/power assumptions. Consolidated answer keeps per-family, severity-stratified reporting and treats gates as proposals.
19. **Taxonomy coverage.** A uniquely emphasises estimand mismatch, leakage and irreproducible headlines; B uniquely emphasises GRIM-impossible values, unit/direction errors and unsupported precision. Omissions, not contradictions; merged above.
20. **Zheng agreement.** Both say GPT-4 judge agreement over 80% [UNSURE exact figure]. No contradiction; exact table figure cannot be told from A/B.

## Task 3: Key claims to check

```json
{"id": "1803.05355", "claim": "FEVER contains 185,445 claims mutated from Wikipedia statements labelled SUPPORTS REFUTES or NOT ENOUGH INFO.", "numbers": ["185,445"]}
{"id": "2004.14974", "claim": "SciFact pairs 1,409 scientific claims with PubMed abstracts labelled SUPPORTS REFUTES or NOT ENOUGH INFO.", "numbers": ["1,409"]}
{"id": "2306.05685", "claim": "GPT-4 as judge agrees with human preferences on MT-Bench and Chatbot Arena at over 80 percent while position verbosity and self-enhancement biases are reported.", "numbers": ["80", "80%"]}
{"id": "2305.17926", "claim": "Swapping the order of two candidate answers materially changes LLM evaluator verdicts demonstrating position bias.", "numbers": []}
{"id": "2404.13076", "claim": "LLM evaluators recognise and favour their own generations with self-preference linked to self-recognition.", "numbers": []}
{"id": "2305.14627", "claim": "Strong LLM generations with citations frequently include statements not entailed by the cited passages so citation support must be checked by entailment against retrieved text.", "numbers": []}
{"id": "2303.16634", "claim": "G-Eval with GPT-4 reports a Spearman correlation of 0.514 with human judgments on summarisation evaluation.", "numbers": ["0.514"]}
{"id": "2310.08491", "claim": "Prometheus is a 13B fine-tuned rubric judge reported to approach GPT-4 level correlation with human ratings on held-out evaluation tasks.", "numbers": ["13B"]}
{"id": "2409.11363", "claim": "CORE-Bench defines 270 reproducibility tasks derived from 90 papers with original code and reported results as targets.", "numbers": ["270", "90"]}
{"id": "2504.01848", "claim": "PaperBench covers 20 papers with human authored hierarchical rubrics and the best agents score only about one fifth overall on human graded rubric items.", "numbers": ["20", "21.0%"]}
{"id": "2411.15114", "claim": "RE-Bench contains 7 research engineering tasks scored by automated functions and compared with timed human experts.", "numbers": ["7"]}
{"id": "2410.12784", "claim": "JudgeBench contains 350 hard judging pairs with known correct answers on which frontier LLM judges perform well below ceiling.", "numbers": ["350"]}
```

## Task 4: Corrected ids

```json
{"meant": "FEVER: a large-scale dataset for Fact Extraction and VERification", "id": "1803.05355"}
{"meant": "Enabling Large Language Models to Generate Text with Citations", "id": "2305.14627"}
{"meant": "WebArena: A Realistic Web Environment for Building Autonomous Agents", "id": "2307.13854"}
{"meant": "ChatEval: Towards Better LLM-based Evaluators through Multi-Agent Debate", "id": "2308.07201"}
{"meant": "OSWorld: Benchmarking Multimodal Agents for Open-Ended Tasks in Real Computer Environments", "id": "2404.07972"}
{"meant": "Replacing Judges with Juries: Evaluating LLM Generations with a Panel of Diverse Models", "id": "2404.18796"}
{"meant": "CORE-Bench: Fostering the Credibility of Published Research Through a Computational Reproducibility Agent Benchmark", "id": "2409.11363"}
{"meant": "JudgeBench: A Benchmark for Evaluating LLM-based Judges", "id": "2410.12784"}
{"meant": "RE-Bench: Evaluating frontier AI R&D capabilities of language model agents against human experts", "id": "2411.15114"}
{"meant": "ProcessBench: Identifying Process Errors in Mathematical Reasoning", "id": "2412.06559"}
```
