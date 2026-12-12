# Evaluating research results automatically: what works, what fails, and how to test it

**Scope:** the artifact is a result section or short paper. The unit of evaluation is not overall quality or preference. It is a specific claim connected to specific evidence: a number, table, statistic, dataset, cited source, or stated conclusion.

Numbers and citations marked **[UNSURE]** should be checked before reuse. I have preferred fewer, better-attested sources to a long list.

## 1. Methods

| Method | What it measures on this target | Known failure modes |
|---|---|---|
| **Human expert audit / peer review** | Whether an expert reading methods, results, tables and cited work notices inconsistency, spin, or unsupported conclusions. | Low and variable recall for planted subtle errors; reviewers reward fluency and plausibility; expertise differs by statistic and subfield; slow and inconsistent between raters. |
| **Deterministic rule / test-based checking** e.g. `statcheck`, GRIM-type tests, CI–p algebra, percentage/\(n\) arithmetic | Recomputes \(p\) from \(t,F,\chi^2,r\) and df; checks whether a CI implies the reported SE/\(p\); checks impossible means given integer data and \(N\); checks that counts sum to totals; checks DOI/title/author existence in Crossref-like records. | Only works when the reported quantities are sufficient and extraction is correct. Fails on ambiguous reporting: one- vs two-sided tests, rounding, corrections already applied, paired vs unpaired tests, or statistics copied without df. Deterministic on arithmetic, brittle on parsing. |
| **Recomputation / reproduction** | Re-runs the authors' code/data, or independently reanalyses the data, and compares regenerated numbers with reported numbers. | Detects wrong numbers and cherry-picking only if data/code are available and the analysis choices are recoverable. Environment failure, missing seeds, and undisclosed exclusions become confounders: “does not reproduce” is not automatically “reported number is wrong”. |
| **Claim decomposition + retrieval + entailment** | Splits text into atomic claims; retrieves the cited paper/full text or supporting evidence; labels each claim SUPPORTS / REFUTES / NOT ENOUGH INFO. This family includes SciFact-style verification, ALCE citation evaluation, FActScore and SAFE. | Retrieval may fetch the abstract rather than the relevant table/appendix. Entailment models often confuse topical relevance with support, and NEI with refutation. Atomic decomposition can lose qualifiers such as population, dose, comparator and time window. |
| **Single LLM-as-judge** | One model scores correctness, support, overclaiming, or gives a verdict from the manuscript alone. | Good at surface coherence and overall preference; weak at exact arithmetic, cross-checking table against text, and reading a cited source that is not in context. Documented biases: position, verbosity/length, self-preference, and favouring fluent plausible prose. |
| **Rubric / checklist LLM judge** e.g. G-Eval-style form filling, Prometheus-style rubric scoring | Forces the judge to answer many leaf questions separately: “Is \(p\) consistent with \(t\) and df?”, “Does citation 7 entail this sentence?”, “Is the conclusion causal while the design is observational?” | Better localisation and auditability than a single score, but only as complete as the rubric. A missing rubric item is a blind spot. The model can still answer each leaf item impressionistically without calculating or retrieving. |
| **Fine-tuned judge** e.g. Prometheus | A smaller model trained to score against rubrics and reference answers. | Cheap and consistent, but training references are usually preference/quality ratings, not verified fault labels for result sections. Domain shift to statistics and citations is unproven. |
| **Panel / jury, debate, repeated sampling** | Multiple judges vote; or advocates argue for/against a claim; or the same judge is sampled repeatedly. | Reduces variance from one model's idiosyncrasies. Does not fix shared blind spots: models trained on similar data often miss the same subtle numeric fault. Debate can reward rhetoric unless every assertion must quote evidence or call a tool. |
| **Tool-using agent judge / orchestrator with specialists** | An orchestrator extracts claims and statistics, calls a statistics calculator/`statcheck`, looks up citations, searches full texts, runs code, then a verifier synthesis­es. | Strongest where a subproblem has an external tool oracle. Weakness moves upstream: wrong extraction, wrong test family, wrong paper version, or a specialist hallucinated verdict that the orchestrator trusts. Long agent runs compound errors. |
| **Hybrid pipeline** | Deterministic checks first; citation existence and entailment second; recomputation where possible; LLM rubric only for judgement calls such as spin/overclaiming; human adjudicates flagged items plus a random sample of clean items. | More engineering and more places to calibrate thresholds. But each fault type is routed to the mechanism that can in principle verify it. |

**Bottom line for method choice:** do not ask one LLM judge to “check this results section”. Route faults: arithmetic to calculators, existence to bibliographic databases, support to retrieved text, numbers to recomputation, and only normative overclaiming to an LLM rubric with quoted evidence.

## 2. Evidence: agreement with ground truth

Most published evidence is **proxy evidence**: general preference judging, summarisation rating, citation generation, or whole-paper replication. Direct evidence on detecting planted faults in a result section across all six fault types is thin; see §7.

| Method / paper | Dataset / ground truth | Key reported numbers |
|---|---|---|
| **Human review with planted errors** — Godlee et al., *BMJ* 1998 [UNSURE citation]; Schroter et al., *BMJ* 2004 [UNSURE citation] | Manuscripts sent to reviewers with deliberately inserted errors. | Reviewers detected only a minority of planted errors — roughly 2–3 per manuscript in these experiments **[UNSURE exact means and error counts]**. Human review is a baseline, not a gold standard. |
| **Deterministic statistic checking** — Nuijten et al. 2016, DOI `10.1177/0956797616665970` | Psychology articles 1991–2014 screened for reported \(p\)-values and test statistics; inconsistencies recomputed. | Authors report that about **51.1%** of papers contained at least one statistical reporting inconsistency and about **12.9%** contained an inconsistency that changed a significance decision **[UNSURE exact decimals/corpus size]**. This measures prevalence in the literature and the value of recomputation, not LLM accuracy. |
| **Single LLM judge, general preference** — Zheng et al. 2023, arXiv:2306.05685, “Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena” | MT-Bench / Chatbot Arena human preferences. | GPT-4-as-judge agreement with humans is **over 80%**, comparable to human–human agreement **[UNSURE exact percentage]**. The same work documents position bias, verbosity bias and self-enhancement bias. This is agreement on answer preference, not sensitivity to a wrong digit. |
| **Length bias in LLM judges** — Dubois et al. 2024, arXiv:2404.04475, “Length-Controlled AlpacaEval” | AlpacaEval preferences against human arena outcomes. | Controlling for response length changes rankings and improves correspondence with human preference **[UNSURE exact correlations]**. Direct implication here: a longer, more detailed results section can look more credible to a judge without being more correct. |
| **Self-preference** — Panickssery et al. 2024, arXiv:2404.13076, “LLM Evaluators Recognize and Favor Their Own Generations” | Evaluators judging their own vs other models' outputs, with self-recognition measured/manipulated. | Evaluators, especially GPT-4-class models, favour their own generations, partly linked to self-recognition **[UNSURE exact effect sizes]**. Risk: a judge model reviewing a paper it helped write/draft will under-flag faults. |
| **Rubric/form-filling judge** — Liu et al. 2023, arXiv:2303.16634, G-Eval | SummEval human ratings of summaries. | GPT-4 G-Eval reports average Spearman correlation about **0.514** across dimensions **[UNSURE]**. Evidence that decomposition helps correlation with human quality ratings; no evidence here about statistical fault detection. |
| **Fine-tuned rubric judge** — Kim et al. 2023, arXiv:2310.08491, Prometheus | Human ratings collected for rubric-based evaluation with reference answers. | Authors report a 13B fine-tuned judge approaching GPT-4-level correlation on held-out human ratings **[UNSURE exact correlations/datasets]**. The training task assumes a reference answer is supplied; in result checking the “reference” must be retrieved or recomputed. |
| **Scientific claim verification** — Wadden et al. 2020, arXiv:2004.14974, SciFact | About **1.4k** scientific claims with evidence sentences labelled SUPPORTS / REFUTES / NEI **[UNSURE exact split]**. | Systems can do substantially above chance but far from perfectly, especially once evidence selection and label prediction are combined **[UNSURE exact F1]**. Supports claim decomposition, but SciFact evidence is abstracts, not full result tables. |
| **Citation support in generated text** — Gao et al. 2023, arXiv:2305.14627, ALCE / “Enabling Large Language Models to Generate Text with Citations” | ELI5, ASQA, QAMPARI generations; citation precision/recall judged by entailment against retrieved sources. | Even GPT-4-based generation had only roughly **half of statements fully supported** by their citations on the hardest/long-form setting **[UNSURE exact setting/value]**. Topical citations frequently do not entail the sentence. |
| **Atomic factuality** — Min et al. 2023, arXiv:2305.14251, FActScore; Wei et al. 2024, arXiv:2403.18802 [UNSURE], SAFE/LongFact | Human-annotated atomic facts in long-form generations; LongFact questions and human factuality ratings. | FActScore is built on human annotation of thousands of atomic facts **[UNSURE exact count]**; SAFE’s authors report human agreement around **72%** and improvement from search augmentation **[UNSURE]**. Decomposition plus retrieval helps, but verifier agreement remains well below certainty. |
| **Hard pairwise judging** — JudgeBench, arXiv:2410.12784 [UNSURE] | About **350** difficult judging pairs where a correct answer is known from source benchmarks **[UNSURE]**. | Frontier judges are reported well below ceiling, roughly in the **60–70%** range on the hardest items **[UNSURE]**. Where ground truth is verifiable and items are hard, single-judge accuracy drops sharply. |
| **Whole-paper replication by agents** — Starace et al. 2025, arXiv:2504.01848, PaperBench | **20** ICML 2024 papers, hierarchical rubrics with **8,512** leaf requirements **[UNSURE]**; leaf grading by human experts. | Best reported agent replication score is about **21.0%**, with human experts under the time limit substantially higher at about **41%** **[UNSURE exact scores]** . Agents/tool judges cannot yet reliably recreate results, let alone certify every number. |
| **Computational reproducibility benchmark** — CORE-Bench 2024, arXiv:2409.11372 [UNSURE] | Tasks derived from published papers across several fields, with original reported results as targets **[UNSURE: about 270 tasks from 90 papers]**. | Baseline agents succeed on only a minority of tasks, especially end-to-end result matching **[UNSURE exact accuracy]**. Recomputation is the right oracle where data/code exist, but current agents are weak executors. |
| **Automated peer-review agent** — Lu et al. 2024, arXiv:2408.06292, The AI Scientist | OpenReview papers/decisions used to test a GPT-4o-based reviewer prompt. | Authors report roughly **70%** accuracy/agreement in predicting reviewer decisions **[UNSURE exact metric and split]**. Predicting a review score is not the same as detecting a planted statistical or citation fault. |

**Pattern across studies:** LLM judges agree with humans at 80%+ on broad preference, decompose-and-retrieve systems improve factuality/citation checking, deterministic recomputation is exact conditional on extraction — and agent replication of whole papers remains low. None of these numbers is a measured recall for “CI and \(p\)-value inconsistent” in a real result section.

## 3. Benchmarks and datasets with ground-truth labels

| Benchmark | ID | Size / labels | How labels were made | Usable to test which faults |
|---|---|---|---|---|
| **SciFact** | arXiv:2004.14974 | ~1.4k claims **[UNSURE]**; SUPPORTS/REFUTES/NEI plus evidence sentences | Claims written from scientific abstracts; annotators marked supporting/refuting evidence sentences. | Citation/evidence support, wrong-direction claims. Abstract-only: weak for table arithmetic. |
| **FEVER** | arXiv:1803.04128 | ~185k claims **[UNSURE]**; SUPPORTS/REFUTES/NEI | Human writers mutated Wikipedia facts; annotators labelled against evidence. | General entailment logic and evaluator calibration. Not scientific statistics. |
| **ALCE** | arXiv:2305.14627 | ELI5/ASQA/QAMPARI generations; citation precision/recall | Automatic entailment checking of cited passages against statements, with human studies in the paper. | “Citation exists but does not support claim”; missing citations. |
| **FActScore** | arXiv:2305.14251 | Thousands of human-labelled atomic facts **[UNSURE]** | Annotators checked atomic facts extracted from generated biographies against knowledge sources. | Decomposition quality; unsupported atomic claims. |
| **LongFact / SAFE** | arXiv:2403.18802 [UNSURE] | 2,239 long-form questions **[UNSURE]**; supported/unsupported facts | Human ratings used to validate the search-augmented automatic evaluator. | Search-grounded verification vs LLM-only judging. |
| **CORE-Bench** | arXiv:2409.11372 [UNSURE] | ~270 tasks from ~90 papers **[UNSURE]**; original numeric results as targets | Benchmark authors curated papers with data/code and defined result-matching tasks. | Wrong numbers, non-reproducible numbers, code/result mismatch. |
| **PaperBench** | arXiv:2504.01848 | 20 papers; 8,512 rubric leaves **[UNSURE]** | Per-paper hierarchical rubrics; human-expert leaf grading in the original study. | Claim-level rubric checking, partial credit, localisation of missing/wrong components. |
| **RE-Bench** | arXiv:2411.15114 [UNSURE] | 7 AI R&D tasks; deterministic scores and human baselines | Task scoring functions plus timed human-expert baselines. | Agent execution reliability and time/cost; less direct for prose claims. |
| **JudgeBench** | arXiv:2410.12784 [UNSURE] | ~350 hard pairs **[UNSURE]**; known correct answer | Pairs assembled from existing benchmarks where the correct response is known. | Whether a judge architecture picks the verifiably correct item under controlled difficulty. |
| **OpenReview / conference review corpora** as used by AI Scientist and peer-review studies | via arXiv:2408.06292; arXiv:2208.10342 [UNSURE] for Yuan et al. reviewer study | Real reviews/scores/decisions | Operational peer-review outcomes. | Proxy only: score prediction is noisy and does not label individual faults. Do not treat accept/reject as fault ground truth. |

No public benchmark I am sure of directly labels, span-by-span, all of: recomputed-\(p\) mismatch, CI–\(p\) mismatch, missing multiplicity correction, cherry-picked subgroup, citation non-entailment, and causal overclaim in the same result sections. That gap is the reason for the planted-fault testbed in §6.

## 4. Fault taxonomy

Examples below are illustrative, invented for the taxonomy.

1. **Transcription / arithmetic mismatch** — Text says “\(n=214\)” while Table 1 groups sum to 241.  
2. **Statistic–\(p\) inconsistency** — “\(t(48)=2.10, p=.001\)”; correct two-sided \(p\approx .041\).  
3. **CI–\(p\) / CI–SE inconsistency** — Mean difference \(0.40\), 95% CI \([0.05,0.75]\) reported with \(p=.20\); the CI excludes 0 and implies a much smaller \(p\).  
4. **Impossible descriptive statistic** — With integer scores and \(N=17\), a mean of 3.47 is GRIM-impossible; percentages sum to 112%.  
5. **Missing multiple-comparison correction** — Twelve outcomes tested; the one outcome with \(p=.04\) is presented as confirmatory, with no familywise/FDR statement.  
6. **Cherry-picked subset / outcome switching** — Primary outcome is null overall, but a post-hoc subgroup is highlighted without an interaction test or multiplicity control.  
7. **Citation does not exist or is bibliographically wrong** — Author/year/title in the reference list do not match any real paper, or the DOI resolves to a different title.  
8. **Citation exists but does not entail the claim** — Sentence claims “the drug reduced mortality”; cited paper studied a different population and found no mortality effect.  
9. **Wrong direction, scale or unit** — Hazard ratio 0.82 described as “18% higher risk”; mmHg values reported as kPa without conversion.  
10. **Overclaiming beyond design/data** — Observational association described as “the intervention caused…”, or an underpowered pilot generalises to “all patients”.  
11. **Spin relative to the presented result** — \(p=.08\) called “a clear trend proving efficacy”; abstract conclusion asserts benefit while the primary endpoint is null.  
12. **Unsupported precision / missing uncertainty** — Effect given to three decimals with no \(n\), SD/SE, CI, or exact \(p\), so the claim cannot be checked from the artifact.

Severity matters: \(p=.049\) reported as \(p=.04\) is different from an error crossing the .05 threshold or reversing direction. A testbed should record severity, not just fault type.

## 5. Judge architectures: evidence for and against

### Single judge
**For:** cheap, fast, and >80% agreement with humans on broad MT-Bench-style preference (arXiv:2306.05685). Useful as a triage score for readability/clarity.  
**Against:** preference agreement does not imply fault recall. Length, position and self-preference biases are documented (arXiv:2404.04475; arXiv:2404.13076). Without tools, a single judge must do arithmetic and cross-document checking in its head — exactly where errors hide.

### Rubric / checklist judge
**For:** G-Eval-style decomposition improves correlation with human ratings over a single holistic prompt (arXiv:2303.16634 [UNSURE exact value]); PaperBench-style leaf rubrics localise *which* requirement failed. For this target, leaf items can demand a quote, a recomputation, or a cited passage for every verdict.  
**Against:** rubric authors must anticipate fault types. Fine-tuned rubric judges (arXiv:2310.08491) are trained mostly on quality ratings with supplied references, not on adversarial numeric faults. A checklist can create false assurance if the model ticks boxes impressionistically.

### Panel / jury
**For:** “Replacing Judges with Juries” reports that aggregating diverse models improves alignment with human preferences over relying on one judge (arXiv:2404.18741 [UNSURE]). A jury also gives a disagreement signal for human adjudication.  
**Against:** jurors share training data, tokenisation and often failure modes. Majority vote on a \(p\)-value arithmetic item will confidently ratify the same miscalculation. No direct evidence I am sure of that juries improve planted-fault recall in result sections.

### Debate
**For:** Khan et al. report that debate with persuasive models can improve truthfulness of judgements compared with one-sided consultancy in QA settings (arXiv:2402.06782 [UNSURE]). Transferred cautiously: requiring a critic to quote the exact table cell and recompute may expose omissions.  
**Against:** in numeric/citation checking, rhetoric is not evidence. Unless each debating step must supply a tool output or verbatim span, the more fluent wrong side can win.

### Orchestrator with specialist workers
**For:** matches the fault taxonomy. Extractor \(\rightarrow\) statistics tool; citation lookup \(\rightarrow\) bibliographic database; support checker \(\rightarrow\) retrieved full text; reproduction worker \(\rightarrow\) code execution; synthesiser \(\rightarrow\) rubric constrained to tool outputs. SAFE-style search augmentation and `statcheck`-style recomputation are existence proofs for the specialist pieces.  
**Against:** AI Scientist / Agent Laboratory / PaperBench lines of work show long-horizon agents still fail at whole-paper replication (arXiv:2504.01848, best agent ~21% **[UNSURE]**; arXiv:2408.06292 [UNSURE metrics]). Orchestration error — wrong file, wrong table, wrong cited version — can silently poison downstream specialists.

### Tool-using agent judge
**For:** strongest for verifiable subclaims. A calculator does not miscompute \(p\) from \(t\) and df; a DOI lookup does not hallucinate existence; code execution produces a number that can be diffed.  
**Against:** the agent must first extract the right statistic, test family, sidedness and correction policy. Most observed failures will be extraction/selection failures, which must be measured separately from reasoning failures or the testbed will misdiagnose the system.

**Practical ranking for this target, from evidence:** deterministic tools \(>\) retrieval-grounded decomposed verification \(>\) rubric LLM judge with quoted evidence \(>\) panel/debate as variance reduction \(>\) single holistic LLM judge. The panel/debate benefit on *fault recall specifically* is unproven.

## 6. Test plan: a testbed with known ground truth

### A. Corpus of clean artifacts
1. Start from published result sections **with** tables and, where possible, data/code — CORE-Bench/PaperBench-style papers and psychology/medicine articles with analysis code.  
2. Verify a “clean” version before planting anything: two independent experts plus deterministic checks agree there is no fault of the target types at the labelled spans. Disagreements are adjudicated or the paper is excluded.  
3. Record for every paper: available evidence (text only / +tables / +data / +code / +cited full texts). An evaluator cannot be blamed for missing a fault that is undetectable from the evidence given to it.

### B. Planted faults, span-level
Inject faults programmatically where possible, manually where semantics require it. Stratify by type in §4 and by severity:

- change a digit so \(p\), CI and \(t\) become mutually inconsistent, including half crossing .05 and half not;
- alter a mean to a GRIM-impossible value;
- delete the multiplicity correction sentence and highlight the smallest \(p\) among many tests;
- replace a citation with a real, topically similar paper that studied a different population or found the opposite result;
- replace a citation with a fabricated DOI/title;
- rewrite the conclusion causally while keeping the observational results unchanged;
- elevate a subgroup claim and remove the interaction \(p\)-value.

Store for each injection: fault type, severity, exact span, expected verdict, the recomputation or source passage that proves it, and an “acceptable evidence” string.

Target size for a first testbed: e.g. 60 verified-clean papers \(\times\) 3 planted faults = **180 fault instances**, balanced across the six headline types \(\times\) severity, plus the 60 clean originals and 60 benign-edit controls. Report per-type counts; do not hide a weak fault type inside overall accuracy.

### C. Controls that prove the testbed is valid
1. **Clean-control validity:** independent experts blind to injection status confirm clean versions contain no target fault at labelled spans.  
2. **Injection validity:** a deterministic diff or source quotation proves the fault is present and detectable from the supplied evidence. A fault requiring a paywalled full text not provided is invalid for text-only conditions.  
3. **Benign edits:** paraphrases, rounding to the reported precision, reordering sentences, and formatting changes that must **not** be flagged. These measure false-alarm behaviour under superficial change.  
4. **Human ceiling:** domain experts \(\pm\) tools on a sample, blinded, with the same evidence pack. Report human recall/precision per fault type; evaluator claims are relative to this ceiling.  
5. **Contamination control:** prefer recent/syntheticised papers, renamed variables and altered-but-consistent numbers for at least one split; keep a held-out split whose papers post-date judge training cutoffs where feasible.  
6. **Judge controls:** freeze model/version, temperature and prompts; randomise claim order; never let the judge be the same model that generated the draft unless that condition is an explicit experimental arm (self-preference, arXiv:2404.13076). Run each judge at least twice to estimate run-to-run variance.  
7. **Ablation controls:** text-only vs +tables vs +cited full texts vs +tools vs +data/code. This attributes gains to evidence/tools rather than to a bigger prompt.

### D. Metrics
Report separately for clean, benign-edit, and fault-injected items; never pool them into one accuracy number.

- **Per-fault-type precision, recall, F1** at claim/span level. Matching requires the right span and roughly the right reason: a correct flag for the wrong reason should not count as a true positive for that fault type.
- **Localisation:** exact span match and relaxed overlap; a judge that says “statistics are wrong somewhere” gets low credit.
- **False alarms per 100 claims** on clean and benign-edit items — the operational cost driver.
- **Severity-stratified recall:** errors crossing .05 or reversing direction vs cosmetic rounding.
- **Calibration:** if judges output confidence, report reliability by confidence bin; abstention rate and accuracy among non-abstentions.
- **Agreement:** Cohen’s \(\kappa\) / Krippendorff’s \(\alpha\) judge-vs-ground-truth and judge-vs-judge; human inter-rater agreement as ceiling.
- **Cost:** wall-clock, tokens/tool calls, and human adjudication minutes saved per correctly caught fault.
- **Paired comparisons:** bootstrap CIs by paper (cluster by source paper), McNemar-style paired tests for two judges on identical items. Pre-register the primary metric: macro-F1 across fault types, with false-alarm rate on clean items as a co-primary endpoint.

### E. Semi-automatic deployment rule implied by the testbed
Auto-flag only tool-verified faults. Send rubric-only flags (spin, overclaim, NEI citations) to a human with the quoted span + tool output attached. Audit a random sample of judge-approved clean claims to estimate the false-negative rate in production; without that sample, recall is unknown.

## 7. Open questions where evidence is thin or conflicting

1. **No direct benchmark.** I know of no validated public testbed that measures span-level detection of all six headline fault types in real result sections. General judge agreement (arXiv:2306.05685), citation generation (arXiv:2305.14627), and whole-paper replication (arXiv:2504.01848) are proxies with different base rates and difficulty.
2. **Human ceiling is low and variable.** Planted-error peer-review studies suggest experts miss many subtle faults **[UNSURE exact rates]**; therefore “agreement with one human reviewer” is a weak target, and disagreement may mean the judge found a real fault the reviewer missed.
3. **When is correction required?** Missing multiplicity correction depends on the intended error-rate family, which papers often do not state. Evaluators need a discipline-specific policy, not a universal rule; otherwise precision/recall trade-offs are arbitrary.
4. **NEI vs refutation for citations.** Abstracts often understate tables and appendices. A claim can be unsupported by the cited abstract yet supported by the full text, or vice versa. Benchmarks built on abstracts will mislabel such cases.
5. **Do panels/debate help on verifiable faults?** Evidence from preference judging and QA debate does not transfer automatically. Correlated model errors may make a jury confidently wrong on arithmetic that a single calculator call would settle.
6. **Error asymmetry.** Faults that inflate the claimed effect (“spin in the authors' favour”) may be detected less often than neutral transcription errors because fluent, hypothesis-consistent prose looks right to a judge. This needs a dedicated test arm: plant favouring vs disfavouring errors of equal magnitude.
7. **Extraction vs reasoning attribution.** For tool-using judges, published agent failures mix up parsing the manuscript, choosing the tool, and interpreting output. Without component-level labels, it is impossible to know whether to improve prompts, extractors, or tools.
8. **Cost-effectiveness at low prevalence.** In clean published work most claims are correct. Even a judge with good recall can generate more false alarms than true catches. Deployment decisions need false-alarm rates on clean text and the cost of human adjudication, not F1 on a fault-enriched set alone.