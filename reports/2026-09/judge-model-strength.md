# Does the judge have to be stronger than the generator? — verified, and measured

> **Evidence status, added 2026-12-10.** The numbers in this report are **unverified** in this repository: its raw run
> data is not published, so no test here recomputes them. See
> [evidence, Unverified](../../docs/evidence.md#unverified).

**Date:** 2026-09-03 · **Method:** a deep-research skill, all phases, on Fable 5.1 · **Time box:** 90 min · **Spend:**
USD 0.80 (capped OpenRouter account, exhausted at $70.08 / $70.00 before the two frontier conditions finished — see
Unknowns)

**Verdict in one line:** **"The judge must be stronger than the generator" is Convention for preference/quality judging, Measured-true only for objective-correctness judging without tools, and not the operative variable at all for oracle-verifiable tasks.** On my own ladder (SummEval coherence, 480 held-out summaries, 30 documents, 9 judges, planted controls per judge) a mean of three sub-20-cent open models reached Spearman **0.621 [0.557, 0.685]** against expert labels at **$0.17 per 1,000 items**, statistically tied with Claude Haiku 4.5 (**0.602**, $0.81 per 1,000; Δ +0.019 [−0.021, +0.058]); the two frontier judges could only be scored on 27 and 45 items before the account ran dry and are **partial**. The published primaries say the same thing once their tables are read instead of their abstracts: Prometheus-13B's "0.897 vs GPT-4's 0.882" is a 45-instance figure with no variance that the same lab's 2,000-response follow-up reverses (0.449 vs 0.679); PandaLM-70B "beats GPT-4" by +0.4 pp accuracy on its own in-distribution 1K set and scores 13% (random = 50%) off it; topic-specific LoRA adapters on 64–256 human labels do beat every prompted LLM at ρ ≥ 0.96 system-level, with the authors' own caveat that they are valid for one topic and one assessor only. Where capability does buy agreement is objective correctness: on JudgeBench the 2026 κ spread across 21 judges is **60.4 pp** (Opus 4.6 0.875 → Mixtral 0.271) versus **13.5 pp** on MT-Bench preference judging.

---

## 1 · Decision table — what to run, what it costs, how solid the evidence is

| Situation | Judge to use | Cost (measured) | What the evidence rests on | Where it is thin |
|---|---|---|---|---|
| **Verifiable task with an oracle** (tests, a binary to run, a checker) | Any model that can **execute against the oracle** — capability tier is not the variable. Judge = executor + a planted known-bad control | Compute, not tokens. Our own case: a peer-tier agent compiled and ran the candidate and measured **20.6 s / 3.58 GB** against TL 2 s / ML 256 MB — a defect no scoring judge found ([doc 07](lager-internal-representations.md), 2026-09-02) | `Measured` (own run) · JudgeBench Table 4: a judge's accuracy tracks the same model's *solver* accuracy (GPT-4o 54.6 solve / 56.6 judge; Claude-3.5-Sonnet 64.6 / 64.3) — without tools the judge is only as good as its ability to solve | Nothing thin: if you can run it, run it |
| **Preference / quality judging** (Likert or pairwise on coherence, helpfulness, style) | A mid-tier open model (llama-3.3-70B, qwen3-235B-2507, mistral-small-24B) **or the mean of three different cheap models**; a **different family from the generator**; position-swap if pairwise | Mine, per 1,000 items: llama-8B $0.02 · gemma-12B $0.04 · mistral-24B $0.06 · qwen3-235B $0.08 · llama-70B $0.12 · gpt-4o-mini $0.11 · **3-model ensemble $0.17** · Haiku 4.5 $0.81 · Sonnet 5 ≈ $1.87 and GPT-5.4 ≈ $1.60 (projected from 27 / 45 scored items — not a completed run) | `Measured` by me (n = 480, 30 docs): 70B / 235B / ensemble within ±0.02 of Haiku 4.5; `Measured` in 2604.13717 Table 4 (RewardBench 2, N ≈ 1,730): mini-class k = 8 ensemble **79.2–84.8 %** at 1.2–1.3× the cost of a single frontier call at **71.7–72.3 %**; Judge's Verdict (n = 1,994, 54 judges): Llama-3-70B ranks 1st, gpt-4o 29th, gpt-4o-mini 34th | Frontier-single vs cheap-ensemble **at full n on my task is partial** (27 / 45 items). On those items GPT-5.4 sits +0.04 to +0.09 above the best ensembles, CIs span zero |
| **High-volume offline filtering** (millions of rows, fixed criteria) | If you can label ~100–256 rows per slice: **train a small classifier / reward model** and stop paying per token. Otherwise the cheap ensemble above with a labelled audit set | One-off training; inference on a consumer GPU or CPU (2510.04633 §6) | `Measured` in primaries: topic adapters ρ ≥ 0.96 at k = 50 vs best prompted LLM 0.87–0.90 (2510.04633 Table 3); Skywork-Reward-V2-**Llama-3.1-8B** tops RewardBench 2 at **84.1** above gemini-2.5-pro 79.5 and claude-opus-4 76.5 (2506.01937 Table 3) | Not run by me. Adapters are valid **only for the topic and assessor they were fitted to** (2510.04633 §6, "no cross-topic transfer"); the 8B RM was trained on 26 M curated pairs — the label budget, not the parameter count, is what you are buying |
| **Production monitoring** (drift, regressions, policy) | Fixed-version open model for reproducibility; k = 3 of **different families**; position swap; a small labelled audit set to re-check agreement each release; escalate flagged slices, not everything, to a frontier judge | ≈ $0.2 per 1,000 rows + escalation volume | `Measured` components: test–retest ≥ 0.95 coexists with position bias > 0.10 in Qwen3-8B and Gemini 2.5 Flash (2606.19544 Table 3) — consistency is not validity; variance-based escalation was dominated by a plain mini k = 8 ensemble (2604.13717 §5) | The assembled pipeline is `Convention` — no primary measured this exact stack end to end |
| **Objective correctness without an oracle** (grading math / code / logic you cannot execute) | A **reasoning-tier** judge. Small fine-tuned judges collapse here | Frontier reasoning prices | `Measured`: JudgeBench Table 2 — o3-mini (high) 80.9 %, o1-preview 75.4 %, DeepSeek-R1 73.1 %, Claude-3.5-Sonnet 64.3 %, GPT-4o 56.6 %, Llama-3.1-8B 40.9 %, Claude-3-Haiku 33.1 %; Table 1 — PandaLM 13.1 %, Prometheus2-7b 34.9 %, JudgeLM-7B 25.1 % (random 50 %) | This is the one regime where the rule is true — and it is about *reasoning* tier, not size: o3-mini beats GPT-4o and Llama-405B |

```mermaid
flowchart TD
    Q["What are you judging?"] --> V{"Is there an oracle<br/>(tests, checker, binary)?"}
    V -- yes --> E["Run it. Judge = executor + planted known-bad.<br/>Tier irrelevant. (Measured: 20.6 s / 3.58 GB case)"]
    V -- no --> O{"Objective correctness<br/>(math / code / logic)?"}
    O -- yes --> R["Reasoning-tier judge.<br/>JudgeBench κ spread 60 pp; small fine-tuned judges < random"]
    O -- no --> P{"Labels available?<br/>(~100-256 per slice)"}
    P -- yes --> T["Train a small classifier / RM.<br/>Adapters ρ ≥ 0.96; 8B RM tops RewardBench 2"]
    P -- no --> M["Mid open model or mean of 3 cheap models,<br/>different family from generator, position-swap.<br/>Mine: 0.62 vs Haiku 0.60 at 1/5 the cost"]
```

## 2 · Trust boundary

**This rests on:**

1. **My own measurement, 2026-09-03 14:53–15:00 SGT** — SummEval coherence, the same 480 held-out summaries / 30
   documents and the same zero-shot prompt as the earlier golden-rubric run; 9 judge models via OpenRouter (capped key),
   temperature 0, seed 0, `max_tokens 10`, one `Score: N` line; instrument self-test **13/13** (harness) + **12/12**
   (ladder additions); planted known-good / known-bad controls **run per judge** — 7 of 9 separated all 4 pairs, Sonnet
   5 separated 2/2 scorable pairs and *refused* 2 garbled inputs (`finish_reason=content_filter`, reproduced on the
   Anthropic route), GPT-5.4 separated 5/5 scorable calls with 3 calls lost to HTTP 402; **4,800 judged items with 0 API
   failures and 0 parse failures** across the 10 conditions completed in this run (the gpt-4o-mini zero-shot and repeat
   rows are reused unchanged from the 13:51–14:08 golden-rubric run on the identical prompt and slice, not re-run);
   doc-cluster bootstrap, 2,000 resamples; two repeat runs for the noise floor. Harness, prompts, raw responses, logs:
   raw run data (not published) — `judge_ladder.py` (sha256 `7941ae9f…3980`), `out_ladder/results_*.jsonl`,
   `out_ladder/plant_*.json`, `out_ladder/final_summary.txt`, `out_ladder/ladder_report.json`, `out_ladder_*.log`.
2. **Primaries opened and read in their own tables**: Prometheus (§5.1, Fig. 4, Tables 3–5, App. J), Prometheus 2
   (Tables 2–4), PandaLM (§4, Tables 2, 12), 2510.04633 (§5.2–5.3, §6, Tables 3–4), MT-Bench (Tables 2, 3, 5, 6, 13,
   §3.3, App. D.3), JudgeBench (Tables 1–4, Fig. 4), RewardBench 2 (Table 3), 2604.13717 (Tables 2, 4, §5), Judge's
   Verdict 2510.09738 (Tables 2–3), Reliability-without-Validity 2606.19544 (Tables 1–3), Panickssery 2404.13076 (§2),
   Wataoka 2410.21819 (§4), RoPoLL 2606.30931 (§6 text), Skywork-Reward-V2 2507.01352 (abstract).

**Everything else below is context** — vendor claims about distilled judges, Jury-on-Demand, the judge-panel routing
paper — and was not verified to that standard.

**Evidence distribution, 36 load-bearing claims in the ledger (§10):** **29 Measured** (7 by me, 22 read in a primary's
own tables or text) · 3 Reported · 2 Convention · 2 Contested. The decision table rests on the Measured rows; the one
cell that depends on an incomplete measurement (frontier single vs cheap ensemble at full n) says so in the cell.

## 3 · Phase 0 — what had to be true before any source was opened

| Derivation | Consequence | What the data then showed |
|---|---|---|
| "Stronger judge" is three separable claims: **capability tier**, **task calibration** (trained on the label distribution), **tool access** (can execute an oracle) | Evidence on one component does not transfer to another; every claim must be tagged with which component it tests | Prometheus / PandaLM / adapters test *calibration*; JudgeBench tests *tier*; our 20.6 s case tests *tools*. The three give different answers — that is the finding, not a contradiction |
| No judge can measurably exceed inter-annotator agreement of the gold | Two judges both near the human ceiling cannot be ordered by a 0.015 gap | MT-Bench: GPT-4 85 % vs human-human 81 % and human-majority 90 % ceiling; Prometheus 0.897 vs 0.882 has no reported n of scores or CI |
| A k-sample ensemble of **one** model at temperature 0 with a fixed seed is the same sample k times; gains need independent errors | "k = 3 of the cheapest model" must use T > 0 or different models | Mine: 3 samples of llama-8B at T = 1 → **0.384**, no better than one T = 0 call (0.400); 3 *different* cheap models → **0.621** |
| Matched cost is trivial: cheap-to-frontier price ratios are 15–40× per token, so k = 3–5 cheap calls cost 1/5–1/10 of one frontier call | The only open question is agreement, never cost | Mine: 3-model ensemble $0.080 / 480 vs Haiku $0.39 vs Sonnet 5 ≈ $0.90 (projected) |
| Pearson / Spearman are invariant to monotone rescaling — a judge that is merely harsher cannot lose rank correlation | Score-distribution differences are not agreement differences | gpt-4o-mini never gave a 5 (mean 2.67) and still correlates 0.47; qwen3-235B mean 3.53, 0.58 |

## 4 · The three small-judge claims, re-graded from the tables

| # | Claim as circulated | What the primary's table actually says | n · scope · variance | Grade now |
|---|---|---|---|---|
| 1 | **Prometheus-13B Pearson 0.897 with humans vs GPT-4 0.882 on 45 customised rubrics** | True as printed (§5.1, Fig. 4): **45 instances** in total, sampled from Feedback Bench (unseen rubrics), Vicuna Bench and MT Bench, **math and coding excluded**; 9 crowd annotators in 3 groups, 45 instances each, paid $50 (App. J). GPT-3.5-Turbo 0.392. **No CI, no per-dataset numbers in text, no count of scored responses.** The same paper's Table 4 (320 responses per set, vs GPT-4-0613's own scores): Prometheus-13B **0.466 / 0.473 / 0.467** (Vicuna / MT / FLASK) against GPT-4-0613's self-agreement **0.925 / 0.952 / 0.835** — the authors write "it lacks behind GPT-4". The same lab's Prometheus 2 paper, Table 3, **FLASK with 2,000 human-scored responses**: Prometheus-13B **0.449**, GPT-4-1106 **0.679**, Claude-3-Opus 0.573, Prometheus-2-8x7B 0.555 | 45 instances · rubric-following on non-math prompts · none reported | 🔴 **Parity refuted by the same lab** — `Measured` (read in primary). The headline is a 45-instance figure; the larger human measurement puts the 13B judge 0.23 Pearson below GPT-4. Reported as parity by secondaries — inflation in the flattering direction, as usual |
| 2 | **PandaLM-70B beats GPT-4 on a 1K human-annotated test set** | Table 2: accuracy **0.6687 vs 0.6647** (+0.4 pp; binomial SE ≈ 1.5 pp at n = 1,000 — inside noise); F1 **0.6923 vs 0.6180** (+7.4 pp, carried by precision 0.740 vs 0.662); GPT-3.5 0.6296 / 0.582; PandaLM-7B 0.5926 / 0.546. Test set (§4): **1K items kept from 2.5K** after removing every item where 3 annotators disagreed (κ 0.85 / 0.86 / 0.88); responses from the **same five ~7B Alpaca-style models** (LLaMA-7B, Bloom-7B, Cerebras-6.7B, OPT-7B, Pythia-6.9B) that generated its 300K GPT-3.5-labelled training pairs; 105 ties / 422 / 472. Off-distribution: **JudgeBench Table 1 — PandaLM 13.14 % (random 50 %)**; Table 12 on unseen Llama-2 pairs: F1 0.68–0.69 against humans | 1,000 items · in-distribution, disagreement-filtered · none reported | 🟡 **In-distribution only** — `Measured` (read in primary). A scope problem, exactly as suspected: accuracy is a tie, the F1 win is in-distribution, and the same judge is below random on JudgeBench |
| 3 | **Per-topic LoRA adapters on 64–256 human judgments beat prompted LLM judges, system-level ρ > 0.94** | Table 3 (TREC DL20, 54 topics, ρ between system rankings from human vs predicted labels): monoT5 adapters t = 64 / 128 / 192 / 256 — **NDCG@50 0.96 / 0.96 / 0.96 / 0.97**, Prec@50 & Rec@50 0.98–0.99, RR@50 0.87–0.93, NDCG@10 0.84–0.89; Krippendorff α with human labels **0.81–0.88**. Best prompted LLMs (GPT-4o, GPT-OSS, Minimax-M1, Qwen3-Next, Ministral-3, two prompts, zero- and 8-shot): NDCG@50 **≤ 0.87**, α **0.32–0.58**; GPT-4o/UMBRELA α 0.539. Table 4 (paired one-sided t, n = 54): k = 50 **p < 0.001** for every comparison (survives Bonferroni 0.003); k = 10 p = 0.015–0.025 for 3 of 4 at t = 256 — **not** significant after correction. §5.3: "No clear pattern emerges favoring larger or reasoning-capable models … relevance assessment may be a calibration task rather than a reasoning task." §6 validity constraints: **no cross-topic transfer, no use inside a system, no distillation** — one adapter per topic per assessor | 54 topics · binary relevance · CIs and p-values reported | 🟢 **Holds, narrowly** — `Measured` (re-confirmed). "Per-topic" means one query and one assessor; the win is decisive at depth (k = 50) and suggestive at the top ranks (k = 10) |

## 5 · Is there direct evidence FOR the rule? — yes, in exactly one regime

| Benchmark (primary) | What is judged | Ordering the table gives | Does it track capability tier? |
|---|---|---|---|
| **MT-Bench** (2306.05685, Table 6, Chatbot Arena 3K votes) | Pairwise human preference | Non-tie agreement with humans: **GPT-4 87 %** (1,944 votes), Claude-v1 84 % (1,475), GPT-3.5 83 % (1,567). All-votes (ties + position flips counted): 64 % / 53 % / 54 %. Table 5/13 (MT-Bench, 58 expert labelers): GPT-4 vs human 85 %, human-human 81 %, human-majority vs human **90 %** (the ceiling) | **Weakly**: 3–4 pp on decided votes; the 10 pp all-votes gap is because weaker judges tie and flip more, not because they pick the wrong side |
| **JudgeBench** (2410.12784, Tables 1–2, 350 pairs, objective correctness) | Which of two GPT-4o responses is *correct* | o3-mini high **80.9**, o1-preview 75.4, DeepSeek-R1 73.1, Claude-3.5-Sonnet 64.3, Llama-405B 56.9, GPT-4o 56.6, Llama-70B 52.3, GPT-4o-mini 50.0, Gemini-1.5-pro 47.1, Llama-8B 40.9, Claude-3-Haiku 33.1; fine-tuned judges: PandaLM 13.1, JudgeLM-7B 25.1, Prometheus2-7b 34.9 — below random. But Skywork-Reward-**8B** 62.3 > GPT-4o 56.6 (Table 3) | **Strongly, for reasoning tier** — o3-mini > Llama-405B; and Table 4 shows judge accuracy ≈ solver accuracy for the same model. Size alone does not: an 8B trained RM beats GPT-4o |
| **RewardBench 2** (2506.01937, Table 3) | Best-of-4 preference incl. factuality, math, safety, precise IF | **Skywork-Reward-V2-Llama-3.1-8B 84.1** > LMUnit-qwen2.5-72b 82.1 > gemini-2.5-pro 79.5 > Skywork-V2-Qwen3-8B 78.4 > gemini-2.5-flash 77.7 > claude-opus-4 76.5 > claude-3-7-sonnet 75.4; Skywork-V2-Qwen3-**4B** 75.5, Llama-3.2-**3B** 74.7 | **No** — a 3B–8B trained classifier matches or beats every frontier generative judge listed. What it tracks is the label budget: V2 was trained on 26 M curated pairs (2507.01352) |
| **Judge's Verdict** (2510.09738, Tables 2–3; 1,994 RAG answer-accuracy items, 3 annotators each, 54 judges) | Answer accuracy vs ground truth | By correlation: Llama-3-70B **0.880**, Mixtral-8x22B 0.879, Gemma-3-27B 0.879, gpt-4.5 0.874, … claude-sonnet-4 14th (0.847), Qwen3-4B 30th (0.818), **gpt-4o 29th (0.818), gpt-5-chat 33rd (0.809), gpt-4o-mini 34th (0.804), Llama-3.1-8B 36th (0.800)**. Human-human κ 0.801; 27 judges reach "Tier 1" | **No** — the authors: "judge excellence is not solely dependent on model size but on specific training strategies" |
| **Reliability without Validity** (2606.19544, Table 2; 21 judges, 541K judgments, March–April 2026) | Cohen's κ vs human labels on three benchmarks | **MT-Bench κ**: Gemini 3.1 Pro 0.511, Opus 4.6 0.489, DeepSeek V3.2 0.486, Sonnet 4.6 0.484, Llama 3.3 70B 0.465, **GPT-5.4 0.457, GPT-4o 0.451**, Haiku 4.5 0.435, GPT-4.1-mini 0.432, Qwen3-8B 0.406, GPT-4o-mini 0.396, GPT-5.4-mini 0.376 — spread **13.5 pp**. **JudgeBench κ**: Opus 4.6 0.875, Gemini 3.1 Pro 0.841, Sonnet 4.6 0.782, Kimi K2.5 0.720, gpt-oss-120B 0.687, Haiku 4.5 0.653, GPT-5.4 0.606, GPT-4.1 0.487, GPT-5.4-mini 0.372, GPT-4o 0.309, Qwen3-8B 0.289, Llama 3.3 70B 0.283, Mixtral 0.271 — spread **60.4 pp** | **Only on objective correctness.** The paper's own line: "JudgeBench discriminates 4.5× more sharply than MT-Bench". Rankings shift by up to 14 positions across benchmarks |

```mermaid
flowchart LR
    subgraph PREF["Preference / quality judging"]
        A1["MT-Bench non-tie gap GPT-4 vs GPT-3.5: 4 pp"] --- A2["2026 κ spread across 21 judges: 13.5 pp"] --- A3["Judge's Verdict: Llama-3-70B rank 1, gpt-4o rank 29"] --- A4["Mine: 3 cheap models 0.62 vs Haiku 0.60"]
    end
    subgraph OBJ["Objective correctness, no oracle"]
        B1["JudgeBench: o3-mini 81 → Haiku-3 33"] --- B2["2026 κ spread: 60.4 pp"] --- B3["judge accuracy ≈ solver accuracy"]
    end
    PREF --> C1["tier is NOT the variable"]
    OBJ --> C2["reasoning tier IS the variable"]
```

## 6 · The biases — measured magnitudes, by judge tier

| Bias | Measurement (primary) | Magnitude | Strong judges too? | Reads as |
|---|---|---|---|---|
| **Self-enhancement** | MT-Bench §3.3, Fig. 3(b), ~3K votes: win-rate of the judge's own model vs humans | **GPT-4 +10 %**, **Claude-v1 +25 %**; GPT-3.5 none. Authors: "Due to limited data and small differences, our study cannot determine whether the models exhibit a self-enhancement bias" — uncontrolled, hedge kept | yes | `Measured`, hedged |
| | Wataoka et al. 2410.21819 §4, Chatbot Arena 33K dialogues, 8 evaluators, equal-opportunity metric | **GPT-4 0.520** (recall 0.945 when humans preferred its own answer vs 0.425 when they did not); Vicuna-13b and Koala-13b "significant"; three small models negative (under-rate themselves). Mechanism: lower-perplexity (familiar) text is preferred regardless of authorship | yes — the *strongest* model had the largest bias | `Measured` |
| | Panickssery et al. 2404.13076 §2–3 (summarisation) | GPT-4 recognises its own text at **73.5 %** vs 2 other LLMs + humans; self-preference rises linearly with self-recognition under fine-tuning; weaker models cannot distinguish themselves from stronger ones | yes | `Measured` |
| | JudgeBench Fig. 4 | Claude-3.5-Sonnet **64.3 % on GPT-4o pairs → 44.8 % on its own pairs**; GPT-4o 53.9 % on Claude pairs | yes | `Measured` — a judge is worst on its own family's hard cases |
| **Position** | MT-Bench Table 2 (80 near-identical GPT-3.5 pairs) | Consistency on swap: **GPT-4 65.0 %** (30 % prefer first), GPT-3.5 46.2 %, Claude-v1 23.8 % (75 % prefer first) | yes, less | `Measured` |
| | 2606.19544 Table 3, MT-Bench AB + BA | \|P(A) − 0.5\|: Gemini 2.5 Pro 0.002, Opus 4.6 0.004, Sonnet 4 0.008, Sonnet 4.6 0.015, Haiku 4.5 0.041, GPT-4o 0.045, GPT-4o-mini 0.047, **GPT-5.4 0.083**, DeepSeek V3.2 0.094, Gemini 2.5 Flash 0.125, Qwen3-8B 0.192 | yes — GPT-5.4 is worse than GPT-4o-mini; **does not track tier** | `Measured` |
| **Verbosity** | MT-Bench Table 3, "repetitive list" attack, 23 answers | Failure: **GPT-4 8.7 %**, GPT-3.5 91.3 %, Claude-v1 91.3 % | yes, much less | `Measured` |
| | 2606.19544 Table 3, Pearson(length, verdict) | **< 0.011 for all 21 judges** under a pairwise rubric, "in sharp contrast to the 20–40 % variance reported in 2023" | negligible everywhere now | `Measured` |

**Does self-enhancement justify Rule 2 ("different family, same tier")?** Yes, and cheaply: the measured magnitudes are
10–25 pp of win-rate (uncontrolled) and a 0.52 recall gap (controlled for human preference) in the *strongest* judge of
each study, and the cause (familiar-text preference) cannot be prompted away. Switching family costs nothing. Position
bias is handled by swapping, not by tier. Verbosity bias is no longer a reason to pick a frontier judge.

## 7 · What changed since May 2026 — the cheap-ensemble question

| Source (primary) | Design | Numbers | Grade |
|---|---|---|---|
| **2604.13717** *On Cost-Effective LLM-as-a-Judge Improvement Techniques* (Table 4; RewardBench 2 minus Ties, N = 1,700–1,746, best-of-4, T = 1.0, reasoning off; cost unit = one GPT-5.4 call) | Same prompt, vary model class and k | **Single frontier k = 1: GPT-5.4 71.7 % (1.0×), Sonnet 4.6 72.3 % (1.1×)**. **Mini k = 8: GPT-5.4-mini 79.2 % at 1.2×, Haiku 4.5 84.8 % at 1.3×**; + criteria 81.5 % / **85.8 %**. Nano k = 8: 71.4 % at **0.4×** — equals the single frontier call at 40 % of its cost. Full k = 8: 81.5 % / 82.7 % at 5.0–5.1×. Gain k = 1 → 8: +9.8 full, +14.4 mini, +19.1 nano; "most of the gain is captured by k = 3" | `Measured` (table opened). **This is the matched-cost comparison the earlier run had not seen settled: a small-model ensemble beats a single frontier judge by 7–13 pp at 1.2–1.3× its cost, and a nano ensemble ties it at 0.4×.** Haiku 4.5 k = 8 also beats Sonnet 4.6 k = 8 at a quarter of the price |
| **RoPoLL** 2606.30931 (AWS, June 2026; §6) | 13-judge pool, HelpSteer 2 / 3, UltraFeedback; robust (geometric-median) aggregation under injected contamination | "Any 3-judge committee (114–267 B forward-pass compute) beats a single 675 B judge at evaluation cost"; a 38 B 3-judge committee beats Mistral-Large-3 (675 B) by **1.31× RMSE on HelpSteer 2 under 30 % bimodal-random contamination**; clean-baseline premium ≤ 6.4 % relative RMSE | `Measured` (text) — headline is under synthetic corruption; the clean-data claim is the compute-matched one |
| **2606.19544** (Berkeley, June 2026) | 21 judges × 3 benchmarks × 3 protocols | As in §5–6. Also: Qwen3-8B and Gemini 2.5 Flash have test–retest ≥ 0.95 *and* position bias > 0.10 — reproducible and wrong | `Measured` |
| **Judge's Verdict** 2510.09738 (NVIDIA) | 54 judges vs 1,994 × 3 human labels | As in §5: open 27–70 B models top the table; frontier closed models mid-pack | `Measured` |
| **Jury-on-Demand** 2512.01786 (Wells Fargo) | Reliability predictors pick a per-item jury | "significantly higher correlation with human judgment than both single-judge and static-jury baselines" — numbers not read | `Reported` |
| **Stopping and Routing LLM Judge Panels** 2608.19802 (Aug 2026) | Copy / complement / specialist roles from a labelled audit set | A regime map, no single headline number | `Reported` |
| Vendor distilled judges (Galileo Luna-2, Future AGI) | Own benchmarks | "agreement with GPT-4o at 10–50× lower cost" | `Reported`, Tier 4 — not load-bearing |

## 8 · Measured — the judge ladder on SummEval coherence

```mermaid
flowchart LR
    D["SummEval, 100 articles × 16 summaries<br/>expert coherence 1–5 (mean of 3)"] --> S["split by DOCUMENT, seed 20260903<br/>dev 40 · test 30 · control 30<br/>(identical to the golden-rubric run)"]
    S --> T["held-out test: 30 docs / 480 items"]
    S --> C["control docs: 4 reference summaries<br/>+ word-shuffled garble of each = planted pairs"]
    C --> P["plant PER JUDGE: known-good must beat known-bad on every pair"]
    P --> J["same system prompt, same user prompt,<br/>T = 0, seed 0, max_tokens 10, 'Score: N'<br/>only the judge model varies"]
    T --> J
    J --> A["pooled Spearman / Kendall vs gold<br/>doc-cluster bootstrap CI (2,000×)<br/>paired Δ vs Haiku 4.5 · ensembles = mean score<br/>noise floor = verbatim repeat"]
```

**Instrument:** `judge_bench.py selftest` 13/13; `judge_ladder.py selftest` 12/12 (ensemble of identical members
reproduces the member; member + its reverse is flat and must not correlate; missing parse drops the item; unknown tag
must fail; perfect judge → CI [1, 1]).

**Planted controls (known-good reference summary vs its word-and-sentence-shuffled copy, 4 documents):**

| Judge | known-good | known-bad | Verdict |
|---|---|---|---|
| llama-3.1-8b-instruct | 4, 4, 5, 4 | 1, 2, 2, 2 | separates 4/4 |
| gemma-3-12b-it | 3, 4, 3, 3 | 1, 1, 1, 1 | 4/4 |
| mistral-small-3.2-24b | 4, 4, 4, 4 | 1, 1, 2, 1 | 4/4 |
| llama-3.3-70b-instruct | 4, 5, 5, 4 | 1, 1, 1, 1 | 4/4 |
| qwen3-235b-a22b-2507 | 4, 5, 4, 4 | 1, 1, 1, 1 | 4/4 |
| gpt-4o-mini | 3, 4, 3, 3 | 1, 1, 1, 1 | 4/4 |
| claude-haiku-4.5 | 4, 4, 4, 3 | 1, 1, 1, 1 | 4/4 |
| claude-sonnet-5 | 4, 4, 4, 3 | **refused**, 1, 1, **refused** | 2/2 scorable pairs separated; **2 of 4 garbled inputs refused** (`finish_reason=content_filter`, `native_finish_reason=refusal`, no usage billed) — reproduced with the provider pinned to Anthropic for doc 83 |
| gpt-5.4 (`reasoning: none`) | 5, 402, 402, 5 | 1, 1, 1, 402 | 5/5 scorable calls consistent; 3 calls lost to HTTP 402 (credit reservation), not to the model |

**Ladder — 480 held-out items, 30 documents, single zero-shot call per item:**

| Judge (OpenRouter id) | $/M in | Spearman ρ | 95 % CI (doc bootstrap) | Kendall τ | MAE | mean score | Δρ vs Haiku 4.5 [95 % CI] | cost / 480 | cost / 1K items |
|---|---|---|---|---|---|---|---|---|---|
| meta-llama/llama-3.1-8b-instruct | 0.05 | **0.400** | [0.310, 0.486] | 0.330 | 1.03 | 2.76 | −0.203 [−0.282, −0.126] | $0.010 | $0.021 |
| openai/gpt-4o-mini | 0.15 | **0.470** | [0.392, 0.550] | 0.398 | 0.93 | 2.67 | −0.131 [−0.197, −0.064] | $0.053 | $0.109 |
| google/gemma-3-12b-it | 0.05 | **0.564** | [0.487, 0.643] | 0.460 | 0.83 | 3.09 | −0.038 [−0.096, +0.018] | $0.018 | $0.037 |
| mistralai/mistral-small-3.2-24b | 0.075 | **0.566** | [0.491, 0.641] | 0.469 | 0.69 | 3.36 | −0.035 [−0.098, +0.023] | $0.027 | $0.055 |
| qwen/qwen3-235b-a22b-2507 | 0.087 | **0.576** | [0.512, 0.635] | 0.474 | 0.74 | 3.53 | −0.027 [−0.071, +0.020] | $0.036 | $0.075 |
| meta-llama/llama-3.3-70b-instruct | 0.10 | **0.591** | [0.521, 0.655] | 0.495 | 0.78 | 3.41 | −0.012 [−0.055, +0.035] | $0.055 | $0.115 |
| anthropic/claude-haiku-4.5 | 1.00 | **0.602** | [0.540, 0.666] | 0.500 | 0.76 | 3.27 | reference | $0.391 | $0.814 |
| **mean of 3: gemma-12b + mistral-24b + qwen3-235b** | — | **0.621** | [0.557, 0.685] | 0.486 | 0.65 | 3.33 | **+0.019 [−0.021, +0.058]** | $0.080 | $0.168 |
| mean of 5 sub-20-cent models (adds llama-8b, llama-70b) | — | **0.619** | [0.553, 0.682] | 0.476 | 0.67 | 3.23 | +0.016 [−0.021, +0.056] | $0.146 | $0.304 |
| mean of 3: llama-8b + gemma-12b + mistral-24b | — | 0.583 | [0.521, 0.647] | 0.454 | 0.73 | 3.07 | −0.019 [−0.063, +0.025] | $0.055 | $0.114 |
| **3 samples of llama-8b at T = 1 (seeds 1–3), mean** | 0.05 | **0.384** | [0.295, 0.470] | 0.297 | 0.95 | 2.81 | −0.219 [−0.297, −0.142] | $0.032 | $0.066 |

**Noise floor (verbatim repeats):** llama-8b — 88.3 % identical scores, ρ between runs 0.879, Δρ vs gold **+0.025
[−0.009, +0.058]**; gpt-4o-mini — 97.1 % identical, Δρ **−0.016 [−0.030, −0.002]**. Differences under ≈ 0.03 are
run-to-run noise on this slice.

**Readings:**

- **Capability tier buys agreement only at the bottom of the ladder.** llama-8B (0.40) and gpt-4o-mini (0.47) are
  clearly below Haiku; everything from a 12B open model upward is within ±0.04 of Haiku 4.5 and inside the CI. The 70B
  and 235B open models tie Haiku at 1/7 and 1/11 of its cost.
- **gpt-4o-mini ranks below three cheaper open models** (0.470 vs 0.564–0.576, a gap of ≈ 0.10 — three times the 0.03
  noise floor; paired Δ vs Haiku −0.131 [−0.197, −0.064] against −0.027 to −0.038 for the open models). A general
  benchmark rank did not predict this task.
- **Ensembling helps only when the members are different models.** Three different cheap models: **0.621**, above Haiku
  by +0.019 (CI spans zero — a tie, at 21 % of Haiku's cost). Three T = 1 samples of the same 8B model: **0.384**, no
  better than one T = 0 call — the Phase 0 derivation held. 2604.13717's k = 8 same-model gains came at T = 1.0 with a
  1–10 scale on a four-way task; on a 1–5 Likert single call the same-model variance is not useful signal.
- **Score-scale differences are large and invisible to Spearman:** gpt-4o-mini never gave a 5; qwen3-235B gave 97. Rank
  agreement, not calibration, is what this table measures.

**Partial frontier results (labelled partial — the capped account ran out of credit at $70.08 / $70.00):**

| Frontier judge | Items scored (docs) | ρ on those items | Cheap comparators **on the same items**, paired Δ (comparator − frontier) [95 % CI] | Projected cost / 480 |
|---|---|---|---|---|
| anthropic/claude-sonnet-5 | **27** of 480 (4 docs; 2 further real summaries refused by the content filter) | 0.646 | mistral-24b 0.642, **Δ +0.01 [−0.13, +0.20]**; llama-70b 0.284, Δ −0.36 [−0.97, +0.09]; Haiku 0.431, Δ −0.25 [−0.58, −0.05]; 3-model ensemble 0.442, Δ −0.19 [−0.33, −0.08] | ≈ $0.90 ($1.87 / 1K) |
| openai/gpt-5.4, `reasoning: none` | **45** of 480 (7 docs) | 0.669 | 3-model ensemble 0.625, **Δ −0.04 [−0.22, +0.14]**; qwen3-235b 0.595, Δ −0.09 [−0.26, +0.03]; Haiku 0.579, Δ −0.12 [−0.25, −0.03]; mistral-24b 0.563, Δ −0.10 [−0.32, +0.07]; llama-70b 0.356, Δ −0.30 [−0.50, −0.17] | ≈ $0.77 ($1.60 / 1K) |

On 4–7 documents the CIs are ±0.2 or wider; these rows can neither confirm nor rule out a frontier advantage over the
cheap ensemble. **They are not in the decision table's evidence column.** The harness resumes from the saved rows;
completing both conditions needs ≈ $1.60 of credit on the capped account.

**Spend and bounds:** account usage 69.287 → 70.083 (**$0.80**) for 10 completed conditions (4,800 items), 9
planted-control runs, 6 probes and the two partial frontier runs; every request had a 30 s connect / 180 s read timeout,
every condition a 1,500 s wall-clock bound and a $2.50 halt, the whole ladder a `perl alarm` guard; 8 workers for the
cheap models; completed conditions took 46–115 s each. Public SummEval rows only; capped key only.

## 9 · Disagreements — kept, not averaged

| Question | Position A | Position B | What settles it |
|---|---|---|---|
| Can a 13B judge match GPT-4 on human correlation? | Prometheus §5.1: 0.897 vs 0.882 (45 instances) | Prometheus 2 Table 3, same lab: 0.449 vs 0.679 (2,000 responses); Prometheus 1 Table 4: 0.47 vs GPT-4's 0.95 self-agreement | n. The larger measurement wins; the 45-instance figure has no variance and excluded math and coding |
| Does judge quality track model tier? | JudgeBench (objective correctness): yes, 48 pp between o3-mini and Claude-3-Haiku; 2026 κ spread 60 pp | Judge's Verdict (answer accuracy vs 3 humans, n = 1,994): Llama-3-70B 1st, gpt-4o 29th; RewardBench 2: 8B RM tops frontier; mine: 12B–235B open models tie Haiku | Both are right about their task. Tier matters when the judge must *solve* (reasoning); it does not when the judge must *calibrate* to a human label distribution |
| Does ensembling a cheap model substitute for a frontier judge? | 2604.13717: mini k = 8 at 1.2× cost beats full k = 1 by +7.5 to +12.5 pp (T = 1.0, 1–10 scale, best-of-4) | Mine: 3 T = 1 samples of one 8B model gain nothing (0.384 vs 0.400); 3 *different* cheap models gain +0.04 to +0.06 over their best member and tie Haiku | The members must be independent. Same-model sampling works when the score has resolution and the task is comparative; on a 1–5 single-answer scale use different models |
| Is self-enhancement real? | MT-Bench: observed (+10 %, +25 %) but "our study cannot determine" | Wataoka: GPT-4 0.520 on 33K human-labelled pairs; Panickssery: causal link to self-recognition | The controlled studies. It is real, largest in the strongest judge, and cheap to avoid |

## 10 · Evidence ledger

| # | Claim | Grade | Source |
|---|---|---|---|
| 1 | Prometheus-13B 0.897 vs GPT-4 0.882 on 45 instances, 9 annotators, no CI | Measured (primary §5.1, Fig. 4, App. J) | 2310.08491 |
| 2 | Prometheus-13B vs GPT-4-0613 scores: 0.466 / 0.473 / 0.467 vs GPT-4 self-agreement 0.925 / 0.952 / 0.835 | Measured (Table 4) | 2310.08491 |
| 3 | Prometheus-13B 0.449 vs GPT-4-1106 0.679 vs humans on FLASK, 2,000 responses | Measured (Table 3) | 2405.01535 |
| 4 | PandaLM-70B acc 0.6687 vs GPT-4 0.6647; F1 0.6923 vs 0.6180; n = 1,000 in-distribution, disagreement-filtered from 2.5K | Measured (§4, Table 2) | 2306.05087 |
| 5 | PandaLM 13.14 % on JudgeBench (random 50 %) | Measured (Table 1) | 2410.12784 |
| 6 | Topic adapters t = 64–256: NDCG@50 ρ 0.96–0.97, α 0.81–0.88; best LLM NDCG@50 ≤ 0.87, α 0.32–0.58; k = 50 p < 0.001; k = 10 not significant after correction | Measured (Tables 3–4) | 2510.04633 |
| 7 | Adapters valid for one topic and one assessor only; "calibration task rather than a reasoning task" | Measured (§5.3, §6) | 2510.04633 |
| 8 | MT-Bench Arena non-tie agreement 87 / 83 / 84 % (GPT-4 / GPT-3.5 / Claude-v1); all-votes 64 / 54 / 53 % | Measured (Table 6) | 2306.05685 |
| 9 | GPT-4 vs human 85 %, human-human 81 %, human-majority ceiling 90 % | Measured (Tables 5, 13) | 2306.05685 |
| 10 | Self-enhancement +10 % GPT-4, +25 % Claude-v1, "cannot determine" | Measured (§3.3) | 2306.05685 |
| 11 | Position consistency 65.0 / 46.2 / 23.8 %; verbosity failure 8.7 / 91.3 / 91.3 % (n = 23) | Measured (Tables 2–3) | 2306.05685 |
| 12 | JudgeBench Table 2 ordering; fine-tuned small judges below random; 8B RM 62.3 > GPT-4o 56.6; judge ≈ solver | Measured (Tables 1–4) | 2410.12784 |
| 13 | Claude-3.5-Sonnet 64.3 % → 44.8 % on its own pairs | Measured (Fig. 4 text) | 2410.12784 |
| 14 | RewardBench 2: Skywork-V2-Llama-3.1-8B 84.1 > gemini-2.5-pro 79.5 > claude-opus-4 76.5; 3B–4B RMs ≈ claude-3-7-sonnet | Measured (Table 3) | 2506.01937 |
| 15 | Skywork-Reward-V2 trained on 26 M curated pairs from SynPref-40M, 0.6B–8B | Measured (abstract of primary) | 2507.01352 |
| 16 | 2604.13717 Table 4: full k = 1 71.7 / 72.3 %; mini k = 8 79.2 % at 1.2×, Haiku 4.5 k = 8 84.8 % at 1.3×; nano k = 8 71.4 % at 0.4×; gains +9.8 / +14.4 / +19.1; k = 3 captures most | Measured (Table 4, §5) | 2604.13717 |
| 17 | Judge's Verdict: Llama-3-70B 0.880 rank 1; gpt-4o 29, gpt-5-chat 33, gpt-4o-mini 34, Llama-8B 36; human κ 0.801 | Measured (Tables 2–3) | 2510.09738 |
| 18 | 2026 κ spread: MT-Bench 13.5 pp, JudgeBench 60.4 pp; per-judge κ as in §5 | Measured (Table 2) | 2606.19544 |
| 19 | 2026 position bias 0.002–0.192, GPT-5.4 0.083 > GPT-4o-mini 0.047; verbosity < 0.011 for all 21 | Measured (Table 3) | 2606.19544 |
| 20 | GPT-4 self-preference 0.520 (recall 0.945 vs 0.425), 33K Arena pairs | Measured (§4.3) | 2410.21819 |
| 21 | GPT-4 self-recognition 73.5 %; self-preference linear in self-recognition | Measured (§2–3) | 2404.13076 |
| 22 | RoPoLL: 3-judge 38 B committee beats 675 B single judge by 1.31× RMSE under 30 % contamination; any 3-judge committee beats 675 B at evaluation cost | Measured (§6 text) | 2606.30931 |
| 23 | **Mine:** ladder ρ 0.400 → 0.602 as in §8, CIs, costs | Measured (me) | `out_ladder/final_summary.txt` |
| 24 | **Mine:** 3-different-model ensemble 0.621, Δ vs Haiku +0.019 [−0.021, +0.058] at 21 % of cost | Measured (me) | `out_ladder/ladder_report.json` |
| 25 | **Mine:** 3 T = 1 samples of llama-8b 0.384 — no gain | Measured (me) | same |
| 26 | **Mine:** noise floor Δ +0.025 / −0.016 on repeats | Measured (me) | same |
| 27 | **Mine:** Sonnet 5 refuses 2 of 4 garbled inputs and 2 of 29 real summaries (content filter) | Measured (me) | `out_ladder/plant_sonnet5.json`, `results_sonnet5.jsonl` |
| 28 | **Mine:** frontier vs cheap on 27 / 45 items — inconclusive | Measured (me), **partial** | `out_ladder/final_summary.txt` |
| 29 | **Own prior run:** executor-judge found a 20.6 s / 3.58 GB defect a scoring judge did not | Measured (me, 2026-09-02) | doc 07 |
| 30 | Jury-on-Demand beats single and static juries | Reported (abstract) | 2512.01786 |
| 31 | Judge-panel routing regime map; vendor distilled-judge cost claims | Reported (abstract / vendor) | 2608.19802; Tier-4 blogs |
| — | "Different family, same tier" as a rule; production-monitoring stack as assembled in §1 | Convention, supported by rows 10, 13, 19–21 | — |
| — | Whether a 13B judge equals GPT-4 on human correlation; whether same-model sampling ensembles help on Likert scoring | Contested — see §9 | — |

## 11 · Limitations and Unknowns — classified

| Unknown | Kind | What would settle it |
|---|---|---|
| Single frontier judge vs cheap ensemble at matched cost **on my task, full n** | **Access** — the capped OpenRouter account hit $70.08 / $70.00 mid-run; the unlimited key is forbidden by the task; I did not substitute the Anthropic API because it was not authorised for this spend | ≈ $1.60 of credit on the capped account; `python3 judge_ladder.py run sonnet5` and `run gpt54` resume from the saved rows, then `analyze` |
| Whether the 3-model ensemble's +0.019 over Haiku is real | Unknowable at this n — inside the noise floor and the CI; 30 documents give ±0.04 | More documents (SummEval has 100; 70 are used for dev/control here), or a second dataset |
| Does the topic-adapter result transfer beyond binary relevance? | Method — I found no study and did not search exhaustively | A search for adapter-style judges on preference / Likert tasks; or fit one on SummEval dev (640 labelled rows) and score the test slice |
| Self-enhancement magnitude under a fully controlled design | Unknowable per MT-Bench's authors ("cannot easily rephrase a response to fit the style of another model without changing the quality"); partly resolved by Wataoka's human-anchored metric | Accept the 0.52 recall gap as the working number |
| Vendor distilled-judge agreement claims | Access — internal benchmarks | Their eval sets, or your own audit set |
| One task, one dimension, one prompt, score-only output | Method — chose the fixed harness for comparability with the earlier run | Repeat on a pairwise task with position swap; on a task with an objective label |
| OpenRouter provider variance | Measured but not controlled — llama-70b was served by 10 providers, qwen3-235b by 10, others by 1–3; scores are per-call recorded | Pin `provider.order` per model and rerun |

**Scope of every number I measured:** SummEval coherence only; 480 summaries of 30 CNN/DailyMail articles; expert-label
ceiling is low (coherence was SummEval's most-disagreed dimension); zero-shot single call; rank agreement, not
calibration; costs are OpenRouter list prices on 2026-09-03.

## 12 · Sources

**Primary, opened and read in their tables/text:** [Prometheus 2310.08491](https://arxiv.org/abs/2310.08491) ·
[Prometheus 2 2405.01535](https://arxiv.org/abs/2405.01535) · [PandaLM 2306.05087](https://arxiv.org/abs/2306.05087) ·
[Topic-specific classifiers 2510.04633](https://arxiv.org/abs/2510.04633) · [MT-Bench
2306.05685](https://arxiv.org/abs/2306.05685) · [JudgeBench 2410.12784](https://arxiv.org/abs/2410.12784) · [RewardBench
2 2506.01937](https://arxiv.org/abs/2506.01937) · [Cost-effective judge techniques
2604.13717](https://arxiv.org/abs/2604.13717) · [Judge's Verdict 2510.09738](https://arxiv.org/abs/2510.09738) ·
[Reliability without Validity 2606.19544](https://arxiv.org/abs/2606.19544) · [RoPoLL
2606.30931](https://arxiv.org/abs/2606.30931) · [Panickssery et al. 2404.13076](https://arxiv.org/abs/2404.13076) ·
[Wataoka et al. 2410.21819](https://arxiv.org/abs/2410.21819) · [Skywork-Reward-V2
2507.01352](https://arxiv.org/abs/2507.01352) · dataset [mteb/summeval](https://huggingface.co/datasets/mteb/summeval) ·
own run: raw run data (not published) · own prior measurement: [doc 07](lager-internal-representations.md), [doc
10](rubric-induction.md).

**Context only (abstract or secondary):** [Jury-on-Demand 2512.01786](https://arxiv.org/abs/2512.01786) · [Stopping and
Routing Judge Panels 2608.19802](https://arxiv.org/abs/2608.19802) · [Debate helps weak judges
2605.27483](https://arxiv.org/abs/2605.27483) · [Aggregating weak verifiers for layout
2606.05268](https://arxiv.org/abs/2606.05268) · OpenRouter model list and pricing, fetched 2026-09-03 · vendor posts
(Future AGI, Galileo) — Tier 4.

PDFs and extracted text for every primary are in the session scratchpad (`scratchpad/pdf/*.txt`); the fetch and
extraction commands are in the session log.
