# LAGER — reading the judge's hidden layers: the paper, its code and its data, verified

> **Evidence status, added 2026-12-10.** The numbers in this report are **unverified** in this repository: its raw run
> data is not published, so no test here recomputes them. See
> [evidence, Unverified](../../docs/evidence.md#unverified).

**Date:** 2026-09-03 · **Method:** `/deep-research` on Fable 5.1, all phases incl. Phase 0 derivation and Phase 3.5
instrument control
**Under test:** a five-bullet summary of *Beyond the Surface: Enhancing LLM-as-a-Judge Alignment with Human via Internal
Representations* (Lai et al., NeurIPS 2025, [arXiv 2508.03550v3](https://arxiv.org/html/2508.03550v3)) — every bullet
treated as a claim, plus the paper itself.

**Verdict in one line:** **the mechanism is real — I reproduced it from the authors' own released logits — but it needs
the model's hidden states at every layer, so it cannot run through any API we use; and it measures agreement with human
Likert ratings, not correctness, so "more reliable verifiers" is a scope swap.**

---

## Trust boundary

**This rests on:**

1. **The paper itself**, opened and read end to end — HTML v1, v2, v3 ([abs](https://arxiv.org/abs/2508.03550)), diffed.
   v2 and v3 are byte-identical HTML (437,779 B).
2. **The official code**, [`github.com/sustech-nlp/LAGER`](https://github.com/sustech-nlp/LAGER) at commit `6af57c8`
   (2025-08-19) — read, **not executed**.
3. **My own computation on the authors' released per-layer logits** for `Meta-Llama-3.1-8B-Instruct` (git-LFS objects, **8 of 8 sha256-verified** against the pointers): Flask n = 1,998, HelpSteer n = 1,990, BiGGen n = 2,751. Scripts and logs: raw run data (not published) (`lager_measure.py`, `lager_measure2.py`, `lager_measure3.py` + `.log`). Plain numpy/scipy/torch-autograd; no repo code ran.
4. **transformers v4.49.0 source** (`modeling_llama.py` lines 574–615) for what `output_hidden_states` actually returns.
5. **API references opened today:** [Anthropic Messages API](https://platform.claude.com/docs/en/api/messages) (19
   top-level parameters, **no `logprobs`**), [OpenAI OpenAPI spec](https://github.com/openai/openai-openapi)
   (`top_logprobs` 0–20), [OpenRouter parameters](https://openrouter.ai/docs/api_reference/parameters) (`logprobs`,
   `top_logprobs` 0–20).
6. **Our own judge run**, measured 2026-09-02: [`llm-judge` skill], ladder doc, `LEDGER.md`.
7. **Opened for the addendum (2026-09-03, later the same day):** MT-Bench judge prompts from the FastChat repo
   ([`judge_prompts.jsonl`](https://raw.githubusercontent.com/lm-sys/FastChat/main/fastchat/llm_judge/data/judge_prompts.jsonl)),
   [G-Eval §2](https://arxiv.org/html/2303.16634), [LoRA abstract](https://arxiv.org/abs/2106.09685), and our own
   SummEval run ([doc 10](rubric-induction.md) + `report.json`); new measurement on the same released logits:
   `lager_measure4.py`, `lager_measure5.log`.

**Everything else is context.** In particular: Table 1 rows for the **other five backbones** and **every "reasoning"
row** are `Reported` — only LLaMA-3.1-8B *direct* logits were released, so I could not recompute them. OpenReview
reviews could not be read (bot challenge).

**Evidence distribution, 34 load-bearing claims (25 original + 9 from the addendum):** **30 Measured** (9 of them
computed by me on the authors' data or our own run logs) · 1 Reported · 1 Contested · 2 Unknown. The recommendation
below rests on the Measured rows (#3, #5, #7, #13, #20 in the ledger at the end).

---

## The five bullets, graded

| # | The bullet (paraphrased) | Verdict | What the evidence says |
|--:|---|---|---|
| 1 | Standard LLM-as-a-judge uses only the final-layer token | ✅ **Correct** | By construction: Eq. 3–5 — one argmax over the score tokens at the last layer |
| 2 | Middle-to-upper layers are **more aligned with human judgments than the final layer** | ✅ **Correct — and measured by me** | LLaMA-3.1-8B: **13–14 of 32** non-final entries beat the final layer on **3 of 3** benchmarks; best single layer +0.040 / +0.091 / +0.067 Spearman (entries 19, 22, 22). Caveat: under the *argmax* readout the gain is +0.010 / +0.065 / +0.001 — it is the *expected-score* readout that exposes it. Other backbones: figures only (`Reported`) |
| 3 | LAGER is **post-hoc, plug-and-play** | ⚠️ **Overstated** | Plug-and-play *only* on open weights you run yourself with `output_hidden_states=True`. The authors say so themselves (§3.4, Limitation). The recommended variant is additionally **fit on 1,000 human-labelled rows** |
| 4 | Aggregates cross-layer logits → fine-grained score distribution, **backbone completely frozen** | ✅ Backbone frozen · ⚠️ **incomplete** | Backbone weights untouched ✓. But the recommended `w. tuning` variant trains **34 scalars (33 layer weights + α, i.e. L+2)** on labelled data; and the "uniform" untuned variant is not uniform in effect — the final layer alone carries **48.5 %** of the summed logit mass |
| 5 | "Directly addresses the human-alignment gap in automated **verification**" | 🔴 **Scope swap** | The benchmarks are Likert ratings of helpfulness/quality (Flask, HelpSteer, BiGGen). Correctness against a ground-truth verifier is **never measured** anywhere in the paper |
| 6 | "**Significantly** more reliable verifiers without prompt engineering, reasoning loops or costly fine-tuning" | 🔴 **Overstated on three counts** | *Significantly* = **+0.010 to +0.075** Spearman per backbone (median **+0.042**); the paper's "p < 1e-5" tests ρ ≠ 0, not the improvement. *Verifiers* = scope swap (row 5). *No fine-tuning* = qualified: 1k labels, 1 epoch. The "no reasoning loop" half is correct — reasoning-first actually **hurts** LAGER in 14 of 18 cells |

---

## What LAGER actually does — the tensor view

```mermaid
flowchart LR
    P["prompt<br/>task + instruction + response + rubric<br/>ends with 'Score:'"] --> F["ONE forward pass<br/>model.generate(output_hidden_states=True,<br/>max_new_tokens=10, greedy)"]
    F --> H["hidden states at the score position<br/>33 tensors x [4096]<br/>entry 0 = embeddings<br/>entries 1..31 = UN-normed residual after layer i<br/>entry 32 = RMSNorm(final)"]
    H --> U["model.lm_head on every entry<br/>33 x [128,256] logits<br/>keep tokens '1'..'5' -> Z [33 x 5]"]
    U --> W["weighted sum over entries<br/>w = 1/33 untuned, or softmax(learned)<br/>-> z [5]"]
    W --> S["softmax over the 5 scores -> p"]
    S --> E["expected value sum k*p_k<br/>-> continuous score in [1, 5]"]
    style F fill:#36C5F0,color:#000
    style E fill:#2EB67D,color:#fff
```

**The formula, verbatim (paper §3.2, equation numbers as printed):**

$$\hat{\mathbf z}_l = \mathbf h^{(l)}_n \mathbf W_{\text{unembd}} \quad (8) \qquad
\hat{\mathbf z}_{[\mathcal M]} = \sum_{i=0}^{L} w_i\,[\mathbf h^{(i)}_n \mathbf W_{\text{unembd}}]_{\mathcal M} \quad
(10)$$

$$P(s) = \frac{\exp(\hat{\mathbf z}[s])}{\sum_{s' \in \mathbb S}\exp(\hat{\mathbf z}[s'])},\; s \in \mathbb S \quad (11)
\qquad
s^* = \sum_{s \in \mathbb S} s \cdot P(s) \quad (12)$$

with $\mathbb S = \{1,\dots,5\}$, $\mathcal M = \{\text{Tokenize}(s)\}$ (single tokens), $w_l = 1/(L+1)$ untuned, or
$L+1$ learned weights (§3.3, Eq. 13: $\mathcal L = \alpha\,\mathcal L_{CE} + (1-\alpha)\,\mathcal L_{MAE}$ — the printed
formula and the code are both **squared** error).

| Three readouts, same forward pass | Where the number comes from | What you need |
|---|---|---|
| **VScore** (vanilla) | argmax over the 5 score tokens, final layer | any API — the generated token |
| **E-Score** (G-Eval, 2023) | softmax over the 5 score-token logits, final layer, expected value | **logprobs** at the score position |
| **LAGER** | same, but logits summed across all 33 layer entries first | **hidden states of every layer** → open weights on your hardware |

### Cost — measured from the code, derived from the config

| Item | Value | Basis |
|---|---|---|
| Forward passes | **1** (`utils.py:137-146`, a single `generate` call) | code |
| Extra compute per sample | 33 × `lm_head` matvecs on one 4,096-vector = **17.3 GMAC** (full vocab, as coded); **0.68 MMAC** if you slice the 5 rows first | `hidden_size 4096`, `vocab 128256`, 32 layers |
| … relative to a 1,000-token prefill on 8 B params | **≈ 0.2 %** | derived |
| Extra memory | HF keeps all 33 hidden states for every prefill position: batch 4 × 2,048 tokens × 33 × 4,096 × bf16 = **2.2 GB** | derived from the call as coded |
| Latency numbers in the paper | **none** — the word "overhead" does not occur; "fewer generation tokens" refers to direct (≤ 10 tokens) vs reasoning (256) | grep of v3 |

---

## Claim-by-claim (the eight questions asked)

| # | Question | Finding | Grade |
|--:|---|---|---|
| 1 | Authorship, title, venue, version | Exact title. **7 authors**: Peng Lai, Jianjie Zheng, Sijie Cheng, Yun Chen, Peng Li, Yang Liu, Guanhua Chen (corr.) — SUSTech / Tsinghua / SUFE. **NeurIPS 2025** (poster [119399](https://neurips.cc/virtual/2025/poster/119399); [proceedings PDF](https://proceedings.neurips.cc/paper_files/paper/2025/file/8629b0fff229b8a27efb1422e990605f-Paper-Conference.pdf) HTTP 200, 941,452 B). v1 **2025-08-05**, v2 **2025-10-15**, v3 **2025-10-16**; v2 ≡ v3. The phrase *"post-hoc, plug-and-play … ensuring no impact on the inference process"* entered at v2 — v1 said *"lightweight and efficient framework"* | Measured |
| 2 | Do mid-upper layers beat the final layer, or does *aggregation* beat it? | **Both, and they are different claims.** Per-layer (Fig. 2/3, Eq. 6–7): "one or more intermediate layers yield better agreement". I measured it on LLaMA-3.1-8B (table below): layers **18–31 of 32** all beat the final layer on every benchmark. Aggregation vs best single layer: uniform LAGER **beats** the best layer on Flask (0.472 vs 0.433) and BiGGen (0.475 vs 0.424), **loses** on HelpSteer (0.520 vs 0.555). Metric: Spearman vs human score; data below | Measured (8B) / Reported (others) |
| 3 | What access does it need? | The hidden-state tensor at the score position **for every layer**, plus `lm_head`. Authors' words: *"applicable and can be optimized only for open-source models … for closed-source or proprietary models … our method cannot be deployed"* (Limitation). API fallback they name: **E-Score** (§3.4) — needs logprobs. Anthropic: none. OpenAI / OpenRouter: `top_logprobs ≤ 20` | Measured |
| 4 | Aggregation formula + score extraction | Eq. 8–12 above. Code: `utils.py:163-180` — `lm_head(hidden_state[i, -1, :])[score_ids]` per entry, **no final norm applied** to intermediate entries (matches Eq. 8 literally; standard logit-lens would norm first). Score set: `str(i)` for i = 1..5 as **single tokens** (`get_pointwise_outputs.py:52-55`). Score position (direct): the generated token; (reasoning): the **last** digit token in the 256-token generation (`utils.py:154-157`) | Measured |
| 5 | Backbone frozen — is *anything* trained? | Backbone: frozen. **Trained:** `w. tuning` fits **33 softmax-parametrised layer weights + α (sigmoid, init 0.5) — L+2 = 34 trainable scalars, not the paper's L+1** — on **1,000 HelpSteer rows** (990 usable), Adam lr 0.01, batch 4, **1 epoch** (2 for Qwen), seed 42 (`optimize_layer_weights.py`, App. E.5). The paper calls α a *hyperparameter*; the code learns it. `w.o. tuning` is genuinely training-free. Tuning gain, avg Spearman: **+0.003, +0.002, +0.065, +0.022, +0.003, +0.001** across the six backbones — material for InternLM only | Measured |
| 6 | The real numbers | Spearman, Table 1. "Up to 7.5 %" = **Mistral-7B** average 0.277 → 0.352 (+0.075, absolute Spearman points). Per backbone, `w. tuning` avg minus best non-training baseline avg: **+0.075 / +0.055 / +0.033 / +0.032 / +0.010 / +0.051** (median **+0.042**); beats the best non-training baseline in **33 of 36** cells. "p < 1e-5" is the test that each ρ ≠ 0 with n ≈ 2,000 — **not** a test of the LAGER-vs-baseline delta; **no CI, no seed variance published**. My cluster-bootstrap CIs (LLaMA-8B) below all exclude 0 | Measured |
| 7 | Cost | One forward pass; ≈ 0.2 % extra compute; ≈ 2.2 GB extra activations at batch 4 × 2,048; paper gives no latency figures | Measured + derived |
| 8 | Limitations | Authors: open weights only. Reviewer additions with evidence: see the section below | Measured |

---

## Measured — reproduction on the authors' own data

### Phase 3.5 · instrument control (run before any judgement)

*Definition used:* "my readout is correct" = *the E-score I compute from the stored logits at the final entry equals the
authors' stored `weighted_socre`; the same computation at the first entry must not.*

| Control | Flask | HelpSteer | BiGGen | Result |
|---|---|---|---|---|
| MUST PASS · argmax at final entry = authors' `direct_socre` | 100.00 % | 100.00 % | 100.00 % | ✅ |
| MUST PASS · E-score at final entry = authors' `weighted_socre` | max Δ 0.0136 | 0.0134 | 0.0136 | ✅ — residual is the authors' **bf16 softmax** (`utils.py:176`); their stored `probs` reproduce their `weighted_score` to 0.00e+00, and an fp32 softmax of the stored logits differs from those probs by ≤ 1.95e-3 |
| MUST FAIL · E-score at entry 0 vs `weighted_socre` | differs on 100 % (max Δ 2.006) | 100 % | 100 % | ✅ discriminates |
| Sanity · Spearman(human, human) / (human, permuted) | 1.000 / −0.011 | 1.000 / −0.042 | 1.000 / −0.017 | ✅ |

### Table 1, LLaMA-3.1-8B-Instruct, direct — recomputed

| Method | Flask | HelpSteer | BiGGen | Paper (Table 1) | Match |
|---|--:|--:|--:|---|---|
| VScore | **0.334** | **0.374** | **0.273** | .334 / .374 / .273 | exact |
| E-Score | **0.386** | **0.464** | **0.352** | .386 / .464 / .352 | exact |
| LAGER w.o. tuning — **paper convention, all 33 entries (Eq. 9)** | **0.472** | **0.520** | **0.475** | .472 / .520 / .475 | **exact** |
| LAGER w.o. tuning — **as shipped in `evaluation.py:84,92` (drops entry 32)** | 0.455 | 0.528 | 0.446 | — | **does not reproduce the paper** |
| LAGER w. tuning — my re-fit, paper convention, 3 seeds | 0.470 | 0.524–0.525 | 0.472–0.473 | .477 / .515 / .482 | within 0.01; tuning ≈ untuned |

🔴 **The released evaluation code and the published numbers disagree on whether the final layer is in the sum.** Both
variants still beat E-Score, so the qualitative claim survives either way — but someone reproducing from the repo will
not get Table 1.

### The per-layer curve (E-score readout, Spearman vs human)

Entries 0–14 are all ≤ 0.20 on every benchmark. The interesting region:

| entry | Flask | HelpSteer | BiGGen | HelpSteer, to scale |
|--:|--:|--:|--:|---|
| 15 | 0.194 | 0.162 | 0.234 | ███ |
| 16 | 0.286 | 0.209 | 0.259 | ████ |
| 17 | 0.381 | 0.460 | 0.351 | █████████ |
| 18 | 0.431 | 0.505 | 0.403 | ██████████ |
| **19** | **0.433** | 0.518 | 0.416 | ██████████ |
| 20 | 0.425 | 0.531 | 0.390 | ███████████ |
| 21 | 0.420 | 0.549 | 0.405 | ███████████ |
| **22** | 0.424 | **0.555** | **0.424** | ███████████ |
| 23 | 0.393 | 0.548 | 0.407 | ███████████ |
| 24 | 0.350 | 0.531 | 0.352 | ███████████ |
| 25 | 0.410 | 0.537 | 0.391 | ███████████ |
| 26 | 0.406 | 0.531 | 0.382 | ███████████ |
| 27 | 0.396 | 0.519 | 0.387 | ██████████ |
| 28 | 0.399 | 0.507 | 0.373 | ██████████ |
| 29 | 0.397 | 0.493 | 0.368 | ██████████ |
| 30 | 0.399 | 0.485 | 0.368 | ██████████ |
| 31 | 0.398 | 0.486 | 0.364 | ██████████ |
| **32 = final, normed** | **0.393** | **0.464** | **0.356** | █████████ |
| entries beating the final | 13 of 32 | 14 of 32 | 13 of 32 | |
| best − final | +0.040 | +0.091 | +0.067 | |

The shape — **a contiguous plateau from entry 18 to 31, every point above the final layer** — is what makes this more
than a best-of-32 artefact. The peak sits at 19–22 of 32 (60–70 % depth), consistent with the paper's "approximately
layers 20 to 30".

### Uncertainty the paper does not publish — cluster bootstrap, 2,000 resamples

Rows are not independent: Flask's 1,998 rows come from **168 instructions / 668 (instruction, response) clusters**;
HelpSteer's 1,990 rows from **371 clusters** × 5 criteria (the 2,001-row files hold 669 and 372; the difference is the
2,048-token filter and rows with no score token). So I resampled **clusters**, not rows.

| Δ Spearman (paper-convention LAGER) | Flask (668 clusters) | HelpSteer (371) | BiGGen (2,737) |
|---|---|---|---|
| LAGER − E-Score | **+0.086** [+0.048, +0.125] | **+0.056** [+0.028, +0.086] | **+0.123** [+0.099, +0.150] |
| LAGER − VScore | +0.138 [+0.091, +0.185] | +0.145 [+0.110, +0.183] | +0.202 [+0.172, +0.233] |
| E-Score − VScore | +0.052 [+0.022, +0.083] | +0.090 [+0.062, +0.120] | +0.079 [+0.057, +0.102] |
| best single layer − final (optimistic: best picked on the same data) | +0.040 [**+0.004**, +0.074] | +0.091 [+0.070, +0.112] | +0.067 [+0.044, +0.093] |

Every LAGER interval excludes zero. The *single-layer* claim on Flask is the fragile one — its lower bound is +0.004
before any correction for picking the best of 32.

### "Uniform weights" are not uniform in effect

The un-normed residual stream grows with depth; so do the score-token logits (mean L2 norm: entry 5 = 0.1, entry 31 =
12.0, normed final = 51.9). In an **unnormalised logit sum with equal weights**, the layer with the biggest logits wins:

| Share of the summed logit mass (Flask) | entries 0–17 | entries 18–26 | entries 27–31 | entry 32 (final) |
|---|--:|--:|--:|--:|
| paper convention (33 entries) | 2.6 % | 12.8 % | 36.1 % | **48.5 %** |
| code convention (drop 32) | 5.0 % | 24.9 % | 70.1 % | — |

So `LAGER w.o. tuning` ≈ *final layer × ½ + the top five layers × ⅓ + everything else*. This is also the mechanism
behind the paper's ablation "logits aggregation beats probability aggregation (up to +0.07)": probability aggregation
gives the noisy bottom layers an equal vote; logit aggregation silently down-weights them by norm. *(Interpretation
mine; the shares are measured.)*

### What the tuning actually learns

| Fit (my code, authors' hyper-parameters unless stated) | Flask | HelpSteer | BiGGen | learned weights |
|---|--:|--:|--:|---|
| Adam, lr 0.01, batch 4, **1 epoch**, seeds 42/0/1 | 0.470 | 0.524–0.525 | 0.472–0.473 | stays near 1/33; entry 23 rises to 0.13–0.16, entry 32 = 0.05; α ≈ 0.46 |
| **Full-batch optimum** (L-BFGS, same loss) | 0.456 | 0.535 | 0.466 | **collapses to entry 23 = 0.92**, entry 32 = 0.08, **α → 0** (pure MSE) |
| Best single entry chosen on the tuning set (entry 24) | 0.350 | 0.531 | 0.352 | — |

Two engineering facts fall out. **(a)** The one-epoch schedule is doing the regularising: run the objective to
convergence and it overfits to HelpSteer and loses 0.016 / 0.009 on the other two sets. Nobody wrote that hyperparameter
down. **(b)** "Pick the best layer on a validation set" transfers badly across benchmarks (entry 24 → 0.350 on Flask
where entry 19 gives 0.433) — the paper's argument for aggregating instead of selecting is supported.

### Data hygiene, checked

| Check | Result |
|---|---|
| Tuning rows overlap the HelpSteer test rows? | **0** at exact-prompt level, **0** at (instruction, response) level. Tuning rows are `helpsteer.json` rows 7,945–8,944 — same split, same template, different prompts |
| HelpSteer scale | Source is **0–4** ([NVIDIA card](https://huggingface.co/datasets/nvidia/HelpSteer)); the LAGER data holds **1–5** — a +1 shift, invisible to Spearman/Pearson |
| Flask "2,001 entries" | 2,001 rows = 168 instructions × 4 model responses × ~3 skills, human score = mean of 3 labellers (FLASK's human set is 200 instances × GPT-3.5/Bard/Vicuna-13B/Alpaca-13B) |
| BiGGen rows with human score **−1** kept in the correlation | 4 of 2,751 (0.1 %); removing them moves ρ by ≤ 0.003 — immaterial, reported for completeness |
| Rows dropped silently by the 2,048-token filter | Flask 3, HelpSteer 5; plus 6 / 29 rows where no score token was generated |

---

## The paper's own arithmetic, re-run from Table 1

| Sentence in the paper | Recomputed | Verdict |
|---|---|---|
| "improvements of **up to 7.5 %** over the best baseline" | max over backbones = +0.075 (Mistral-7B); **min +0.010** (Mistral-Small-24B); median +0.042 | ✅ true as an "up to"; the typical gain is **4 points, not 7.5** |
| "Even without tuning, lager outperforms E-Score in **5 out of 6** backbone models, with an **average improvement of 4.5 %**" | 5/6 ✓; mean over all six **+3.1 %**; mean over the five winners **+4.3 %** | ⚠️ the 4.5 % is a winners-only average, and slightly high |
| "In the few cases where it underperforms, the performance gap is **within 3 %**" | InternLM3-8B untuned vs E-Score: **−6.6** (Flask direct), **−9.6** (BiGGen direct), −2.7, −0.4, −0.1, −0.1; average −3.2 | 🔴 false per cell; roughly true only on the average |
| "Fine-tuning brings **up to +0.10**" (ablation) | InternLM Flask 0.449 → 0.545 = +0.096; the other five backbones gain **≤ +0.022** on average | ✅ as "up to"; not representative |
| Table 5, Flask direct, E-Score Pearson = **0.386** | From their own stored scores: **0.423** (the printed value equals the *Spearman* cell). The other 8 cells I checked match to 3 decimals | 🔴 transcription error; makes LAGER's Pearson gain read 0.101 instead of 0.064 |
| "consistently weaker results for lager (with tuning) under the reasoning setting" | reasoning − direct is negative in **14 of 18** cells | ✅ the authors' own caveat is accurate |

Direction check: of the four statements that are off, **all four err in the flattering direction** — consistent with the
skill's prior.

---

## Disagreements

| Where | Version A | Version B | What settles it |
|---|---|---|---|
| Is the final layer in the sum? | Paper Eq. 9: $\sum_{i=0}^{L}$ — yes | Code `evaluation.py:84` `[:-1]`, `optimize_layer_weights.py:50,65` — no | **Paper.** Only the 33-entry sum reproduces Table 1 (0.472/0.520/0.475) and Table 5 (0.487/0.483/0.473) exactly |
| Loss | Paper text: "MAE" | Paper Eq. 13 and code: squared error (`nn.MSELoss`) | Formula and code agree; the word is wrong |
| α | Paper: "weighting hyperparameter α" | Code: `nn.Parameter`, learned through a sigmoid | Code; the fitted value is ≈ 0.46 after 1 epoch, → 0 at the optimum |
| Table 5 Flask E-Score Pearson | Paper: 0.386 | My computation on their data: 0.423 | `Contested` — I trust the data; the cell duplicates the Spearman value |

---

## Limitations — the authors' and the ones a reviewer adds

**Stated by the authors:** *"Our method relies on obtaining the hidden states from all model layers … applicable and can
be optimized only for open-source models."* That is the whole Limitation section.

| # | Reviewer addition | Evidence |
|--:|---|---|
| 1 | **Single-token score set.** The code enumerates `"1"…"max_score"` as single tokens; a 1–10 rubric needs a tokenizer where `"10"` is one token (Llama-3: yes; SentencePiece models: no) | `get_pointwise_outputs.py:52-55`, `utils.py:256` |
| 2 | **Not for chain-of-thought judging.** Under reasoning-first, LAGER is worse than direct in 14/18 cells; the score position is found as the *last digit token in the generation* — a brittle heuristic | Table 1; `utils.py:154-157` |
| 3 | **Hidden hyperparameters:** 1 epoch (2 for Qwen "since some models may not converge"), `max_length 2048` filter, greedy decoding, the choice to sum *un-normed* residuals | App. E.5; code; measured norm shares |
| 4 | **In-distribution tuning.** Layer weights are fit on HelpSteer and one of the three test sets is HelpSteer (0 row overlap, same distribution). Yet tuning barely moves HelpSteer for 4/6 backbones — which suggests the weights hardly leave the uniform prior | Table 1; my re-fit |
| 5 | **No uncertainty.** No CI, no seed variance; effective n is 168 instructions (Flask) and 372 pairs (HelpSteer), far below the 2,001 row counts | data files; cluster bootstrap |
| 6 | **Shipped code ≠ published numbers** for the untuned row (see Disagreements) | measured |
| 7 | **The benchmark is agreement with human raters**, whose own reliability is bounded — FLASK's GPT-4 reaches ρ = 0.680 with humans on its 200-instance set; nothing in LAGER's evaluation touches a ground truth that is *right* rather than *agreed* | FLASK paper Table 1; LAGER §4.1 |
| 8 | **Raw LAGER scores are compressed.** The 33-way logit average shrinks the logits, the 5-way softmax goes flat (mean max-prob 0.30 vs 0.81 at the final layer) and the expectation collapses toward 3: untuned scores span **2.3–3.8, std 0.25–0.28** vs human std 1.1–1.4. Harmless for Spearman; wrong for any absolute threshold. Figure 4 is drawn on min-max-normalised scores | `lager_measure5.log` (addendum) |

---

## What this means for our judge

```mermaid
flowchart LR
    subgraph L["LAGER judge — the paper"]
        L1["frozen forward pass<br/>on an open-weights model"] --> L2["score-token distribution<br/>summed over 33 layers"] --> L3["Spearman with<br/>human Likert ratings"]
    end
    subgraph O["our judge — llm-judge skill, measured 2026-09-02"]
        O1["agent compiles and runs<br/>the candidate binary"] --> O2["measures 20.6 s / 3.58 GB<br/>against TL 2 s / ML 256 MB"] --> O3["ACCEPT / REJECT, scored against<br/>a planted known-bad control"]
    end
    style L3 fill:#ECB22E,color:#000
    style O3 fill:#2EB67D,color:#fff
```

### Q1 · Does LAGER apply to the judging we do here? — **No.**

```mermaid
flowchart TB
    A["Where does the judge run?"] -->|"API only — Anthropic, OpenRouter"| B["no hidden states<br/>LAGER impossible"]
    A -->|"open weights on our GPU"| C["hidden states available"]
    B --> B1{"logprobs exposed?"}
    B1 -->|"Anthropic Messages API: no"| B2["VScore only<br/>the generated token"]
    B1 -->|"OpenAI / OpenRouter: top_logprobs up to 20"| B3["E-Score possible<br/>expected score from final-layer logprobs"]
    C --> C1{"verdict is one score token<br/>at a known position?"}
    C1 -->|"no — tool use, CoT verdict"| C2["LAGER does not apply as published"]
    C1 -->|"yes — 'Score: 1-5'"| C3["LAGER applies<br/>untuned: free<br/>tuned: 1k labels, 1 epoch"]
    style B fill:#E01E5A,color:#fff
    style C2 fill:#E01E5A,color:#fff
    style C3 fill:#2EB67D,color:#fff
    style B3 fill:#ECB22E,color:#000
```

Our judges are Fable 5.1 / Opus 5 agents behind the Anthropic API (and OpenRouter for other models). Two independent
blockers, either sufficient:

| Blocker | Fact | What it would take |
|---|---|---|
| **No hidden states over an API** | LAGER needs `h^{(0..L)}` at the score position; no chat API exposes them, and Anthropic exposes **no logprobs either** (19 request parameters, none of them `logprobs`) | An open-weights judge you host: HF `transformers` with `output_hidden_states=True` exactly as the authors did (`utils.py:137-146`), or vLLM with a hidden-state hook. Budget ≈ 2.2 GB extra activations per batch-4 × 2,048 prefill on an 8 B model, ≈ 0.2 % extra compute |
| **Our verdict is not a score token** | Our judge's output is a *procedure* — compile, run, measure, compare to TL/ML — ending in `VERDICT candidate_X ACCEPTED/REJECTED`. LAGER reads one token at one position of a frozen forward pass and is measured *worse* when a reasoning trace precedes the score | Reformatting the judge to emit `Score: 1–5` would throw away the part that produced our only real finding |

### Q2 · Is human alignment the right target for us? — **No, it is a different problem.**

| | LAGER | Our judge |
|---|---|---|
| Ground truth | human Likert rating (1–5) of helpfulness / quality | a **deterministic verifier**: compile + run + time + memory against the limits |
| Metric | Spearman with the rating | precision / recall of ACCEPT / REJECT against the oracle, gated by a **planted known-bad control** |
| Failure that matters | a score that ranks responses differently from a human | a confident ACCEPT of a solution that fails at max size |
| Can the target itself be wrong? | yes — humans disagree; FLASK's GPT-4 tops out at ρ ≈ 0.68 with them | no — the limits are the definition |

The paper contains **zero** correctness evaluation. Its nearest relative is App. D.2 (SelfAware "know / don't know", F1
0.590) — still self-report, not a verifier. A judge that agrees more with humans can be exactly as wrong as the humans
about whether `2061/F2` runs in 2 s. Our 2026-09-02 result is the case in point: the artefact I had labelled "known
good" was refuted by a judge that **ran** it (20.6 s / 3.58 GB), not by one that scored it more human-like.

### Q3 · What transfers? — three things, each bounded

| Transfers | Evidence | How to use it here |
|---|---|---|
| **Read the distribution, not the argmax token.** E-Score beats VScore by +0.052 / +0.090 / +0.079 (LLaMA-8B, all CIs exclude 0) and on average for 5 of 6 backbones (70B: −0.024) | measured + Table 1 | Only where logprobs exist (**OpenRouter/OpenAI, not Anthropic**) and only for single-token verdicts. Treat the resulting probability as a *confidence*, and **calibrate it against the deterministic oracle with a planted control first** — an uncalibrated confidence is Phase-3.5 failure with extra decimals |
| **A single final-layer token is a lossy readout of what the model "knows".** Layers 18–31 carry more rank information than the normed output | measured on 8B | Real, but exploitable only with weights. If we ever self-host a judge for *scoring* tasks (data selection, rubric grading), LAGER-untuned is a free +0.05–0.12 Spearman — with the caveat that it is a norm-weighted top-layer ensemble, not a 33-way vote |
| **Reasoning does not always help a score readout** (14/18 cells) | Table 1 | Does **not** transfer to tool-using judges. The paper's "reasoning" is a 256-token feedback paragraph before `Score:`; our judges' value came from executing code. Different regime — do not cite this paper to shorten our judges' reasoning |

**Bottom line for the protocol:** keep the planted control, the blind randomised assignment, and the
reproduce-the-refutation rule. LAGER is orthogonal to all three.

---

## Implementation sketch — derived by me from the paper and `utils.py`, **not run**

```python
# DERIVED from Eq. 8-12 and utils.py:137-180 (transformers 4.49.0 conventions). NOT EXECUTED here.
import torch
out = model.generate(**inputs, max_new_tokens=10, do_sample=False,
                     output_hidden_states=True, return_dict_in_generate=True)
# out.hidden_states[step] is a tuple of L+1 tensors [batch, seq, d]:
#   entry 0        = embedding output
#   entries 1..L-1 = residual stream after layer i, UN-normed
#   entry L        = model.model.norm(final)          <- the only normed entry
score_ids = [tok.convert_tokens_to_ids(str(i)) for i in range(1, 6)]   # single tokens "1".."5"
step = 0                                   # direct scoring: the first generated token is the score
Z = torch.stack([model.lm_head(h[0, -1, :])[score_ids]                 # [L+1, 5]
                 for h in out.hidden_states[step]]).float()
w = torch.full((Z.shape[0],), 1.0 / Z.shape[0])                        # untuned: 1/33 (paper Eq. 9, ALL entries)
z = (w[:, None] * Z).sum(0)                                            # [5]  — unnormalised logit sum
p = torch.softmax(z, -1)
lager_score = (p * torch.arange(1, 6)).sum()                           # in [1, 5]
e_score     = (torch.softmax(Z[-1], -1) * torch.arange(1, 6)).sum()    # G-Eval baseline, final layer only
v_score     = int(Z[-1].argmax()) + 1                                  # vanilla
# Tuned variant: w = softmax(theta), theta in R^{L+1}, fit with alpha*CE + (1-alpha)*MSE on ~1k
# labelled rows, Adam lr 0.01, batch 4, ONE epoch — run it to convergence and it collapses to one layer.
# Note: inserting model.model.norm() before lm_head gives a different method the paper did not evaluate.
```

**E-Score through an OpenAI-compatible API** (the only piece that works remotely): request `logprobs=true,
top_logprobs=20`, take the score position, keep entries whose token is `"1"…"5"`, renormalise, take the expectation. Not
available on the Anthropic Messages API.

---

## Unknowns — classified

| Item | Kind | Detail |
|---|---|---|
| NeurIPS reviewer critiques | **Access** | OpenReview forum `BCWQ5w9aGd` answers curl, both APIs and WebFetch with a bot challenge (HTTP 403 `ChallengeRequiredError`). A logged-in browser session would pass it; I did not drive the user's browser |
| Per-layer curve on the other five backbones | **Method — chose not to** | No logits released for them; reproducing needs GPU runs of Mistral-7B/24B, InternLM3-8B, Qwen2.5-14B, Llama-3.3-70B. Possible on our AWS standing authorisation, not done here (out of the question's scope; would run third-party code) |
| Whether the tuned weights the authors used match the 33-entry convention | **Access** | The learned weight vectors are not released; my re-fit under the paper convention lands within 0.01 of Table 1, under the code convention it does not |

---

## Addendum 2026-09-03 — a circulated "industry standard vs LAGER" comparison, checked

**Under test:** a four-row comparison table, four numbered analyses and a trade-off line pasted by the user
(LLM-generated in style). Every cell treated as a claim. **New primaries opened:** MT-Bench judge prompts from the
FastChat repo, G-Eval §2, LoRA abstract, our own SummEval run (doc 10 + `report.json`). **New measurement:** score
distributions and scale compression on LAGER's own released logits (`lager_measure4.py`, `lager_measure5.log` in the raw
run data, not published).

**Verdict in one line:** **the white-box row is right; the other three rows credit LAGER with G-Eval's readout, turn the
authors' own *speculation* into a *finding*, and call "parameter-free" a method that trains 34 scalars.**

### Who actually introduced what

```mermaid
flowchart LR
    G["G-Eval, Liu et al. 2023<br/>score = sum_i p(s_i) * s_i over the<br/>score-token probabilities + auto-CoT"] --> E["E-Score<br/>LAGER's own BASELINE, credited in §3.4"]
    M["MT-Bench, Zheng et al. 2023, single-v1:<br/>'Begin your evaluation by providing a short<br/>explanation ... rate ... Rating: [[N]]'"] --> R["explanation-first judging<br/>what the table calls 'industry standard'"]
    L["LAGER, Lai et al. 2025"] --> L1["sum the score-token logits over all 33<br/>layer entries BEFORE the softmax (Eq. 10)"]
    L --> L2["33 softmax layer weights + alpha<br/>fit on 1,000 HelpSteer rows, 1 epoch"]
    style E fill:#ECB22E,color:#000
    style L1 fill:#2EB67D,color:#fff
    style L2 fill:#2EB67D,color:#fff
```

### Verdict table

| Item | Claim (condensed) | Verdict | Evidence |
|---|---|---|---|
| **Row 1 · Model access** | Industry = black-box / API-first; LAGER = white-box, needs hidden layers + $W_{\text{unembd}}$ | ✅ **Correct on LAGER** — matches §3.4, the Limitation section, `utils.py:163-174` and Q1 above. One flattened detail: the code applies `lm_head` to **un-normed** residuals, which is not the standard logit lens. "Industry = API-first" is `Convention`; the paper itself asserts the opposite for large-scale evaluation (*"powerful open-source models still remain the mainstream"*, §3.4, citing Lambert 2024, Gu 2024, Malik 2025) | Measured / Convention |
| **Row 2 · CoT** | Industry = reasoning-first; LAGER = direct, "avoids overconfidence bias and reasoning drift" | ⚠️ **Effect right, mechanism invented.** Direct LAGER beats reasoning LAGER in **14/18** cells and beats the same backbone's *reasoning* VScore in **16/18** (Table 1). But **"drift" occurs 0 times in v3**; "overconfident" occurs once, inside *"We speculate that this phenomenon may be due to reasoning potentially causing the model to become overconfident (Yang et al., 2024; Wagner et al., 2024)"*. Reasoning-first as the norm: `Convention`, documented in MT-Bench's default `single-v1` prompt and G-Eval's auto-CoT, and consistent with the paper's own baseline — reasoning improves **VScore in 14/18 cells** | Measured (effect) / the paper's speculation (mechanism) |
| **Row 3 · Scoring** | Industry = discrete integers; LAGER = "continuous expected scores via softmax" | 🔴 **Misattribution.** Softmax over score tokens + expected value is **G-Eval (2023) §2 "Scoring Function": $\text{score}=\sum_i p(s_i)\,s_i$** — run in this paper as the **E-Score baseline** and credited by the authors (*"this method is proposed in G-Eval (Liu et al., 2023)"*). LAGER's only new pieces are the **cross-layer logit sum before the softmax** (Eq. 10) and the learned layer weights | Measured |
| **Row 4 · Tuning** | "Parameter-free layer tuning … L+1 parameters … avoids domain over-fitting, transferability" | ⚠️ **Contradiction in terms, one property unsupported.** Trains **L+2 = 34 scalars** on LLaMA-8B (33 layer weights + α, `optimize_layer_weights.py:50-54`), on 1,000 rows (990 usable), 1 epoch (2 for Qwen). *Transferability:* supported — tuned ≥ untuned on the two out-of-domain sets for **all six** backbones (+0.001 … +0.133, Table 1). *"Avoids over-fitting":* **not a property of the method** — the full-batch optimum of the same loss collapses to entry 23 (w = 0.92, α → 0) and generalises **worse** (−0.016 Flask, −0.009 BiGGen); the one-epoch stop is the undocumented regulariser, and the tuning set is in-distribution with one of the three test sets. Also LoRA is not "full weight fine-tuning": it *"freezes the pre-trained model weights and injects trainable rank decomposition matrices"* (LoRA abstract) | Measured |
| **Analysis 1** | "LAGER **demonstrates** final-layer outputs discard evaluative signal **because** top layers optimise for next-token prediction" | ⚠️ **Effect measured, cause is the authors' hedge.** The drop is real: peak-to-final **−0.040 / −0.091 / −0.067** Spearman on my per-layer curve. The cause in the paper is *"we believe … likely because its focus on next-token prediction leads to the loss of fine-grained evaluative information"* (§5.1) — no probe or ablation tests it. It is not the final norm either: un-normed entry 31 (0.398 / 0.486 / 0.364) ≈ normed final (0.393 / 0.464 / 0.356) | Measured (effect) / Reported-as-hedge (cause) |
| **Analysis 2** | "The paper **reveals** CoT introduces overconfidence bias and reasoning drift … LAGER achieves superior alignment … **drastically lowering token consumption and latency**" | 🔴 **"Reveals" is "speculates"; "drift" is not in the paper; latency has no numbers.** "Token consumption", "latency" and "overhead" occur **0 times** in v3. The ≤ 10-token direct setting is **shared by VScore, E-Score and LAGER** (`scripts/run_direct.sh: --max_new_tokens 10`), so LAGER lowers tokens only relative to a *reasoning* judge (256 tokens), not to the standard direct baseline — and it **adds** 33 `lm_head` reads (≈ 0.2 % compute) and ≈ 2.2 GB retained activations at batch 4 × 2,048. "Superior alignment" vs same-backbone reasoning baselines: **16/18 vs VScore, 15/18 vs E-Score** — supported; vs GPT-4o-mini-reasoning it wins **7/18** cells and never on HelpSteer | Measured |
| **Analysis 3** | "Discrete scoring often causes **high-score bias** (over-indexing on 4s and 5s) … LAGER's continuous expected values smooth the distribution to **match human curves closely**" | ⚠️ **Setup-dependent — and the continuous readout does not remove the bias.** *On LAGER's own data (LLaMA-3.1-8B, direct):* VScore over-scores by **+0.60 / +0.68 / +0.96** mean points and gives a 5 on **69 % / 53 % / 67 %** of items vs human ≥ 4.5 on 34 % / 20 % / 33 %. **E-Score — continuous — carries the same bias (+0.55 / +0.62 / +0.93)**, so discreteness is not the cause. *In our own run (doc 10):* gpt-4o-mini on SummEval coherence, zero-shot, **0 fives in 480**, mean 2.67 vs gold 3.41 — the **opposite** direction, flipped to a mean of 4.0 by two contrast demos. LAGER-uniform's mean lands near the human mean (−0.39 / −0.06 / −0.01), but its **raw scores span only 2.3–3.8 (std 0.25–0.28 vs human 1.1–1.4)**: the 33-way average shrinks the logits, the softmax goes flat (mean max-prob 0.30 vs 0.81 at the final layer) and the expectation collapses toward 3. Figure 4's "match" is drawn on **min-max-normalised** scores; even there LAGER's normalised mean (0.77 / 0.68 / 0.81) sits above the human's (0.70 / 0.59 / 0.63) — *closer* than VScore/E-Score, not matching. The paper's Table 3 says the same: KL 0.312 (VScore) → **0.102 (E-Score)** → 0.087 (LAGER) — most of the distribution gain belongs to the G-Eval baseline | Measured (both directions) |
| **Analysis 4** | "backbone frozen, trains L+1 scalars on 1,000 samples, avoids over-fitting, transfers" | Frozen ✓ · 1,000 rows (990 usable), 1 epoch (2 for Qwen) ✓ · L+1 ✗ (L+2, α is an `nn.Parameter` — the paper's text calls it a hyperparameter, its code learns it) · transfer ✓ as run · "avoids over-fitting" ✗ (see Row 4) | Measured |
| **Trade-off** | "Where LAGER wins: latency-sensitive evaluation systems where white-box access is available" | ⚠️ "White-box access" ✓. "Latency-sensitive" is a **non-sequitur**: the latency saving belongs to direct scoring (shared with VScore/E-Score) and the paper never measures latency. What LAGER actually wins: **+0.05 … +0.12 Spearman over E-Score on the same forward pass** (cluster-bootstrap CIs above), when you own the weights | Measured |

### Inventions, misattributions, and what is simply right

| Kind | Items |
|---|---|
| **Invented** — no support in the paper | "reasoning drift" (word absent) · "overconfidence bias" stated as a finding (paper: *"we speculate"*) · "drastically lowering … latency" (no latency data anywhere) · "parameter-free" (34 parameters) · "avoids domain over-fitting" as a property of the method (the loss's optimum overfits; early stopping saves it) |
| **Misattributed** — real, but not LAGER's | continuous expected score via softmax over score tokens → **G-Eval 2023**, LAGER's baseline · the token saving of direct scoring → shared by VScore and E-Score · most of the distribution smoothing (KL 0.312 → 0.102) → E-Score |
| **Overstated** — true effect, wrong strength | "demonstrates … because next-token prediction" (a hedged belief in the paper) · "match human curves closely" (closer, not matching; raw scale compressed ≈ 4×) · "high-score bias" as a rule (inverted in our SummEval run) |
| **Correct** | white-box requirement, hidden layers + unembedding matrix · direct beats reasoning for LAGER (14/18) and beats same-backbone reasoning baselines (16/18, 15/18) · backbone frozen · 1,000-row tuning set · reasoning-first is the documented default in MT-Bench and G-Eval · reasoning helps VScore (14/18) · tuned weights transfer across the three benchmarks as run |

### The comparison table, corrected — one a reader can act on

| Dimension | Conventional black-box judge (MT-Bench / G-Eval lineage) | E-Score (G-Eval 2023) | LAGER (Lai et al. 2025) |
|---|---|---|---|
| **Access needed** | generated text only | final-layer **logprobs** at the score token — OpenAI / OpenRouter `top_logprobs ≤ 20`; **not** the Anthropic API | **hidden states of every layer** at the score token + `lm_head` → open weights on hardware you control |
| **Prompting** | explanation first, then a rating (MT-Bench `single-v1`; G-Eval auto-CoT) | either | **direct** `Score:` — reasoning-first *hurts* it (14/18 cells) |
| **Readout** | argmax / parsed integer | softmax over score-token logits → expected value (continuous) | the same readout, but the logits are **summed across 33 layer entries** first; raw scores compressed to ≈ 2.3–3.8, so use ranks or rescale |
| **Training** | none, or judge fine-tuning (Prometheus-2, TIGERScore); LoRA is *not* full fine-tuning | none | none (`w.o. tuning`) **or** 34 scalars (33 layer weights + α) on ≈ 1,000 labelled rows for **1 epoch** — run to convergence and it overfits |
| **Cost per item** | prompt + N reasoning tokens | prompt + ≤ 10 tokens | prompt + ≤ 10 tokens **+ 33 `lm_head` reads (≈ 0.2 %) + ≈ 2.2 GB retained activations** at batch 4 × 2,048 |
| **Measured gain, LLaMA-3.1-8B direct (Spearman, Flask / HelpSteer / BiGGen)** | VScore 0.334 / 0.374 / 0.273 | 0.386 / 0.464 / 0.352 | 0.472 / 0.520 / 0.475 untuned; over E-Score +0.086 / +0.056 / +0.123, CIs exclude 0 |
| **Score bias, same model and data (mean − human mean)** | **+0.60 / +0.68 / +0.96** | **+0.55 / +0.62 / +0.93** | −0.39 / −0.06 / −0.01, by compression toward 3 |
| **What it optimises** | human agreement | human agreement | human agreement — **not correctness** |

---

## Evidence ledger (the 34 claims behind the distribution line)

| # | Claim | Grade |
|--:|---|---|
| 1 | Title, 7 authors, NeurIPS 2025, v1/v2/v3 dates | Measured |
| 2 | v2 ≡ v3; "post-hoc, plug-and-play" wording entered at v2 | Measured |
| 3 | Entries 18–31 beat the final layer, LLaMA-3.1-8B, 3/3 benchmarks | **Measured by me** |
| 4 | Same pattern on the other five backbones (Fig. 2/3) | Reported |
| 5 | Needs per-layer hidden states; open weights only; API fallback = E-Score | Measured |
| 6 | Aggregation = Eq. 8–12; code applies `lm_head` to un-normed residuals | Measured |
| 7 | Published untuned row reproduces only with all 33 entries; shipped code drops the final layer | **Measured by me** |
| 8 | Tuned variant fits 33 weights + α on 1,000 HelpSteer rows, 1 epoch | Measured |
| 9 | Tuning set has zero overlap with the HelpSteer test rows | **Measured by me** |
| 10 | Tuning adds ≤ +0.003 average Spearman for 4 of 6 backbones | Measured |
| 11 | "Up to 7.5 %" = Mistral-7B; range +0.010 … +0.075; median +0.042 | Measured |
| 12 | "p < 1e-5" tests ρ ≠ 0, not the delta; no CI or seed variance published | Measured |
| 13 | Cluster-bootstrap CIs for the LLaMA-8B deltas all exclude 0 | **Measured by me** |
| 14 | Table 5 Flask-direct E-Score Pearson: printed 0.386, data says 0.423 | Contested |
| 15 | "Within 3 %" false per cell; "4.5 % average" is winners-only (all six: 3.1 %) | Measured |
| 16 | One `generate` call; +17.3 GMAC/sample (≈ 0.2 %); ≈ 2.2 GB activations at batch 4 × 2,048 | Measured + derived |
| 17 | No latency numbers in the paper | Measured |
| 18 | Reasoning-first hurts LAGER in 14/18 cells | Measured |
| 19 | Score set = single tokens; score position = last digit token in the generation | Measured |
| 20 | Anthropic API exposes no logprobs; OpenAI / OpenRouter `top_logprobs ≤ 20` | Measured (stated constraint) |
| 21 | Final entry carries 48.5 % of the uniform logit sum | **Measured by me** |
| 22 | Full-batch optimum of the tuning loss collapses to entry 23 and generalises worse | **Measured by me** |
| 23 | OpenReview reviewer critiques | Unknown — Access |
| 24 | Per-layer curve on the other backbones | Unknown — Method |
| 25 | E-Score − VScore = +0.052 / +0.090 / +0.079 on LLaMA-8B, CIs exclude 0; average gain on 5/6 backbones | **Measured by me** + Table 1 |
| 26 | "drift" absent from v3; "overconfident" occurs once, inside "we speculate" | Measured (addendum) |
| 27 | E-Score = G-Eval §2 scoring function $\sum_i p(s_i)\,s_i$; credited by the paper as its origin and run as a baseline | Measured (addendum) |
| 28 | High-score bias on LAGER's own data: VScore +0.60 / +0.68 / +0.96, E-Score +0.55 / +0.62 / +0.93 | **Measured by me** (addendum) |
| 29 | Opposite direction in our SummEval run: 0 fives of 480, mean 2.67 vs gold 3.41 (gpt-4o-mini, zero-shot) | Measured (doc 10, `report.json`) |
| 30 | LAGER-uniform raw scores span 2.3–3.8, std 0.25–0.28; Figure 4 is min-max normalised | **Measured by me** (addendum) |
| 31 | Explanation-first is the default in MT-Bench `single-v1` and G-Eval auto-CoT; reasoning improves VScore in 14/18 Table 1 cells — the generalisation "industry standard" is Convention | Measured (primaries) / Convention |
| 32 | Trainable scalars = L+2 (α is a learned `nn.Parameter`), not L+1 | Measured (addendum) |
| 33 | LAGER-direct beats same-backbone reasoning baselines 16/18 (VScore) and 15/18 (E-Score); vs GPT-4o-mini reasoning 7/18 | Measured (addendum) |
| 34 | Tuned ≥ untuned on the two out-of-domain sets for 6/6 backbones (+0.001 … +0.133) | Measured (addendum) |

---

## Sources

**Primary (opened and read):**
- [arXiv 2508.03550 abs](https://arxiv.org/abs/2508.03550) · [HTML v3](https://arxiv.org/html/2508.03550v3) ·
  [v2](https://arxiv.org/html/2508.03550v2) · [v1](https://arxiv.org/html/2508.03550v1) · [NeurIPS 2025 proceedings
  PDF](https://proceedings.neurips.cc/paper_files/paper/2025/file/8629b0fff229b8a27efb1422e990605f-Paper-Conference.pdf)
  · [NeurIPS poster 119399](https://neurips.cc/virtual/2025/poster/119399)
- [github.com/sustech-nlp/LAGER](https://github.com/sustech-nlp/LAGER) @ `6af57c85c1eadfc29e9916388cb9cd5119f1065f` —
  `utils.py`, `lager/get_pointwise_outputs.py`, `lager/optimize_layer_weights.py`, `lager/evaluation.py`,
  `scripts/run_direct.sh`; LFS objects
  `results/{flask,helpsteer,biggen,valid}/Meta-Llama-3___1-8B-Instruct_logits.json`, `data/main/*.json`,
  `data/valid/hs_valid.jsonl` (sha256 = pointer OIDs, 8/8)
- [transformers v4.49.0
  `modeling_llama.py`](https://raw.githubusercontent.com/huggingface/transformers/v4.49.0/src/transformers/models/llama/modeling_llama.py)
  lines 574–615 · [Llama-3.1-8B-Instruct
  `config.json`](https://huggingface.co/unsloth/Llama-3.1-8B-Instruct/raw/main/config.json) (ungated mirror;
  `hidden_size 4096`, `num_hidden_layers 32`, `vocab_size 128256`)
- Benchmarks: [FLASK, arXiv 2307.10928](https://arxiv.org/html/2307.10928) · [HelpSteer dataset
  card](https://huggingface.co/datasets/nvidia/HelpSteer) · [BiGGen Bench, arXiv
  2406.05761](https://arxiv.org/html/2406.05761)
- APIs: [Anthropic Messages API](https://platform.claude.com/docs/en/api/messages) · [OpenAI OpenAPI
  spec](https://raw.githubusercontent.com/openai/openai-openapi/master/openapi.yaml) · [OpenRouter
  parameters](https://openrouter.ai/docs/api_reference/parameters)
- Local, measured: [`llm-judge` skill] · `06-superhard-ladder-opus5-solo-20260902.md` · `solo-opus5/LEDGER.md` · my
  scripts and logs in raw run data (not published)

- Addendum primaries: [FastChat
  `judge_prompts.jsonl`](https://raw.githubusercontent.com/lm-sys/FastChat/main/fastchat/llm_judge/data/judge_prompts.jsonl)
  (MT-Bench `single-v1`) · [MT-Bench, arXiv 2306.05685](https://arxiv.org/html/2306.05685) · [G-Eval, arXiv
  2303.16634](https://arxiv.org/html/2303.16634) §2 · [LoRA, arXiv 2106.09685](https://arxiv.org/abs/2106.09685) · [doc
  10, SummEval run](rubric-induction.md) · `golden-rubric-20260903/out/report.json`

**Secondary (orientation only):** [Inside the Unfair Judge, arXiv 2607.11871](https://arxiv.org/html/2607.11871v1) —
cites LAGER in related work without critique · [Beyond Scores, arXiv 2609.01604](https://arxiv.org/abs/2609.01604) —
does not mention LAGER · OpenReview forum [`BCWQ5w9aGd`](https://openreview.net/forum?id=BCWQ5w9aGd) — blocked (403
challenge) · Semantic Scholar — 429 rate-limited, no citation count obtained.

**House template:** `03-frontiercode-fable51-claim-verified-20260903.md`.
