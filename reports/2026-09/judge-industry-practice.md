# LLM-as-judge in industry: what is preached, what is shipped, what we measured — verified against source

> **Evidence status, added 2026-12-10.** The numbers in this report are **unverified** in this repository: its raw run
> data is not published, so no test here recomputes them. See
> [evidence, Unverified](../../docs/evidence.md#unverified).

**Date:** 2026-09-04 · **Method:** a deep-research skill on Fable 5.1 — Phase 0 predictions written before any search
(`scratchpad/phase0-predictions.md`), Phase 3.5 instrument control, Phase 6 measurement over cloned source · **Time
box:** cut from 2 h to 45 min mid-run (01:03–01:48 SGT); the dissent section and the "what to test next" ranking were
dropped on the coordinator's instruction · **Spend:** $0 — no API calls, no Bedrock, no GPU; everything below is read
from cloned source and fetched primary pages

**Question (verbatim):** *"about how to use llm as judge from standard industry, community, big compay"* — sharpened to: **when big companies, eval vendors and practitioners run LLM judges, what do they document doing, what do they actually ship as defaults, and where does that agree or disagree with what this project measured on 2026-09-03?**

**Verdict in one line:** **"Standard practice" splits into three things that disagree.** Published guidance (OpenAI,
Anthropic, Google) names position bias, reasoning-first and human-label calibration; the shipped defaults of 15 open
judge libraries implement almost none of it — **0 of 14 plant a known-bad control, 1 of 14 swaps pair order by default
(FastChat, a research artefact), 0 of 14 measure a noise floor by default, 7 of 12 leave the judge temperature at the
provider default, and 4 ship score-before-reasoning as the default** — while the one big-company practice that agrees
with our measurements (calibrate on 50–100 human labels: Databricks/MLflow MemAlign, Ragas `align`, TruLens
`FewShotOptimizer`) is an opt-in nobody turns on for you. The single largest documented contradiction with our own
numbers is OpenAI's *"use the most capable model to grade if you can"*: on our 480-item ladder three sub-20-cent models
tied Claude Haiku 4.5 at one-fifth the cost.

---

## 0 · Trust boundary

**This rests on:**

1. **Source read directly** in 15 repositories shallow-cloned 2026-09-04 01:06 SGT, pinned by commit: openai/evals
   `8eac7a7` (2026-04-14) · lm-sys/FastChat `587d5cf` (2025-06-02) · langchain-ai/openevals `bdb122e` (2026-08-20) ·
   langchain-ai/langsmith-sdk `abf10e8` (2026-09-02) · confident-ai/deepeval `077c81b` (2026-09-03) · wandb/weave
   `499eaba` (2026-09-02) · explodinggradients/ragas `298b682` (2026-02-24) · truera/trulens `5c69547` (2026-09-03) ·
   braintrustdata/autoevals `b0e1055` (2026-07-24) · promptfoo `81eac06` (2026-09-03) · mlflow `647a94d` (2026-09-03,
   sparse: `mlflow/genai/judges`) · Azure/azure-sdk-for-python `b5a5a87` (2026-09-03, sparse:
   `azure-ai-evaluation/_evaluators`) · googleapis/python-aiplatform `7c94277` (2026-09-01, sparse:
   `vertexai/preview/evaluation`) · UKGovernmentBEIS/inspect_ai `65173c1` (2026-09-03) · Arize-ai/phoenix `64f6c60`
   (cloned, **not read** — see Unknowns). Every matrix cell cites file:line in that checkout. No third-party code was
   executed.
2. **Primary pages opened and grepped as text** (fetched 01:06–01:13 SGT): OpenAI *Evaluation best practices* ·
   Anthropic *Define success criteria and build evaluations* · Google *Configure a judge model* (Vertex/Agent Platform)
   · Microsoft *General purpose evaluators* · Databricks *Significant improvements to the built-in LLM judges* blog ·
   AWS Bedrock *LLM-as-a-judge* job page.
3. **This project's own measurements** (doc 10 and doc 12, 2026-09-03): 13 conditions and a 9-judge ladder on 480
   held-out SummEval items, planted controls per judge, noise floor by verbatim repeat.

**Everything else is context** — the MemAlign blog figures, Meta's Self-Taught Evaluator protocol, Shopify's human-swap
check, and the dissent papers (fetched, not read) are `Reported` or `Unknown` and carry no weight in §5.

**Evidence distribution, 45 load-bearing claims in the ledger (§7): 33 Measured (27 read in source or a primary's own
text, 6 from this project's own runs) · 5 Reported · 7 Unknown.** The matrix (§1) and the contradictions (§4) rest only
on the Measured rows.

---

## 1 · The practice matrix — library × practice, shipped defaults

Legend: **D** = on by default · **O** = shipped as an option, off by default · **—** = absent (judge path read; see §2
for how negatives were checked) · **n/a** = not applicable (no pairwise judge in the module) · **?** = not checked in
the time box (`Unknown / Method`). File paths are relative to each clone.

| Library (commit) | 1 Planted known-bad control | 2 Blind / randomised order | 3 Position swap (both orders) | 4 Repeat run / noise floor | 5 Held-out split | 6 Few-shot slot | 7 Multi-model ensemble | 8 Calibrate on human labels | a Reasoning before score | b Logprobs | c Judge temperature |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **openai/evals** `8eac7a7` | — | — | — `battle.yaml:1-25` fixed order; `classify.py` + `classify_utils.py` read in full, no swap | — | — | — no slot | — judge is the *last* completion fn only, `classify.py:30-32` | **O** `metaeval` scores judge choice vs labelled `choice` → `metascore`, `classify.py:25,96-98,123-125`; 3 registry evals use it | **D in registry**: 48 of 53 `eval_type` declarations are `cot_classify` (reason first, `classify_utils.py:19-22`); `classify_cot` (answer first) 2; library default `eval_type=None` appends nothing | — | **unset** → provider default; only `max_tokens` set, `classify.py:34-36` |
| **FastChat / MT-Bench** `587d5cf` | — | — (both orders, deterministic) | **D** `run_judge_pair` called twice with answers reversed, `common.py:326-329` | — | — | — | — | — | **D** pair-v2 system prompt: explanation, then verdict; also instructs "avoid any position biases" | — | **0**, `common.py:167,271` |
| **openevals** `bdb122e` | — | — | n/a (0 pairwise code in `llm.py`) | — | — | **O** `few_shot_examples`, `llm.py:160,241-247` | — | — (server-side in LangSmith, see next row) | **D** `use_reasoning=True`, schema order `reasoning` → `score`, must end "Thus, the score should be", `llm.py:101-110,556` | — | **unset** (0 occurrences) → provider default |
| **langsmith-sdk** `abf10e8` | — | **O** `evaluate_comparative(randomize_order=False)`, `_runner.py:681,943-944` | — (randomises one order; no both-orders call found) | — | — | **O** server: `num_few_shot_examples`, `online_llm_evaluator.py:19` | — | **O** server: `corrections_dataset_id`, `use_corrections_dataset`, `online_llm_evaluator.py:15,25` | **—** `include_explanation=False`; schema is `score` then `explanation`, `llm_evaluator.py:18,29,38-63`; class deprecated in favour of openevals, `:79-81` | — | **unset**, model `"gpt-4o"`, `llm_evaluator.py:90` |
| **deepeval** `077c81b` | — | **D** (ArenaGEval) contestants shuffled and given shuffled fake names, `arena_g_eval/utils.py:69-70,95-97` | — one masked judge call per case in the randomised order; no reverse-order call, `arena_g_eval.py:97-107` | ? | ? | ? | ? | ? (23 files match `align` or `calibrat`, unread) | **D** G-Eval auto-generates its own evaluation steps when none are given, `g_eval.py:145-146,256-258`; reason/score order not verified | **D** `top_logprobs=20`, probability-weighted score when the model supports it, `g_eval.py:59,87,312-318`, `utils.py:337-383` | **0.0**, `models/llms/openai_model.py:102` (forced to 1 where unsupported, `:111`) |
| **weave** `499eaba` | — | — | n/a | — | — | — no slot | — | ? (21 files, unread) | **—** nothing enforced; prompt is the user's, `llm_as_a_judge_scorer.py:66-74` | — (hits are chat-client types only) | **unset** `temperature: float or None = None`, `llm_structured_model.py:61`; a `DEFAULT_TEMPERATURE = 0.7` constant exists, `default_models.py:13`, with no use found in `scorers/` |
| **ragas** `298b682` | — | — | n/a | **O** n-sample aggregation: `get_temperature(n)`, `llms/base.py:71`; `ensembler.from_discrete`, `_context_recall.py:152` (default n not verified) | **O** `align_and_validate(test_size=0.2)` → `train_test_split`, `metrics/base.py:1285-1310` | **D** examples shipped inside prompts, `_faithfulness.py:40,77`, `pydantic_prompt.py:87` | — (same-model samples) | **O** `train`/`align`, `metrics/base.py:307,1310` | **D** per-statement `reason` before `verdict`, `_faithfulness.py:59-61` | — | **0.01**, `llms/base.py:80,90,104` |
| **trulens** `5c69547` | — | — | n/a | — (no `n_samples`/`repeat` in `llm_provider.py`, `feedback.py`) | ? | **O** `FewShotOptimizer`, `optimize.py:121,227` | **O** `Jury`: mean / median / trimmed_mean / majority_vote / weighted_mean, default mean, `jury.py:30-80` | **O** `GroundTruthAgreement` with `cohen_kappa_score`, `groundtruth.py:14,261` | **O** `generate_score_and_reasons` / `_with_cot_reasons`; plain `generate_score` returns score only, `llm_provider.py:208-222,316-322` | — | **0.0**, `llm_provider.py:208,322` |
| **autoevals** (Braintrust) `b0e1055` | — | — | — `templates/battle.yaml` fixed order; no shuffle/swap in `llm.py` | — | — | — | — | ? (3 files, unread) | **D** `use_cot=True`, `llm.py:341,367`; reasoning inside the `select_choice` tool call, `llm.py:82-88` | — | **None** → provider default, `llm.py:7,155-166,343`; `DEFAULT_MODEL = "gpt-5-mini"`, `:92` |
| **promptfoo** `81eac06` | — | — `select-best` passes outputs in the given order, ties broken by index, `matchers/comparison.ts:38,81-82,176` | — | ? | ? | — | ? | ? (54 files, unread) | **—** `DEFAULT_GRADING_PROMPT` asks for `"score"` then `"reason"`, `prompts/index.ts:307-308,319` | ? | ? |
| **mlflow** `647a94d` | — | — | n/a | — | — (`align` takes traces, no split) | — | — | **O** `align()`; default optimizer `MemAlignOptimizer`, `judges/base.py:107-140`, `judges/utils/__init__.py:44-52` | **—** `generate_rationale_first=False` → fields `[result, rationale]`, `instructions_judge/__init__.py:101,406-408` | — | **unset** → provider default (temperature appears only in docstrings) |
| **Azure `azure-ai-evaluation`** `b5a5a87` | — | — | n/a | — | — | — | — | — | **D** "The reasoning should always precede the score", `_relevance/relevance.prompty:51` | — | **0.0** in every prompty header, `relevance.prompty:7`, `groundedness_*.prompty:7`, `coherence.prompty:7` |
| **Vertex SDK (preview)** `7c94277` | — | — | **O** `flip_enabled`, default `False`, `metric_utils.py:241`, `_schema.py:126-127`; docs: "half of the calls to the judge model flips" | **O** `sampling_count` 1–32, default 1, `_evaluation.py:162-167`, `predefined_rubric_metrics.py:50` | — | — | — | — | **mixed** pairwise template: STEP 4 output the preference, STEP 5 output the reasoning, `_default_templates.py:87-88` (verdict first); pointwise asks for step-by-step explanation, `:24`, order unverified | — | n/a (service-side) |
| **inspect_ai** `65173c1` | — | — | n/a | **O** task-level `epochs` with reducers, `_eval/task/task.py:100`, `_eval/task/epochs.py:4` | — | — | **O** `model=[...]` → `multi_scorer`, reducer `"majority"`, `_model.py:43,123,218-219` | — | **D** default instructions: reason step by step, then `GRADE: $LETTER`, `_model.py:405-411` | — (hits are perplexity scorers) | **unset** |
| **phoenix** `64f6c60` | ? | ? | ? | ? | ? | ? | ? | ? | **D** explanation requested by default, `include_explanation: bool = True`, `llm/wrapper.py:314,453,514`; order vs label not verified | ? | ? — only `llm/wrapper.py` read |

### Counts (over the 14 libraries read)

| Practice we measured as load-bearing | Default | Option | Absent / n/a | Not checked |
|---|--:|--:|--:|--:|
| 1 Planted known-bad control | **0** | **0** | 14 | 0 |
| 2 Blind / randomised order | 1 (DeepEval arena) | 1 (LangSmith) | 12 | 0 |
| 3 Position swap, both orders | **1** (FastChat) | 1 (Vertex, off) | 5 absent among the 7 that ship a pairwise judge (openai/evals, autoevals, promptfoo, LangSmith, DeepEval); 7 n/a | 0 |
| 4 Repeat run / noise floor | **0** | 3 (Vertex `sampling_count=1`, Ragas n, inspect `epochs`) | 9 | 2 |
| 5 Held-out split | 0 | 1 (Ragas) | 11 | 2 |
| 6 Few-shot slot | 1 (Ragas) | 3 (openevals, LangSmith, TruLens) | 9 | 1 |
| 7 Multi-model ensemble | 0 | 2 (TruLens Jury, inspect multi_scorer) | 11 | 1 |
| 8 Calibrate on human labels | 0 | 5 (MLflow MemAlign, Ragas, TruLens, LangSmith server, openai/evals metaeval-measure) | 5 | 4 |
| a Reasoning before score | 9 (incl. Phoenix, order unverified) | 1 | **4 score-first** (LangSmith, MLflow, promptfoo, Vertex pairwise) | 0 |
| b Logprob-weighted score | 1 (DeepEval) | 0 | 12 | 1 |
| c Temperature | 5 pin 0 / 0.01 | — | **7 leave provider default** | 2 |

```mermaid
flowchart LR
    G["PUBLISHED GUIDANCE<br/>OpenAI · Anthropic · Google<br/>names position bias, reason-first,<br/>calibrate on human labels"] --> S["SHIPPED DEFAULTS, 14 libs read<br/>planted control 0/14<br/>swap default 1/14<br/>noise floor default 0/14<br/>calibration default 0/14<br/>score-before-reason 4/14"]
    S --> P["WHAT WE MEASURED 2026-09-03<br/>plant separated 4/4 per judge<br/>noise floor -0.016 at T=0<br/>3 cheap models tie Haiku at 1/5 cost<br/>judge's own rubric -0.023"]
    G -. "guidance vs shipped: the gap" .-> S
    S -. "shipped vs measured: contradictions in section 4" .-> P
    style G fill:#36C5F0,color:#000
    style S fill:#ECB22E,color:#000
    style P fill:#2EB67D,color:#fff
```

---

## 2 · Phase 3.5 — the instrument, and where it failed

| Step | What was done | Result |
|---|---|---|
| Definition written before grepping | one sentence per practice in `phase0-predictions.md §0.6` (e.g. *position swap = the library issues the judge call in both A/B and B/A orders and reconciles*) | fixed before any repo was opened |
| Sensitivity control (must pass) | grep `swap\|flip` over FastChat, the reference position-swap implementation | 🔴 **FAILED** — 4 files matched, none in `fastchat/llm_judge/`; the implementation names the two orders `g1`/`g2` (`common.py:326-345`). The grep has a false negative on the positive control |
| Specificity control (must fail) | grep `swap\|flip` over Azure `azure-ai-evaluation` | passed only by reading: the hits are text-perturbation enum values `CHARACTER_SWAP`, `FLIP` (`_common/onedp/models/_enums.py:48,60`), unrelated to judging |
| Consequence | every **—** cell for practice 3 was set by reading the pairwise code path (`classify.py`, `classify_utils.py`, `battle.yaml`, `comparison.ts`, `llm.py`), never from grep | cells that could not be read in the time box are **?**, not **—** |
| Planted-control negatives | second-pass grep with a different vocabulary (`canary`, `known_bad`, `sanity_check`, `planted`, `golden_control`) over every judge directory | 1 hit, a TruLens rubric sentence mentioning "sanity checks" (`templates/agent.py:80`) — not a feature. A control under a name neither vocabulary contains would still be missed; that is the residual risk on row 1 |

**What this means for the counts:** the *absent* cells for practice 3 are read, not grepped. The *absent* cells for
practices 1, 4, 5, 7 rest on reading the core judge file plus two grep vocabularies; a feature hidden in a file I did
not open would be missed. Where I did not open enough to be confident the cell says **?**.

---

## 3 · What the big companies document — primaries opened

| Company · page (opened 2026-09-04) | What it says, quoted | Position bias | Calibration / human agreement | Judge model advice |
|---|---|---|---|---|
| **OpenAI** · *Evaluation best practices* (developers.openai.com) | "Challenges: Position bias (response order), verbosity bias (preferring longer responses). Recommendations: Use pairwise comparison or pass/fail for more reliability. Use the most capable model to grade if you can." · "LLMs are better at discriminating between options… focus on tasks like pairwise comparisons, classification, or scoring against specific criteria" · "Maintain agreement: Use human feedback to calibrate automated scoring" | named, no mitigation mechanism shipped in `openai/evals` (§1) | "validate agreement against your human labels before optimizing for cost or latency" — no number | "Start with gpt-5.6 when you need a strong LLM judge" |
| **Anthropic** · *Define success criteria and build evaluations* (docs.anthropic.com) | "LLM-based grading: Fast and flexible, scalable and suitable for complex judgment. **Test to ensure reliability first then scale.**" · "Encourage reasoning: Ask the LLM to reason first before producing an evaluation score, and then discard the reasoning." · "Have detailed, clear rubrics" · output "only 'correct' or 'incorrect', or… a scale of 1–5" | not mentioned | "test to ensure reliability first" — no protocol, no number | none |
| **Google** · *Configure a judge model* (docs.cloud.google.com) | "Response flipping: Flip the responses from the baseline model and the candidate model to reduce judge model bias" · "half of the calls to the judge model flips the baseline model and candidate model response" · "Multi-sampling: Adjust the number of times to call the judge model" | **opt-in** `AutoraterConfig(flip_enabled=True)`; SDK default `False` (§1) | none on the page | Gemini judge, system instructions configurable |
| **Microsoft** · *General purpose evaluators* (learn.microsoft.com) + SDK | prompty files pin `temperature: 0.0`, `top_p: 1.0`, JSON output; "The reasoning should always precede the score" (`relevance.prompty:51`) · docs: "For the best balance of performance and cost, use gpt-5-mini" | not mentioned (pointwise evaluators) | the search-engine summary claimed "each evaluator has been validated against human judgment" — **that sentence was not found on the page**; no number | gpt-5-mini |
| **Databricks** · *Significant improvements to the built-in LLM judges* blog | "On academic datasets, the new judge reported **88.1 ± 5.5 % agreement and Cohen's kappa scores of 0.64 ± 0.13**" · "On industry datasets, achieving **82.2 ± 4.6 % agreement** and Cohen's kappa scores of 0.65 ± 0.0…" (cut in extract) · bootstrapped 95 % intervals, repeated runs "to account for non-determinism" · label balance in industry sets 52.4 % yes / 46.6 % no · "outperformed the next closest open-source baseline [RAGAS, PromptFlow, MLflow] by 13-14 % in agreement and 0.27 in Cohen's kappa" | n/a (pointwise correctness judge) | **the only big-company human-agreement number with a CI found in the time box**; academic sets named in the text are NQ and HotPotQA (the search summary's "FinanceBench, DocsQA" does not appear in the extract); **n of items and the human–human κ are not in the text I extracted** → the 88.1 % cannot be placed against its ceiling | Databricks-hosted judge; open-source `mlflow` ships `align()` → MemAlign as the default optimizer (§1) |
| **AWS** · Bedrock *LLM-as-a-judge* job page | job mechanics only (S3, IAM, built-in vs custom metrics); the metrics page returned a 1 kB JS stub | **Unknown (Method)** — not fetched with a JS engine | Unknown | choose "an LLM as your judge from several available on Bedrock" (GA announcement, March 2025 — `Reported`) |

Context only, not opened (`Reported`): **Meta** *Self-Taught Evaluators* (2408.02666) randomises response order and
reports position-consistent accuracy; **Shopify** engineering (ICML 2025 talk) validates a judge by randomly replacing
it with humans and measuring correlation; **MLflow MemAlign** blog: judges disagreed with experts "by up to 0.68 MAE on
a 3-point scale", ~50 labelled examples, "reduced judge error by 74–89 %" on the three worst dimensions; docs recommend
10 traces minimum, 50–100 for better results.

---

## 4 · Where industry practice agrees with what we measured, and where it contradicts it

| Our measured finding (doc 10 / doc 12, 2026-09-03) | Industry guidance | Industry shipped default | Verdict |
|---|---|---|---|
| **Planted known-bad control separates 4/4 pairs per judge; without it a rubber stamp is invisible** | Anthropic: "test to ensure reliability first"; nobody names a plant | **0 of 14** libraries ship one | 🔴 **Absent everywhere — the Phase 0 prediction held.** The one practice that can invalidate a vendor's own output is the one no vendor ships |
| **Noise floor at temperature 0: Δρ −0.016, 97.1 % identical scores; gains under ≈0.02 are noise** | Databricks blog repeats runs "to account for non-determinism"; OpenAI/Anthropic silent | **0 of 14** repeat by default; Vertex `sampling_count=1`, Ragas n opt-in; **7 of 12 leave temperature at the provider default** (1.0 for OpenAI chat) | 🔴 **Contradiction by omission** — most shipped judges run hotter than our floor was measured at, and none report the floor |
| **3 different cheap models (mean) ρ 0.621 vs Haiku 4.5 0.602 at 1/5 the cost; tier is not the variable for preference judging** | OpenAI: "Use the most capable model to grade if you can. Start with gpt-5.6"; Microsoft: gpt-5-mini "best balance" | ensemble is an option in 2 of 14 (TruLens Jury, inspect multi_scorer), default in none | 🔴 **Direct contradiction with OpenAI's guidance** for preference/quality judging; consistent with JudgeBench for objective correctness (κ spread 60 pp) — the guidance does not distinguish the two regimes |
| **Same-model resampling gives nothing (3 × llama-8B at T=1: 0.384 vs 0.400 single)** | Vertex multi-sampling, Ragas n-samples are same-model | as left | ⚠️ the two shipped "repeat" options are the variant we measured as useless on a Likert task; 2604.13717 measured it useful on a 1–10 best-of-4 task — regime-dependent, and no vendor says which |
| **Judge's own induced rubric −0.023; strong-model rubric +0.016 alone (noise), +0.104 only with contrast demos** | Anthropic: "Have detailed, clear rubrics"; OpenAI: "scoring against specific criteria" | **DeepEval G-Eval default lets the judge write its own evaluation steps** from the criteria (`g_eval.py:145-146`) | ⚠️ **Related, untested equivalence** — we measured induction *from labelled data*, DeepEval decomposes *the criteria text*; G-Eval's own paper reports gains from auto-CoT. Not a contradiction until measured on the same task |
| **Contrast demos +0.069; rubric + demos +0.104 (best of 13)** | OpenAI/Anthropic: rubrics, no demo guidance | few-shot slot in 4 of 14 (Ragas default examples, openevals/LangSmith/TruLens option) | 🟡 partial agreement — the mechanism exists in a minority, none selects *contrast* pairs |
| **Post-hoc calibration on 20–100 labelled rows** (`Reported` in doc 10, untested by us) | OpenAI: "use human feedback to calibrate"; Databricks: MemAlign on ~50 traces | opt-in in 5 of 14; MLflow makes MemAlign the default *once you call* `align()` | 🟢 **agreement** — and the strongest shipped implementation of any practice on the list |
| **Position swap for pairwise** (recommended in doc 12 from MT-Bench Table 2; not measured by us) | OpenAI names position bias; Google ships flipping; Meta randomises | default in FastChat only; Vertex opt-in off; openai/evals `battle`, autoevals `battle`, promptfoo `select-best` fixed order | 🔴 **guidance vs shipped gap** — the lab that names the bias ships a pairwise template with no swap |
| **Reason-first** (Anthropic/OpenAI guidance; we ran score-only, `max_tokens 10`, so **not measured here**) | both labs: reason first | 8 of 14 default reason-first; **LangSmith `LLMEvaluator`, MLflow `make_judge`, promptfoo `llm-rubric`, Vertex pairwise template put the score first** | ⚠️ guidance vs shipped gap; **our own harness sits on the score-first side** — a limitation of doc 10/12, not evidence either way |

**The single biggest gap between documented guidance and shipped defaults:** *"test the judge before trusting it"* is in
every lab's guidance and in **no** library's defaults — not as a plant, not as a repeat run, not as an agreement check
that runs unless asked. The closest shipped artefacts (`metaeval` in openai/evals, `GroundTruthAgreement` in TruLens,
`validate_alignment` in Ragas) are all opt-in and all measure agreement rather than plant a known failure.

---

## 4b · The community's published validation protocol vs what ships — primary opened

*Reliability without Validity* (arXiv 2606.19544, Berkeley, 17 Jun 2026; 21 judges, 3 benchmarks, ≈541,000 judgments) closes with a **Minimum Viable Validation Protocol** (§5.3, quoted). Its motivating case: Qwen 3 8B has test–retest **0.992**, position bias **0.192**, JudgeBench κ **0.289** — "a judge that deterministically prefers position A across runs achieves near-perfect test–retest while exhibiting maximal position bias."

| MVVP step (quoted) | Our matrix column | Shipped as a default in the 14 libraries read | Our own practice (doc 10/12) |
|---|---|---|---|
| 1 "Chance-correct. Report Cohen's κ (or Krippendorff's α) alongside any exact-match figure, and treat the chance-corrected metric as the headline reliability number" | 8 (measure agreement) | **0** — TruLens `GroundTruthAgreement` and openai/evals `metaeval` are opt-in | Spearman/Kendall on ordinal labels; κ not used (ordinal task) |
| 2 "Swap positions. Measure position bias via paired AB+BA evaluations and report \|P(A wins) − 0.5\|" | 3 | **1** (FastChat); Vertex opt-in | recommended, not measured (pointwise task) |
| 3 "Replicate. Measure test–retest reliability over ≥ 3 independent runs at temperature 0 with response caching disabled" | 4 + c | **0** repeat by default; 7 of 12 not even at temperature 0 | verbatim repeat run, T=0: Δρ −0.016, 97.1 % identical |
| 4 "Cross-validate. Evaluate on ≥ 2 benchmarks spanning preference-style and correctness-style label distributions" | — (not in our list) | 0 | one dataset only — a stated limitation of doc 10/12 |
| 5 "Audit the paradox. When test–retest exceeds 0.95, verify position bias is below 0.10 before claiming reliability" | 3 + 4 | 0 | n/a (pointwise) |
| *(absent from MVVP)* a planted known-bad item in every run | 1 | 0 | plant separated 4/4 per judge — the one step we run that the published protocol does not name |

Reading: the strongest published community protocol and this project's own stack overlap on the repeat run and the swap,
and **neither is a shipped default anywhere**; the protocol does not include the planted control, and this project does
not include cross-benchmark validation.

## 5 · What a team should actually adopt — one line, then the evidence it stands on

**Take the shipped judge you already have, keep its reason-first prompt, pin temperature and a seed, and add the three
things nothing ships: a planted known-bad item in every run, a verbatim repeat run for the floor, and a 50–100-row
human-labelled slice you re-check each release — then, if the task is preference/quality rather than objective
correctness, replace the single frontier judge with the mean of three cheap models of different families.**

Stands on: plant 4/4 per judge and noise floor −0.016 (doc 10, doc 12, `Measured`, own runs); 3-model ensemble 0.621 vs
Haiku 0.602 (doc 12, `Measured`, own run, CI spans zero — a tie at 21 % of the cost); the matrix in §1 (`Measured`,
source read). The 50–100-row figure is MLflow/Databricks' documented recommendation and 2502.04997's `Reported` result —
a stated vendor constraint, not a performance number, and it is the one `Reported` input to the sentence.

---

## 6 · Unknowns — classified

| Unknown | Kind | What would settle it |
|---|---|---|
| Phoenix's remaining defaults (only explanation and schema read); DeepEval's 23 `align`/`calibrat` files; promptfoo's temperature and alignment; Weave's 21 `align` hits; TruLens/inspect repeat-run options | **Method** — time box cut to 45 min | ~40 min of reading in the existing clones at `scratchpad/repos/` |
| Whether any library ships a planted control under a name neither grep vocabulary contains | **Method** (residual) | read every judge directory's README/tests, not just the core file |
| OpenAI Evals API graders: the page (developers.openai.com) documents `score_model` / `label_model` with `sampling_params` (`seed`, `top_p`, `max_completions_tokens`, `reasoning_effort`), `pass_threshold`, `range`, example judge `o4-mini-2025-04-16`; `temperature` is a `sampling_params` field with no default stated, and "temperature changes not supported for reasoning models" — **no position-bias or calibration mechanism on the page** | **Method** (residual) — default value when the field is omitted is not on the page | the API reference or a probe call (paid, not run) |
| Bedrock built-in judge metrics and any published human-agreement figure | **Method** — metrics page returned a 1 kB JS stub | JS fetch; the console (paid, forbidden here) |
| Databricks 88.1 % / κ 0.64: **n of items, human–human κ ceiling, exact dataset list** | **Access** (partly Method) — not in the extracted text; may be in the blog's figures | open the blog's Figure 1–2 captions and any linked dataset card |
| Does DeepEval's self-written evaluation steps hurt as our judge-written rubric did (−0.023)? | **Method** — testable for ≈ $0.10 on the doc-10 harness; not run, $0 budget | run `combo`-style condition with judge-generated steps on the 480-item slice |
| Does reason-first beat score-only on our task? | **Method** — our harness was score-only by design | rerun zero-shot with a short CoT before `Score:` (~$0.5, doc 10 Unknowns) |
| The dissent literature beyond 2606.19544 §5.3 (Preference Leakage, Judge Reliability Harness, Bias in the Loop, Are-we-on-the-right-way) | **Method** — fetched to `scratchpad/docs/`, not read; dropped on instruction | 30 min of reading; doc 12 already read 2606.19544 Tables 1–3, this doc its §5.3 |

---

## 7 · Evidence ledger

| # | Claim | Grade | Source |
|--:|---|---|---|
| 1 | openai/evals sets only `max_tokens`, no temperature, in the judge call | Measured (source) | `classify.py:34-36` |
| 2 | openai/evals registry: 48/53 `eval_type` = `cot_classify`; `metaeval` option; judge = last completion fn; `battle` fixed order; no swap | Measured (source) | `classify.py`, `classify_utils.py`, `registry/` |
| 3 | FastChat judges each pair in both orders, T=0, explanation-then-verdict | Measured (source) | `common.py:167,271,326-345`; `judge_prompts.jsonl` |
| 4 | openevals: `use_reasoning=True`, reasoning→score schema, `few_shot_examples`, no temperature | Measured (source) | `llm.py:101-110,160,241-247,556` |
| 5 | LangSmith `LLMEvaluator`: no explanation by default, score-first schema, deprecated; `randomize_order=False`; server corrections dataset + few-shot fields | Measured (source) | `llm_evaluator.py:18-81,90`; `_runner.py:681,943-944`; `online_llm_evaluator.py:15-25` |
| 6 | DeepEval: `top_logprobs=20` weighted score; auto evaluation steps; T=0.0; arena shuffles contestants and names, one masked call per case (`arena_g_eval.py:97-107`) | Measured (source) | `g_eval.py:59,87,145-146,256-258,312-318`; `utils.py:337-383`; `openai_model.py:102,111`; `arena_g_eval/utils.py:69-70,95-97` |
| 7 | Weave `LLMAsAJudgeScorer` enforces nothing; temperature None; `DEFAULT_TEMPERATURE=0.7` unused in scorers; built-in coherence scorer is a DeBERTa classifier | Measured (source) | `llm_as_a_judge_scorer.py:66-74`; `llm_structured_model.py:61`; `default_models.py:13`; `coherence_scorer.py:14-17` |
| 8 | Ragas: T=0.01; n-sample ensembler; `align_and_validate(test_size=0.2)`; shipped examples; reason-before-verdict | Measured (source) | `llms/base.py:71,80-104`; `metrics/base.py:307,1285-1310`; `_faithfulness.py:40,59-61,77`; `_context_recall.py:152` |
| 9 | TruLens: `Jury` ensemble (default mean); T=0.0; `FewShotOptimizer`; `GroundTruthAgreement` with Cohen's κ; CoT variants optional | Measured (source) | `jury.py:30-80`; `llm_provider.py:208-222,316-322`; `optimize.py:121,227`; `groundtruth.py:14,261` |
| 10 | autoevals: `use_cot=True`; temperature None; `gpt-5-mini` default; `battle` fixed order | Measured (source) | `llm.py:7,82-92,155-166,341-369`; `templates/battle.yaml` |
| 11 | promptfoo: default grading prompt score-then-reason; `select-best` in given order | Measured (source) | `prompts/index.ts:307-319`; `matchers/comparison.ts:38,81-82,176` |
| 12 | MLflow: `align()` default MemAlign; `generate_rationale_first=False`; temperature passthrough | Measured (source) | `judges/base.py:107-140`; `judges/utils/__init__.py:44-52`; `instructions_judge/__init__.py:101,406-408` |
| 13 | Azure evaluators: T=0.0 in prompty; reasoning precedes score | Measured (source) | `relevance.prompty:7,51`; `groundedness_*.prompty:7`; `coherence.prompty:7` |
| 14 | Vertex SDK preview: `flip_enabled` default False; `sampling_count` 1–32 default 1; pairwise steps put preference before reasoning | Measured (source) | `metric_utils.py:241`; `_schema.py:126-127`; `_evaluation.py:162-167`; `predefined_rubric_metrics.py:50`; `_default_templates.py:24,87-88` |
| 15 | inspect_ai: model list → `multi_scorer` majority; default instructions reason-first; task-level `epochs` | Measured (source) | `_model.py:43,123,218-219,405-411`; `_eval/task/task.py:100` |
| 16 | No library among the 14 ships a planted known-bad control (core judge files read; two grep vocabularies) | Measured (source, negative) | §2 |
| 17 | grep `swap\|flip` misses FastChat's swap (`g1`/`g2`) | Measured (own control) | §2 |
| 18 | OpenAI guidance: position/verbosity bias named; "use the most capable model"; "start with gpt-5.6"; calibrate with human feedback; prefer pairwise/pass-fail | Measured (primary text) | developers.openai.com *Evaluation best practices* |
| 19 | Anthropic guidance: reason first then discard; clear rubrics; "test to ensure reliability first then scale"; no bias/calibration protocol | Measured (primary text) | docs.anthropic.com *develop-tests* |
| 20 | Google: response flipping opt-in, "half of the calls… flips"; multi-sampling | Measured (primary text) | docs.cloud.google.com *configure-judge-model* |
| 21 | Microsoft docs recommend gpt-5-mini; no human-agreement number on the page; "validated against human judgment" not found | Measured (primary text, negative) | learn.microsoft.com *general-purpose-evaluators* |
| 22 | Databricks: 88.1 ± 5.5 % agreement, κ 0.64 ± 0.13 (academic); 82.2 ± 4.6 %, κ 0.65 (industry); bootstrap 95 % CI; +13–14 % / +0.27 κ over the next OSS baseline | Measured (primary text) | databricks.com blog |
| 23 | Databricks n of items and human–human κ | Unknown (Access/Method) | — |
| 24 | Bedrock judge metrics and any agreement figure | Unknown (Method) | — |
| 25 | OpenAI Evals API: `score_model`/`label_model` graders with `sampling_params` (seed, top_p, temperature, max_completions_tokens, reasoning_effort), `pass_threshold`, `range`; no bias/calibration mechanism on the page | Measured (primary text; temperature default not established) | developers.openai.com *Graders* |
| 26 | Phoenix: `include_explanation=True` default (`llm/wrapper.py:314,453,514`); everything else in the row unread | Measured (that one cell) / Unknown (Method) for the rest | phoenix-evals `llm/wrapper.py` |
| 27–32 | Own measurements: plant 4/4 per judge; noise floor −0.016 / 97.1 %; 3-model ensemble 0.621 vs Haiku 0.602; same-model resample 0.384; judge rubric −0.023; rubric+demos +0.104 | Measured (own runs, 2026-09-03) | doc 10, doc 12 |
| 33 | MT-Bench Table 2 position consistency 65.0 / 46.2 / 23.8 %; Table 5/13 GPT-4–human 85 %, human–human 81 % | Measured (primary opened in doc 12) | 2306.05685 |
| 34 | JudgeBench κ spread 60.4 pp vs MT-Bench 13.5 pp across 21 judges | Measured (primary opened in doc 12) | 2606.19544 Table 2 |
| 35 | 2604.13717: same-model k=8 ensemble +9.8 pp on RewardBench 2 at T=1.0 | Measured (primary opened in doc 10/12) | 2604.13717 Table 4 |
| 36 | Post-hoc linear calibration on 20–100 rows, +142 % across 29 tasks | Reported (abstract, doc 10) | 2502.04997 |
| 37 | MemAlign: up to 0.68 MAE gap, ~50 examples, 74–89 % error reduction; 10 min / 50–100 recommended | Reported (search summary of mlflow.org blog + Databricks docs; not opened) | mlflow.org/blog/memalign |
| 38 | Meta Self-Taught Evaluators randomise order and report position-consistent accuracy | Reported (search summary) | 2408.02666 |
| 39 | Shopify validates judges by random human replacement | Reported (search summary) | shopify.engineering |
| 40 | Bedrock LLM-as-a-judge GA March 2025, judge chosen among Bedrock models | Reported (AWS what's-new summary) | aws.amazon.com |
| 41–44 | Cells marked **?** in §1 (DeepEval calibration/few-shot/ensemble, Weave calibration, promptfoo temperature/calibration/logprobs, TruLens held-out) | Unknown (Method) | — |
| 45 | MVVP five steps as quoted in §4b; Qwen 3 8B test–retest 0.992 / position bias 0.192 / κ 0.289; ≈541,000 judgments, 21 judges | Measured (primary §5.3–5.4 text) | 2606.19544 |

---

## 8 · Sources

**Primary — source read (clones at `scratchpad/repos/`, commits in §0):**
[openai/evals](https://github.com/openai/evals) · [lm-sys/FastChat](https://github.com/lm-sys/FastChat) ·
[langchain-ai/openevals](https://github.com/langchain-ai/openevals) ·
[langchain-ai/langsmith-sdk](https://github.com/langchain-ai/langsmith-sdk) ·
[confident-ai/deepeval](https://github.com/confident-ai/deepeval) · [wandb/weave](https://github.com/wandb/weave) ·
[explodinggradients/ragas](https://github.com/explodinggradients/ragas) ·
[truera/trulens](https://github.com/truera/trulens) ·
[braintrustdata/autoevals](https://github.com/braintrustdata/autoevals) ·
[promptfoo/promptfoo](https://github.com/promptfoo/promptfoo) · [mlflow/mlflow](https://github.com/mlflow/mlflow) ·
[Azure/azure-sdk-for-python
(azure-ai-evaluation)](https://github.com/Azure/azure-sdk-for-python/tree/main/sdk/evaluation/azure-ai-evaluation) ·
[googleapis/python-aiplatform (vertexai/preview/evaluation)](https://github.com/googleapis/python-aiplatform) ·
[UKGovernmentBEIS/inspect_ai](https://github.com/UKGovernmentBEIS/inspect_ai) ·
[Arize-ai/phoenix](https://github.com/Arize-ai/phoenix) (not read).

**Primary — pages opened:** [OpenAI Evaluation best
practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices) · [Anthropic: Define success
criteria and build evaluations](https://docs.anthropic.com/en/docs/test-and-evaluate/develop-tests) · [Google: Configure
a judge model](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/configure-judge-model) ·
[Microsoft: General purpose
evaluators](https://learn.microsoft.com/en-us/azure/ai-foundry/concepts/evaluation-evaluators/general-purpose-evaluators)
· [Databricks: improvements to the built-in LLM
judges](https://www.databricks.com/blog/databricks-announces-significant-improvements-built-llm-judges-agent-evaluation)
· [AWS Bedrock LLM-as-a-judge](https://docs.aws.amazon.com/bedrock/latest/userguide/model-evaluation-type-judge.html).

**Own prior measurements:** [doc 10 — golden dataset / rubric induction](rubric-induction.md) · [doc 12 — judge model
strength](judge-model-strength.md) · [`llm-judge` skill].

**Context only (not opened):** [MemAlign blog](https://mlflow.org/blog/memalign/) · [Meta Self-Taught Evaluators
2408.02666](https://arxiv.org/abs/2408.02666) · [Shopify: production-ready agentic
systems](https://shopify.engineering/building-production-ready-agentic-systems) · [2606.19544 §5.3
opened](https://arxiv.org/abs/2606.19544) · fetched but unread dissent: [2502.01534](https://arxiv.org/abs/2502.01534) ·
[2603.05399](https://arxiv.org/abs/2603.05399) · [2604.16790](https://arxiv.org/abs/2604.16790) ·
[2512.16041](https://arxiv.org/abs/2512.16041) · [Judge Arena](https://huggingface.co/blog/arena-atla) · [Hamel Husain,
LLM-as-a-judge](https://hamel.dev/blog/posts/llm-judge/) · [Eugene Yan, LLM
evaluators](https://eugeneyan.com/writing/llm-evaluators/) · [Hamel & Shreya, Evals
FAQ](https://hamel.dev/blog/posts/evals-faq/).

Working files: `scratchpad/phase0-predictions.md` (predictions and Phase 3.5 log), `scratchpad/clone_logs/_summary.txt`
(commit pins), `scratchpad/docs/*.txt` (stripped page text).
