# LLM as a judge, or fine-tuning, for one expert domain

A team uses a language model for one expert domain (medicine, law, finance, tax, code review, compliance). This page
says when to prompt a general model and put a judge in the loop, when to fine-tune the generator, and when to fine-tune
or calibrate a domain judge. It rests on published measurements only: four Gemini 4 Neon High review rounds gave leads,
and every number below was then read in the paper itself ([how](#how-this-was-checked)). This repository did not run
these comparisons; its own judge experiments are on the other pages.

## The short answer

| Situation | Start with | Rows below |
|---|---|---|
| A strong frontier model is allowed, and the answers are knowledge questions | prompting, retrieval and a few samples; fine-tune only if a gap remains | A1, A4 |
| The model must be small, local or cheap per call | a domain-trained checkpoint, or a task LoRA | R2, R1, C1 |
| The output has a fixed format the general model does not know (citations, review edits, bug fixes) | fine-tune the generator (or train a re-ranker) | R3, C2, R4 |
| A program can check the answer (tests, an answer key) | sample several answers and let the program pick; no LLM judge | C8 |
| Prose that experts judge (clinical advice, legal analysis) | a prompted frontier judge with expert rubrics or references, from a different model family than the generator, calibrated on expert labels | B3, R8, B5, R7, B6, C5 |
| A narrow, repeatable rule check with curated examples | a small fine-tuned judge, for triage, not sign-off | B7, C4 |

## Improving the outputs: prompting and retrieval, or fine-tuning

| Finding | Measure | Value | Unit | Paper | Evidence |
|---|---|---|---|---|---|
| Prompting a strong general model can beat a domain-tuned one (A1) | GPT-4, 5-shot, MedQA | 81.4 | % | [2311.16452](https://arxiv.org/abs/2311.16452) | [`facts.json#facts.A1.values.gpt4_5shot`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | GPT-4 with Medprompt (retrieved examples, chain of thought, 5-way ensemble) | 90.2 | % | [2311.16452](https://arxiv.org/abs/2311.16452) | [`facts.json#facts.A1.values.medprompt`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | Med-PaLM 2 (domain-tuned), best reported | 86.5 | % | [2311.16452](https://arxiv.org/abs/2311.16452) | [`facts.json#facts.A1.values.medpalm2`](../reports/2026-12-judge-vs-finetune/facts.json) |
| Retrieval adds facts better than unsupervised fine-tuning (A4) | Mistral-7B, MMLU anatomy, base | 55.6 | % | [2312.05934](https://arxiv.org/abs/2312.05934) | [`facts.json#facts.A4.values.mistral_base`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | the same with retrieval | 68.1 | % | [2312.05934](https://arxiv.org/abs/2312.05934) | [`facts.json#facts.A4.values.mistral_rag`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | the same after fine-tuning on the knowledge base | 57 | % | [2312.05934](https://arxiv.org/abs/2312.05934) | [`facts.json#facts.A4.values.mistral_ft`](../reports/2026-12-judge-vs-finetune/facts.json) |
| A small model gains most from domain training (R2) | MedGemma 4B (domain-trained checkpoint), MedQA | 64.4 | % | [2507.05201](https://arxiv.org/abs/2507.05201) | [`facts.json#facts.R2.values.medgemma_4b`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | Gemma 3 4B (base) | 50.7 | % | [2507.05201](https://arxiv.org/abs/2507.05201) | [`facts.json#facts.R2.values.gemma3_4b`](../reports/2026-12-judge-vs-finetune/facts.json) |
| Same at 4B, controlled (R1) | MedGemma-4B, MedQA-USMLE | 53.3 | % | [2604.23801](https://arxiv.org/abs/2604.23801) | [`facts.json#facts.R1.values.medgemma_4b`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | Gemma-3-4B | 46.4 | % | [2604.23801](https://arxiv.org/abs/2604.23801) | [`facts.json#facts.R1.values.gemma3_4b`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | adding retrieval to MedGemma-4B (not significant) | -1.9 | points | [2604.23801](https://arxiv.org/abs/2604.23801) | [`facts.json#facts.R1.values.rag_change`](../reports/2026-12-judge-vs-finetune/facts.json) |
| Task LoRA on an 8B model beats a prompted frontier model on narrow finance and tax tasks (C1) | Llama-3.1-8B LoRA, average of 19 tasks | 74.74 | % | [2505.19819](https://arxiv.org/abs/2505.19819) | [`facts.json#facts.C1.values.lora_avg`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | GPT-4o prompted, same tasks | 63.39 | % | [2505.19819](https://arxiv.org/abs/2505.19819) | [`facts.json#facts.C1.values.gpt4o_avg`](../reports/2026-12-judge-vs-finetune/facts.json) |
| A fixed output format the general model does not know (R3) | citation-tuned 7B, Australian case citations, accuracy at 1 | 51.7 | % | [2412.06272](https://arxiv.org/abs/2412.06272) | [`facts.json#facts.R3.values.cite_saullm`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | GPT-4o choosing from retrieved candidates | 42.9 | % | [2412.06272](https://arxiv.org/abs/2412.06272) | [`facts.json#facts.R3.values.gpt4o_rag`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | a trained re-ranker, best setting | 51.2 | % | [2412.06272](https://arxiv.org/abs/2412.06272) | [`facts.json#facts.R3.values.reranker_high`](../reports/2026-12-judge-vs-finetune/facts.json) |
| Code review edits (C2) | GPT-3.5 fine-tuned, exact match (CodeReviewer) | 37.93 | % | [2402.00905](https://arxiv.org/abs/2402.00905) | [`facts.json#facts.C2.values.finetuned_em`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | GPT-3.5 few-shot | 26.55 | % | [2402.00905](https://arxiv.org/abs/2402.00905) | [`facts.json#facts.C2.values.fewshot_em`](../reports/2026-12-judge-vs-finetune/facts.json) |
| Fine-tuning a model to use retrieved documents (R4) | RAFT 7B, HuggingFace API questions | 74 | % | [2403.10131](https://arxiv.org/abs/2403.10131) | [`facts.json#facts.R4.values.raft_hf`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | GPT-3.5 with retrieval | 29.08 | % | [2403.10131](https://arxiv.org/abs/2403.10131) | [`facts.json#facts.R4.values.gpt35_rag_hf`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | RAFT 7B, open-domain HotpotQA | 35.28 | % | [2403.10131](https://arxiv.org/abs/2403.10131) | [`facts.json#facts.R4.values.raft_hotpot`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | GPT-3.5 with retrieval, HotpotQA (retrieval wins here) | 41.5 | % | [2403.10131](https://arxiv.org/abs/2403.10131) | [`facts.json#facts.R4.values.gpt35_rag_hotpot`](../reports/2026-12-judge-vs-finetune/facts.json) |

What this says: a strong general model with retrieval and good prompts often wins on knowledge questions (A1, A4); a
small model gains a lot from domain training (R2, R1), and narrow formats are learned by fine-tuning (C1, R3, C2).
MedGemma is a domain-trained checkpoint (continued training and distillation), not a cheap LoRA; the LoRA evidence is
C1, C2 and R5 on the papers' own tasks. Teach facts with retrieval and skills or formats with fine-tuning: fine-tuning
on new facts raises hallucination (R11).

## Judge loops

| Finding | Measure | Value | Unit | Paper | Evidence |
|---|---|---|---|---|---|
| A program as the selector keeps paying off (C8) | SWE-bench Lite solved, 1 sample | 15.9 | % | [2407.21787](https://arxiv.org/abs/2407.21787) | [`facts.json#facts.C8.values.swe_1`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | 250 samples, picked by unit tests | 56 | % | [2407.21787](https://arxiv.org/abs/2407.21787) | [`facts.json#facts.C8.values.swe_250`](../reports/2026-12-judge-vs-finetune/facts.json) |
| A learned selector stalls (C8) | MATH: some sample correct, 100 samples | 82.9 | % | [2407.21787](https://arxiv.org/abs/2407.21787) | [`facts.json#facts.C8.values.cov_100`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | 10,000 samples | 98.44 | % | [2407.21787](https://arxiv.org/abs/2407.21787) | [`facts.json#facts.C8.values.cov_10000`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | picked by majority vote or reward model, 100 samples | 40.50 | % | [2407.21787](https://arxiv.org/abs/2407.21787) | [`facts.json#facts.C8.values.math_sel_100`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | the same, 10,000 samples | 41.41 | % | [2407.21787](https://arxiv.org/abs/2407.21787) | [`facts.json#facts.C8.values.math_sel_10000`](../reports/2026-12-judge-vs-finetune/facts.json) |
| Best-of-N against a learned reward first helps, then hurts (C7) | largest N studied (gold reward rises, then falls) | 60,000 | samples | [2210.10760](https://arxiv.org/abs/2210.10760) | [`facts.json#facts.C7.values.n_max`](../reports/2026-12-judge-vs-finetune/facts.json) |
| Self-correction without an outside check (A9) | GPT-3.5, CommonSenseQA, first answer | 75.8 | % | [2310.01798](https://arxiv.org/abs/2310.01798) | [`facts.json#facts.A9.values.csqa_before`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | after self-correction | 41.8 | % | [2310.01798](https://arxiv.org/abs/2310.01798) | [`facts.json#facts.A9.values.csqa_after`](../reports/2026-12-judge-vs-finetune/facts.json) |
| Self-refine on expert annotation (A10b) | GPT-4o average accuracy change, finance, law, biomedicine | -1.4 | points | [2508.07827](https://arxiv.org/abs/2508.07827) | [`facts.json#facts.A10b.values.change`](../reports/2026-12-judge-vs-finetune/facts.json) |
| Fine-tuned judges' critiques (A7) | refinement ratio, lowest of six judges (1 = no gain) | 0.941 | ratio | [2504.15253](https://arxiv.org/abs/2504.15253) | [`facts.json#facts.A7.values.ratio_low`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | highest | 0.996 | ratio | [2504.15253](https://arxiv.org/abs/2504.15253) | [`facts.json#facts.A7.values.ratio_high`](../reports/2026-12-judge-vs-finetune/facts.json) |
| Judge-driven training helps style and harmlessness (A11) | RLAIF win rate against SFT, summaries | 71 | % | [2309.00267](https://arxiv.org/abs/2309.00267) | [`facts.json#facts.A11.values.rlaif_summ`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | harmless rate, RLAIF | 88 | % | [2309.00267](https://arxiv.org/abs/2309.00267) | [`facts.json#facts.A11.values.harmless_rlaif`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | harmless rate, SFT | 64 | % | [2309.00267](https://arxiv.org/abs/2309.00267) | [`facts.json#facts.A11.values.harmless_sft`](../reports/2026-12-judge-vs-finetune/facts.json) |
| ... more than accuracy (A12) | MT-Bench maths, code and reasoning, SFT | 3.93 | score | [2401.10020](https://arxiv.org/abs/2401.10020) | [`facts.json#facts.A12.values.mcr_sft`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | after three rounds of self-rewarding training | 4.17 | score | [2401.10020](https://arxiv.org/abs/2401.10020) | [`facts.json#facts.A12.values.mcr_m3`](../reports/2026-12-judge-vs-finetune/facts.json) |

What this says: when a program can check the answer, more samples keep helping (C8); a learned selector stalls and,
pushed hard, gets worse (C8, C7). Asking a model to critique and revise its own answer without an outside check does not
improve accuracy (A9, A10b, A7); this is about prompted loops, not models trained to self-correct. Training on a
judge's preferences improves style and harmlessness more than technical accuracy (A11, A12).

## Cost

| Finding | Measure | Value | Unit | Paper | Evidence |
|---|---|---|---|---|---|
| Fine-tuning compute is cheap (C1, C10) | LoRA run on 4 A5000s, lowest estimate | 14.66 | USD | [2505.19819](https://arxiv.org/abs/2505.19819) | [`facts.json#facts.C1.values.cost_low`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | highest estimate | 16.54 | USD | [2505.19819](https://arxiv.org/abs/2505.19819) | [`facts.json#facts.C1.values.cost_high`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | FinGPT LoRA, A100 hours | 64 | GPU-hours | [2307.10485](https://arxiv.org/abs/2307.10485) | [`facts.json#facts.C10.values.gpu_hours`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | the same, estimated at cloud prices | 262 | USD | [2307.10485](https://arxiv.org/abs/2307.10485) | [`facts.json#facts.C10.values.usd`](../reports/2026-12-judge-vs-finetune/facts.json) |
| Continued pre-training is not (C9) | Meditron-70B on 48.1B medical tokens | 42,496 | GPU-hours | [2311.16079](https://arxiv.org/abs/2311.16079) | [`facts.json#facts.C9.values.gpu_hours`](../reports/2026-12-judge-vs-finetune/facts.json) |
| Adapters must be retrained when the base model changes (C12) | one study of four Qwen releases, training only | 148.7 | GPU-hours | [2608.20918](https://arxiv.org/abs/2608.20918) | [`facts.json#facts.C12.values.train_gpu_hours`](../reports/2026-12-judge-vs-finetune/facts.json) |
| Expert labels dominate the cost (C14, C16) | contract clauses labelled (CUAD) | 13,101 | clauses | [2103.06268](https://arxiv.org/abs/2103.06268) | [`facts.json#facts.C14.values.clauses`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | their estimated value at lawyer rates | 2 | million USD | [2103.06268](https://arxiv.org/abs/2103.06268) | [`facts.json#facts.C14.values.value_musd`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | clinician time per relevance judgement | 2.05 | minutes | [2603.09986](https://arxiv.org/abs/2603.09986) | [`facts.json#facts.C16.values.minutes`](../reports/2026-12-judge-vs-finetune/facts.json) |
| A fine-tuned domain judge needs about this many expert labels (C4) | training utterances, clinical judge | 1,611 | items | [2506.11221](https://arxiv.org/abs/2506.11221) | [`facts.json#facts.C4.values.train`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | its accuracy, lowest of four criteria | 0.820 | share | [2506.11221](https://arxiv.org/abs/2506.11221) | [`facts.json#facts.C4.values.acc_low`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | highest | 0.840 | share | [2506.11221](https://arxiv.org/abs/2506.11221) | [`facts.json#facts.C4.values.acc_high`](../reports/2026-12-judge-vs-finetune/facts.json) |
| Calibrating a prompted judge needs fewer (C5) | expert labels used to set the judge's threshold | 300 | items | [2508.16889](https://arxiv.org/abs/2508.16889) | [`facts.json#facts.C5.values.labels`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | F1 of the calibrated judge | 0.891 | share | [2508.16889](https://arxiv.org/abs/2508.16889) | [`facts.json#facts.C5.values.f1`](../reports/2026-12-judge-vs-finetune/facts.json) |
| A judge no better than the evaluated model saves at most a factor of labels (C6) | label saving, any unbiased method | 2 | x | [2410.13341](https://arxiv.org/abs/2410.13341) | [`facts.json#facts.C6.values.factor`](../reports/2026-12-judge-vs-finetune/facts.json) |

What this says: compute for a task LoRA is small next to the cost of expert labels (C1, C10, C14, C16). Budget a
retraining whenever the base model changes (C12). Calibrating a prompted judge needs hundreds of labels; a fine-tuned
judge needs around a thousand or more (C5, C4). When the judge is no better than the model it grades, no unbiased method
saves more than half the labels (C6).

## What fine-tuning can break

| Finding | Measure | Value | Unit | Paper | Evidence |
|---|---|---|---|---|---|
| Benign fine-tuning can remove safety behaviour (R12) | GPT-3.5 harmful answers, before | 5.5 | % | [2310.03693](https://arxiv.org/abs/2310.03693) | [`facts.json#facts.R12.values.before`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | after one epoch of benign instruction data | 31.8 | % | [2310.03693](https://arxiv.org/abs/2310.03693) | [`facts.json#facts.R12.values.after`](../reports/2026-12-judge-vs-finetune/facts.json) |
| Narrow fine-tuning on flawed targets can misalign broadly (R13) | GPT-4o fine-tuned on insecure code, misaligned free-form answers | 19.8 | % | [2502.17424](https://arxiv.org/abs/2502.17424) | [`facts.json#facts.R13.values.misaligned`](../reports/2026-12-judge-vs-finetune/facts.json) |
| Full fine-tuning forgets more, LoRA learns less (R14) | general-task average after code instruction tuning, full | 0.414 | score | [2405.09673](https://arxiv.org/abs/2405.09673) | [`facts.json#facts.R14.values.full`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | the same, LoRA | 0.509 | score | [2405.09673](https://arxiv.org/abs/2405.09673) | [`facts.json#facts.R14.values.lora`](../reports/2026-12-judge-vs-finetune/facts.json) |
| Preference tuning hurts calibration (R15) | calibration error after DPO or RLHF, lowest model | 14.22 | % | [2505.01997](https://arxiv.org/abs/2505.01997) | [`facts.json#facts.R15.values.ece_before_low`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | highest model | 20.10 | % | [2505.01997](https://arxiv.org/abs/2505.01997) | [`facts.json#facts.R15.values.ece_before_high`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | after calibration-aware fine-tuning, lowest | 2.39 | % | [2505.01997](https://arxiv.org/abs/2505.01997) | [`facts.json#facts.R15.values.ece_after_low`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | highest | 6.51 | % | [2505.01997](https://arxiv.org/abs/2505.01997) | [`facts.json#facts.R15.values.ece_after_high`](../reports/2026-12-judge-vs-finetune/facts.json) |

What this says: check safety, general skills and calibration again after every fine-tune (R12, R13, R14, R15). Mixing
safety data into the training set reduces the safety loss but does not remove it (R12).

## The judge itself

| Finding | Measure | Value | Unit | Paper | Evidence |
|---|---|---|---|---|---|
| Prompted judges trail experts in expert domains (B3, B4) | dietetics: LLM judge agreeing with experts | 64 | % | [2410.20266](https://arxiv.org/abs/2410.20266) | [`facts.json#facts.B3.values.sme_llm_diet`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | experts agreeing with each other | 75 | % | [2410.20266](https://arxiv.org/abs/2410.20266) | [`facts.json#facts.B3.values.sme_sme_diet`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | GPT-4o accuracy on six expert annotation sets | 67.8 | % | [2410.03254](https://arxiv.org/abs/2410.03254) | [`facts.json#facts.B4.values.gpt4o_avg`](../reports/2026-12-judge-vs-finetune/facts.json) |
| A judge must be able to solve the task (B1) | JudgeBench, prompted o1-preview | 75.43 | % | [2410.12784](https://arxiv.org/abs/2410.12784) | [`facts.json#facts.B1.values.o1_preview`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | prompted GPT-4o | 56.57 | % | [2410.12784](https://arxiv.org/abs/2410.12784) | [`facts.json#facts.B1.values.gpt4o`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | fine-tuned judge, Skywork-Critic 70B | 57.43 | % | [2410.12784](https://arxiv.org/abs/2410.12784) | [`facts.json#facts.B1.values.skywork70b`](../reports/2026-12-judge-vs-finetune/facts.json) |
| ... and a reference it wrote itself does not help (R8) | GPT-4o kappa with experts on questions it got wrong, own reference | 0.16 | kappa | [2503.05061](https://arxiv.org/abs/2503.05061) | [`facts.json#facts.R8.values.self_ref`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | the same with a human-verified reference | 0.83 | kappa | [2503.05061](https://arxiv.org/abs/2503.05061) | [`facts.json#facts.R8.values.human_ref`](../reports/2026-12-judge-vs-finetune/facts.json) |
| Human references raise agreement (B5) | GPT-4o kappa with finance experts, no reference | 0.47 | kappa | [2503.05061](https://arxiv.org/abs/2503.05061) | [`facts.json#facts.B5.values.no_ref`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | with a human-verified reference | 0.68 | kappa | [2503.05061](https://arxiv.org/abs/2503.05061) | [`facts.json#facts.B5.values.human_ref`](../reports/2026-12-judge-vs-finetune/facts.json) |
| Atomic criteria beat holistic scores in law (R7) | holistic correctness score vs legal experts (Pearson r) | 0.077 | r | [2510.07243](https://arxiv.org/abs/2510.07243) | [`facts.json#facts.R7.values.holistic`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | atomic criteria (LeMAJ) | 0.700 | r | [2510.07243](https://arxiv.org/abs/2510.07243) | [`facts.json#facts.R7.values.atomic`](../reports/2026-12-judge-vs-finetune/facts.json) |
| Expert rubrics make a prompted judge usable (B6) | HealthBench grader GPT-4.1 against physicians, macro-F1 | 0.709 | F1 | [2505.08775](https://arxiv.org/abs/2505.08775) | [`facts.json#facts.B6.values.gpt41_f1`](../reports/2026-12-judge-vs-finetune/facts.json) |
| Style beats substance for reward models (R10) | reward model accuracy, easy items | 89 | % | [2410.16184](https://arxiv.org/abs/2410.16184) | [`facts.json#facts.R10.values.easy`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | when the wrong answer is better formatted | 46.6 | % | [2410.16184](https://arxiv.org/abs/2410.16184) | [`facts.json#facts.R10.values.hard`](../reports/2026-12-judge-vs-finetune/facts.json) |
| Older fine-tuned judges break out of distribution (R18) | best in-domain accuracy | 81.8 | % | [2502.18874](https://arxiv.org/abs/2502.18874) | [`facts.json#facts.R18.values.best_in_domain`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | PandaLM-7B on LLMBar | 25.9 | % | [2502.18874](https://arxiv.org/abs/2502.18874) | [`facts.json#facts.R18.values.pandalm`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | Prometheus2-7B on LLMBar | 41.5 | % | [2502.18874](https://arxiv.org/abs/2502.18874) | [`facts.json#facts.R18.values.prometheus2`](../reports/2026-12-judge-vs-finetune/facts.json) |
| Fine-tuned judges age with the generators they judge (R17) | accuracy regained by retraining on new outputs (largest model) | 7.6 | points | [2509.23542](https://arxiv.org/abs/2509.23542) | [`facts.json#facts.R17.values.dpo_refresh`](../reports/2026-12-judge-vs-finetune/facts.json) |
| A small fine-tuned judge for narrow rule checks (B7) | Qwen3-8B, airline compliance, conversation accuracy, base | 1.22 | % | [2604.12312](https://arxiv.org/abs/2604.12312) | [`facts.json#facts.B7.values.base_airline`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | after fine-tuning on 1,400 instances (still misses about half) | 51.47 | % | [2604.12312](https://arxiv.org/abs/2604.12312) | [`facts.json#facts.B7.values.ft_airline`](../reports/2026-12-judge-vs-finetune/facts.json) |
| Calibration is cheap (B9) | calibration error cut by probes vs sampling, lowest | 70 | % | [2512.22245](https://arxiv.org/abs/2512.22245) | [`facts.json#facts.B9.values.low`](../reports/2026-12-judge-vs-finetune/facts.json) |
|  | highest | 92 | % | [2512.22245](https://arxiv.org/abs/2512.22245) | [`facts.json#facts.B9.values.high`](../reports/2026-12-judge-vs-finetune/facts.json) |

What this says: a prompted judge is only as good as the task it can solve (B1, R8) and trails experts without their
rubrics or references (B3, B4, B5, R7, B6). Fine-tuned judges break when the inputs or the generators change (R18,
R17). Judges also prefer their own model family's answers (this repository's [self-preference test](follow-ups.md)),
so use a judge from another family than the generator.

## A procedure

1. Decide whether a program can check the answer; if it can, use it, and keep judges for what it cannot check.
2. Build a held-out set labelled by experts. Size it for the smallest difference you need to detect (a power
   calculation; small differences need hundreds to thousands of items), label part of it twice and report the experts'
   agreement as the ceiling.
3. Try a prompted frontier model with retrieval on that set.
4. Add a judge only with expert rubrics or references, from another model family, calibrated on expert labels; report
   its agreement with the experts.
5. Fine-tune when the model must be small or local, the format is specific, or step 3 stops improving. Keep the dataset,
   not the adapter, as the asset; check safety, general skills and calibration after each fine-tune.
6. Use a fine-tuned judge only for narrow rule checks with curated violations, as triage, and retrain it when the
   generators change.

## Not measured anywhere

- No study holds the base model, the data budget and the domain fixed and compares a judge loop, generator fine-tuning
  and retrieval head to head.
- No study compares a prompted judge, a fine-tuned domain judge and a calibrated judge on the same clinical, legal
  or tax data.

## How this was checked

Four rounds with Gemini 4 Neon High (literature map, the opposite case, cost and data, a review of the draft); each
prompt carried one deliberately false statement, and every reply caught it. Each lead was then read in the paper (arXiv
abstract and full text); a number counts only if it was found there. Where Gemini's number differed from the
paper's, the paper's number is used and the fact is marked PARTLY or CONTRADICTED in
[facts.json](../reports/2026-12-judge-vs-finetune/facts.json); one cited paper could not be found and is not used.
Prompts and replies: [gemini/](../reports/2026-12-judge-vs-finetune/gemini/).
