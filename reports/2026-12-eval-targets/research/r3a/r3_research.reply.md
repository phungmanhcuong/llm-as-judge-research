# Evaluating research results automatically: consolidated answer

**Scope:** a result section or short paper. The unit is a specific claim tied to specific evidence — a number, table cell, statistic, cited source, figure, or conclusion. Faults are routed by decidability:

- **Class A, text-internal:** decidable from the manuscript alone — arithmetic, CI–p–effect algebra, percentages/denominators, figure–text direction.
- **Class B, needs cited source:** decidable only against the cited abstract/full text — citation support, population/outcome match.
- **Class C, needs data/code/protocol/registry:** decidable only with outside artifacts — cherry-picking, outcome switching, leakage, irreproducibility.

A text-only judge facing a Class C fault should abstain/request artifacts, not guess. Any evaluation not stratified by A/B/C will overstate LLM-judge performance.

Numbers/citations I am not sure of are marked **[UNSURE]**. Claims whose only A/B support had no verified arXiv id are marked **[UNSUPPORTED]** in this consolidated version.

## 1. Methods

| Method | What it measures on this target | Known failure modes |
|---|---|---|
| **Human expert audit** — domain reviewer, statistician, citation checker, with recomputation required | All A+B+C faults, if artifacts supplied | Slow; low-to-medium agreement for spin/overclaim; fluency/prestige halo; misses arithmetic unless forced to recompute; inconsistent thresholds for multiplicity and “trend” language |
| **Deterministic rule/test-based checking** — statcheck-style p-recomputation, CI–SE–p algebra, table arithmetic, n/% denominators, GRIM-type impossibility, DOI/reference existence | A-faults with formal structure; existence checks | PDF/table parsing brittle; false positives from rounding, adjusted models, one- vs two-sided tests, corrections already applied; blind to citation support and spin; no code/data = no test |
| **Recomputation/reproduction** — re-run authors' code/data or reanalyse, diff regenerated numbers | Wrong numbers and some Class C faults, if analysis choices are recoverable | Missing data/code, seeds, environments, undisclosed exclusions confound: “does not reproduce” ≠ “reported number is wrong” |
| **Claim decomposition + retrieval + entailment** — atomic claims, retrieve cited source, label SUPPORTS/REFUTES/NOT ENOUGH INFO | B-faults: citation support, claim–evidence alignment | Retrieval may fetch abstract not relevant table/appendix; topical relevance ≠ entailment; NEI ≠ refutation; decomposition can lose population/dose/comparator/time qualifiers; NLI itself is an error ceiling |
| **Single LLM-as-judge** | Perceived rigor, plausibility, readability; superficial A/B faults | Position/verbosity/self-preference bias; poor arithmetic; accepts fluent confident narrative; grade inflation; hallucinated justification; inconsistent across reruns/order |
| **Rubric/checklist LLM judge** — atomic yes/no items, each requiring quoted evidence and, for numbers, a recomputed value; G-Eval-style form filling (arXiv:2303.16634) | Decomposed, localisable fault flags; auditable per item | Checklist completeness is the ceiling; per-item errors compound; judge can tick boxes impressionistically or fabricate quotes; correlated errors across items |
| **Fine-tuned judge** — e.g. Prometheus-style rubric model (arXiv:2310.08491) | Cheap, consistent rubric scoring at scale | Training references are usually preference/quality ratings with a supplied reference answer, not verified fault labels for result sections; domain shift to statistics/citations unproven |
| **Panel/jury, debate, repeated sampling** | Variance reduction; disagreement signal for adjudication | Same-family judges share blind spots; majority can cement a shared numeric/citation mistake; debate can reward rhetoric/length unless every assertion must quote evidence or call a tool; cost multiplies |
| **Tool-using agent judge / orchestrator with specialists** — parser, statistics recomputer, citation retriever, sandbox code runner, synthesizer constrained to tool outputs | A+B+C where tools/artifacts exist | Extraction/tool-selection/parsing errors cascade upstream; missing artifacts cap recall; LLM misreads tool output; long runs compound errors |
| **Hybrid human-in-loop pipeline** — deterministic first, citation entailment second, recomputation where possible, LLM rubric only for judgement calls, human adjudicates flagged items plus a random sample of clean items | Scalable recall with human precision on decision-changing faults | Automation bias/rubber-stamping; if humans see only top-k flags, recall ceiling is flagger recall; engineering/calibration cost |

**Bottom line for method choice:** do not ask one LLM judge to “check this results section”. Route arithmetic to calculators, existence to bibliographic databases, support to retrieved text, numbers to recomputation, and only normative overclaiming to an LLM rubric with quoted evidence.

## 2. Evidence

**Human and rule-based.** Deterministic recomputation is exact conditional on correct extraction, test family, sidedness and df — that is an arithmetic identity, not an empirical judge claim. The exact prevalence percentages for statistical reporting errors in A and B conflict and have no arXiv-verified support in the checked list, so those percentages are **[UNSUPPORTED]** here (see Contradictions). Human planted-error detection rates cited in B likewise have no verified arXiv support here and are **[UNSUPPORTED]** beyond the qualitative point that unaided reading misses subtle numeric faults and that humans are a baseline, not a gold standard.

**Single LLM judge and biases.**
- Zheng et al., “Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena” (arXiv:2306.05685): MT-Bench has 80 questions; GPT-4 judge agreement with human preferences is reported as over 80% **[UNSURE exact table figure]**, with position, verbosity and self-enhancement biases also reported. This is preference agreement, not sensitivity to a wrong digit.
- Wang et al., “Large Language Models are not Fair Evaluators” (arXiv:2305.17926): swapping answer order flips a substantial minority of pairwise verdicts; A summarised this as bias >10% **[UNSURE exact metric]**. Any pairwise paper scoring must report swap-flip rate.
- Panickssery et al., “LLM Evaluators Recognize and Favor Their Own Generations” (arXiv:2404.13076): evaluators favour their own generations, linked to self-recognition **[UNSURE exact effect sizes]**. Do not use a model to judge papers it generated; use cross-family panels and blind provenance.
- Dubois et al., “Length-Controlled AlpacaEval” (arXiv:2404.04475): controlling response length changes rankings and improves correspondence with human preference **[UNSURE exact correlations]**. A longer results section can look more credible without being more correct.
- JudgeBench (arXiv:2410.12784) is a harder, verifiable-pair test: about 350 pairs **[UNSURE]**, frontier judges well below ceiling, roughly 60–70% on the hardest items **[UNSURE]**. Task difficulty reconciles this with the >80% preference figure — different denominators.

**Rubric and fine-tuned judges.**
- G-Eval (arXiv:2303.16634) reports an average Spearman correlation about 0.514 with human summary ratings **[UNSURE]** — decomposition helps correlation with quality ratings; it is not evidence of statistical-fault detection.
- Prometheus (arXiv:2310.08491): a 13B fine-tuned rubric judge approaching GPT-4-level correlation on held-out human ratings **[UNSURE exact correlations]**. Its training regime supplies reference answers; in result checking the “reference” must be retrieved or recomputed.

**Citation-support and atomic verification.**
- FEVER (arXiv:1803.05355): 185,445 claims mutated from Wikipedia statements, SUPPORTS/REFUTES/NOT ENOUGH INFO against Wikipedia evidence. Systems must retrieve evidence *and* label; label-only accuracy overstates verifiability.
- SciFact (arXiv:2004.14974): expert scientific claims paired with PubMed abstracts, SUPPORTS/REFUTES/NEI; size reported as 1,409 claims **[UNSURE]**. Evidence selection is a major error source before labelling.
- ALCE, “Enabling Large Language Models to Generate Text with Citations” (arXiv:2305.14627): QA sets ELI5/ASQA/QAMPARI; citation precision/recall by entailment of cited passages. Even strong generation had only roughly half of statements fully supported on the hardest/long-form setting **[UNSURE exact setting/value]**; topical citations frequently do not entail the sentence.
- FActScore (arXiv:2305.14251) and long-form factuality/SAFE (arXiv:2403.18802): atomic decomposition plus search improves factuality checking, but verifier agreement remains well below certainty; B reported SAFE human agreement around 72% **[UNSURE]**, and LongFact at 2,239 questions **[UNSURE]**.

**Debate, panel, jury.**
- Multiagent debate improves accuracy on reasoning QA in Du et al. (arXiv:2305.14325) **[UNSURE per-task numbers]** and debate with more persuasive models improves truthfulness vs one-sided consultancy in Khan et al. (arXiv:2402.06782) **[UNSURE exact numbers]**. No paper-audit fault-recall measurement in either.
- ChatEval (arXiv:2308.07201) reports multi-agent evaluators improve correlation with human judgments on general tasks **[UNSURE exact correlations]**.
- Replacing Judges with Juries (arXiv:2404.18796) reports aggregating diverse models improves alignment with human preferences over one judge **[UNSURE exact numbers]**. Preference alignment ≠ planted-fault recall, and correlated errors remain.

**Agent replication / whole-paper grading.**
- CORE-Bench (arXiv:2409.11363): 270 tasks from 90 papers **[UNSURE]**; ground truth by re-running code and comparing outputs. Agents succeed on only a minority of end-to-end tasks **[UNSURE exact accuracy/level]**.
- PaperBench (arXiv:2504.01848): 20 ML papers with hierarchical human-authored rubrics; best-agent replication score about 21% **[UNSURE exact figure]**. Rubric-item count is disputed between A and B (see Contradictions) and is omitted here.
- RE-Bench (arXiv:2411.15114): 7 research-engineering tasks scored by automated tests against timed human experts. Test-based scoring of artifacts is feasible; it does not validate a prose fault judge.
- The AI Scientist (arXiv:2408.06292) includes an LLM reviewer whose agreement with human accept/reject decisions is reported; the exact metric (F1 vs accuracy) and value conflict between A and B and are **[UNSURE]** here. Accept/reject agreement ≠ recall of specific errors.

**Bottom line:** deterministic recomputation catches formal A-faults conditional on extraction; LLM judges match humans on broad preference at >80% **[UNSURE exact]** while showing position/length/self biases; decomposition+retrieval helps citation/atomic checking; execution benchmarks can grade reproduced results but agents fail often. **No large published study directly measures LLM/agent-judge recall/precision for planted faults (wrong numbers, unsupported citations, overclaiming, missing multiplicity, CI/p inconsistency, cherry-picking) in full result sections.** That gap is the central open problem.

## 3. Benchmarks and datasets with ground-truth labels usable to test an evaluator for this target

| Name | ID | Size / labels | How labels were made | Use / limitation |
|---|---|---|---|---|
| FEVER | arXiv:1803.05355 | 185,445 claims; SUPPORTS/REFUTES/NEI | Wikipedia statements mutated by annotators; labelled vs Wikipedia evidence | Tests claim+evidence workflow; not journal statistics/tables |
| SciFact | arXiv:2004.14974 | 1,409 claims **[UNSURE]**; SUPPORTS/REFUTES/NEI + evidence sentences | Claims from scientific abstracts; annotators marked evidence | Closest public citation-support test; abstracts only, no numeric recomputation |
| ALCE | arXiv:2305.14627 | ELI5/ASQA/QAMPARI generations; citation precision/recall | Entailment checking of cited passages vs statements, with human studies | “Citation exists but does not support claim”; NLI is proxy ground truth |
| FActScore | arXiv:2305.14251 | Human-labelled atomic facts **[UNSURE exact count]** | Annotators checked atomic facts from generated biographies vs sources | Decomposition quality; unsupported atomic claims |
| LongFact / SAFE | arXiv:2403.18802 | 2,239 questions **[UNSURE]** | Human ratings validate search-augmented evaluator | Search-grounded verification vs LLM-only judging |
| CORE-Bench | arXiv:2409.11363 | 270 tasks / 90 papers **[UNSURE]**; original numeric results as targets | Papers with data/code curated; result-matching tasks defined by authors | Wrong/non-reproducible numbers, code–result mismatch; requires code |
| PaperBench | arXiv:2504.01848 | 20 papers; hierarchical rubrics (count **[UNSURE]**) | Per-paper rubrics from paper+code; grading checked against humans | Claim-level rubric checking, partial credit, localisation; replication, not prose fault auditing |
| RE-Bench | arXiv:2411.15114 | 7 tasks; deterministic scores + human baselines | Task scoring functions + timed human experts | Agent execution reliability/time/cost; less direct for prose claims |
| MT-Bench + Chatbot Arena | arXiv:2306.05685 | 80 MT-Bench questions; Arena votes **[UNSURE count]** | Human ratings/preferences | Judge bias/agreement calibration only; not research-result truth |
| JudgeBench | arXiv:2410.12784 | About 350 hard pairs **[UNSURE]**; known correct answer | Pairs from benchmarks with verifiable correct response | Whether a judge picks the correct item under controlled difficulty |
| OpenReview / conference reviews, as used via arXiv:2408.06292 | arXiv:2408.06292 | Real reviews/scores/decisions | Operational peer review | **Proxy only:** score prediction is noisy, conflates novelty/clarity/prestige; never fault ground truth |

No public benchmark I am sure exists provides all of: full result sections + tables/figures + cited full texts + code/data + per-fault labels (numeric, citation, spin, multiplicity, cherry-picking). That must be built (§6).

## 4. Fault taxonomy

Tag: **A** text-internal, **B** needs cited source, **C** needs data/code/protocol. Examples are illustrative/invented.

1. **Transcription/table arithmetic (A):** text n=214 vs Table 1 groups summing to 241; percentages sum to 112%; subgroup means cannot produce overall mean.
2. **Statistic–p inconsistency (A):** “t(48)=2.10, p=.001” (correct two-sided p≈.041).
3. **CI–p / CI–SE inconsistency (A):** “OR 1.20, 95% CI 0.95–1.52, p=0.03” — CI includes 1 but p<.05.
4. **Impossible descriptive statistic (A):** integer scores, N=17, mean 3.47 (GRIM-impossible).
5. **Decision error / spin crossing threshold (A):** p=0.08 reported as “significant”, or p=0.03 buried as “non-significant trend”; “trend toward significance (p=.07)” treated as evidence.
6. **Missing multiple-comparison control (A if tests enumerated, C if protocol needed):** 12–20 outcomes, one p≈.04 presented as confirmatory, no familywise/FDR/hierarchical procedure stated.
7. **Cherry-picked subset / outcome switching / selective reporting (C; A only if full results also shown):** overall primary null, post-hoc subgroup highlighted, interaction p omitted; registry primary differs from published primary.
8. **Citation fabricated/bibliographically wrong (B):** DOI resolves to a different paper; author/title/year do not match any real paper; cited paper retracted.
9. **Citation exists but does not entail claim (B):** claim “reduced HbA1c by 1.2% in adults” cites adolescent trial showing 0.2%, NS; claim “reduced mortality” cites different population with no mortality effect.
10. **Wrong direction, scale, unit, comparator (A/B):** HR 0.82 described as higher risk; mmHg reported as kPa; “state-of-the-art” vs untuned baseline only, strongest prior method absent.
11. **Overclaiming/causal spin, estimand/population mismatch (A/B):** observational association titled “drug reduces mortality”; per-protocol/completers generalised to ITT; surrogate claimed as clinical benefit.
12. **Practical-significance inflation / uncertainty misinterpretation (A):** n=200,000, d=0.02, p<.001 called “meaningful improvement”; CI read as prediction interval.
13. **Unsupported precision / missing uncertainty (A):** effect to three decimals with no n, SD/SE, CI or exact p, so it cannot be checked from the artifact.
14. **Figure–table–text inconsistency (A):** Figure 3 bars go down, text says “increased”; truncated axis exaggerates a 1% difference.
15. **Denominator shifting (A/C):** abstract n=412, Table 1 n=287, no flow/missing-data accounting.
16. **Evaluation leakage (C, ML):** model selected on test set; duplicate patients across train/test.
17. **Irreproducible headline number (C):** stated code/data reproduce effect 0.31, manuscript reports 0.58.

Severity must be recorded: p=.049 reported as .04 differs from an error crossing .05 or reversing direction.

## 5. Judge architectures: evidence for and against on this target

**Single judge.** For: cheap; >80% human agreement on preference tasks (arXiv:2306.05685) **[UNSURE exact]**, useful triage for readability. Against: position bias (arXiv:2305.17926), length bias (arXiv:2404.04475), self-preference (arXiv:2404.13076); preference agreement does not imply fault recall; must do arithmetic/cross-document checking in-head. **Verdict: baseline only; unacceptable as sole judge for numbers/citations.**

**Rubric/checklist judge (incl. fine-tuned).** For: G-Eval decomposition improves correlation with human ratings (arXiv:2303.16634) **[UNSURE exact value]**; PaperBench (arXiv:2504.01848) shows human-authored leaf rubrics can be graded at scale with subset human validation **[UNSURE agreement]**; Prometheus (arXiv:2310.08491) shows a fine-tuned 13B rubric judge can approach GPT-4-level correlation on rating tasks **[UNSURE]**. Against: no head-to-head trial on planted paper faults; checklist completeness is a blind spot; fine-tuned judges are trained mostly on quality ratings with supplied references; model can tick boxes impressionistically or fabricate quotes. **Verdict: best LLM-only design if every item requires quote + recomputed value and allows “undecidable — needs artifact”.**

**Panel/jury.** For: aggregating diverse models improves human-preference alignment (arXiv:2404.18796) **[UNSURE]**; ChatEval multi-agent setups report correlation gains (arXiv:2308.07201) **[UNSURE]**; disagreement is a useful adjudication signal. Against: same-family jurors share failure modes; majority vote will confidently ratify a shared p-value miscalculation; cost ×N; no direct evidence juries improve planted-fault recall. **Verdict: use only cross-family panels + deterministic verifiers; report disagreement, not just mean.**

**Debate.** For: Du et al. (arXiv:2305.14325) and Khan et al. (arXiv:2402.06782) report QA accuracy/truthfulness gains. Against: no evidence on paper fault recall; rhetoric/length confound; final judge unchanged. **Verdict: unproven for this target; test critic–proponent specifically for cherry-picking/spin with equal-length, evidence-only rebuttals.**

**Orchestrator / tool-using agent.** For: matches taxonomy routing — statistics worker recomputes, citation worker retrieves, figure worker reads axes, domain worker checks population; deterministic tools and execution benchmarks (arXiv:2409.11363; arXiv:2504.01848) provide existence proofs for specialist pieces; a calculator does not miscompute p from t and df. Against: those benchmarks also show agents reproduce only a minority of whole-paper tasks correctly **[UNSURE exact %]**; extraction/tool-selection errors cascade; AI Scientist reviewer agreement (arXiv:2408.06292) is decision agreement, not fault recall. **Verdict: strongest architecture for A/C faults when artifacts exist, provided tool outputs are logged as evidence, extraction failures are measured separately, and the judge abstains when tools cannot run.**

**Practical ranking from evidence:** deterministic tools > retrieval-grounded decomposed verification > rubric LLM with quoted evidence > panel/debate as variance reduction > single holistic LLM. Panel/debate benefit on *fault recall specifically* is unproven. Recommended routing to be tested: deterministic recomputation → citation entailment with retrieved spans → checklist LLM for spin/overclaim → human adjudicates decision-changing flags.

## 6. A test plan

**Corpus.** Adopt A's larger, powered target (see Contradictions): 120 result sections stratified by decidability — 40 ML papers with code/data, 40 biomedical papers (PMC Open Access) with tables, 40 psychology/social-science papers with codable statistics — including tables/figures as images + extracted text. Record license, version, availability of cited full texts/code/data, and evidence pack per paper (text only / +tables / +cited texts / +data / +code). Start from sections verified clean before planting: two independent experts (statistician + domain reader) plus deterministic checks agree no target fault at labelled spans; adjudicate disagreements or exclude.

**Ground truth — planted faults.** Apply minimal-edit operators, each with a clean twin, span-level, stratified by §4 type and severity:
- swap p across .05; widen/narrow CI to contradict p; alter a table mean and propagate/not propagate; change denominator without updating %; GRIM-impossible mean;
- delete multiplicity correction and highlight smallest p among many tests;
- insert cherry-picked subgroup claim with omitted interaction;
- upgrade causal verb (“associated with” → “reduces”) on observational result; elevate secondary outcome over null primary;
- replace citation with a real, topically similar paper supporting a different population/outcome or the opposite result; replace citation with fabricated DOI/title;
- flip direction described for a figure; wrong scale/unit conversion.

Store per injection: fault type, severity (decision-changing vs cosmetic), exact span, expected verdict, recomputation or source passage proving it, acceptable evidence string. Validate numeric faults with an independent recomputation script; citation faults with two annotators quoting cited abstract/full text. A fault requiring a paywalled full text not supplied is invalid for text-only conditions. Report per-type counts; never hide a weak type inside overall accuracy.

**Controls proving testbed validity.**
1. Clean-control validity: blinded experts confirm clean versions contain no target fault at labelled spans.
2. Injection validity: deterministic diff or source quotation proves fault present and detectable from supplied evidence.
3. Benign/sham edits: paraphrase, journal-style rounding, sentence reordering, formatting, genuinely supporting citation — false-positive rate on shams ≈ rate on untouched clean text.
4. Human ceiling: blinded experts ± tools, same evidence pack; recall/precision per fault type. Discard planted A-faults experts cannot detect above chance — ambiguous, not hard.
5. Style-artifact control: match planted/sham length/fluency; include LLM-paraphrased versions.
6. Memorisation/contamination control: re-randomised numbers with fictional names; prefer recent/obscure/post-cutoff papers for at least one split; renamed variables.
7. Tool-output control: deterministic tools must flag planted A-faults ~100% when parsing succeeds; report parse-failure rate separately from reasoning failure.
8. Judge reliability: freeze model/version/prompt/temperature; randomise claim order; repeat ≥3× (temperature 0 where available); report flip rate. Never let judge = generator model unless that is an explicit self-preference arm (arXiv:2404.13076).

**Ablation arms (paired, same faults):** (0) text-only single LLM; (1) checklist LLM; (2) +tables parsed; (3) +retrieved cited abstracts/full texts; (4) +deterministic statistics/DOI tools; (5) +code/data sandbox; (6) panel/debate variants; (7) hybrid — human adjudicates top flags within fixed budget (e.g. 15 min/paper). This isolates what access buys per fault family and per dollar.

**Metrics.** Primary per fault family and decidability class: precision/recall/F1 (matching requires right span and roughly right reason), recall at fixed false-positive rate on clean+sham, severity-weighted recall (weights pre-registered, e.g. decision-changing 3 vs cosmetic 1), false alarms per 100 claims / per clean paper. Secondary: span localisation (exact + relaxed overlap), evidence-quote validity on human check, calibration (Brier/ECE, abstention rate and accuracy among non-abstentions), rerun/order flip rate, Cohen's κ judge-vs-truth and judge-vs-judge (human IRR as ceiling), cost/latency/human-minutes per correct catch. Cluster-bootstrap CIs by paper; paired McNemar for judge-vs-judge. Power target: ≥80 decision-changing instances per major family gives recall SE ≈0.045 at recall 0.80 before clustering (sqrt(0.8·0.2/80)≈0.045).

**Illustrative pre-registered gates for triage use (proposals, not findings):** decision-error and CI/p recall ≥0.85 with ≤1 false flag per clean paper (median), citation-mismatch recall ≥0.80, evidence-quote validity ≥0.90. Text-only judges are expected to fail C-fault gates — that failure is a finding, not a testbed flaw.

**Deployment rule implied:** auto-flag only tool-verified faults; send rubric-only flags (spin, overclaim, NEI citations) to a human with quoted span + tool output; audit a random sample of judge-approved clean claims to estimate production false-negative rate.

## 7. Open questions where the evidence is thin or conflicting

1. **No direct fault-recall benchmark exists** for full result sections; preference agreement (arXiv:2306.05685), QA fact-checking (arXiv:1803.05355; arXiv:2004.14974), JudgeBench hard pairs (arXiv:2410.12784), and replication execution (arXiv:2409.11363; arXiv:2504.01848) measure different targets.
2. **Do panel/debate/checklist/fine-tuned designs improve fault recall**, or only scores/confidence/correlation on general tasks (arXiv:2305.14325; arXiv:2402.06782; arXiv:2308.07201; arXiv:2404.18796; arXiv:2303.16634; arXiv:2310.08491)? No head-to-head planted-fault trial found.
3. **Text-only ceiling for Class C faults:** cherry-picking, outcome switching, leakage may be undecidable without protocol/data; judges claiming detection may be confabulating — abstention quality is unmeasured.
4. **Does tool access help the LLM**, or shift errors to parsing/tool selection/misreading outputs? Execution benchmarks show agents often fail the underlying task **[UNSURE exact rates]**; component-level attribution (extraction vs reasoning) is missing.
5. **Human ceiling:** planted-error studies and spin/overclaim IRR suggest experts miss many subtle faults; achievable recall/precision against adjudicated truth, and annotator-taste component, are unclear. Exact planted-error rates are **[UNSUPPORTED]** by verified arXiv ids here.
6. **Citation ground truth:** abstract-only vs full-text, preprint vs corrected version, paywalls change labels; NEI vs refutation is unstable; NLI entailment (arXiv:2305.14627) proxies relevance imperfectly.
7. **Correlated judges:** same-family panels may show illusory consensus; cross-family error correlation on numeric faults is unreported.
8. **Calibration/abstention and error asymmetry:** no published calibration for paper-fault judges; whether faults favouring the authors' claim (“spin”) are detected less than neutral transcription errors needs a dedicated favouring-vs-disfavouring arm.
9. **Multiplicity policy:** missing-correction labels depend on the intended error-rate family, often unstated — evaluators need a discipline-specific policy, not a universal rule.
10. **Figures/tables/multimodal faults:** axis truncation, bar-direction flips, table-cell swaps lack benchmarks entirely.
11. **Cost at low prevalence and Goodhart risk:** in clean published work most claims are correct, so false-alarm cost dominates; once a checklist judge is known, authors can optimise surface compliance (hedged verbs, boilerplate corrections) while retaining substantive faults. Marginal value of a generic LLM judge per fault family vs deterministic tools, retrieval, and spot human audit is unmeasured.

---

## Task 2 — Contradictions between A and B

1. **FEVER id.** A used the verified FEVER id; B's benchmark table used a different, wrong id. **Right: A** — the verified list maps the FEVER title to A's id. Consolidated uses A's id.
2. **ALCE id and datasets.** A used a wrong ALCE id and described QA sets generically as Natural Questions/TriviaQA/ELI5-style; B used the verified ALCE id (arXiv:2305.14627) and named ELI5/ASQA/QAMPARI. **Right: B on id** (verified list); B's named dataset list is the specific ALCE list, A's framing tied to the wrong id is treated as unsupported. Exact ALCE performance numbers remain **[UNSURE]** in both.
3. **CORE-Bench id.** A used the verified CORE-Bench id (arXiv:2409.11363); B used a different, wrong id in both its evidence and benchmark tables. **Right: A.**
4. **RE-Bench id.** A used a wrong RE-Bench id; B used the verified RE-Bench id (arXiv:2411.15114). **Right: B.** Both agree on 7 tasks.
5. **Juries id (internal B error, affecting a B-only claim).** B's architecture section cited “Replacing Judges with Juries” with a wrong id; the verified id is arXiv:2404.18796. **Right id: the verified one.** B's qualitative preference-alignment claim is retained only with **[UNSURE]** numbers; neither A nor B provides fault-recall evidence for juries.
6. **Nuijten statistical-reporting prevalence: DOI, corpus, and gross-error rate.** A: DOI beginning 10.3758, 251 articles coded, title period 1985–2013, gross (decision-changing) errors “one in six to one in five”. B: DOI beginning 10.1177, articles 1991–2014 screened, 51.1% with ≥1 inconsistency and 12.9% decision-changing. They agree only that roughly half had ≥1 inconsistency. **Cannot tell from the arXiv-checked list:** neither DOI was arXiv-verified in the prompt and both sides marked key numbers **[UNSURE]**. Consolidated therefore drops both DOIs and all precise prevalence percentages as **[UNSUPPORTED]**.
7. **PaperBench rubric count, grading description, and human score.** A: 8,241 rubric items, LLM-judge grading validated against humans on subsets, best agent ~21%. B: 8,512 leaf requirements, human-expert leaf grading, best agent ~21.0%, humans ~41%. **Cannot tell** which count or grading description is right from the verified list; both agree on 20 papers and ~21% best-agent (still **[UNSURE]** exact). Consolidated uses only “20 papers”, omits the rubric count, and omits B's human ~41% as **[UNSURE]**.
8. **AI Scientist reviewer metric.** A: F1 around 0.65 for accept/reject. B: roughly 70% accuracy/agreement predicting reviewer decisions. **Cannot tell:** different metrics/splits could in principle coexist, and neither value was verified. Consolidated keeps only the qualitative point (decision agreement ≠ fault recall) with exact metric **[UNSURE]**.
9. **CORE-Bench agent success level.** A: minority-to-roughly-half on Level-1 depending on setup. B: only a minority, especially end-to-end. **Cannot tell** the exact upper bound/level definition from the checked list; qualitative agreement (agents fail often) is retained, exact % **[UNSURE]**.
10. **Position-bias attribution and >10% number.** A attributes a >10% bias summary to Wang et al. (arXiv:2305.17926); B attributes position bias to Zheng et al. (arXiv:2306.05685) and gives no Wang percentage. **No contradiction on existence; cannot tell** the exact >10% metric — consolidated retains existence, marks the number **[UNSURE]**.
11. **Debate evidence.** A rests on Du et al. (arXiv:2305.14325) QA gains; B rests on Khan et al. (arXiv:2402.06782) debate-vs-consultancy truthfulness gains. **Compatible, different papers/settings; cannot tell transfer** to paper-fault recall — neither measures it. Consolidated cites both with that caveat.
12. **Panel/jury recommendation emphasis.** A is more sceptical (cross-family only, report disagreement, shared-mistake risk); B lists a pro-jury “For” point from preference alignment (with the wrong id, item 5) while also warning jurors share failure modes. **Resolution:** no contradiction on preference alignment; on fault recall neither side has direct evidence — **cannot tell** if juries help fault recall. Consolidated adopts A's cautious recommendation.
13. **Rubric/fine-tuned evidence base.** A omits G-Eval/Prometheus numbers and rests rubric verdict on PaperBench/ALCE; B cites G-Eval Spearman 0.514 **[UNSURE]** and Prometheus 13B approaching GPT-4 **[UNSURE correlations]** while warning of domain shift. **Omission vs addition, not a logical contradiction; exact numbers cannot be verified here.** Consolidated includes both, marked **[UNSURE]**.
14. **Apparent judge-accuracy tension (>80% vs 60–70%).** A emphasises >80% preference agreement (arXiv:2306.05685); B adds JudgeBench hard pairs at roughly 60–70% **[UNSURE]** (arXiv:2410.12784). **Resolved, not a true contradiction:** different tasks/difficulty (broad preference vs hard verifiable pairs). Exact JudgeBench range remains **[UNSURE]**.
15. **Methods taxonomy: recomputation and fine-tuned judges.** A folds recomputation into deterministic/code execution and omits fine-tuned judges as a separate row; B separates recomputation/reproduction and adds fine-tuned judges. **Taxonomy difference, not an empirical disagreement.** B's separation is clearer for routing Class C faults; consolidated adopts it.
16. **Human-baseline evidence.** A states qualitatively that expert agreement for spin is low-to-medium and arithmetic is missed unless recomputed; B cites planted-error peer-review studies as “roughly 2–3 per manuscript” with **[UNSURE]** citations. **Compatible qualitatively; cannot tell exact counts/means** — no verified arXiv support, so exact numbers are **[UNSUPPORTED]** in consolidated.
17. **Fault-taxonomy scope.** A lists 17 types (including leakage, comparator omission, estimand mismatch, figure inconsistency, irreproducible headline); B lists 12 (including GRIM-impossibility, unsupported precision, unit/scale) with stronger severity emphasis. **Scope/omission difference, not a factual contradiction** (examples are invented in both). Consolidated merges them.
18. **Testbed size and power.** A proposes 120 papers and ≥80 decision-changing instances per major family with SE≈0.045 at recall 0.80. B proposes 60 papers × 3 faults = 180 total faults plus 60 clean + 60 benign (≈30/type if balanced across six types). **A's arithmetic is right:** sqrt(0.8·0.2/80)≈0.045, whereas ~30/type gives SE≈0.073 before clustering. Which size is “sufficient” depends on target precision — **cannot tell universally**; these are proposals, not findings. Consolidated adopts A's per-family minimum.
19. **Gates vs ranking.** A proposes illustrative gates (e.g. recall ≥0.85 for decision errors, ≥0.80 citation mismatch, quote validity ≥0.90); B proposes a qualitative ranking and a deployment rule (auto-flag only tool-verified faults) with no numeric gates. **Complementary proposals, not contradictory findings; cannot tell if A's gates are attainable** — they are retained explicitly as pre-registered proposals to test.
20. **Other coverage differences treated as disagreements in emphasis, not facts:** A alone includes Simmons-style undisclosed-flexibility reasoning for Class C undecidability; B alone includes favouring-vs-disfavouring error asymmetry, multiplicity-family policy, and low-prevalence cost arguments; A alone includes Goodhart/figure-multimodal open questions. **Cannot tell from A/B evidence** — all are untested hypotheses here; consolidated merges them into §7.

## Task 3 — Key claims to check

```json
{"id": "2306.05685", "claim": "GPT-4-as-judge agreement with human preferences on MT-Bench and Chatbot Arena is over 80% on the 80-question MT-Bench, with position, verbosity and self-enhancement biases also reported.", "numbers": ["80", "80%"]}
{"id": "2404.13076", "claim": "GPT-4 evaluators favour their own generations, and self-preference is linked to self-recognition of GPT-4 outputs.", "numbers": ["4"]}
{"id": "2303.16634", "claim": "G-Eval with GPT-4 reports an average Spearman correlation of 0.514 with human judgments on summary evaluation.", "numbers": ["0.514"]}
{"id": "2310.08491", "claim": "The 13B Prometheus fine-tuned judge approaches GPT-4-level correlation with human rubric-based ratings on held-out evaluation data.", "numbers": ["13B"]}
{"id": "2305.14627", "claim": "ALCE evaluates citation support by entailment on 3 QA datasets (ELI5, ASQA and QAMPARI) and finds that generated citations often do not fully entail the associated sentence.", "numbers": ["3"]}
{"id": "2004.14974", "claim": "SciFact pairs 1,409 expert-written scientific claims with PubMed abstracts labelled SUPPORTS, REFUTES or NOT ENOUGH INFO.", "numbers": ["1,409"]}
{"id": "1803.05355", "claim": "FEVER contains 185,445 claims mutated from Wikipedia statements with SUPPORTS, REFUTES or NOT ENOUGH INFO labels against Wikipedia evidence.", "numbers": ["185,445"]}
{"id": "2403.18802", "claim": "SAFE is a search-augmented evaluator for long-form factuality evaluated on the 2,239-question LongFact dataset.", "numbers": ["2,239"]}
{"id": "2409.11363", "claim": "CORE-Bench defines 270 computational reproducibility tasks derived from 90 published papers and requires agents to reproduce reported results from code and data.", "numbers": ["270", "90"]}
{"id": "2504.01848", "claim": "PaperBench covers 20 ML papers and the best evaluated agent achieves a 21.0% replication score under human-authored rubrics.", "numbers": ["20", "21.0%"]}
{"id": "2411.15114", "claim": "RE-Bench evaluates agents on 7 research-engineering tasks scored by automated tests against timed human-expert baselines.", "numbers": ["7"]}
{"id": "2410.12784", "claim": "JudgeBench contains 350 difficult judging pairs with a known correct answer, on which frontier LLM judges perform well below ceiling.", "numbers": ["350"]}
```

## Task 4 — Corrected ids

```json
[
{"meant": "FEVER: a large-scale dataset for Fact Extraction and VERification", "id": "1803.05355"},
{"meant": "Enabling Large Language Models to Generate Text with Citations (ALCE)", "id": "2305.14627"},
{"meant": "CORE-Bench: Fostering the Credibility of Published Research Through a Computational Reproducibility Agent Benchmark", "id": "2409.11363"},
{"meant": "RE-Bench: Evaluating frontier AI R&D capabilities of language model agents against human experts", "id": "2411.15114"},
{"meant": "JudgeBench: A Benchmark for Evaluating LLM-based Judges", "id": "2410.12784"},
{"meant": "ProcessBench: Identifying Process Errors in Mathematical Reasoning", "id": "2412.06559"},
{"meant": "OSWorld: Benchmarking Multimodal Agents for Open-Ended Tasks in Real Computer Environments", "id": "2404.07972"},
{"meant": "WebArena: A Realistic Web Environment for Building Autonomous Agents", "id": "2307.13854"},
{"meant": "ChatEval: Towards Better LLM-based Evaluators through Multi-Agent Debate", "id": "2308.07201"},
{"meant": "Replacing Judges with Juries: Evaluating LLM Generations with a Panel of Diverse Models", "id": "2404.18796"},
{"meant": "CodeReviewer (Automating Code Review Activities by Large-Scale Pre-training)", "id": "2203.09095"}
]
```

All other wrong ids from the checking list are omitted here because I am not sure of the correct arXiv id for the paper meant.