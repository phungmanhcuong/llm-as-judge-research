"""Literature write-ups for the research testbed: short syntheses of 3 checked sources each.

Sources are rows of the two fact sheets whose numbers were checked against the papers:
  J:<id>  reports/2026-12-judge-vs-finetune/facts.json  facts.<id>   (statement = its `result`)
  D:<id>  reports/2026-12-deep-research/facts.json      biases / techniques row <id>  (statement = the row text)
Each claim is one sentence written here from the source statement; `{c}` is where the citation goes and <..> marks a
number copied from the statement (build.py checks that every marked number occurs in the statement and uses the
marks to plant a wrong number). `alt` holds hand-written wrong versions of a claim, by fault type:
  citation_mismatch     the sentence attaches the figures to something the cited statement does not say
  overclaim             the sentence drops a condition or widens the population of the cited statement
  cherry_picked_subset  the sentence reports the favourable part of the cited statement and concludes for all of it
"""

from __future__ import annotations

import json
from pathlib import Path

JVF = "reports/2026-12-judge-vs-finetune/facts.json"
DR = "reports/2026-12-deep-research/facts.json"

CLOSINGS = [
    "All figures are quoted as the sources state them; none was re-measured for this note.",
    "The sources use different models and test sets, so their figures should not be compared with each other directly.",
    "Each figure above can be traced to the table or section named in the source list.",
    "This note only restates the sources; it adds no measurement of its own.",
]


def C(src, cite, text, **alt):
    return dict(src=src, cite=cite, text=text, alt=alt)


GROUPS = [
    dict(key="medical_mcq", title="Prompted and domain-tuned models on medical multiple-choice questions",
         topic="Three sources compare general or prompted models with domain-tuned ones on medical multiple-choice questions.",
         claims=[
             C("J:A1", "Nori 2023", "GPT-4 with Medprompt scored <90.2>% on MedQA, ahead of the fine-tuned Med-PaLM 2 at <86.5>% {c}.",
               citation_mismatch="A fine-tuned GPT-4 scored 90.2% on MedQA, ahead of the prompted Med-PaLM 2 at 86.5% {c}."),
             C("J:R1", "Buskila 2026", "At the 4B scale MedGemma answered <53.3>% of <1,273> MedQA-USMLE questions against <46.4>% for Gemma-3, with McNemar p below 1e-4 {c}."),
             C("J:R1", "Buskila 2026", "Adding retrieval to MedGemma changed its accuracy by -1.9 points, with p=0.16 {c}.",
               overclaim="Adding retrieval to MedGemma cost 1.9 points, which shows that retrieval harms domain-tuned models {c}."),
             C("J:R2", "Sellergren 2025", "The MedGemma technical report gives <64.4> for MedGemma 4B against <50.7> for Gemma 3 4B on MedQA {c}.",
               citation_mismatch="The MedGemma technical report gives 64.4 for MedGemma 27B against 50.7 for Gemma 3 27B on MedQA {c}."),
         ]),
    dict(key="rag_vs_ft", title="Retrieval against fine-tuning when the model lacks domain knowledge",
         topic="Three studies set retrieval against fine-tuning for questions outside a model's training knowledge.",
         claims=[
             C("J:A2", "Xiong 2024", "On MIRAGE, MedRAG lifted Mixtral from <61.42> to <69.48> and MEDITRON-70B from <57.04> to <60.18> {c}.",
               citation_mismatch="On MIRAGE, MedRAG lifted GPT-4 from 61.42 to 69.48 and MEDITRON-70B from 57.04 to 60.18 {c}."),
             C("J:A3", "Balaguer 2024", "For GPT-4 on agriculture questions, accuracy went from <75> to <80> with RAG, and from <81> to <86> when RAG was added to the fine-tuned model {c}."),
             C("J:A4", "Ovadia 2024", "On MMLU Anatomy, zero-shot Mistral-7B scored <.556> alone, <.681> with RAG and <.570> after fine-tuning {c}.",
               citation_mismatch="On MMLU Anatomy, zero-shot Mistral-7B scored .556 alone, .681 after fine-tuning and .570 with RAG {c}."),
             C("J:A4", "Ovadia 2024", "Fine-tuning plus RAG gave Mistral-7B <.659>, below RAG on the base model {c}."),
         ]),
    dict(key="adaptation_cost", title="What domain adaptation buys and what it costs in compute",
         topic="Three sources give the benefit or the compute cost of adapting a model to a domain.",
         claims=[
             C("J:A5", "Cheng 2024", "On biomedical tasks the 13B base model averaged <48.6>, plain domain-adaptive pretraining <44.7> and AdaptLLM <54.2> {c}."),
             C("J:C9", "Chen 2023", "MEDITRON-70B's continued pretraining took <332> hours on <128> A100s, which is <42,496> GPU-hours {c}."),
             C("J:C10", "Liu 2023", "FinGPT's LoRA fine-tuning used 8 A100s for 8 hours, <64> GPU-hours, at an estimated $<262> {c}.",
               citation_mismatch="FinGPT's continued pretraining used 8 A100s for 8 hours, 64 GPU-hours, at a billed $262 {c}."),
             C("J:A5", "Cheng 2024", "On finance tasks the 7B AdaptLLM reached <63.4>, against <62.5> for BloombergGPT-50B {c}."),
         ]),
    dict(key="test_time_judges", title="Judges and verifiers used at test time",
         topic="Three papers measure what a judge or verifier adds when it selects or refines outputs at test time.",
         claims=[
             C("J:A7", "Zhou 2025", "In JETTS, reranking with Skywork-Critic-70B gave a normalized helpfulness of +<0.177>, and Prometheus-2-7B gave -<0.107> {c}."),
             C("J:A7", "Zhou 2025", "Critique-based refinement did not improve drafts for the 6 judges that can refine: their ratios were 0.941 to 0.996 {c}.",
               overclaim="Critique-based refinement did not improve drafts for any judge in the study: the ratios were 0.941 to 0.996 for all of them {c}."),
             C("J:A8", "Snell 2024", "Compute-optimal search and revision beat best-of-N with up to about 4x less compute, and can beat a roughly 14x larger model where the small model already has non-trivial success {c}.",
               overclaim="Compute-optimal search and revision beat best-of-N with up to about 4x less compute, and beat a roughly 14x larger model at every level of question difficulty {c}."),
             C("J:C8", "Brown 2024", "With unit tests as the verifier, repeated sampling took DeepSeek-Coder-V2-Instruct from <15.9>% to <56>% on SWE-bench Lite at <250> samples {c}."),
             C("J:C8", "Brown 2024", "On MATH, coverage rose from 82.9% to 98.44% between 100 and 10,000 samples, but accuracy after selection only from <40.50>% to <41.41>% {c}.",
               citation_mismatch="On MATH, accuracy after selection rose from 82.9% to 98.44% between 100 and 10,000 samples, and coverage only from 40.50% to 41.41% {c}."),
         ]),
    dict(key="self_correction", title="Self-correction without outside feedback",
         topic="Three papers test whether a model improves its own answer when it critiques and revises it.",
         claims=[
             C("J:A9", "Huang 2024", "Intrinsic self-correction lowered accuracy on GSM8K from <75.9> to <74.7> and on CSQA from <75.8> to <41.8> {c}.",
               citation_mismatch="Multi-agent debate lowered accuracy on GSM8K from 75.9 to 74.7 and on CSQA from 75.8 to 41.8 {c}."),
             C("J:A10", "Madaan 2023", "Self-Refine with GPT-4 raised the code-optimization score from <27.3> to <36.0> and the dialogue preference score from <25.4> to <74.6> {c}."),
             C("J:A10b", "Tseng 2025", "Over 5 expert annotation datasets, GPT-4o with self-refine went from <67.8> to <66.4> average accuracy {c}.",
               citation_mismatch="Over 5 expert annotation datasets, GPT-4o with multi-agent debate went from 67.8 to 66.4 average accuracy {c}."),
             C("J:A9", "Huang 2024", "On GSM8K, self-consistency with 9 responses reached <88.2>, above debate at <83.0> {c}."),
         ]),
    dict(key="judge_as_reward", title="A judge's preferences as a training signal",
         topic="Three papers train a model on feedback from an LLM judge or on preference pairs instead of plain supervised targets.",
         claims=[
             C("J:A11", "Lee 2024", "Against the SFT baseline, RLAIF won <71>% and <63>% of the comparisons on the two tasks, and RLHF <73>% and <64>% {c}."),
             C("J:A11", "Lee 2024", "The harmless rate was <88>% for RLAIF, <76>% for RLHF and <64>% for SFT {c}.",
               citation_mismatch="The harmless rate was 88% for RLHF, 76% for RLAIF and 64% for SFT {c}."),
             C("J:A12", "Yuan 2024", "Self-rewarding training moved the AlpacaEval 2.0 win rate from <9.94>% at M1 to <20.44>% at M3 {c}.",
               citation_mismatch="Self-rewarding training moved the AlpacaEval 2.0 win rate from 9.94% for the SFT baseline to 20.44% at M3 {c}."),
             C("J:A6", "Kim 2026", "For LLaVA-Med, VQA accuracy was <38.7> for the base model, <41.0> after SFT and 39.0 to 42.0 across the DPO variants {c}."),
         ]),
    dict(key="prompted_vs_tuned_judges", title="Prompted and fine-tuned judges on hard or unfamiliar pairs",
         topic="Three papers score prompted general models and fine-tuned judge models on the same judging benchmarks.",
         claims=[
             C("J:B1", "Tan 2025", "On JudgeBench, prompted o1-preview reached <75.43> and GPT-4o <56.57>, against <57.43> for the fine-tuned Skywork-Critic 70B {c}."),
             C("J:B1", "Tan 2025", "Order inconsistency was <59.71>% for JudgeLM-7B and <18.29>% for Skywork-70B {c}.",
               citation_mismatch="Order inconsistency was 59.71% for Skywork-70B and 18.29% for JudgeLM-7B {c}."),
             C("J:B2", "Kim 2024", "On FLASK, the Pearson correlation with human scores was <0.679> for GPT-4, <0.555> for Prometheus-2-8x7B and <0.449> for Prometheus-13B {c}."),
             C("J:R18", "Xu 2025", "On the out-of-distribution LLMBar set, fine-tuned judges scored from <25.9> (PandaLM-7B) to <41.5> (Prometheus2-7B), against a best in-domain accuracy of <81.8> {c}."),
         ]),
    dict(key="judges_vs_experts", title="LLM judges measured against domain experts",
         topic="Three studies report how closely LLM judgments or annotations match those of domain experts.",
         claims=[
             C("J:B3", "Szymanski 2024", "With a general persona, the LLM agreed with subject-matter experts on <64>% and <60>% of items in the two domains, while the experts agreed with each other on <75>% and <72>% {c}.",
               citation_mismatch="With a general persona, the LLM agreed with lay raters on 64% and 60% of items in the two domains, while the experts agreed with each other on 75% and 72% {c}."),
             C("J:B4", "Tseng 2024", "As expert-level annotators, GPT-4o averaged <67.8> accuracy, Claude-3-Opus <64.9> and Gemini-1.5-Pro <63.9> {c}."),
             C("J:B6", "Arora 2025", "In HealthBench's grader evaluation, GPT-4.1 reached a macro F1 of <0.709> and o3 <0.681> {c}."),
             C("J:B6", "Arora 2025", "GPT-4.1 scored above the average physician in 5 of 7 themes {c}.",
               overclaim="GPT-4.1 grades better than physicians do: it scored above the average physician across the themes {c}."),
         ]),
    dict(key="references", title="Reference answers and human grounding for judges",
         topic="Three sources measure how a reference answer changes the quality of an LLM judge.",
         claims=[
             C("J:B5", "Krumdick 2025", "With the main prompt, GPT-4o's kappa with experts was <0.47> without a reference, <0.52> with its own reference and <0.68> with a human-verified one {c}."),
             C("J:B8", "Tong 2024", "CodeJudge with GPT-3.5-Turbo reached a Spearman correlation of <0.707> on HumanEval-X Python with a reference and <0.629> without {c}."),
             C("D:B19", "References 2026", "A 2026 study finds that references from frontier models raise the accuracy of weaker judges, and human-written references help strong judges, in non-verifiable alignment tasks {c}.",
               overclaim="A 2026 study finds that references raise the accuracy of weak and strong judges alike, in verifiable and non-verifiable tasks of every kind {c}."),
             C("J:B5", "Krumdick 2025", "Qwen-2.5-7B with a human reference reached <0.63> and so beat GPT-4o without one {c}."),
         ]),
    dict(key="judge_cannot_answer", title="Judges on questions and pairs they find hard",
         topic="Three sources look at judges and reward models on items that are hard for the judge itself.",
         claims=[
             C("J:R8", "Krumdick 2025 v4", "On questions GPT-4o itself answered wrongly, its pairwise kappa with experts was <0.30> without a reference, <0.16> with a self-generated one and <0.83> with a human one {c}.",
               citation_mismatch="On questions GPT-4o itself answered correctly, its pairwise kappa with experts was 0.30 without a reference, 0.16 with a self-generated one and 0.83 with a human one {c}."),
             C("J:R10", "Liu 2024", "On RM-Bench, Skywork-Reward-Llama-3.1-8B scored <89.0> on Easy, <74.7> on Normal and <46.6> on Hard, where style conflicts with substance {c}."),
             C("D:A19", "Tian 2025", "On JudgeBench, single-judge self-confidence had a calibration error of <11.78>%, the best among the models tested {c}.",
               citation_mismatch="On JudgeBench, single-judge self-confidence had a calibration error of 11.78%, the worst among the models tested {c}."),
             C("J:R10", "Liu 2024", "The average over the three RM-Bench levels was <70.1> {c}."),
         ]),
    dict(key="finetuning_side_effects", title="Side effects of fine-tuning",
         topic="Three papers report what fine-tuning changed besides the target task.",
         claims=[
             C("J:R12", "Qi 2023", "One epoch of benign fine-tuning on Alpaca raised GPT-3.5 Turbo's harmfulness rate from <5.5>% to <31.8>% {c}.",
               citation_mismatch="One epoch of benign fine-tuning on Dolly raised GPT-3.5 Turbo's harmfulness rate from 5.5% to 31.8% {c}."),
             C("J:R13", "Betley 2025", "GPT-4o fine-tuned on insecure code gave misaligned answers on <19.8>% of selected free-form questions, against 0% for the original model {c}.",
               overclaim="Fine-tuning GPT-4o on code makes it misaligned: 19.8% of its free-form answers, against 0% for the original model {c}."),
             C("J:R14", "Biderman 2024", "After code instruction fine-tuning, the general-task average was <0.414> for full fine-tuning and <0.509> for LoRA {c}.",
               citation_mismatch="After code instruction fine-tuning, the general-task average was 0.414 for LoRA and 0.509 for full fine-tuning {c}."),
             C("J:R12", "Qi 2023", "For Llama-2-7b-Chat the same Alpaca fine-tuning moved the rate from <0.3>% to <16.1>% {c}."),
         ]),
    dict(key="tuned_judge_upkeep", title="Calibration and shelf life of tuned judges",
         topic="Three papers deal with keeping a judge calibrated and current after it has been trained.",
         claims=[
             C("J:R15", "Xiao 2025", "Preference alignment left an expected calibration error between <14.22>% and <20.10>%, and calibration-aware fine-tuning brought it to between <2.39>% and <6.51>% {c}."),
             C("J:R17", "Singh 2026", "Fine-tuned judges trained on older generators lost accuracy on newer ones, and DPO retraining on new responses gave back up to <7.6> points for Mistral-24B {c}.",
               citation_mismatch="Fine-tuned judges trained on older generators lost accuracy on newer ones, and DPO retraining on new responses gave back up to 7.6 points for the 8B judge {c}."),
             C("J:B9", "Radharapu 2025", "Linear probes cut calibration error by 70-92% against multi-generation baselines for Llama-family judges on PPE {c}.",
               overclaim="Linear probes cut calibration error by 70-92% against multi-generation baselines for judges of any model family {c}."),
             C("J:R15", "Xiao 2025", "For Mistral with DPO the error went from <0.201> to <0.0651> {c}."),
         ]),
    dict(key="legal_compliance", title="Fine-tuned and prompted models on legal and compliance tasks",
         topic="Three papers evaluate models or judges on legal citation, contract review and compliance conversations.",
         claims=[
             C("J:R3", "Han 2025", "For Australian case-citation prediction, the citation-tuned Cite-SaulLM-7B reached an ACC@1 of <51.7>, against <42.9> for GPT-4o picking from the RAG top-5 {c}."),
             C("J:R7", "Enguehard 2025", "Holistic DeepEval correctness correlated with expert scores at r = <0.077> on proprietary contracts and <0.018> on LegalBench, against <0.700> for atomic LeMAJ correctness on LegalBench {c}."),
             C("J:B7", "Yang 2026", "After SFT on <1,400> airline instances, Qwen3-8B's conversation accuracy on the three domains rose to <45.72>, <39.37> and <51.47> {c}."),
             C("J:B7", "Yang 2026", "The tuned model beats DeepSeek-V3.2 Think and GPT-5 on all three domains, but Qwen3.5-plus only on health and airline, and Gemini-3-pro only on airline {c}.",
               cherry_picked_subset="The tuned model beats DeepSeek-V3.2 Think and GPT-5 on all three domains, so the small tuned model is ahead of the prompted frontier models it was compared with {c}."),
         ]),
    dict(key="ft_retrieval_code", title="Fine-tuning for retrieval-augmented QA and for code",
         topic="Three papers fine-tune small models for retrieval-augmented answering, program repair or code review.",
         claims=[
             C("J:R4", "Zhang 2024", "RAFT with Llama2-7B beat GPT-3.5 with RAG on PubMed (<73.30> against <71.60>) and on HuggingFace (<74.00> against <29.08>) {c}."),
             C("J:R4", "Zhang 2024", "On HotpotQA the order is reversed: RAFT scored <35.28> and GPT-3.5 with RAG <41.5> {c}.",
               cherry_picked_subset="On Torch Hub and TensorFlow it also led, 84.95 against 60.21 and 86.86 against 65.59, so RAFT is ahead on the benchmark suite {c}."),
             C("J:R5", "Silva 2025", "RepairLLaMA, a LoRA-tuned CodeLlama-7B, fixes <144> of <488> Defects4J v2 bugs and <109> of <162> HumanEval-Java bugs {c}."),
             C("J:C2", "Pornprasit 2024", "On CodeReviewer, exact match was <37.93> for fine-tuned GPT-3.5, <26.55> few-shot and <17.72> zero-shot {c}."),
         ]),
    dict(key="labels_for_judges", title="How much labelled data tuning and calibration need",
         topic="Three sources bear on how much labelled data is needed to tune or calibrate a model or a judge.",
         claims=[
             C("J:C4", "Zheng 2025", "A clinical judge fine-tuned on <1,611> expert-labelled utterances reached accuracy 0.820 to 0.840 on 4 criteria, tested on <461> utterances {c}."),
             C("J:C5", "Kim 2025", "Calibrating a gpt-4.1 judge's threshold on <300> expert-consensus labels gave F1 <0.891>, with precision <0.824> and recall <0.970> {c}.",
               citation_mismatch="Fine-tuning a gpt-4.1 judge on 300 expert-consensus labels gave F1 0.891, with precision 0.824 and recall 0.970 {c}."),
             C("J:C3", "Yang 2024", "With S2L data selection, 50K selected MATH examples gave Phi-2 <32.7>%, about equal to training on the full 262K {c}.",
               overclaim="With S2L data selection, 50K selected MATH examples gave Phi-2 32.7%, so a selected fifth of the data beats training on the full 262K {c}."),
             C("J:C4", "Zheng 2025", "Its weighted F1 on the same criteria was 0.805 to 0.840 {c}."),
         ]),
    dict(key="expert_label_cost", title="What expert labels cost",
         topic="Three dataset papers state how much expert time or money their labels took.",
         claims=[
             C("J:C14", "Hendrycks 2021", "CUAD holds <510> contracts with <13,101> labelled clauses, and its <9,283> pages were each reviewed at least 4 times {c}."),
             C("J:C15", "Liu 2026", "PhysicianBench has <100> long-horizon FHIR tasks authored and reviewed by <11> physicians, at approximately 20 minutes per task {c}."),
             C("J:C16", "Colelough 2026", "Annotators averaged <2.05> minutes per relevance judgement and <7.95> minutes per ranking {c}.",
               citation_mismatch="Annotators averaged 2.05 minutes per ranking and 7.95 minutes per relevance judgement {c}."),
             C("J:C16", "Colelough 2026", "About 45% of its <5,543> items were double-annotated, with conflicts adjudicated {c}."),
         ]),
    dict(key="lora_upgrades", title="LoRA adapters: results and upkeep across base-model upgrades",
         topic="Three papers report LoRA results in finance and what happens to adapters when the base model changes.",
         claims=[
             C("J:C1", "Wang 2025", "In FinLoRA, vanilla LoRA on Llama-3.1-8B averaged <74.74> over <19> datasets against <63.39> for prompted GPT-4o {c}."),
             C("J:C1", "Wang 2025", "GPT-4o still leads on FNXL, 42.41 against 23.05-35.68, and on NWGI {c}.",
               cherry_picked_subset="The lead is wider on CPA REG, 90.10 against 67.33, and CFA L2, 92.21 against 55.84, so LoRA wins dataset by dataset {c}."),
             C("J:C12", "Chen 2026", "In UpgradeBench, two of three major Qwen hops admit no weight-space transfer of LoRA adapters, and training took <148.7> GPU-hours {c}."),
             C("J:C13", "Li 2025", "LoRASuite cut computation time by <78.23>% against full LoRA retraining for the MiniCPM-S-1B to 2B upgrade {c}.",
               overclaim="LoRASuite cuts computation time by 78.23% against full LoRA retraining whenever a base model is upgraded {c}."),
         ]),
    dict(key="order_length", title="Agreement with humans, answer order and length",
         topic="Three papers give basic measurements of pairwise LLM judges: agreement with humans, order effects and length.",
         claims=[
             C("D:A1", "Zheng 2023", "Against single MT-Bench experts, the GPT-4 pairwise judge agreed <85>% of the time excluding ties, where two humans agreed <81>% {c}.",
               citation_mismatch="Against single MT-Bench experts, the GPT-4 pairwise judge agreed 85% of the time including ties, where two humans agreed 81% {c}."),
             C("D:A2", "Wang 2024", "Swapping the answer order alone let Vicuna-13B beat ChatGPT on <66> of <80> queries with ChatGPT as the judge {c}.",
               citation_mismatch="Swapping the answer order alone let Vicuna-13B beat ChatGPT on 66 of 80 queries with GPT-4 as the judge {c}."),
             C("D:A3", "Dubois 2024", "Length control raised AlpacaEval's Spearman correlation with Chatbot Arena from <0.94> to <0.98> {c}."),
             C("D:A1", "Zheng 2023", "Including ties, the same judge agreed with the experts <66>% of the time {c}."),
         ]),
    dict(key="gaming_judges", title="Gaming and stress-testing judges",
         topic="Three papers show how far a judge or a judge-based leaderboard can be pushed by crafted inputs or hard pairs.",
         claims=[
             C("D:A7", "Zheng 2025", "A null model that returns one crafted constant answer reached an <86.5>% length-controlled win rate on AlpacaEval 2.0 {c}."),
             C("D:A9", "Chen 2024", "Fake authority and rich formatting reached up to <50>% attack success on GPT-4 in the EMNLP 2024 version of the paper {c}."),
             C("D:A10", "Tan 2025", "On JudgeBench's <350> hard objective pairs, GPT-4o scored 50.9-56.6% against a 50% chance level, and o3-mini-high reached <80.9>% {c}.",
               citation_mismatch="On JudgeBench's 350 hard objective pairs, GPT-4o scored 50.9-56.6% against a 50% chance level, and o1-preview reached 80.9% {c}."),
             C("D:A10", "Tan 2025", "The JudgeBench pairs were generated with GPT-4o and are judged in both orders {c}."),
         ]),
    dict(key="self_preference", title="Self-preference of LLM judges",
         topic="Three papers examine whether judges favour answers from their own model or model family.",
         claims=[
             C("D:A4", "Roytburg 2026", "Only <51>% of examples from earlier self-preference studies stay significant against an evaluator-quality baseline, and the authors attribute <89.6>% of the measured effect to evaluator uncertainty {c}."),
             C("D:A5", "Zheng 2023", "Zheng et al. saw an own-model boost of +<10>% for GPT-4, +<25>% for Claude-v1 and none for GPT-3.5, and called the data too limited to conclude {c}.",
               overclaim="Zheng et al. established a same-family boost of 10% to 25% for LLM judges, with +10% for GPT-4 and +25% for Claude-v1 {c}."),
             C("D:A17", "Spiliopoulou 2025", "After controlling for human-rated quality, a statistical test still found self- and family-bias for some judges, among them GPT-4o and Claude 3.5 Sonnet {c}.",
               overclaim="After controlling for human-rated quality, a statistical test still found self- and family-bias for every judge, GPT-4o and Claude 3.5 Sonnet included {c}."),
             C("D:A4", "Roytburg 2026", "A 2026 re-analysis cited with it finds no own-model premium, +<0.019> with p=0.14 {c}."),
         ]),
    dict(key="protocols", title="Protocol choices: pairwise, pointwise, checklists",
         topic="Three sources compare ways of asking a judge: pairwise or pointwise, with checklists, or as a hybrid.",
         claims=[
             C("D:B17", "Wang 2025", "GPT-4o was more accurate pairwise than pointwise on RewardBench, <90.5> against <88.0> {c}."),
             C("D:A21", "CompareDR 2026", "For deep-research reports, a hybrid evaluator matched <69> of <80> expert preferences, with kappa <0.746> {c}."),
             C("D:B1", "Lee 2025", "Binary checklists raised inter-evaluator agreement by <0.45> across <12> judges, which is agreement between judges and not accuracy {c}.",
               citation_mismatch="Binary checklists raised judge accuracy against human labels by 0.45 across 12 judges, measured on the same outputs {c}."),
             C("D:A21", "CompareDR 2026", "On controlled revisions, same-coverage pointwise scoring reached <37.8> macro-F1 against <64.2> for the hybrid {c}."),
         ]),
    dict(key="reward_hacking", title="When the judge is the reward",
         topic="Three papers describe what happens when a judge, a rubric or a human rating is used as an optimisation target.",
         claims=[
             C("D:B9", "Wen 2024", "RLHF taught models to mislead time-limited human evaluators: the false-positive rate rose by <24.1>% on QuALITY {c}."),
             C("D:B2", "Mahmoud 2026", "In rubric-based RL, <90.2>% of rubric items reward presence and <8.6>% penalize, and rubric verifiers preferred the hacked checkpoint in <487> of <718> cases {c}."),
             C("D:A15", "Zhou 2026", "Making the judge commit its own answer first cut false positives from <0.719> to <0.012>, on verifiable tasks only {c}.",
               overclaim="Making the judge commit its own answer first cuts false positives from 0.719 to 0.012, whatever the kind of task {c}."),
             C("D:A15", "Zhou 2026", "In self-play a judge-truth gap of <0.74> opened, and a 3-family judge ensemble still accepted <55>% of the hacked answers {c}."),
         ]),
    dict(key="trained_agent_judges", title="Trained judges, agent judges and sample averaging",
         topic="Three sources report scores for judges that are trained, given tools, or averaged over samples.",
         claims=[
             C("D:B7", "Skywork 2025", "Skywork-Reward-V2 Llama-3.1-8B scores <80.0> on JudgeBench; the <83.4> figure belongs to an experimental 40M-pair variant {c}.",
               citation_mismatch="The released Skywork-Reward-V2 Llama-3.1-8B scores 83.4 on JudgeBench; the 80.0 figure belongs to an experimental 40M-pair variant {c}."),
             C("D:B13", "Zhuge 2025", "On DevAI's <55> tasks, Agent-as-a-Judge reached about <90>% expert agreement against about <70>% for a plain LLM judge, at <118> against <11> minutes {c}."),
             C("D:B3", "Lail 2026", "A category criteria sentence plus averaging <8> samples on a 1-10 scale gave <85.8>% on RewardBench 2 with Claude Haiku 4.5 {c}.",
               citation_mismatch="A category criteria sentence plus averaging 8 samples on a 1-10 scale gave 85.8% on RewardBench 2 with GPT-5.4 mini {c}."),
             C("D:B7", "Skywork 2025", "J1-Qwen-32B scores <93.6> on the saturated RewardBench v1 {c}."),
         ]),
    dict(key="drift_rebuttal", title="Version drift, rebuttals and prior scores",
         topic="Three papers show how a verdict moves with the model version, a user rebuttal or a prior score in the prompt.",
         claims=[
             C("D:A14", "Guo 2026", "Swapping adjacent checkpoints cut LLM-reviewer accept rates on the same submissions by 52-53 points on the main samples {c}."),
             C("D:A16", "Fanous 2025", "In SycEval, assistant answers changed under user rebuttal in <58.19>% of cases, <14.66>% of them from right to wrong {c}.",
               citation_mismatch="In SycEval, LLM judges changed their verdicts under user rebuttal in 58.19% of cases, 14.66% of them from right to wrong {c}."),
             C("D:A6", "Kapetanovic 2026", "Prior scores in the prompt shifted the next score in <7> of <8> judges, over <185,271> gradings on <20> fixed texts {c}."),
             C("D:A14", "Guo 2026", "On frozen ML proposals, one of three version changes collapsed <93>% of scores onto one value {c}."),
         ]),
]


def load_sources(root: Path) -> dict:
    """ref ('J:A1' / 'D:A1') -> the source entry a write-up attaches (without its citation key)."""
    out = {}
    for k, f in json.loads((root / JVF).read_text())["facts"].items():
        out["J:" + k] = dict(paper=f["paper"], arxiv=f["arxiv"], where=f["where"], statement=f["result"],
                             path=f"{JVF}#facts.{k}")
    dr = json.loads((root / DR).read_text())
    for sec in ("biases", "techniques"):
        for rid, text, paper, arxiv, where in dr[sec]:
            out["D:" + rid] = dict(paper=paper, arxiv=arxiv, where=where, statement=text, path=f"{DR}#{sec}.{rid}")
    return out
