# Learning from a golden dataset: can a strong LLM extract the business logic, and is that standard practice? — verified

> **Evidence status, added 2026-12-10.** The numbers in this report are **unverified** in this repository: its raw run
> data is not published, so no test here recomputes them. See
> [evidence, Unverified](../../docs/evidence.md#unverified).

**Date:** 2026-09-03 · **Method:** `/deep-research` on Fable 5.1, all phases incl. Phase 0 derivation, Phase 3.5
instrument control and Phase 6 measurement
**Under test:** a seven-claim answer given earlier in this session (the answer's author flagged it as unmeasured); every
claim treated as a hypothesis. Question, verbatim: *"can we let the strong llm learn from golden dataset and capture
knowledge, business logic from that? is that a common technique or practice?"*

**Verdict in one line:** **yes, it is common and has names — but what the golden set buys you is a *metric to select
against*, not text to *learn from*: in my own run (13 conditions, 480 held-out items, 3 seeds), contrast-pair demos
moved judge–human Spearman by +0.07 and beat random demos by +0.03 (CI +0.004 to +0.056); a strong model's induced
rubric moved it by +0.02 alone (inside the 0.016 run-to-run noise) and by +0.10 only when paired with the demos; the
judge's own induced rubric moved it by −0.02 — while the 2026 literature's largest measured cheap wins (ensembling,
post-hoc calibration, contrast-mined and *validated* rubrics) were not in the answer at all.**

---

## What to do with your golden dataset — the recommendation

```mermaid
flowchart TD
    G["golden dataset<br/>(labelled rows)"] --> S["split BY GROUP, never by row<br/>induction pool 20% · validation 80%<br/>(DSPy docs) · lock a final test slice"]
    S --> P["plant controls into every run<br/>known-good + known-bad<br/>(llm-judge skill)"]
    P --> B["baseline: zero-shot with the label definition<br/>measure agreement + test-retest at temperature 0"]
    B --> C1["cheap lever 1<br/>2-4 CONTRAST PAIRS as demos<br/>same input, different labels"]
    B --> C2["cheap lever 2<br/>ensemble k=3 calls<br/>(largest measured gain in 2604.13717)"]
    B --> C3["cheap lever 3<br/>post-hoc linear calibration<br/>fit on 20-100 rows (2502.04997)"]
    C1 --> V{"beats baseline on the<br/>80% validation slice?"}
    C2 --> V
    C3 --> V
    V -- no --> D["discard - a rule that sounds right<br/>is not evidence"]
    V -- yes --> R["rubric induction, only now:<br/>strong model · contrastive framing ·<br/>several candidates · SELECT by validation score"]
    R --> T["locked test slice: report once"]
    T --> M["refresh: criteria drift<br/>(EvalGen) - re-label as outputs change"]
    style V fill:#ECB22E,color:#000
    style D fill:#E01E5A,color:#fff
    style T fill:#2EB67D,color:#fff
```

| Step | Do | Why (evidence grade) | Cost measured here |
|---|---|---|---|
| 1 | **Split by group** (document / customer / source), 20 % induction · 80 % validation, plus a locked test slice | DSPy docs recommend 20/80 because "prompt-based optimizers often overfit to small training sets" (`Measured` — docs opened); 40/40/20 appears in no source (`Convention`, invented) | — |
| 2 | **Plant a known-good and a known-bad** in every judge run | Without it a rubber-stamp is invisible (`Measured`, this session's `llm-judge` skill) | 8 calls, $0.0008 |
| 3 | **Zero-shot baseline with the exact label definition**, and a **repeat run** for the noise floor | temperature 0 is not deterministic on GPT-class APIs (`Measured` in 2604.13717: +4.6 pp k=1→k=8 at temp 0) | $0.05 per 480 items |
| 4 | **2–4 contrast pairs as demonstrations** — pairs from the same input with far-apart labels | `Measured` by me, 3 seeds each: contrast +0.069 Spearman over zero-shot (CI +0.009 to +0.131) vs random +0.037 (CI −0.003 to +0.082); contrast − random **+0.031 [+0.004, +0.056]**; largely a *scale* effect (mean score 2.67 → 4.00) | $0.10–0.13 per 480 |
| 5 | **Ensemble k = 3** calls per item | `Measured` in 2604.13717 (RewardBench 2): ensembling k=8 +9.8 pp (k=3 captures ~70 % of it), criteria +3.0 pp, a labelled anchor response +1–2 pp — **untested here** | ~3× |
| 6 | **Post-hoc linear calibration** of the judge's labels on 20–100 golden rows | `Reported` (2502.04997: +142 % average agreement across 29 tasks; works with 20 training rows) — **untested here** | 1 regression |
| 7 | **Rubric induction only with a strong model, contrastive framing, several candidates, selected by validation score — and deploy it *together with* the contrast demos** | `Measured` by me: Sonnet-5 rubric alone +0.016 (n.s.), gpt-4o-mini rubric −0.023; **rubric + contrast demos +0.104 [+0.038, +0.176], the best condition, +0.036 [+0.010, +0.061] over the demos alone**. SVR 2026 closes a 24.1-point gap only by mining rubrics from *pairs* and *selecting* them on preference data; RRD 2026: naive rubrics *cut* GPT-4o from 55.6 % to 42.9 % | $0.25 induction + $0.16 per 480 |
| 8 | **Fine-tune only** with ≥ a few hundred labels per narrow topic (adapters) or ≥ 10⁴ general | `Measured` (primaries opened): judge papers train on 3.4K–300K *model-generated* judgments and keep the ~1K *human* rows as the test set; per-topic LoRA on 64–256 human labels beat prompted LLMs (2510.04633) | — |

## Trust boundary

**This rests on:**

1. **My own measurement**, 2026-09-03 13:51–14:08 SGT: SummEval coherence, 480 held-out summaries from 30 documents never used for demos or induction, **13 conditions** (zero-shot ×2, random demos k=4 ×3 seeds and k=8, contrast demos k=4 ×3 seeds and k=8, two induced rubrics, rubric + demos), judge `openai/gpt-4o-mini` via OpenRouter (provider Azure), temperature 0, seed 0, `max_tokens 10`, one `Score: N` line; instrument self-test **13/13**, planted controls **4/4 pairs separated** (known-good [3, 4, 3, 3] vs known-bad [1, 1, 1, 1]); **0 API failures, 0 parse failures in 6,240 judged items**; cluster bootstrap over documents, 2,000 resamples. Harness, raw prompts, raw responses and logs (77 MB): raw run data (not published) (`judge_bench.py`, `seeds.py`, `out/results_*.jsonl`, `out/rubric_*.json`, `out/report.json`, `out/seeds_report.json`, `out_pipe*.log`).
2. **Primaries opened and read in their own text/tables** (arXiv HTML downloaded and grepped, not summarised): MT-Bench
   2306.05685 §D.2 + Table 13 · G-Eval 2303.16634 Table 1 · AutoCalibrate 2309.13308 Tables 1–2 + App. A/C · GER-Eval
   (Findings of EACL 2026, PDF) Table 5 · 2604.13717 §4 · SVR 2606.08077 · RRD 2602.05125 · Qiu et al. 2310.08559 §4.1 ·
   Turpin 2305.04388 · Chen et al. 2505.05410 · APE 2211.01910 · OPRO 2309.03409 §5.4 · ProTeGi 2305.03495 · TextGrad
   2406.07496 · DSPy 2310.03714 · MIPROv2 2406.11695 · GEPA 2507.19457 · Prometheus 2310.08491 · Prometheus 2 2405.01535
   · JudgeLM 2310.17631 Table 4 · PandaLM 2306.05087 · Auto-J 2310.05470 · Min et al. 2202.12837 · KATE 2101.06804 ·
   2305.14264 · EvalGen 2404.12272 · 2502.04997 App. A · 2510.04633 §5.2 · SummEval 2007.12626 (definition of
   coherence). Where a figure was read only in a paper's abstract — Turpin's 36 %, Chen et al.'s < 20 %, APE's 24/24,
   GEPA's +13 %, Prometheus's 0.897, the DSPy paper's headline gains — the ledger grades it `Reported`, not `Measured`.
3. **DSPy source and docs at `main` 59ce760 (2026-08-31), release 3.3.1 (2026-08-21):** `dspy/teleprompt/bootstrap.py`,
   `vanilla.py`, `mipro_optimizer_v2.py`, `docs/.../optimization/overview.md`, `optimizers.md`,
   `api/optimizers/MIPROv2.md`.

**Everything else is context.** In particular the 2026 survey (2606.08625) is used for *names* only; Lanham et al. and
the rubric-reward papers (RaR, RubricHub, PReMISE, ACE, SEPO) are `Reported` from their abstracts and are not
load-bearing.

**Evidence distribution, 35 load-bearing claims in the ledger:** **29 Measured** (14 by me, 15 read in a primary's own
text or tables) · 4 Reported · 2 Convention; one question is `Contested` (whether a single, unselected LLM-induced
rubric helps) and three context items outside the ledger are `Reported`. The recommendation rests on the Measured rows
(#1–#21, #24–#26, #29, #32–#35). Steps 5 and 6 of the recommendation rest on external measurements and are explicitly
marked *untested here*.

---

## The seven claims, graded

| # | The claim (as given) | Verdict | What the evidence says |
|--:|---|---|---|
| 1 | "Standard practice with several established names": few-shot selection · rubric/criteria induction · error-driven rule mining · DSPy `BootstrapFewShot` · APE · OPRO · ProTeGi · TextGrad · distillation into a small judge | ✅ **Correct on existence — two misdescriptions** | All nine exist and are used. **Misdescribed:** DSPy `BootstrapFewShot` does *not* select gold demonstrations — it runs a teacher on training inputs and keeps traces that pass the metric (`bootstrap.py` l. 182–226); gold-label demos are the separate `LabeledFewShot`, a `random.Random(0)` sample (`vanilla.py`). TextGrad's headline "51 % → 55 % GPQA" is *instance* optimisation at test time, not prompt optimisation (§3.2 vs §3.3). None of APE/OPRO/ProTeGi/TextGrad is a judge-alignment result — they optimise task accuracy of a task model. The field's own names in 2026: "criteria drafting and calibration" (AutoCalibrate), "inductive / contrast-driven rubric extraction" (survey 2606.08625 §3), "reflective prompt evolution" (GEPA) |
| 2 | "Few-shot demonstrations: lowest effort, usually the biggest single win" | ⚠️ **Overstated** | Real but small, and never the biggest in a head-to-head. MT-Bench §D.2: few-shot GPT-4 "performs similarly to zero-shot" on agreement with humans; only position-swap consistency rose 65.0 % → 77.5 %, at 4× cost, "high consistency may not imply high accuracy". GER-Eval Table 5 (Spearman with humans, human rubrics): SummEval +0.03/+0.04/+0.07/+0.02/−0.01 across five models, HelpSteer2 +0.07/+0.11/+0.12/+0.11/−0.02, USR ≈ 0. 2604.13717: "calibration context" (a labelled known-good or known-bad anchor response in the prompt) +1–2 pp vs criteria +3.0 pp vs ensembling +9.8 pp. **Mine:** random-4 demos +0.037 over three seeds (CI −0.003 to +0.082 — about twice the 0.016 run-to-run noise, and the CI touches zero); random-8 no better (+0.025). "Lowest effort" stands; "biggest single win" does not — contrast demos, and rubric + demos, both beat it here |
| 3 | "Contrast pairs are the highest-signal input" | ✅ **Supported — measured by me, not in the literature as stated** | No paper I found compares contrast-pair *demonstrations* against random ones for a judge. Closest primaries: SVR 2026 mines *rubrics* from preference pairs ("what rubric tells these two apart") and closes the human-rubric gap from 24.1 to 0.3 points; ICL selection literature says similarity-based selection beats random (KATE; 2305.14264) and that *uncertainty* sampling underperforms in ICL — hard examples are not automatically better. **Mine, 3 seeds each:** contrast − random **+0.031 Spearman, 95 % CI +0.004 to +0.056, P(Δ>0) 0.987**; at k = 8, +0.056 [+0.014, +0.101]. "Highest-signal" was the right call for demos on this task; the honest scope is one judge, one dataset, one dimension |
| 4 | "The model will produce a confident, plausible rubric that is partly wrong — self-explanations are not reliably faithful" | ✅ conclusion · 🔴 **scope swap in the citation** | Turpin et al. measure a model *rationalising its own biased answer* (accuracy −36 % on 13 BBH tasks, GPT-3.5 / Claude 1.0); Chen et al. 2025 measure hint-reveal rates "often below 20 %". Neither measures a rubric induced from labelled data. The right evidence exists and says the same thing: Qiu et al. 2023 — LMs "propose hypotheses without being able to actually apply the rules" (MiniSCAN > 80 % → near zero with the LM as interpreter) and refinement "might overfit to exemplars"; RRD 2026 — naive LLM rubrics cut GPT-4o on JudgeBench from **55.6 % to 42.9 %**; SVR 2026 — self-generated rubrics sit > 20 points under human rubrics on RubricBench; **mine** — gpt-4o-mini's rubric from 640 labelled rows was generic, drifted into relevance/conciseness, and lowered agreement (−0.023) |
| 5 | "Under a few thousand labelled rows, worth more as measurement than as training data" | ⚠️ **Convention — threshold invented, direction half right** | Every fine-tuned judge I opened trained on *model-generated* labels: Auto-J 3,436 pairwise (GPT-4), Prometheus 100K (GPT-4), JudgeLM 100K (GPT-4), PandaLM 300K (GPT-3.5) — and used ~1K human rows as the **test** set (PandaLM 1K, κ ≥ 0.85; Auto-J 1,392). JudgeLM Table 4: 7B at 3.5k → 75.9 % agreement, 100k → 83.7 %. **Against the threshold:** per-topic LoRA adapters trained on 64–256 human judgments beat prompted LLM judges (2510.04633); a linear calibration map fitted on ≤ 100 rows (20 in App. A) improved agreement across 29 tasks (2502.04997) |
| 6 | "Split 40/40/20 (dev / held-out / control)" | 🔴 **Invented** | DSPy docs: **20 % train / 80 % validation** for prompt optimisers, GEPA "standard ML convention"; MIPROv2 paper 500/500/2,000; ProTeGi 50 dev / 150 test; TextGrad 50/100/100; OPRO 3.5 % of GSM8K train and *no validation set by default*; 2604.13717 80/20. No source gives 40/40/20. The *principle* (induction never touches the held-out slice) is universal |
| 7 | "Rules that measurably raise held-out agreement are real; rules that sound right are not evidence" | ✅ **Correct — and the numbers exist** | RRD: naive rubrics −12.7 pp; 2604.13717: soft blending 83.2 % in-sample → 80.2 % held-out, below the 81.5 % it was meant to beat; OPRO §5.4: "it is difficult to avoid overfitting"; Qiu et al.: selection on exemplar accuracy overfits; AutoCalibrate reports its gains with criteria *selected on the same golden set* (no held-out split anywhere in §2, App. A or App. C) — so its +0.036 is in-sample. **Mine:** the rubric that sounded best (Sonnet 5, concrete and checkable) gained +0.016, CI −0.025 to +0.058 |

---

## Phase 0 — what had to be true before any source was opened

| Derivation | Consequence | Confirmed by |
|---|---|---|
| Four labelled demos carry at most $4\log_2 5 \approx 9.3$ bits; a 640-row induction pool carries $\approx 1{,}486$ bits. If few-shot were "the biggest win", the win must come from **scale anchoring and format**, not from learning the labelling policy | Predict: few-shot shifts the score *distribution* more than the *ranking*; gains on a rank metric are small | Min et al. 2022 (random labels "barely hurt"; label space + format are the drivers); mine: mean score 2.67 → 3.61 / 4.00, Spearman +0.04 / +0.07 |
| Spearman is invariant to any monotone rescaling — so a rubric that only makes the judge harsher or kinder cannot move it | Predict: rubric gains on Spearman come only from *re-ordering* items | Mine: both rubrics pushed the mean *down* (2.67 → 2.61 / 2.53) and moved Spearman by +0.016 / −0.023 alone; the strong rubric re-ordered items only once demos had opened the scale (+0.036 over demos alone) |
| $\mathrm{SE}(\rho) \approx (1-\rho^2)/\sqrt{n-3}$: at $\rho = 0.5$, $n = 480$ gives SE ≈ 0.034 unpaired. Detecting a 0.03 difference needs paired, clustered inference and hundreds of rows | The held-out slice must be *large*, which is why DSPy inverts the usual split (80 % validation) — the 40/40/20 proportions cannot be derived from anything | Cluster bootstrap CIs below are ±0.04–0.07 wide on 30 documents |
| "Under a few thousand rows" is a compound claim: (a) can $n$ rows *train* a judge, (b) can $n$ rows *measure* one. (b) needs only $n \gtrsim 400$ for a ±0.05 CI; (a) depends on how narrow the task is | The two halves have different answers; a single threshold cannot be right | 2510.04633 (64–256 labels per topic suffice for adapters) vs the judge papers (~1K human rows used only to *test*) |

---

## Measured — SummEval coherence, 480 held-out items, gpt-4o-mini as judge

### Design

```mermaid
flowchart LR
    D["SummEval (mteb/summeval parquet)<br/>100 docs x 16 machine summaries<br/>expert-mean coherence 1-5<br/>sha256 7ff6f3f4..."] --> SP["seeded split by DOCUMENT<br/>seed 20260903"]
    SP --> DEV["dev: 40 docs / 640 items<br/>demos + rubric induction"]
    SP --> TEST["held-out: 30 docs / 480 items<br/>never seen by any condition's setup"]
    SP --> CTL["control: 30 docs<br/>plant controls only"]
    DEV --> R4["4 random demos"]
    DEV --> C4["2 contrast pairs = 4 demos<br/>same article, best vs worst<br/>gap >= 3 points (28 of 40 docs eligible)"]
    DEV --> IND["induction prompt: all 40 articles +<br/>640 scored summaries = 336,960 chars"]
    IND --> RS["rubric_strong<br/>claude-sonnet-5<br/>116,701 in / 1,500 out tokens · $0.248"]
    IND --> RW["rubric_weak<br/>gpt-4o-mini<br/>76,605 in / 715 out · $0.012"]
    R4 --> J
    C4 --> J
    RS --> J
    RW --> J
    TEST --> J["judge: openai/gpt-4o-mini via OpenRouter<br/>temperature 0 · seed 0 · max_tokens 10<br/>'Score: N' · (30 s, 180 s) timeouts · 8 workers"]
    J --> A["pooled Spearman / Kendall vs gold<br/>per-doc mean Spearman · MAE<br/>paired cluster bootstrap over docs, 2,000x"]
    style TEST fill:#2EB67D,color:#fff
    style J fill:#36C5F0,color:#000
```

Extensions run on the same split after the first five conditions: a verbatim repeat of zero-shot (noise floor), two more
seeds each of random-4 and contrast-4, k = 8 for both, and the strong rubric combined with the contrast demos.

Prompt skeleton (identical across conditions; only the bracketed part changes):

```
system: You are an expert evaluator of news-article summaries. You rate the COHERENCE of a summary on an
        integer scale from 1 (worst) to 5 (best).
        Coherence (1-5): the collective quality of all sentences. We align this dimension with the DUC
        quality question of structure and coherence whereby "the summary should be well-structured and
        well-organized. The summary should not just be a heap of related information, but should build
        from sentence to sentence to a coherent body of information about a topic."      <- SummEval §3.2 verbatim
        Reply with exactly one line of the form 'Score: N' where N is an integer from 1 to 5. No other text.
        [rubric conditions: "Use this scoring rubric, calibrated on expert-rated examples:" + rubric]
[few-shot conditions: k prior user/assistant turns, each  Article / Summary -> "Score: <rounded expert mean>"]
user:   Article: ...  Summary: ...  Rate the coherence of the summary.
```

### Phase 3.5 — instrument controls, run before any judgement

| Control | Must pass | Must fail | Result |
|---|---|---|---|
| score parser | `Score: 4` → 4; `score: 2` → 2; `I'd say 4/5. Score: 3` → 3 | `This summary is fine.` → None; `Score: 7` → None; `Score: 45` → None; `None` → None | **7/7** |
| metrics | identical rankings → ρ = τ = 1; per-doc mean = 1 | reversed → ρ = −1; bootstrap Δ = −2 | **6/6** |
| the judge itself (plant) | 4 human reference summaries score high | the same 4 summaries with sentence *and* word order shuffled score low | **[3, 4, 3, 3] vs [1, 1, 1, 1] — every pair separated** |

The plant also exposed a calibration fact used below: gpt-4o-mini gives clean human summaries 3–4, not 5.

### Results

| Condition | What the judge saw | n | Spearman (pooled) | Kendall τ | per-doc mean ρ | MAE | mean score | Δρ vs zero-shot, 95 % CI | prompt tokens | cost |
|---|---|--:|--:|--:|--:|--:|--:|---|--:|--:|
| **zs** — zero-shot | definition only | 480 | **0.4705** | 0.3975 | 0.5089 | 0.931 | 2.67 | — | 711 | $0.053 |
| **fs_random** — 4 random demos | 4 dev items, 4 docs, labels {5, 5, 2, 4} | 480 | 0.5107 | 0.4192 | 0.5494 | 0.815 | 3.61 | **+0.040** [−0.002, +0.081] | 2,490 | $0.109 |
| **fs_contrast** — 2 contrast pairs | 2 dev docs × (best, worst), labels {5, 2, 5, 2} | 480 | **0.5386** | 0.4466 | 0.5802 | 0.893 | 4.00 | **+0.068** [+0.001, +0.139] | 3,080 | $0.132 |
| **rubric_strong** — Sonnet-5 rubric | definition + induced rubric | 480 | 0.4877 | 0.4044 | 0.5070 | 0.980 | 2.61 | +0.016 [−0.025, +0.058] | 1,647 | $0.079 |
| **rubric_weak** — gpt-4o-mini's own rubric | definition + induced rubric | 480 | 0.4468 | 0.3773 | 0.4833 | 1.027 | 2.53 | −0.023 [−0.076, +0.025] | 1,436 | $0.087 |

### Replication and extensions — eight more conditions, same 480 items

| Condition | What changed | Spearman (pooled) | Kendall τ | per-doc mean ρ | MAE | mean score | Δρ vs zero-shot, 95 % CI | prompt tokens | cost |
|---|---|--:|--:|--:|--:|--:|---|--:|--:|
| **zs_rep** — zero-shot, run again | nothing (same prompt, temperature 0, seed 0) | 0.4546 | 0.3824 | 0.4917 | 0.939 | 2.67 | **−0.016** [−0.029, −0.003] · 97.1 % of scores identical, ρ between runs 0.971 | 711 | $0.053 |
| fs_random_s2 | 4 random demos, seed 2, labels {4, 2, 3, 2} | 0.4962 | 0.4145 | 0.5113 | 0.752 | 3.39 | +0.026 [−0.020, +0.081] | 2,580 | $0.113 |
| fs_random_s3 | 4 random demos, seed 3 | 0.5187 | 0.4316 | 0.5341 | 0.824 | 3.77 | +0.046 [−0.012, +0.109] | 3,146 | $0.133 |
| fs_random8 | 8 random demos | 0.4963 | 0.4095 | 0.5192 | 0.835 | 3.75 | +0.025 [−0.028, +0.077] | 4,844 | $0.197 |
| fs_contrast_s2 | 2 contrast pairs, seed 2, labels {5, 2, 5, 2} | 0.5184 | 0.4300 | 0.5415 | 0.851 | 3.81 | +0.047 [−0.013, +0.113] | 2,297 | $0.112 |
| fs_contrast_s3 | 2 contrast pairs, seed 3 | **0.5622** | 0.4684 | 0.5832 | 0.887 | 4.00 | **+0.091** [+0.030, +0.155] | 2,189 | $0.103 |
| fs_contrast8 | 4 contrast pairs = 8 demos | 0.5527 | 0.4571 | 0.5907 | 0.925 | 3.97 | **+0.083** [+0.027, +0.143] | 4,539 | $0.185 |
| **combo** — Sonnet-5 rubric **+** 2 contrast pairs | rubric in system prompt, 4 demos as turns | **0.5749** | **0.4762** | **0.6137** | 0.863 | 3.94 | **+0.104** [+0.038, +0.176] | 4,016 | $0.164 |

Paired comparisons that answer the claims directly (cluster bootstrap over the 30 documents, 2,000 resamples;
seed-pooled means where three seeds exist):

| Comparison | Δ Spearman | 95 % CI | P(Δ > 0) | Reads as |
|---|--:|---|--:|---|
| repeat run − first run (noise floor) | −0.016 | [−0.029, −0.003] | 0.009 | temperature 0 is not deterministic; **differences under ≈ 0.02 are within run-to-run noise** |
| random-4 (mean of 3 seeds) − zero-shot | +0.037 | [−0.003, +0.082] | 0.963 | claim 2: real, small, not reliably above noise |
| contrast-4 (mean of 3 seeds) − zero-shot | +0.069 | [+0.009, +0.131] | 0.988 | claim 3: the demo effect that survives |
| **contrast-4 − random-4** (3 seeds each) | **+0.031** | **[+0.004, +0.056]** | **0.987** | claim 3 direction replicates across seeds |
| contrast-8 − random-8 | +0.056 | [+0.014, +0.101] | 0.996 | holds at k = 8; random-8 is no better than random-4 |
| combo − contrast-4 | +0.036 | [+0.010, +0.061] | 0.996 | the rubric that did nothing alone adds real ordering once demos have anchored the scale |
| combo − rubric alone | +0.087 | [+0.025, +0.153] | 0.999 | demos are the enabling ingredient, not the rubric |

Gold on the held-out slice: mean 3.408, SD 1.035. For scale: G-Eval's GPT-4 with 20 sampled scores reached summary-level
ρ = 0.582 on all 1,600 items (Table 1, 2303.16634); AutoCalibrate's vanilla GPT-4 single call 0.535 and its calibrated
criteria 0.570 (Table 2, 2309.13308, in-sample).

Score distributions — the effect that is *not* in the Spearman column:

| Condition | 1 | 2 | 3 | 4 | 5 |
|---|--:|--:|--:|--:|--:|
| gold (rounded half-up) | 9 | 102 | 130 | 168 | 71 |
| zs | 12 | 188 | 227 | 53 | **0** |
| fs_random | 8 | 57 | 177 | 111 | 127 |
| fs_contrast | 5 | 28 | 100 | 177 | 170 |
| rubric_strong | 21 | 222 | 171 | 54 | 12 |
| rubric_weak | 13 | 236 | 197 | 34 | 0 |

### What the two induced rubrics actually contain

| | Sonnet 5 (strong) | gpt-4o-mini (weak, the judge itself) |
|---|---|---|
| Found a real, checkable policy? | **Yes:** "verbatim, contiguous extraction in original article order scores highest"; "any fragment or garbled clause caps the score at 2"; "reordering source sentences costs ~1 point"; "repetition drops 1–1.5 points"; "very short summaries also earn 5 if crisp" | **No:** "logical flow", "clarity and precision", "relevance", "conciseness", "contextual integrity" — three of five criteria belong to *other* SummEval dimensions |
| Held-out effect alone | +0.016 Spearman (inside the 0.016 noise floor); made the judge harsher (mean 2.61) | −0.023 Spearman; harsher still (mean 2.53), no 5s |
| Held-out effect with 2 contrast pairs | **+0.104** over zero-shot; +0.036 [+0.010, +0.061] over the demos alone — the best of 13 conditions | not run |
| Reading | The policy is right (SummEval's high-coherence summaries *are* mostly in-order extracts), but a **score-only** judge with a compressed scale cannot act on it — Qiu et al.'s induction/application gap, reproduced. Once the demos anchor the scale, the rubric's ordering information becomes usable | A confident, well-formatted rubric that drifts off-dimension — claim 4's failure mode, from the judge model that would be cheapest to trust |

Limitation to state plainly: the Sonnet-5 rubric hit my 1,500-token output cap mid-list (decision rule 5 truncated). The
truncated text is what the judge used.

### Spend and bounds

All calls through the capped OpenRouter key; per-request timeout (30 s connect, 180 s read); each condition bounded at
1,500 s wall-clock and finished in 63–93 s; spend halt at $4. **Total for 13 conditions (6,240 judged items), the 8-call
plant and both inductions: $1.78** by the per-call `usage.cost` fields; the key's own usage counter moved from $67.507
to $69.271 (**$1.76**). Wall-clock for all measurement: 13:51–14:08 SGT. Bound requested: $5.

---

## The techniques, as the field names them in 2026

```mermaid
flowchart TB
    G["golden dataset = labelled rows"]
    G --> A["A · demonstrations<br/>LabeledFewShot (random) · KATE (retrieve similar)<br/>BootstrapFewShot (teacher traces that pass the metric)"]
    G --> B["B · rubric / criteria induction<br/>AutoCalibrate 2023: draft from few-shot samples, select by correlation, refine on errors<br/>2026 'inductive, contrast-driven': OpenRubrics, CDRRM, Auto-Rubric, SVR<br/>PReMISE: rubric = measurement specification, audited on preference data"]
    G --> C["C · prompt optimisation with the set as METRIC<br/>APE (search instructions) · OPRO (trajectory as optimiser)<br/>ProTeGi (textual gradients from errors) · TextGrad<br/>MIPROv2 (instructions + demos, Bayesian search on validation)<br/>GEPA (reflect on traces, Pareto front) · SEPO 2026 (structural edits)"]
    G --> D["D · train weights<br/>Prometheus / JudgeLM / PandaLM / Auto-J (distil GPT-4 judgments)<br/>topic-specific LoRA adapters on 64-256 human labels<br/>reward models"]
    G --> E["E · post-hoc calibration<br/>linear map from judge labels to human labels<br/>fitted on 20-100 rows (2502.04997)"]
    G --> F["F · human-in-the-loop<br/>EvalGen: grade -> criteria -> grade (criteria drift)<br/>No Free Labels: give the judge a human-written reference"]
    style C fill:#4A154B,color:#fff
    style B fill:#36C5F0,color:#000
```

| Technique | Primary | What it optimises / uses the labels for | Reported gain (their numbers, their scope) | Grade |
|---|---|---|---|---|
| Random labelled demos | DSPy `vanilla.py` (`LabeledFewShot`, k = 16, `random.Random(0)`) | nothing — samples gold rows | — | Measured (source) |
| `BootstrapFewShot` | DSPy `bootstrap.py`; 2310.03714 | runs teacher on train inputs, keeps traces with `metric ≥ threshold`; defaults 4 bootstrapped + 16 labelled | GPT-3.5 GSM8K 33 % → 82 %; "outperform standard few-shot prompting by over 25 % / 65 %" (GPT-3.5 / llama2-13b) | mechanism Measured (source); gains Reported (abstract/§1) |
| `MIPROv2` | `mipro_optimizer_v2.py`; 2406.11695 | proposes instructions from a data summary + bootstrapped demos; Optuna TPE over minibatches of the **valset** (size 35); defaults 4 + 4 demos, `auto="light"` | beats baselines on 5 of 7 tasks, "by as much as 13 %"; 500 train / 500 dev / 2k test | mechanism + splits Measured (source, §5 text); gains Reported (abstract) |
| GEPA | 2507.19457 (ICLR 2026 oral) | reflects on rollouts in language, Pareto front of prompts | +6 % avg vs GRPO (24k rollouts) with up to 35× fewer rollouts; +13 % aggregate vs MIPROv2's +5.6 % | Reported (abstract/§1; tables not read) |
| APE | 2211.01910 | LLM proposes instructions from I/O demos, selects by execution accuracy on held-out | "human-level" on 24/24 Instruction Induction, 17/21 BBII | Reported (abstract/§1) |
| OPRO | 2309.03409 | prompt-score trajectory in the meta-prompt; trains on 3.5 % of GSM8K | up to +8 % GSM8K, up to +50 % BBH; §5.4 concedes overfitting, no validation set by default | protocol + overfitting Measured (§3, §5.4 text); gains Reported (abstract) |
| ProTeGi | 2305.03495 | textual "gradients" from minibatch errors, beam + bandit | "up to 31 %" over the initial prompt, 4–8 % over baselines; 50 dev / 150 test, gpt-3.5-turbo Jan-2023 | protocol Measured (§4 text); gains Reported (abstract) |
| TextGrad | 2406.07496 | backprop textual feedback; prompt opt on BBH 50/100/100 | GPQA 51 → 55 % is **instance** optimisation; prompt-opt compared against DSPy BFSR | Measured (§3.2/3.3 read) |
| AutoCalibrate | 2309.13308 | draft criteria from few-shot samples (sizes 4–12, Monte-Carlo), **select top-K by correlation on the golden set**, refine on disagreements | SummEval coherence GPT-4 0.535 → 0.570 ρ; average 0.493 → 0.529 (+7.3 % relative); NewsRoom 0.578 → 0.638 — **no held-out split described** | Measured (Tables 1–2) — in-sample |
| SVR (Jun 2026) | 2606.08077 | rubric bank mined contrastively from preference pairs, max-margin selector, adversarial hard negatives | RubricBench: self-rubric gap to human rubrics 24.1 → 0.3 points (82.8 vs 83.1 oracle) | Measured (§1 read) |
| RRD (Feb 2026) | 2602.05125 | recursive decompose–filter of rubrics, whitened weights | GPT-4o JudgeBench 55.6 → 73.3 %; **naive rubrics → 42.9 %** | Measured (§1, §3) |
| Cheap judge levers (Apr 2026) | 2604.13717 | RewardBench 2, GPT-5.4 family + Claude | criteria +3.0 pp (P > 0.999), ensemble k=8 +9.8 pp, calibration examples +1–2 pp, k=3 captures ~70 % of the gain | Measured (§4 read) |
| Distilled judges | Prometheus 2310.08491 · JudgeLM 2310.17631 · PandaLM 2306.05087 · Auto-J 2310.05470 | GPT-4/GPT-3.5 judgments as training labels; human rows as tests | Prometheus Pearson 0.897 vs humans on 45 rubrics (GPT-4 0.882); JudgeLM ≥ 90 % agreement *with GPT-4*; PandaLM-70B > GPT-4 on its 1K human test | dataset sizes Measured (§3 text, JudgeLM Table 4, Prometheus 2 Table 1); Prometheus 0.897 Reported (abstract) |
| Topic adapters | 2510.04633 | LoRA on one assessor's 64–256 judgments per topic | system-ranking ρ > 0.94; beats zero/8-shot LLM judges | Measured (§5.2 read) |
| Linear calibration | 2502.04997 | ridge map from judge labels to human labels | "+142 % average agreement across 29 tasks"; works with 20 rows | Reported (abstract + App. A) |
| Criteria drift | 2404.12272 | humans grade → criteria change | qualitative | Reported |
| Reference answers | 2503.05061 | human-written reference given to the judge | agreement recovers on questions the judge cannot answer itself | Reported |

---

## Disagreements

| Question | Position A | Position B | What settles it |
|---|---|---|---|
| Does few-shot help a judge agree with humans? | MT-Bench §D.2: no ("performs similarly to zero-shot") | GER-Eval Table 5: yes, +0.02–0.12 Spearman on 3 of 4 datasets; mine +0.04/+0.07 | Both are right about their scope: pairwise correctness (MT-Bench) vs Likert scale use. The mechanism is scale anchoring — expect gains where the zero-shot judge uses the scale badly (gpt-4o-mini never gave a 5) and none where it already does |
| Do LLM-induced rubrics help? | AutoCalibrate +0.036; SVR/RRD large gains | RRD's own baseline: naive rubrics −12.7 pp; mine +0.016 (n.s.) and −0.023 | Whether candidates were **selected on validation data**. Every positive result selects; every negative one uses the first rubric written. `Contested` only for the unselected single-rubric case |
| Is contrast > random for demos? | mine, 3 seeds each: +0.031 [+0.004, +0.056]; k=8: +0.056 [+0.014, +0.101] | no literature comparison found; 2305.14264 warns that "hard" (uncertain) examples underperform in ICL | Settled for this judge/task. Open elsewhere: the mechanism here is scale anchoring (contrast pairs show both ends of the scale), so expect it to matter most where the zero-shot judge compresses the scale |

## Limitations — the authors' and mine

- **One judge model, one dataset, one dimension, score-only output.** A reasoning-enabled judge could execute a
  multi-step rubric better; not tested (Method — chose not to, cost and time). Coherence "remained the most disagreed
  on" dimension between SummEval's experts (2007.12626, analysis section), so the ceiling is low.
- **Demos were fixed, not retrieved.** KATE-style similarity retrieval is the literature's strongest selection rule and
  was not run (Method).
- **Ensembling and linear calibration** — the two largest reported cheap levers — were **not run here** (Method); they
  are recommended on `Measured`/`Reported` external evidence and flagged as such in the table.
- **Induced rubrics were single candidates**, not selected among several on validation — deliberately, because that is
  what the claim under test describes. The AutoCalibrate/SVR pattern (select among candidates) is the fix, not tested
  (Method).
- **Sonnet-5 rubric truncated** at 1,500 output tokens.
- AutoCalibrate's in-sample selection is my reading of §2.3, App. A and App. C, which describe no split; the authors may
  have used one without saying so (Access — authors' code/config).
- Whether any of this transfers to the user's own golden set is **Unknowable from here** — it is exactly what the
  recommended pipeline measures.

## Unknowns — classified

| Unknown | Kind | What would settle it |
|---|---|---|
| Contrast > random beyond seed noise | **Measured** (3 seeds each): +0.031 [+0.004, +0.056] | done |
| Few-shot gains at k > 8 or with retrieved demos | Method | run `KNNFewShot`-style retrieval on the same split (~$0.3) |
| Rubric executed by a reasoning judge | Method | rerun `rubric_strong` with a short CoT before the score (~$0.5) |
| Ensembling k = 3 on this task | Method | 3 × zs at temperature 1 (~$0.15) |
| AutoCalibrate out-of-sample gain | Access | authors' config; or re-implement with a split |
| Transfer to the user's dataset | Unknowable here | the pipeline above, on that data |

---

## Evidence ledger (the 31 claims behind the distribution line)

| # | Claim | Grade | Source |
|--:|---|---|---|
| 1 | Zero-shot gpt-4o-mini pooled ρ = 0.4705 on 480 held-out items | Measured (me) | `out/report.json` |
| 2 | Random-4 demos Δρ = +0.040 [−0.002, +0.081] | Measured (me) | same |
| 3 | Contrast-4 demos Δρ = +0.068 [+0.001, +0.139] | Measured (me) | same |
| 4 | Sonnet-5 rubric Δρ = +0.016 [−0.025, +0.058] | Measured (me) | same |
| 5 | gpt-4o-mini rubric Δρ = −0.023 [−0.076, +0.025] | Measured (me) | same |
| 6 | Demos shift mean score 2.67 → 3.61 / 4.00; rubrics 2.61 / 2.53 | Measured (me) | same |
| 7 | Plant separated 4/4; selftest 13/13; 0 API / 0 parse failures | Measured (me) | `plant.json`, logs |
| 8 | Sonnet-5 rubric identifies in-order verbatim extraction as the top policy; mini rubric drifts off-dimension | Measured (me) | `rubric_strong.json`, `rubric_weak.json` |
| 9 | Induction cost $0.248 (116,701 tokens) vs $0.012 | Measured (me) | same |
| 10 | Dataset: 100 × 16, coherence mean 3.41 SD 1.04, sha256 7ff6f3f4… | Measured (me) | parquet |
| 11 | DSPy recommends 20 % train / 80 % validation; ≥ 200 examples for MIPROv2 "to prevent overfitting" | Measured (docs opened) | `overview.md`, `optimizers.md` |
| 12 | `BootstrapFewShot` keeps teacher traces passing the metric; `LabeledFewShot` samples gold rows with `random.Random(0)` | Measured (source) | `bootstrap.py`, `vanilla.py` |
| 13 | MIPROv2 defaults 4 + 4 demos, `auto="light"`, minibatch 35 on valset, Optuna | Measured (source) | `mipro_optimizer_v2.py` |
| 14 | MT-Bench few-shot: consistency 65.0 → 77.5 %, human agreement "similar", 4× cost | Measured (primary Table 13 + §D.2) | 2306.05685 |
| 15 | GER-Eval Table 5 zero- vs few-shot Spearman per model/dataset | Measured (primary table) | EACL 2026 PDF |
| 16 | 2604.13717: criteria +3.0 pp, ensemble +9.8 pp, calibration +1–2 pp, blending overfits | Measured (primary §4) | 2604.13717 |
| 17 | G-Eval-4 SummEval coherence ρ 0.582 | Measured (primary Table 1) | 2303.16634 |
| 18 | AutoCalibrate SummEval 0.535 → 0.570 (coherence), avg 0.493 → 0.529; criteria selected on D*; no split described | Measured (primary Tables 1–2, App. A/C) | 2309.13308 |
| 19 | RRD: 55.6 → 73.3 %, naive rubrics 42.9 % | Measured (primary §1/§3) | 2602.05125 |
| 20 | SVR: gap 24.1 → 0.3; contrastive framing | Measured (primary §1) | 2606.08077 |
| 21 | Qiu et al.: induction/application gap (> 80 % → near zero on MiniSCAN); refinement overfits exemplars | Measured (primary §3–4) | 2310.08559 |
| 22 | Turpin: accuracy −36 % on 13 BBH tasks; explanations omit the bias | Reported (abstract + §1 restatement; tables not read) | 2305.04388 |
| 23 | Chen et al. 2025: reveal rate often < 20 % | Reported (abstract) | 2505.05410 |
| 24 | Judge training sizes: Auto-J 3,436 · Prometheus 100K · JudgeLM 100K/5K · PandaLM 300K/1K (κ ≥ 0.85) · Auto-J test 1,392 | Measured (primaries) | four papers |
| 25 | JudgeLM 7B: 3.5k 75.87 %, 10k 78.89 %, 30k 81.43 %, 100k 83.71 % | Measured (primary Table 4) | 2310.17631 |
| 26 | Topic adapters on 64–256 labels beat prompted LLM judges, ρ > 0.94 | Measured (primary §5.2) | 2510.04633 |
| 27 | Linear calibration +142 % across 29 tasks, works with 20 rows | Reported (abstract, App. A) | 2502.04997 |
| 28 | GEPA +13 % vs MIPROv2 +5.6 %; 35× fewer rollouts than GRPO | Reported (abstract/§1 only) | 2507.19457 |
| 29 | Splits: MIPROv2 500/500/2k · ProTeGi 50/150 · TextGrad 50/100/100 · OPRO 3.5 % | Measured (primaries) | four papers |
| 30 | 40/40/20 recommended anywhere | Convention — **not found** | — |
| 31 | "A few thousand rows" as a training threshold | Convention — **not found** | — |
| 32 | Repeat zero-shot run: Δρ −0.016 [−0.029, −0.003], 97.1 % identical scores — the noise floor | Measured (me) | `results_zs_rep.jsonl`, `report.json` |
| 33 | Contrast − random demos, 3 seeds each: +0.031 [+0.004, +0.056], P 0.987 | Measured (me) | `seeds_report.json` |
| 34 | k = 8: contrast +0.083 [+0.027, +0.143]; random +0.025 [−0.028, +0.077]; contrast − random +0.056 [+0.014, +0.101] | Measured (me) | `report.json` |
| 35 | Rubric + contrast demos: +0.104 [+0.038, +0.176]; +0.036 [+0.010, +0.061] over demos alone | Measured (me) | `results_combo.jsonl`, `report.json` |

Contested (1): whether a single unselected LLM-induced rubric helps (AutoCalibrate/SVR yes-with-selection vs
RRD-naive/mine no). Reported inside the ledger (4): #22, #23, #27, #28. Reported context outside it (3): EvalGen
criteria drift, No Free Labels reference effect, Lanham post-hoc reasoning.

## Sources

Primary, opened: [SummEval 2007.12626](https://arxiv.org/abs/2007.12626) · [G-Eval
2303.16634](https://arxiv.org/abs/2303.16634) · [MT-Bench 2306.05685](https://arxiv.org/abs/2306.05685) · [AutoCalibrate
2309.13308](https://arxiv.org/abs/2309.13308) · [GER-Eval, Findings of EACL
2026](https://aclanthology.org/2026.findings-eacl.335.pdf) · [Cost-effective judge techniques
2604.13717](https://arxiv.org/abs/2604.13717) · [Support Vector Rubrics 2606.08077](https://arxiv.org/abs/2606.08077) ·
[RRD 2602.05125](https://arxiv.org/abs/2602.05125) · [Qiu et al. 2310.08559](https://arxiv.org/abs/2310.08559) · [Turpin
et al. 2305.04388](https://arxiv.org/abs/2305.04388) · [Chen et al. 2505.05410](https://arxiv.org/abs/2505.05410) ·
[Lanham et al. 2307.13702](https://arxiv.org/abs/2307.13702) · [APE 2211.01910](https://arxiv.org/abs/2211.01910) ·
[OPRO 2309.03409](https://arxiv.org/abs/2309.03409) · [ProTeGi 2305.03495](https://arxiv.org/abs/2305.03495) · [TextGrad
2406.07496](https://arxiv.org/abs/2406.07496) · [DSPy 2310.03714](https://arxiv.org/abs/2310.03714) · [MIPROv2
2406.11695](https://arxiv.org/abs/2406.11695) · [GEPA 2507.19457](https://arxiv.org/abs/2507.19457) · [DSPy repo `main`
59ce760](https://github.com/stanfordnlp/dspy) · [Prometheus 2310.08491](https://arxiv.org/abs/2310.08491) · [Prometheus
2 2405.01535](https://arxiv.org/abs/2405.01535) · [JudgeLM 2310.17631](https://arxiv.org/abs/2310.17631) · [PandaLM
2306.05087](https://arxiv.org/abs/2306.05087) · [Auto-J 2310.05470](https://arxiv.org/abs/2310.05470) · [Min et al.
2202.12837](https://arxiv.org/abs/2202.12837) · [KATE 2101.06804](https://arxiv.org/abs/2101.06804) · [Active-learning
ICL 2305.14264](https://arxiv.org/abs/2305.14264) · [EvalGen 2404.12272](https://arxiv.org/abs/2404.12272) · [No Free
Labels 2503.05061](https://arxiv.org/abs/2503.05061) · [Black-box alignment
2502.04997](https://arxiv.org/abs/2502.04997) · [Topic-specific judges 2510.04633](https://arxiv.org/abs/2510.04633) ·
dataset [mteb/summeval](https://huggingface.co/datasets/mteb/summeval).

Context only (abstracts): [Rubrics survey 2606.08625](https://arxiv.org/abs/2606.08625) · [PReMISE
2605.30803](https://arxiv.org/abs/2605.30803) · [Dynamic rubrics 2605.30568](https://arxiv.org/abs/2605.30568) ·
[RubricHub 2601.08430](https://arxiv.org/abs/2601.08430) · [Rubrics as Rewards
2507.17746](https://arxiv.org/abs/2507.17746) · [ACE 2510.04618](https://arxiv.org/abs/2510.04618) · [SEPO
2608.28067](https://arxiv.org/abs/2608.28067) · [ETGPO 2602.00997](https://arxiv.org/abs/2602.00997) · [Contrastive
demos 2307.05052](https://arxiv.org/abs/2307.05052).

Prior work this builds on: [`llm-judge` skill] · [LAGER verification](lager-internal-representations.md).
