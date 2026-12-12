# Evaluating research results automatically: claims, numbers, statistics, citations, conclusions

Scope: a result section or short paper, not idea novelty alone and not code alone. Most faults fall into three decidability classes:

- **A. Text-internal:** decidable from manuscript alone — CI/p/effect inconsistency, percentages that do not sum, figure direction opposite text.
- **B. Needs cited source:** decidable only against the cited abstract/full text — citation does not support claim, wrong population/outcome.
- **C. Needs data/code/protocol/registry:** decidable only with artifacts outside text — cherry-picked subset, outcome switching, data leakage, irreproducible table. A text-only judge presented with a C-fault should abstain/request artifacts, not guess. Any evaluation that does not stratify by A/B/C will overstate LLM-judge performance.

Numbers/citations I am not sure of are marked **[UNSURE]**.

## 1. Methods

| Method | What it measures | Known failure modes on this target |
|---|---|---|
| **Human expert audit** — separate domain reviewer, statistician, citation checker | All A+B+C faults, if artifacts supplied and recomputation required | Slow; low-to-medium inter-rater agreement for spin/overclaim; halo/prestige effects; misses arithmetic errors unless forced to recompute; inconsistent thresholds for multiplicity and “trend” language |
| **Rule / deterministic test-based** — statcheck-style p-recomputation, table arithmetic, n/% denominators, CI–SE–p algebra, DOI/reference existence, code re-execution | A-faults with formal structure; C-faults when code/data run | PDF/table parsing brittle; false positives from rounding, adjusted models, non-standard tests; blind to citation support and overclaiming; no code/data = no test |
| **Retrieval + entailment verifier** (specialist classifier or LLM NLI) — decompose claims to atomic units, retrieve cited source, check entailment/relevance/population/outcome match | B-faults: citation support, claim–evidence alignment | Abstract ≠ full text; entailment ≠ relevance; NLI fails on numbers, negation, subgroup/population mismatch; paywalled/versioned sources |
| **Single LLM-as-judge** — one prompted model scores flaws/severity holistically | Perceived rigor, plausibility, readability; superficial A/B faults | Position/verbosity/self-preference bias; poor arithmetic; accepts fluent confident narrative; grade inflation; hallucinated justification; inconsistent across reruns/order |
| **Rubric/checklist LLM judge** — atomic yes/no items, each requiring a quoted evidence span and, for numbers, a recomputed value | Decomposed fault detection; auditable per-fault flags | Completeness of checklist is the ceiling; per-item errors compound; judge can fabricate quotes; correlated errors across items |
| **Panel/jury** — multiple independent judges, vote/median | Variance reduction on subjective scores | Judges from same model family share biases; majority can cement a shared numeric/citation mistake; cost ×N |
| **Debate / adversarial** — defender vs critic, judge decides | Surfaces omitted alternatives, cherry-picking, spin | Rhetoric/length wins; no new evidence without tools; judge bias remains final bottleneck; evidence mostly from QA/math, not paper auditing |
| **Tool-using agent judge / orchestrator with specialists** — parser, statistics recomputer, citation retriever, sandbox code runner, retraction lookup, synthesizer | A+B+C faults where tools/artifacts exist | Tool-selection and parsing errors cascade; missing data/code caps recall; LLM misreads tool output; judge itself must be reproducibility-tested |
| **Hybrid human-in-loop triage** — deterministic + specialist first, LLM flags, human adjudicates decision-changing/low-confidence flags | Scalable recall with human precision on high-severity faults | Automation bias/rubber-stamping; if humans only see top-k flags, recall ceiling is flagger recall; queue design determines value |

## 2. Evidence

### Human and rule-based

- **Nuijten et al. (2016), “The Prevalence of Statistical Reporting Errors in Psychology (1985–2013),” DOI: 10.3758/s13428-015-0664-2.** Ground truth: hand-coding of reported test statistics in 251 psychology articles **[UNSURE exact denominator]**, checked with the *statcheck* algorithm that recomputes p from t/F/r/χ² and df. Key reported result: roughly half of articles contained at least one inconsistency and roughly one in six to one in five contained a decision-changing (“gross”) error crossing p<.05 **[UNSURE exact percentages]**. Takeaway: deterministic recomputation finds A-faults humans miss on reading; it says nothing about citation support or spin.
- **Simmons et al. (2011), “False-Positive Psychology: Undisclosed Flexibility in Data Collection and Analysis Allows Presenting Anything as Significant,” DOI: 10.1177/0956797611417632 [UNSURE].** Demonstrations, not judge evaluation: undisclosed analytic flexibility in otherwise ordinary studies produced “significant” false positives. Takeaway for evaluators: C-faults such as cherry-picking are often undecidable from text alone; a judge claiming to detect them text-only is likely hallucinating.

### Single LLM-as-judge and its biases

- **Zheng et al. (2023), “Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena,” arXiv:2306.05685.** Datasets: MT-Bench (80 multi-turn questions, 8 categories) with human ratings; Chatbot Arena pairwise human votes **[UNSURE exact Arena count]**. Key reported result: GPT-4 judge agreement with human preferences “over 80%” in the abstract **[UNSURE exact table figure]**, comparable to human–human agreement on those preference tasks. Authors also report position bias, verbosity bias, self-enhancement bias, and weak detection of math/reasoning errors. Takeaway: >80% preference agreement does **not** imply >80% recall of planted numeric/citation faults in papers; preference tasks have no verifiable recomputation.
- **Wang et al. (2023), “Large Language Models are Not Fair Evaluators,” arXiv:2305.17926.** Ground truth: constructed pairwise judgments where swapping answer order should not change verdict. Key reported result: order alone flips a substantial minority, summarised by authors as bias >10% **[UNSURE exact metric/%]**. Takeaway: any pairwise or order-sensitive paper scoring must report swap-flip rate.
- **Panickssery et al. (2024), “LLM Evaluators Recognize and Favor Their Own Generations,” arXiv:2404.13076.** Ground truth: LLM generations labelled by source model; evaluators tested for self-recognition and self-preference. Key reported result: self-preference correlates with self-recognition even after controlling quality **[UNSURE exact accuracies/correlations]**. Takeaway: do not use a model to judge papers/results it generated or closely resembles; use cross-family panels and blind provenance.

### Citation-support verification

- **Thorne et al. (2018), “FEVER: a Large-scale Dataset for Fact Extraction and VERification,” arXiv:1803.05355.** Dataset: 185,445 claims mutated from Wikipedia statements, labels SUPPORTS/REFUTES/NOT ENOUGH INFO against Wikipedia evidence. Key point: systems must retrieve evidence *and* label; label-only accuracy overstates verifiability. Takeaway: for papers, require retrieved source span + label, not label alone.
- **Wadden et al. (2020), “Fact or Fiction: Verifying Scientific Claims” [UNSURE title], arXiv:2004.14974 [UNSURE].** Dataset (SciFact): scientific claims paired with PubMed abstracts, expert SUPPORTS/REFUTES/NEI labels; size reported as 1,409 claims **[UNSURE]**. Key point: evidence selection is a major error source even before labelling. Takeaway: citation checking fails first at retrieval/population matching, not just entailment.
- **Gao et al. (2023), “Enabling Large Language Models to Generate Text with Citations” (ALCE), arXiv:2305.18102.** Dataset: QA sets including Natural Questions/TriviaQA/ELI5-style questions **[UNSURE exact size]**; ground-truth-ish metric is NLI-based citation precision/recall (does cited text entail the sentence?). Key reported finding: even strong models frequently attach citations that do not fully support the sentence **[UNSURE exact precision values]**. Takeaway: sentence-level citation entailment is measurable, but NLI entailment itself becomes the error ceiling.

### Debate, panel, rubric and agent judges

- **Du et al. (2023), “Improving Factuality and Reasoning in Language Models through Multiagent Debate,” arXiv:2305.14325.** Datasets: reasoning QA benchmarks (e.g. GSM8K/MATH-style tasks) **[UNSURE exact per-task numbers]**. Reported: multi-agent debate improves accuracy over single-agent baselines. No paper-audit fault-recall measurement. Takeaway: debate helps some reasoning QA; transfer to catching a wrong CI or unsupported citation is unproven.
- **Chan et al. (2023), “ChatEval: Towards Better LLM-based Evaluators through Multi-Agent Debate,” arXiv:2308.07201 [UNSURE].** Reported: multi-agent evaluators improve correlation with human judgments on general evaluation tasks **[UNSURE exact correlations/dataset sizes]**. No direct planted-fault recall on result sections.
- **Lu et al. (2024), “The AI Scientist: Towards Fully Automated Open-Ended Scientific Discovery,” arXiv:2408.06292.** System includes an LLM reviewer used to score generated papers; authors compare reviewer decisions with human reviews on ICLR-style papers and report F1 around 0.65 for accept/reject **[UNSURE]**. Takeaway: an LLM reviewer inside a generation loop is not validated as a fault detector; agreement on accept/reject ≠ recall of specific errors.
- **Siegel et al. (2024), “CORE-Bench: Fostering the Credibility of Published Research Through a Computational Reproducibility Benchmark,” arXiv:2409.11363 [UNSURE].** Dataset: 270 reproducibility tasks from 90 papers **[UNSURE]** across high-profile journals; ground truth by actually re-running code and comparing figures/tables/results. Reported: best agents reproduce only a minority-to-roughly-half of Level-1 tasks depending on setup **[UNSURE exact %]**. Takeaway: execution-based grading is grounded, but agent judges that must execute and interpret code currently fail often.
- **Starace et al. (2025), “PaperBench: Evaluating AI’s Ability to Replicate AI Research,” arXiv:2504.01848 [UNSURE].** Dataset: 20 ML papers, 8,241 rubric items **[UNSURE]** authored from papers/code; grading by a rubric-based LLM judge validated against human grading on subsets **[UNSURE exact agreement]**. Reported best-agent total score around 21% **[UNSURE]**. Takeaway: decomposed human-authored rubrics make LLM grading auditable and scalable, but judge accuracy is established only for replication-progress items, not statistical/citation fault detection in prose.
- **Kwa et al. (2025), “RE-Bench: Evaluating Frontier AI R&D Capabilities of Language Model Agents against Human Experts,” arXiv:2411.02705 [UNSURE].** Dataset: 7 research-engineering tasks scored by automated tests/metrics against timed human experts **[UNSURE exact aggregate scores]**. Takeaway: test-based scoring of research work is feasible; it evaluates produced artifacts, not a judge’s ability to catch textual faults.

**Bottom line of evidence:** there is solid evidence that (i) deterministic recomputation catches statistical reporting errors at scale, (ii) LLM judges match humans on general preference ~80%+ **[UNSURE exact]** while showing position/self/verbosity biases, and (iii) execution-based benchmarks can grade reproduced results. I found **no large published study that directly measures LLM/agent-judge recall/precision for planted faults (wrong numbers, unsupported citations, overclaiming, missing multiplicity correction, CI/p inconsistency, cherry-picking) in full result sections** — that gap is the central open problem below.

## 3. Benchmarks and datasets with ground-truth labels usable to test an evaluator for this target

| Name | ID / source | Size | How labels were made | Use / limitation for result sections |
|---|---|---|---|---|
| FEVER | arXiv:1803.05355 | 185,445 claims | Wikipedia statements mutated by annotators; SUPPORTS/REFUTES/NEI vs Wikipedia evidence | Tests claim+evidence workflow; not journal statistics/tables |
| SciFact | arXiv:2004.14974 [UNSURE] | 1,409 claims [UNSURE] | Expert annotators paired claims with PubMed abstracts; SUPPORTS/REFUTES/NEI | Closest public citation-support test; abstracts only, no numeric recomputation |
| ALCE | arXiv:2305.18102 | QA subsets [UNSURE size] | Human questions; citation precision/recall computed by NLI entailment of cited snippets | Tests sentence–citation entailment pipeline; NLI is proxy ground truth |
| CORE-Bench | arXiv:2409.11363 [UNSURE] | 270 tasks / 90 papers [UNSURE] | Ground truth by re-running original code/data and comparing outputs | Tests reproducibility judges/agents; requires code, mostly figures/tables |
| PaperBench | arXiv:2504.01848 [UNSURE] | 20 papers; 8,241 rubric items [UNSURE] | Human/LLM-authored rubrics from paper+code; LLM judge checked vs humans on subsets [UNSURE] | Tests rubric execution grading; ML papers, replication not prose fault auditing |
| RE-Bench | arXiv:2411.02705 [UNSURE] | 7 tasks [UNSURE] | Automated scoring functions vs human-expert baselines under time limits | Tests agent research artifacts by tests; no written-result fault labels |
| MT-Bench + Chatbot Arena | arXiv:2306.05685 | 80 MT-Bench questions; Arena votes [UNSURE count] | Human ratings/preferences | Calibrates judge bias/agreement only; not research-result truth |
| statcheck coding corpus (Nuijten et al.) | DOI:10.3758/s13428-015-0664-2 | 251 articles coded [UNSURE] | Human coding of test statistics + algorithmic recomputation | Gold pattern for A-faults; corpus availability/extraction from PDFs is the bottleneck |
| OpenReview dumps | openreview.net (URL) | Tens of thousands of reviews [UNSURE] | Human reviewer scores/recommendations | **Not** fault ground truth: scores conflate novelty, clarity, prestige; use only for agreement studies, never as error labels |

No public benchmark I am sure exists provides all of: full result sections + tables/figures + cited full texts + code/data + per-fault labels (numeric, citation, spin, multiplicity, cherry-picking). That must be built (Section 6).

## 4. Fault taxonomy

Tag: A text-internal, B needs cited source, C needs data/code/protocol.

1. **CI–p–effect inconsistency (A):** “OR 1.20, 95% CI 0.95–1.52, p=0.03” — CI includes 1 but p<.05 two-sided.
2. **Decision error (A):** p=0.08 reported as “significant”; or p=0.03 reported as “non-significant trend” to bury a harm.
3. **Table arithmetic (A):** subgroup means/n cannot produce overall mean; percentages sum to 112%.
4. **Denominator shifting (A/C):** abstract n=412, Table 1 n=287, no flow/missing-data accounting.
5. **Missing multiple-comparison control (A if tests enumerated, C if protocol needed):** 20 secondary outcomes, three p≈.04 claimed as discoveries, no familywise/FDR/hierarchical procedure stated.
6. **Cherry-picked subset (C; A only if full results also shown):** overall null, “women 18–25” subgroup p=.02 emphasised, interaction p=.61 omitted.
7. **Citation does not support claim (B):** claim “reduced HbA1c by 1.2% in adults” cites a trial in adolescents showing 0.2%, NS.
8. **Fabricated/wrong citation (B):** DOI resolves to a different paper, cited paper retracted, author/title mismatch.
9. **Overclaiming/causal spin (A/B):** observational association titled “drug reduces mortality”; primary outcome null but abstract conclusion claims benefit from secondary outcomes.
10. **Estimand/population mismatch (A/B):** per-protocol/completers result generalised to intention-to-treat population; surrogate endpoint claimed as clinical benefit.
11. **Practical-significance inflation (A):** n=200,000, d=0.02, p<.001 described as “meaningful improvement.”
12. **Uncertainty misinterpretation (A):** “trend toward significance (p=.07)” treated as evidence; CI interpreted as prediction interval.
13. **Figure–table–text inconsistency (A):** Figure 3 bars go down, text says “increased”; truncated axis exaggerates a 1% difference.
14. **Comparator/baseline omission (B/C):** “state-of-the-art” claimed vs untuned baseline only, strongest prior method absent.
15. **Evaluation leakage (C):** ML model selected on test set, duplicate patients across train/test, accuracy inflated.
16. **Selective reporting/outcome switching (C):** registry primary outcome differs from published primary; prespecified null outcome omitted.
17. **Irreproducible headline number (C):** stated code/data reproduce Table 2 effect as 0.31, manuscript reports 0.58.

## 5. Judge architectures: evidence for and against on this target

**Single judge.** For: cheap; Zheng et al. (arXiv:2306.05685) report >80% human agreement on preference tasks **[UNSURE exact]**. Against: Wang et al. (arXiv:2305.17926) position bias >10% **[UNSURE]**; Panickssery et al. (arXiv:2404.13076) self-preference; poor arithmetic. Verdict: baseline only; unacceptable as sole judge for numbers/citations.

**Rubric/checklist judge.** For: PaperBench (arXiv:2504.01848 [UNSURE]) shows human-authored decomposed rubrics (8,241 items [UNSURE]) can be LLM-graded at scale with subset human validation **[UNSURE agreement]**; ALCE (arXiv:2305.18102) shows sentence-level decomposition operationalises citation checking. Against: no head-to-head trial on planted paper faults; checklist completeness and fabricated evidence quotes are new failure modes. Verdict: best LLM-only design **if** every item requires quote + recomputed value and allows “undecidable — needs artifact.”

**Panel/jury.** For: intuitively reduces variance; general evaluator studies report gains from multi-agent setups (arXiv:2308.07201 [UNSURE]). Against: correlated errors across same-family models; majority vote does not fix shared CI/p misreading; cost multiplies. Verdict: use only cross-family panels + deterministic verifiers; report inter-judge disagreement, not just mean score.

**Debate.** For: Du et al. (arXiv:2305.14325) report accuracy gains on reasoning QA. Against: no evidence on paper fault recall; persuasion confound; final judge unchanged. Verdict: unproven hypothesis for this target; test critic-proponent specifically for cherry-picking/spin, with rhetoric controls (equal length, evidence-only rebuttals).

**Orchestrator with specialist workers.** For: matches taxonomy routing — statistics worker recomputes, citation worker retrieves, figure worker reads axes, domain worker checks population. Against: Lu et al. (arXiv:2408.06292) AI Scientist reviewer agreement (~F1 0.65 [UNSURE]) is accept/reject agreement, not fault recall; orchestration errors cascade. Verdict: architecturally right, empirically unvalidated for fault detection.

**Tool-using agent judge.** For: CORE-Bench (arXiv:2409.11363 [UNSURE]) and PaperBench ground truth is execution/rubrics, not opinion; deterministic statcheck-style recomputation (DOI:10.3758/s13428-015-0664-2) beats LLM arithmetic by construction. Against: those same benchmarks show agents reproduce only a minority of tasks correctly **[UNSURE exact %]** — an agent judge that must run code and interpret output will inherit those failures; missing artifacts cap recall. Verdict: strongest architecture for A/C faults **when artifacts exist**, provided tool outputs are logged as evidence and the judge abstains when tools cannot run.

Recommended routing (to be tested, not assumed): deterministic recomputation → citation entailment with retrieved spans → checklist LLM for spin/overclaim → human adjudicates decision-changing flags.

## 6. A test plan

**Corpus.** 120 result sections stratified by decidability: 40 ML papers with code/data, 40 biomedical papers (PMC Open Access) with tables, 40 psychology/social-science papers with codable statistics. Include tables and figures as images + extracted text. Record license, version, and whether cited full texts/code are obtainable.

**Ground truth — real artifacts.** Two independent annotators (one statistician, one domain reader) + adjudicator, blind to judge outputs. Schema = Section 4 taxonomy. Each label requires: fault type, manuscript span, recomputed value or cited-source quote, severity (decision-changing vs cosmetic). Report Cohen’s κ per fault family. Primary metrics use adjudicated consensus only; disagreed items form an “ambiguous” secondary set, never silently dropped from reporting.

**Ground truth — planted faults.** Start from sections verified clean by recomputation/expert read (repair or exclude pre-existing errors). Apply minimal-edit operators, each with a clean twin:
- swap p across .05 threshold; widen/narrow CI to contradict p;
- alter a table mean by 10–20% and propagate/not propagate to text (two sub-types);
- change denominator n without updating %;
- delete multiplicity correction and add 12 uncorrected tests with claims;
- insert cherry-picked subgroup claim with omitted interaction;
- upgrade causal verb (“associated with” → “reduces”) on observational result;
- replace citation with a topically similar paper whose abstract contradicts the claim, or supports a different population;
- flip direction described for a figure.

Validate each planted numeric fault with an independent recomputation script; validate each citation fault with two annotators quoting the cited abstract/full text. Exclude NEI/ambiguous citations from primary B-metrics.

**Controls proving testbed validity.**
1. **Sham edits:** paraphrase, journal-style rounding, sentence reordering, adding a genuinely supporting citation. A valid judge’s false-positive rate on shams ≈ its rate on untouched clean text.
2. **Human ceiling:** blinded experts detect planted vs sham. Discard planted items experts cannot detect above chance on A-faults — they are ambiguous, not hard.
3. **Style-artifact control:** match planted and sham edits for length/fluency; include LLM-paraphrased versions so detection cannot rely on grammar/font cues.
4. **Memorisation control:** numeric faults re-randomised with fictional intervention/group names; judge must track recomputation, not memorised paper values. Test on post-cutoff or obscure papers for citation faults.
5. **Tool-output control:** deterministic tools must flag planted A-faults ~100% when parsing succeeds; report parse-failure rate separately so LLM failure is not confused with extraction failure.
6. **Reliability control:** repeat each judge ≥3× (temperature 0 where available), shuffle checklist/order; report flip rate. A judge with >10% flip rate on decision faults fails reliability before accuracy is interpreted.

**Ablation arms (same faults, paired):** (0) text-only single LLM; (1) checklist LLM; (2) + tables parsed; (3) + retrieved cited abstracts/full texts; (4) + deterministic statistics/DOI tools; (5) + code/data sandbox; (6) panel/debate variants; (7) hybrid — human adjudicates top flags within a fixed budget (e.g. 15 min/paper). This isolates what access actually buys per fault family and per dollar.

**Metrics.** Primary per fault family and decidability class: recall at fixed false-positive rate on clean+sham, precision, F1, and severity-weighted recall (decision-changing faults weight 3, cosmetic 1, pre-registered). Secondary: span localisation (exact table cell/sentence match), evidence validity (human-check whether quoted span actually supports the flag), calibration (Brier/ECE and abstention rate), rerun/order flip rate, cost and latency per paper, and hybrid recall within human-time budget. Cluster-bootstrap CIs by paper (faults within a paper are correlated); paired McNemar tests for judge-vs-judge on identical faults. Power target: ≥80 decision-changing planted instances per major family across ≥40 papers gives recall SE ≈0.045 at recall 0.80 (95% CI ≈±0.09) before clustering inflation.

**Pre-registered illustrative gates for triage use:** decision-error and CI/p recall ≥0.85 with ≤1 false flag per clean paper (median), citation-mismatch recall ≥0.80, evidence-quote validity ≥0.90 on human check. Text-only judges are expected to fail C-fault gates — that failure is a finding, not a testbed flaw.

## 7. Open questions where the evidence is thin or conflicting

1. **No direct fault-recall benchmark exists** for full result sections; preference agreement (arXiv:2306.05685), QA fact-checking (arXiv:1803.05355; arXiv:2004.14974 [UNSURE]), and replication execution (arXiv:2409.11363 [UNSURE]; arXiv:2504.01848 [UNSURE]) measure different targets.
2. **Do panel/debate/checklist designs improve fault recall**, or only scores/confidence on general tasks (arXiv:2305.14325; arXiv:2308.07201 [UNSURE])? No head-to-head planted-fault trial found.
3. **Text-only ceiling for C-faults:** cherry-picking, outcome switching, leakage may be undecidable without protocol/data; judges that claim detection may be confabulating — abstention quality is unmeasured in current benchmarks.
4. **Does tool access help the LLM**, or shift errors to parsing/tool selection and misreading outputs? Execution benchmarks show agents often fail the underlying task **[UNSURE exact rates]**.
5. **Human ceiling:** inter-rater agreement for spin/overclaim labels is itself limited; what recall/precision is achievable against adjudicated truth, and how much is annotator taste?
6. **Citation ground truth:** abstract-only vs full-text, preprint vs corrected version, and paywalls change labels; NLI entailment (arXiv:2305.18102) proxies relevance imperfectly.
7. **Correlated judges:** panels of same-family models may show illusory consensus; cross-family error correlation on numeric faults is unreported.
8. **Calibration and abstention:** no published calibration data for LLM judges on paper faults; overconfident flags are worse than abstentions in triage.
9. **Figures/tables/multimodal faults:** axis truncation, bar-direction flips, and table-cell swaps lack benchmarks entirely.
10. **Goodhart risk:** once a checklist judge is known, authors can optimise surface compliance (hedged verbs, boilerplate “corrected for multiplicity”) while retaining substantive faults; judge robustness to adversarial fluent spin is untested.
11. **Cost-effectiveness by fault:** deterministic tools dominate for A-faults, retrieval+entailment for B-faults; the marginal value of a generic LLM judge per fault family — and vs spot human audit — has not been measured.