# Evaluating research results automatically: claims, numbers, statistics, citations, conclusions

Scope: a result section or short paper, not idea novelty alone and not code alone. The unit is a specific claim connected to specific evidence: a number, table, statistic, dataset, cited source, or stated conclusion.

Faults fall into three decidability classes, from A:

- **A. Text-internal:** decidable from manuscript alone — CI/p/effect inconsistency, percentages that do not sum, figure direction opposite text.
- **B. Needs cited source:** decidable only against the cited abstract/full text — citation does not support claim, wrong population/outcome.
- **C. Needs data/code/protocol/registry:** decidable only with artifacts outside text — cherry-picked subset, outcome switching, leakage, irreproducible table. A text-only judge presented with a C-fault should abstain/request artifacts, not guess. Any evaluation that does not stratify by A/B/C will overstate LLM-judge performance.

Numbers/citations I am not sure of are marked **[UNSURE]**. Exact claims whose only support in A or B was a wrong arXiv id, a conflicting DOI, or an unverified number are marked **[UNSUPPORTED]** for the exact value, even where a corrected verified id is now given for the qualitative claim.

## 1. Methods

| Method | What it measures | Known failure modes on this target |
|---|---|---|
| **Human expert audit** — separate domain reviewer, statistician, citation checker | All A+B+C faults, if artifacts supplied and recomputation required | Slow; low-to-medium inter-rater agreement for spin/overclaim; halo/prestige effects; misses arithmetic errors unless forced to recompute; inconsistent thresholds for multiplicity and "trend" language. Planted-error studies suggest reviewers miss many subtle errors **[UNSUPPORTED exact rates]** |
| **Rule / deterministic test-based** — statcheck-style p-recomputation, GRIM-type tests, table arithmetic, n/% denominators, CI–SE–p algebra, DOI/reference existence, code re-execution | A-faults with formal structure; C-faults when code/data run | PDF/table parsing brittle; false positives from rounding, adjusted models, non-standard tests, one- vs two-sided tests; blind to citation support and overclaiming; no code/data = no test |
| **Recomputation / reproduction** | Re-runs authors' code/data or reanalyses data and compares regenerated numbers with reported numbers | Detects wrong numbers only if data/code and analysis choices are recoverable. Environment failure, missing seeds, undisclosed exclusions are confounders: "does not reproduce" is not automatically "reported number is wrong" |
| **Claim decomposition + retrieval + entailment verifier** — decompose to atomic claims, retrieve cited source, label SUPPORTS/REFUTES/NOT ENOUGH INFO. Includes SciFact-style verification, ALCE citation evaluation, FActScore, SAFE | B-faults: citation support, claim–evidence alignment; unsupported atomic claims | Abstract $\ne$ full text; entailment $\ne$ relevance; NLI fails on numbers, negation, subgroup/population mismatch; decomposition can lose qualifiers (population, dose, comparator, time); paywalled/versioned sources |
| **Single LLM-as-judge** — one prompted model scores flaws/severity holistically | Perceived rigor, plausibility, readability; superficial A/B faults | Position/verbosity/self-preference bias; poor arithmetic; accepts fluent confident narrative; grade inflation; hallucinated justification; inconsistent across reruns/order |
| **Rubric/checklist LLM judge** — atomic yes/no items, each requiring a quoted evidence span and, for numbers, a recomputed value. Includes G-Eval-style form-filling | Decomposed fault detection; auditable per-fault flags | Completeness of checklist is the ceiling; per-item errors compound; judge can fabricate quotes or tick boxes impressionistically; correlated errors across items |
| **Fine-tuned judge** e.g. Prometheus | Rubric scoring against rubrics/reference answers, cheap and consistent | Training references are usually preference/quality ratings, not verified fault labels for result sections. Domain shift to statistics/citations unproven; reference must be retrieved/recomputed here |
| **Panel/jury, debate, repeated sampling** — multiple judges vote; defender vs critic; same judge sampled repeatedly | Variance reduction on subjective scores; surfaces omitted alternatives | Judges from same family share biases; majority can cement a shared numeric/citation mistake; debate rewards rhetoric/length unless evidence/tool output is required; cost $\times N$ |
| **Tool-using agent judge / orchestrator with specialists** — parser, statistics recomputer, citation retriever, sandbox code runner, retraction lookup, synthesizer | A+B+C faults where tools/artifacts exist | Tool-selection, extraction and parsing errors cascade; missing data/code caps recall; LLM misreads tool output; judge itself must be reproducibility-tested |
| **Hybrid human-in-loop triage** — deterministic + specialist first, LLM flags, human adjudicates decision-changing/low-confidence flags, plus random audit of judge-approved clean claims | Scalable recall with human precision on high-severity faults; random audit estimates false-negative rate | Automation bias/rubber-stamping; if humans only see top-k flags, recall ceiling is flagger recall; queue design determines value |

Bottom line for method choice: do not ask one LLM judge to "check this results section". Route faults: arithmetic to calculators, existence to bibliographic databases, support to retrieved text, numbers to recomputation, and only normative overclaiming to an LLM rubric with quoted evidence.

## 2. Evidence

### Human and rule-based

- Deterministic recomputation finds statistical reporting inconsistencies that reading misses. A and B conflict on the exact Nuijten et al. DOI, sample, years and decision-changing percentage; see Contradictions. Exact prevalence is therefore **[UNSUPPORTED]** here. The qualitative takeaway stands: statcheck-style recomputation of $p$ from $t/F/r/\chi^2$ and df is exact conditional on correct extraction, and says nothing about citation support or spin.
- Undisclosed analytic flexibility can produce significant false positives in otherwise ordinary studies **[UNSUPPORTED citation here]**. Takeaway: many C-faults are undecidable from text alone; a judge claiming to detect them text-only is likely hallucinating.

### Single LLM-as-judge and its biases

- **Zheng et al., "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena," arXiv:2306.05685.** MT-Bench has 80 multi-turn questions. GPT-4-as-judge agreement with human preferences is reported as over 80%, comparable to human–human agreement on those preference tasks. Authors also report position bias, verbosity bias, and self-enhancement bias, and weak detection of math/reasoning errors. Takeaway: >80% preference agreement does **not** imply >80% recall of planted numeric/citation faults in papers.
- **Wang et al., "Large Language Models are Not Fair Evaluators," arXiv:2305.17926.** Swapping answer order flips a substantial minority of pairwise verdicts; A summarised this as bias >10% **[UNSURE exact metric/%]**. Any pairwise or order-sensitive scoring must report swap-flip rate.
- **Panickssery et al., "LLM Evaluators Recognize and Favor Their Own Generations," arXiv:2404.13076.** Self-preference is linked to self-recognition, even after controlling quality **[UNSURE exact accuracies/correlations]**. Do not use a model to judge papers/results it generated or closely resembles; use cross-family panels and blind provenance.
- **Dubois et al., "Length-Controlled AlpacaEval," arXiv:2404.04475.** Controlling for response length changes rankings and improves correspondence with human preference **[UNSURE exact correlations]**. A longer results section can look more credible without being more correct.
- **JudgeBench, arXiv:2410.12784.** About 350 difficult judging pairs with known correct answers **[UNSURE exact size]**. Frontier judges are reported well below ceiling on hard verifiable items **[UNSURE exact accuracies]**. Where ground truth is verifiable and items are hard, single-judge accuracy drops sharply.

### Rubric and fine-tuned judges

- **Liu et al., G-Eval, arXiv:2303.16634.** On SummEval human ratings, GPT-4 G-Eval reports average Spearman correlation about 0.514 **[UNSURE]**. Decomposition helps correlation with human quality ratings; no evidence here about statistical fault detection.
- **Kim et al., Prometheus, arXiv:2310.08491.** A 13B fine-tuned rubric judge is reported to approach GPT-4-level correlation on held-out human ratings **[UNSURE exact correlations/datasets]**. Its training task assumes a reference answer is supplied; in result checking the "reference" must be retrieved or recomputed.

### Citation-support verification

- **Thorne et al., FEVER, arXiv:1803.05355.** Dataset: 185,445 claims mutated from Wikipedia statements, labels SUPPORTS/REFUTES/NOT ENOUGH INFO against Wikipedia evidence. Require retrieved source span + label, not label alone.
- **Wadden et al., "Fact or Fiction: Verifying Scientific Claims" (SciFact), arXiv:2004.14974.** Scientific claims paired with PubMed abstracts, expert SUPPORTS/REFUTES/NEI labels; size reported as 1,409 claims **[UNSURE]**. Evidence selection is a major error source even before labelling.
- **Gao et al., "Enabling Large Language Models to Generate Text with Citations" (ALCE), arXiv:2305.14627** — corrected id. Citation precision/recall is computed by entailment of cited passages, on ELI5, ASQA and QAMPARI. Strong systems frequently attach citations that do not fully entail the sentence; exact precision values from A/B are **[UNSUPPORTED]** here. Sentence-level entailment is measurable, but NLI entailment itself becomes the error ceiling.
- **Min et al., FActScore, arXiv:2305.14251; Wei et al., "Long-form factuality in large language models" (SAFE/LongFact), arXiv:2403.18802.** Atomic decomposition plus search/kownledge-source checking helps factuality evaluation **[UNSURE exact counts/agreement, e.g. LongFact size and SAFE human agreement]**. Decomposition quality and verifier agreement remain error sources.

### Debate, panel, repeated sampling

- **Du et al., arXiv:2305.14325** and **Chan et al., ChatEval, arXiv:2308.07201**: multi-agent debate/evaluators improve accuracy or correlation with human judgments on reasoning QA and general evaluation tasks **[UNSURE exact per-task numbers/correlations]**. No paper-audit fault-recall measurement.
- **Khan et al., "Debating with More Persuasive LLMs Leads to More Truthful Answers," arXiv:2402.06782**: debate can improve truthfulness of judgements compared with one-sided consultancy in QA settings **[UNSURE exact accuracies]**. Transfer to catching a wrong CI or unsupported citation is unproven.
- **"Replacing Judges with Juries," arXiv:2404.18796** — corrected id: aggregating diverse models improves alignment with human preferences over one judge **[UNSURE exact numbers]**. No direct evidence juries improve planted-fault recall in result sections.
- Repeated sampling/majority voting helps some reasoning tasks, e.g. **Self-Consistency, arXiv:2203.11171**, and tool-interactive critiquing helps some self-correction tasks, e.g. **CRITIC, arXiv:2305.11738** — qualitative transfer only. Process/step verification, e.g. **"Let's Verify Step by Step," arXiv:2305.20050**, is an analogy for decomposed checking, not direct evidence on paper auditing.

### Agent judges and whole-paper replication

- **Lu et al., "The AI Scientist," arXiv:2408.06292.** An LLM reviewer inside a generation loop was compared with human reviews. A gave F1 around 0.65 and B gave roughly 70% accuracy/agreement, both **[UNSURE]**; the exact metric is **[UNSUPPORTED]** here. Agreement on accept/reject $\ne$ recall of specific errors.
- **CORE-Bench, arXiv:2409.11363** — corrected id. Reproducibility tasks derived from published papers with code/data; size reported as 270 tasks from 90 papers **[UNSURE]**. Ground truth is by re-running/comparing outputs. Best agents succeed on only a minority of end-to-end tasks **[UNSURE exact %]**.
- **Starace et al., PaperBench, arXiv:2504.01848.** 20 ML papers decomposed into hierarchical rubrics; exact rubric-leaf count conflicts between A and B and is **[UNSURE]**. Best reported agent replication score is about 21% **[UNSURE exact format/%]**. Rubric-based LLM grading was checked against human grading on subsets **[UNSURE exact protocol/agreement]**.
- **Kwa et al., RE-Bench, arXiv:2411.15114** — corrected id. 7 research-engineering tasks scored by automated tests/metrics against timed human experts. Test-based scoring of research artifacts is feasible; it does not evaluate a judge's ability to catch textual faults.

**Bottom line:** deterministic recomputation catches statistical reporting errors conditional on extraction; LLM judges match humans on general preference at over 80% while showing position/verbosity/self biases; decompose-and-retrieve improves citation/factuality checking; execution benchmarks can grade reproduced results but agents currently succeed only on a minority. I found **no large published study that directly measures LLM/agent-judge recall/precision for planted faults (wrong numbers, unsupported citations, overclaiming, missing multiplicity correction, CI/p inconsistency, cherry-picking) in full result sections** in either A or B.

## 3. Benchmarks and datasets with ground-truth labels usable to test an evaluator for this target

| Name | ID | Size | How labels were made | Use / limitation |
|---|---|---|---|---|
| FEVER | arXiv:1803.05355 | 185,445 claims | Wikipedia statements mutated; SUPPORTS/REFUTES/NEI vs Wikipedia evidence | Tests claim+evidence workflow; not journal statistics/tables |
| SciFact | arXiv:2004.14974 | 1,409 claims **[UNSURE]** | Expert annotators paired claims with PubMed abstracts; SUPPORTS/REFUTES/NEI | Closest public citation-support test; abstracts only, no numeric recomputation |
| ALCE | arXiv:2305.14627 | ELI5/ASQA/QAMPARI generations; size **[UNSURE]** | Citation precision/recall by NLI entailment of cited snippets, with human studies | Tests sentence–citation entailment; NLI is proxy ground truth |
| FActScore | arXiv:2305.14251 | Thousands of atomic facts **[UNSURE]** | Human annotation of atomic facts from generations vs knowledge sources | Decomposition quality; unsupported atomic claims |
| LongFact / SAFE | arXiv:2403.18802 | 2,239 questions **[UNSURE]** | Human factuality ratings validate search-augmented evaluator | Search-grounded verification vs LLM-only |
| CORE-Bench | arXiv:2409.11363 | 270 tasks / 90 papers **[UNSURE]** | Tasks curated from papers with code/data; original numeric results as targets, checked by re-running | Wrong/non-reproducible numbers; requires code |
| PaperBench | arXiv:2504.01848 | 20 papers; rubric leaves **[UNSURE exact count]** | Human-authored hierarchical rubrics from paper+code; human grading used to validate LLM judge **[UNSURE exact protocol]** | Rubric execution grading; ML replication, not prose fault auditing |
| RE-Bench | arXiv:2411.15114 | 7 tasks | Automated scoring functions vs timed human-expert baselines | Agent execution reliability/cost; less direct for prose claims |
| JudgeBench | arXiv:2410.12784 | ~350 hard pairs **[UNSURE]** | Pairs from existing benchmarks where correct response is known | Whether a judge picks the verifiably correct item under difficulty |
| MT-Bench + Chatbot Arena | arXiv:2306.05685 | 80 MT-Bench questions; Arena votes **[UNSURE count]** | Human ratings/preferences | Calibrates judge bias/agreement only; not research-result truth |
| statcheck coding corpus | no verified id here **[UNSUPPORTED]** | Size/sample conflict, see Contradictions **[UNSURE]** | Human coding of test statistics + algorithmic recomputation | Gold pattern for A-faults; corpus/extraction from PDFs is bottleneck |
| OpenReview dumps | via arXiv:2408.06292 | Tens of thousands of reviews **[UNSURE]** | Human reviewer scores/recommendations | **Not** fault ground truth: scores conflate novelty, clarity, prestige; use only for agreement studies |

No public benchmark I am sure exists provides all of: full result sections + tables/figures + cited full texts + code/data + per-fault labels. That must be built (Section 6).

## 4. Fault taxonomy

Tag: A text-internal, B needs cited source, C needs data/code/protocol. Examples below are illustrative/invented.

1. **CI–p–effect inconsistency (A):** "OR 1.20, 95% CI 0.95–1.52, p=0.03" — CI includes 1 but p<.05 two-sided; or $t(48)=2.10, p=.001$ when correct $p\approx .041$.
2. **Decision error (A):** p=0.08 reported as "significant"; or p=0.03 reported as "non-significant trend" to bury a harm.
3. **Table arithmetic / transcription (A):** subgroup means/n cannot produce overall mean; percentages sum to 112%; text $n=214$ while Table 1 groups sum to 241.
4. **Denominator shifting (A/C):** abstract n=412, Table 1 n=287, no flow/missing-data accounting.
5. **Impossible descriptive statistic (A):** with integer scores and $N=17$, a mean of 3.47 is GRIM-impossible.
6. **Missing multiple-comparison control (A if tests enumerated, C if protocol needed):** 20 secondary outcomes, three p$\approx$.04 claimed as discoveries, no familywise/FDR/hierarchical procedure stated.
7. **Cherry-picked subset / outcome switching (C; A only if full results also shown):** overall null, "women 18–25" subgroup p=.02 emphasised, interaction p=.61 omitted; registry primary differs from published primary.
8. **Citation does not exist / is bibliographically wrong (B):** DOI resolves to a different paper, author/title mismatch, cited paper retracted.
9. **Citation does not support claim (B):** claim "reduced HbA1c by 1.2% in adults" cites a trial in adolescents showing 0.2%, NS; or mortality claimed from a paper with a different population and no mortality effect.
10. **Overclaiming/causal spin (A/B):** observational association titled "drug reduces mortality"; primary outcome null but abstract conclusion claims benefit from secondary outcomes; p=.08 called "clear trend proving efficacy".
11. **Estimand/population mismatch (A/B):** per-protocol/completers result generalised to intention-to-treat; surrogate endpoint claimed as clinical benefit.
12. **Practical-significance inflation / unsupported precision (A):** n=200,000, d=0.02, p<.001 described as "meaningful improvement"; effect to three decimals with no n, SD/SE, CI or exact p.
13. **Uncertainty misinterpretation (A):** "trend toward significance (p=.07)" treated as evidence; CI interpreted as prediction interval.
14. **Wrong direction, scale or unit (A/B):** HR 0.82 described as "18% higher risk"; mmHg reported as kPa without conversion; figure bars go down, text says "increased".
15. **Figure–table–text inconsistency (A):** truncated axis exaggerates a 1% difference; table cell swapped vs text.
16. **Comparator/baseline omission (B/C):** "state-of-the-art" claimed vs untuned baseline only, strongest prior method absent.
17. **Evaluation leakage / irreproducible headline number (C):** model selected on test set, duplicate patients across train/test; stated code/data reproduce Table 2 effect as 0.31, manuscript reports 0.58.

Severity matters: $p=.049$ reported as $p=.04$ is different from an error crossing .05 or reversing direction. Record severity, not just fault type.

## 5. Judge architectures: evidence for and against on this target

**Single judge.** For: cheap; Zheng et al. (arXiv:2306.05685) report over 80% human agreement on preference tasks. Against: Wang et al. (arXiv:2305.17926) position bias; Panickssery et al. (arXiv:2404.13076) self-preference; Dubois et al. (arXiv:2404.04475) length bias; poor arithmetic. Verdict: baseline only; unacceptable as sole judge for numbers/citations.

**Rubric/checklist judge.** For: G-Eval (arXiv:2303.16634) decomposition improves correlation with human ratings; PaperBench (arXiv:2504.01848) shows human-authored decomposed rubrics can be graded at scale; ALCE (arXiv:2305.14627) shows sentence-level decomposition operationalises citation checking. Against: no head-to-head trial on planted paper faults; checklist completeness and fabricated quotes are new failure modes. Verdict: best LLM-only design **if** every item requires quote + recomputed value and allows "undecidable — needs artifact."

**Fine-tuned judge.** For: Prometheus (arXiv:2310.08491) is cheap/consistent and approaches GPT-4 correlation on held-out rubric ratings **[UNSURE exact]**. Against: trained mostly on quality ratings with supplied references, not adversarial numeric faults. Verdict: unproven for fault detection without retrieved/recomputed references.

**Panel/jury.** For: "Replacing Judges with Juries" (arXiv:2404.18796) reports aggregation improves preference alignment; ChatEval (arXiv:2308.07201) reports multi-agent evaluator gains on general tasks **[UNSURE exact]**. Against: correlated errors across same-family models; majority vote does not fix shared CI/p misreading; cost multiplies. Verdict: use only cross-family panels + deterministic verifiers; report disagreement, not just mean.

**Debate.** For: Du et al. (arXiv:2305.14325) report reasoning-QA gains; Khan et al. (arXiv:2402.06782) report debate improves truthfulness vs consultancy in QA **[UNSURE exact]**. Against: no evidence on paper fault recall; rhetoric/length wins unless every assertion must quote evidence or call a tool; final judge bias remains. Verdict: unproven hypothesis for this target; test critic–proponent specifically for cherry-picking/spin with rhetoric controls.

**Orchestrator with specialist workers / tool-using agent judge.** For: matches taxonomy routing — statistics worker recomputes, citation worker retrieves, figure worker reads axes, code worker executes. CORE-Bench (arXiv:2409.11363) and PaperBench (arXiv:2504.01848) ground truth is execution/rubrics, not opinion; deterministic recomputation beats LLM arithmetic by construction. Against: those benchmarks show agents reproduce only a minority of tasks **[UNSURE exact %]**; AI Scientist reviewer agreement is accept/reject, not fault recall **[UNSUPPORTED exact metric]**; extraction/tool-selection errors cascade and must be measured separately from reasoning errors. Verdict: strongest architecture for A/C faults **when artifacts exist**, provided tool outputs are logged as evidence and the judge abstains when tools cannot run.

Practical ranking, from evidence: deterministic tools $>$ retrieval-grounded decomposed verification $>$ rubric LLM judge with quoted evidence $>$ panel/debate as variance reduction $>$ single holistic LLM judge. Panel/debate benefit on *fault recall specifically* is unproven.

Recommended routing (to be tested, not assumed): deterministic recomputation $\rightarrow$ citation entailment with retrieved spans $\rightarrow$ checklist LLM for spin/overclaim $\rightarrow$ human adjudicates decision-changing flags, with random audit of clean approvals.

## 6. Test plan

### A. Corpus of clean artifacts
Start from published result sections **with** tables and, where possible, data/code — CORE-Bench/PaperBench-style papers and psychology/medicine articles with analysis code. Proposed illustrative size: 120 result sections stratified by decidability (40 ML with code/data, 40 biomedical with tables, 40 psychology/social-science with codable statistics), or a smaller first testbed of 60 papers $\times$ 3 planted faults. These sizes are design proposals from A/B, not empirical findings. Record license, version, and evidence available per paper (text only / +tables / +data / +code / +cited full texts). An evaluator cannot be blamed for a fault undetectable from the evidence given.

Verify a "clean" version before planting: two independent annotators (one statistician, one domain reader) + adjudicator, blind to judge outputs, plus deterministic checks. Schema = Section 4. Each label requires fault type, span, recomputed value or cited-source quote, and severity. Report Cohen's $\kappa$ per fault family. Disagreements form an adjudicated/ambiguous set, never silently dropped.

### B. Planted faults, span-level
Inject minimal-edit faults, each with a clean twin, half crossing .05 / reversing direction and half cosmetic:
- swap p across .05; widen/narrow CI to contradict p; alter a table mean and propagate/not propagate to text; GRIM-impossible mean; denominator change without % update;
- delete multiplicity correction and add uncorrected tests with claims; elevate cherry-picked subgroup, remove interaction p;
- upgrade causal verb on observational result;
- replace citation with topically similar paper supporting a different population/opposite result, or with fabricated DOI/title; flip figure direction described in text.

Store fault type, severity, exact span, expected verdict, recomputation/source passage proving it, and acceptable evidence string. Validate numeric faults with an independent recomputation script; validate citation faults with two annotators quoting cited abstract/full text. Exclude NEI/ambiguous citations from primary B-metrics.

### C. Controls proving testbed validity
1. **Clean-control validity:** blind experts confirm clean versions contain no target fault at labelled spans.
2. **Injection validity:** deterministic diff or source quotation proves fault present and detectable from supplied evidence. A fault requiring an unprovided paywalled full text is invalid for text-only conditions.
3. **Sham/benign edits:** paraphrase, rounding to reported precision, sentence reordering, formatting, adding a genuinely supporting citation. False-positive rate on shams $\approx$ rate on untouched clean text is required.
4. **Human ceiling:** blinded experts $\pm$ tools on a sample, same evidence pack. Discard planted A-faults experts cannot detect above chance — ambiguous, not hard. Report human recall/precision per type.
5. **Style-artifact control:** match planted/sham edits for length/fluency; include LLM-paraphrased versions.
6. **Memorisation/contamination control:** re-randomise numbers, fictional names, altered-but-consistent numbers for at least one split; prefer post-cutoff/obscure papers for citation faults; keep a held-out split.
7. **Tool-output control:** deterministic tools must flag planted A-faults near 100% when parsing succeeds; report parse-failure rate separately.
8. **Reliability/judge controls:** freeze model/version, temperature, prompts; randomise claim/order; never let judge be the model that generated the draft unless that is an explicit arm (arXiv:2404.13076); run each judge $\ge$2–3 times, shuffle checklist, report flip rate. A judge with high flip rate on decision faults fails reliability before accuracy is interpreted.
9. **Ablation controls:** text-only vs +tables vs +cited abstracts/full texts vs +deterministic tools vs +data/code vs panel/debate vs hybrid human adjudication within a fixed time budget. This isolates what access buys per fault family and per dollar.

### D. Metrics
Report separately for clean, benign-edit, and fault-injected items; never pool into one accuracy.
- **Per-fault-type / decidability-class precision, recall, F1**, at span level; a correct flag for the wrong reason should not count as true positive for that type. Primary reporting should include both recall at fixed false-positive rate (A) and macro-F1 across fault types with false-alarm rate on clean items as co-primary (B), severity-stratified.
- **Severity-weighted recall** (e.g. decision-changing weight pre-registered higher than cosmetic), **localisation** (exact span / relaxed overlap), **evidence validity** (human check quoted span supports flag), **calibration/abstention** (reliability bins, accuracy among non-abstentions), **rerun/order flip rate**, **false alarms per 100 claims** on clean/benign, **cost/latency/human minutes per correctly caught fault**.
- Cluster-bootstrap CIs by paper; paired McNemar-style tests for judges on identical faults. Pre-register primary metric and any triage gates. A proposed illustrative gate for triage, from A: decision/CI-p recall $\ge$0.85 with $\le$1 false flag per clean paper (median), citation-mismatch recall $\ge$0.80, evidence-quote validity $\ge$0.90 — these are proposals, not findings. Power target, from A: $\ge$80 decision-changing instances per major family across $\ge$40 papers gives recall SE $\approx$0.045 at recall 0.80 before clustering inflation.

### E. Deployment rule implied
Auto-flag only tool-verified faults. Send rubric-only flags (spin, overclaim, NEI citations) to a human with quoted span + tool output. Audit a random sample of judge-approved clean claims to estimate false-negative rate in production; without that sample, recall is unknown.

## 7. Open questions where the evidence is thin or conflicting

1. **No direct fault-recall benchmark exists** for full result sections; preference agreement (arXiv:2306.05685), QA fact-checking (arXiv:1803.05355; arXiv:2004.14974), and replication execution (arXiv:2409.11363; arXiv:2504.01848) measure different targets.
2. **Do panel/debate/checklist designs improve fault recall**, or only scores/confidence on general tasks (arXiv:2305.14325; arXiv:2308.07201; arXiv:2402.06782; arXiv:2404.18796)? No head-to-head planted-fault trial found.
3. **Text-only ceiling for C-faults:** cherry-picking, outcome switching, leakage may be undecidable without protocol/data; abstention quality is unmeasured.
4. **Does tool access help the LLM**, or shift errors to parsing/tool selection and misreading outputs? Execution benchmarks show agents often fail the underlying task **[UNSURE exact rates]**; component-level attribution is lacking.
5. **Human ceiling:** inter-rater agreement for spin/overclaim is limited; agreement with one reviewer is a weak target, and disagreement may mean the judge found a real fault.
6. **Citation ground truth:** abstract vs full text, preprint vs corrected version, paywalls change labels; NLI entailment (arXiv:2305.14627) proxies relevance imperfectly. NEI vs refutation is especially fragile.
7. **When is multiplicity correction required?** Papers often do not state the intended error-rate family; evaluators need a discipline-specific policy, otherwise precision/recall trade-offs are arbitrary.
8. **Error asymmetry:** faults inflating the claimed effect may be detected less often than neutral transcription errors because fluent, hypothesis-consistent prose looks right. Needs a favouring vs disfavouring arms test.
9. **Correlated judges:** same-family panels may show illusory consensus; cross-family error correlation on numeric faults is unreported.
10. **Calibration/abstention and cost at low prevalence:** in clean published work most claims are correct; even a good-recall judge can generate more false alarms than true catches. No published calibration data for LLM judges on paper faults.
11. **Figures/tables/multimodal faults:** axis truncation, bar-direction flips, table-cell swaps lack benchmarks.
12. **Goodhart risk:** once a checklist judge is known, authors can optimise surface compliance (hedged verbs, boilerplate "corrected for multiplicity") while retaining substantive faults; robustness to adversarial fluent spin is untested.

## Contradictions between A and B

1. **Nuijten et al. prevalence paper — DOI, years, sample, percentages.** A: DOI 10.3758/s13428-015-0664-2, 1985–2013, 251 hand-coded articles, about half with $\ge$1 inconsistency, 1 in 6 to 1 in 5 gross. B: DOI 10.1177/0956797616665970, 1991–2014, 51.1% with $\ge$1 inconsistency, 12.9% decision-changing. **Cannot tell exact values from the verified list provided** (it contains no Nuijten arXiv id/DOI). A and B appear to conflate two different 2016 Nuijten papers (Behaviour Research Methods statcheck paper vs Psychological Science prevalence paper), so sample/percentage descriptions are not directly comparable. Consolidated treats exact prevalence as [UNSUPPORTED].
2. **FEVER id and size.** A id arXiv:1803.05355 correct; B id arXiv:1803.04128 WRONG. Size: A 185,445, B ~185k — substantively agree. **A right on id**, per verified list.
3. **ALCE id, datasets, and precision claim.** A id arXiv:2305.18102 WRONG and datasets listed as Natural Questions/TriviaQA/ELI5-style; B id arXiv:2305.14627 correct and datasets ELI5/ASQA/QAMPARI, with "roughly half fully supported" **[UNSURE]** in both. **B right on id and datasets** — ALCE's three long-form QA sets are ELI5, ASQA, QAMPARI. Exact precision values: cannot tell, both marked unsure; consolidated marks them [UNSUPPORTED].
4. **CORE-Bench id, author, and success wording.** A id arXiv:2409.11363 correct, author given as Siegel et al., success "minority-to-roughly-half of Level-1"; B id arXiv:2409.11372 WRONG, no author, success "only a minority, especially end-to-end". Size 270 tasks/90 papers agrees in both, both **[UNSURE]**. **A right on id** per verified list. Author name and exact success %: cannot tell from verified list (title/id only); exact % [UNSUPPORTED].
5. **RE-Bench id.** A arXiv:2411.02705 WRONG; B arXiv:2411.15114 correct in its benchmark table. Both agree on 7 tasks. **B right on id.**
6. **PaperBench rubric count and grading mechanism.** A: 8,241 rubric items, grading by rubric LLM judge validated on subsets. B: 8,512 leaf requirements, leaf grading by human experts (also repeated in benchmark table). Best-agent $\approx$21% agrees, both **[UNSURE]**. **Cannot tell exact count or primary grading protocol from verified list**; both counts were marked unsure originally and may reflect different versions. Likely both human grading for validation and an LLM judge for scale exist, but as stated the descriptions conflict in emphasis. Consolidated omits exact count and marks protocol [UNSURE].
7. **AI Scientist reviewer metric.** A: F1 around 0.65 for accept/reject. B: roughly 70% accuracy/agreement. **Cannot tell** — F1 and accuracy are different metrics and could come from different splits/versions; neither number is in the verified list, both were [UNSURE]. Treated as [UNSUPPORTED] exact metric.
8. **SciFact size phrasing.** A: 1,409 claims **[UNSURE]**; B: about 1.4k **[UNSURE]**. Not a substantive disagreement, rounding; exact 1,409 remains [UNSURE].
9. **Zheng agreement.** Both: GPT-4 judge agreement over 80%, comparable to human–human, both **[UNSURE exact table figure]**. No disagreement in substance.
10. **Wang position-bias quantification.** A asserts bias >10% **[UNSURE]** citing arXiv:2305.17926; B documents position bias qualitatively via Zheng and does not give Wang's %. Not a contradiction, but A's exact % is unverified — marked [UNSURE] in consolidated.
11. **Jury evidence and id.** B cites "Replacing Judges with Juries" as arXiv:2404.18741 WRONG and presents it as improving alignment; A does not cite that paper and is more sceptical of panels, requiring cross-family + deterministic verifiers. Correct id is arXiv:2404.18796 per verified list. On substance both agree correlated errors are a risk and no planted-fault jury trial exists; B's optimism rests partly on a wrong id, so **A's caution is warranted** for fault recall.
12. **Debate evidence base and emphasis.** A cites Du et al. and ChatEval and calls debate an "unproven hypothesis" for paper faults; B cites Khan et al. debate-vs-consultancy and is cautiously more positive if evidence must be quoted. Different papers, similar conclusion: gains on QA/preference, unproven transfer. No factual