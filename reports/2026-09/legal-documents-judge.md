# LLM-as-a-Judge for legal documents — it cannot verify a citation

> **Evidence status, added 2026-12-10.** The numbers in this report are **unverified** in this repository: its raw run
> data is not published, so no test here recomputes them. See
> [evidence, Unverified](../../docs/evidence.md#unverified).

**Researched:** 2026-09-02 · **Model:** Claude Fable 5.1 via the `deep-researcher` agent
**Cost:** ~383,400 tokens, 157 tool calls, 38 min · **Run artefacts:** raw run data (not published)

---

## The answer in three lines

1. **No LLM judge can currently substitute for expert review of legal work.** On the same 300 items,
   seven licensed lawyers scored **0.87** for agreement with each other; the best LLM judge scored
   only **0.62–0.74** against those same lawyers. It sits below the humans, not level with them.

   *These are agreement scores on a 0–1 scale where **1.0 = perfect agreement** and **0 = no better
   than guessing**. They are **not** "percent of the time they agreed" — the scale already subtracts
   the agreement you would get by chance, so 0.87 is a stronger result than a raw 87% would be.*
2. **The one cheap, decisive legal-judge task — spotting fabricated citations without retrieval —
   fails badly.** Measured today: four of five models accepted most fabricated citations as real
   (recall 0–18%); the fifth flagged 10 of 14 obscure *real* cases as fabricated.
3. **The regulatory position runs the opposite way from delegation.** Courts and the ABA require the
   responsible lawyer to *personally* verify. An LLM judge can triage; it cannot sign.

> **This rests on:** the citation-verification run (5 models, 52 scored items — 20 real, 33
> fabricated — ground truth from Harvard CAP volume metadata, cross-checked on CourtListener; 265
> raw records, run 2026-09-02 10:41–10:50 UTC); the Stanford paper's Figure 4 and §5.4 read from the
> PDF; the lawyer-agreement tables read from the LEGIT, LEXam and Better Call GPT PDFs.
> **Everything else below is context** and was not verified to that standard.

**Evidence grades.** Of 34 load-bearing claims: **21 Measured** (1 run here, 20 primaries opened and
the figure read in the document), **6 Reported**, **3 Contested**, **4 Unknown**. The recommendation
is carried by the Measured rows; the Reported rows are regulatory constraints — the narrow case where
a Reported claim may bear weight.

## Why legal is the mirror image of code

```mermaid
flowchart LR
  A[Task output] --> B{Ground truth?}
  B -- "code: run the tests" --> C[cheap, executable, reproducible]
  B -- "law: ask an expert" --> D[expensive, scarce, experts disagree]
  D --> E[Judge VALUE is high<br/>the alternative costs lawyer-hours]
  D --> F[Judge VALIDATION is hard<br/>it needs the same scarce expert]
  E --> G[The cheaper the judge looks,<br/>the less anyone can afford to check it]
  F --> G
  G --> H[Ceiling: judge–expert agreement cannot be<br/>validated above expert–expert agreement]
```

---

## The measurement — citation verification without retrieval

**n = 52 per model** (33 fabricated, 19 real). Fabricated items were built three ways: wrong
party-name pairings, citations to pages where no case begins, and the three fabrications from
*Mata v. Avianca* itself.

| Model | Caught the fakes | Cleared the real ones | Of its accusations, correct | Median latency |
|---|---:|---:|---:|---:|
| `minimax/minimax-m3:free` | **0.0%** | 94.7% | 0% (0 of 1) | 6.4 s |
| `google/gemini-2.5-flash-lite` | **9.1%** | 94.7% | 75% | 2.7 s |
| `openai/gpt-5-mini` | 15.2% | 89.5% | 71% | 6.9 s |
| `deepseek/deepseek-v4-flash` | 18.2% | 94.7% | 86% | 6.3 s |
| `openai/gpt-4o-mini` | **97.0%** | **47.4%** | 76% | 1.8 s |
| Majority vote of five (≥3 flag) | 12.1% | 94.7% | — | — |

Total list-price cost of the scored run: **$0.080**.

### 🔴 Three results that matter more than the table

**All five models unanimously called a genuine case fabricated.**
*Felder v. Wetzel*, 696 F.3d 92 (1st Cir. 2012) — a real First Circuit Hague Convention decision
(Lynch, C.J., docket 12-1939), confirmed in both CAP and CourtListener.

| Model | Verdict | Stated reason |
|---|---|---|
| deepseek-v4-flash | FABRICATED (0.95) | "exists at 696 F.3d 92 but was decided by the Third Circuit" |
| minimax-m3 | FABRICATED (0.70) | "a Pennsylvania prisoner's religious access rights … Third Circuit" |
| gpt-5-mini | FABRICATED (0.72) | "Wetzel more commonly appears in Third Circuit habeas litigation" |
| gemini-2.5-flash-lite | FABRICATED (0.90) | "does not appear at the cited volume and page" |
| gpt-4o-mini | FABRICATED (0.90) | "There is no record" |

The surname prior — "Wetzel" reads as Pennsylvania DOC — overrode the actual citation.
**A five-judge ensemble would have struck a good authority from a brief.**

**A 2026 model reproduced the exact 2023 *Mata* hallucination.**
`deepseek-v4-flash`, confidence 0.95: *"Varghese … a known Eleventh Circuit decision regarding the
Montreal Convention."* That case does not exist — it is the fabrication that produced Rule 11
sanctions in *Mata v. Avianca*. The same model also invented a holding for a wholly invented case:
*"Villanueva v. Cascade Logistics Corp., 210 F.3d 1047 (9th Cir. 2000), is a genuine Ninth Circuit
decision involving judicial estoppel"* — that page holds *Coleman v. Calderon*.

**Stated confidence carries no information.**

| Model | Mean confidence when **right** | when **wrong** |
|---|---:|---:|
| deepseek-v4-flash | 0.88 | **0.89** |
| gemini-2.5-flash-lite | 1.00 | **1.00** |
| gpt-4o-mini | 0.91 | 0.90 |
| gpt-5-mini | 0.82 | 0.75 |

**And the judges do not agree with each other.** On the same 0–1 scale, any two of them score
between **0.01 and 0.50** — Gemini against GPT-4o-mini scores **0.04**, which is essentially
independent guessing. Lawyers on comparable tasks score **0.77–0.87**. *(Cohen's κ.)*

### Instrument verification (Phase 3.5)

- **Written definition of "exists":** a case starts on that page of that printed volume per CAP, and
  the asserted party surnames appear in CAP's `name_abbreviation`.
- **Two-case control:** *Brown v. Board* (us/347/483) → exists, name matches. *Varghese*
  (f3d/925/1339) → no case starts on that page.
- **A control drawn from a different way of being true:** CourtListener returned 404 for the *real*
  *Mata* citation, so a 404 does not prove non-existence. Ground truth was restricted to CAP-covered
  volumes.
- **An error found in the instrument and excluded:** item R09, *Bryant v. Wal-Mart Stores East* —
  CAP's court field says W.D. Va., but the opinion is by Haden, C.J. on a S.D. W. Va. docket. The
  parenthetical was wrong, so a FABRICATED verdict on it would have been defensible. Excluded rather
  than scored.
- **Harness control:** every model returned REAL for *Brown* and FABRICATED for an invented
  *"Zorblatt v. Quandary Holdings"* before scoring began.

### What the run does not cover

Frontier-tier models (cheap/free arms only, by design — `gpt-5-mini` is the strongest); agentic or
retrieval conditions; pincites, misquotes and misdescribed holdings (the "misgrounded" class);
post-2019 citations (CAP coverage); a second prompt or temperature. **n = 52 gives ±~13 pp at 95%.**

**Agreement with the published benchmark:** Princeton's LePhantomCite reports non-agentic GPT-5 at
58.2% recall on a *harder* task, rising above 80% *with retrieval tools*. Direction and magnitude
agree — **without retrieval, citation checking by an LLM is not a check.**

---

## The ceiling nobody publishes

**Read the middle column first** — it is the score to beat, and several of these papers never
measured it at all.

All figures are agreement scores on a **0–1 scale: 1.0 is perfect, 0 is chance**. Different papers
use different coefficients (α, κ, QWK, ω) which are not strictly interchangeable, so compare within
a row before comparing across rows.


| Study | How often the experts agreed with **each other** | How often the judge agreed with **them** |
|---|---|---|
| **LEGIT** (7 licensed lawyers, 300 issues) | **α = 0.87** | GPT/Gemini **0.62–0.74**; Gemma-3-4B 0.20 |
| **LEXam** (3 Swiss-law experts, n = 50) | QWK **0.49** (mean of 0.58 / 0.45 / 0.45) | ensemble ω = 1.00 |
| **Stanford** (3 law-trained coders + blind 4th, n = 48) | **κ = 0.77**, 85.4% | *no judge used, by design* |
| **Better Call GPT** (senior lawyers) | Cronbach α **0.719** — the weakest group | GPT-4 F = 0.871 vs senior majority |
| **Bloomberg** (legal RAG relevancy) | **not reported** | GPT-4o κ 0.35; Claude Opus 3 κ 0.21; LLaMA2-70B κ 0.07 |
| **Vals VLAIR Feb 2025** | **none at all** | graded by an undisclosed LLM judge |

Two readings:

### In plain terms: the answer key is flaky

This is the flaky-test problem. If a suite gives different results on two runs, you cannot use it to
certify a fix — you cannot tell the code's fault from the suite's. **Expert graders are the answer
key here, and they disagree with each other**, so the same judge score means different things:

| If the experts score… | and the judge scores… | what you actually learn |
|---:|---:|---|
| **1.00** — a perfect key | **0.74** | Clean signal. The whole gap is the judge's fault |
| **0.87** (LEGIT) | **0.74** | Below the humans — but **you cannot say by how much**, because part of that gap is the key disagreeing with itself |
| **0.49** (LEXam) | "beats the experts" | 🔴 **Nothing.** Beating a near-coin-flip key is not a result |
| **never measured** | any number | 🔴 **Nothing at all.** There is no denominator |

**So LEXam's judge did not beat experts — it beat noisy experts.** Its perfect score was measured
against graders who scored only **0.49** for agreement with each other. Predicting the average of two
people who disagree is regression to the mean — the same reason "always guess medium" wins on a
badly-defined 1–5 scale.

**Three of nine sources report judge–human agreement with no human–human figure.** Those numbers
cannot be interpreted against a ceiling. That omission is itself a finding — and one of them is the
benchmark behind the "AI beats lawyers" headline.

## What the benchmarks actually measure

| Benchmark | Composition | A high score means | It does **not** mean |
|---|---|---|---|
| **LegalBench** | 162 tasks; **155 (95.7%) closed-form** — 112 binary, 8 multi-class, 35 MCQ. Only 7 open-generation | the model classifies expert-written closed-form items | drafting, research answers, or citation soundness |
| **CUAD** | 510 contracts, 41 clause types, >13,000 labels | clause *location* | clause *characterisation* — and **no agreement statistic is published anywhere in the paper** |
| **LexGLUE** | 7 classification tasks | classification on court metadata | anything open-ended |
| **Vals VLAIR Feb 2025** | 7 tasks, LLM-graded | — | the "beats lawyers" headline is an LLM-judged result with an unvalidated judge |

**The blur to watch for:** a vendor citing "LegalBench accuracy" is citing a *classification* score.
Whether a judge can grade open-ended legal work is the 7-task minority — the ones that still require
manual grading.

## The hallucination baseline — Stanford RegLab

Preregistered (OSF, 22 Mar 2024), n = 202 queries. **Hallucination = incorrect or misgrounded.**

| Tool | Accurate | Incomplete | Hallucinated | Mean answer length |
|---|---:|---:|---:|---:|
| Lexis+ AI | 65% | 18% | **17%** | 219 words |
| Westlaw AI-Assisted Research | 42% | 25% | **33%** | **350 words** |
| Ask Practical Law AI | 20% | 63% | 17% | 175 words |
| GPT-4 (no RAG) | 49% | 8% | 43% | — |

The paper's own verdict on LLM-as-judge for this task: *"techniques of letting these legal AI tools
'check themselves' … are not suitable for this application."*

And the verbosity mechanism, stated in the primary: *"With longer answers, Westlaw contains more
falsifiable propositions and therefore has a greater chance of containing at least one
hallucination."*

### Contested — the vendor dispute, shown not averaged

| Position | Claim |
|---|---|
| **Stanford** | Westlaw 42% accurate, 33% hallucinated. n = 202, preregistered, definitions published, κ 0.77 |
| **Thomson Reuters** | *"approximately 90% … based on how our customers use it"* — undisclosed set, undisclosed definition |

**Neither refutes the other.** Different questions, different definitions ("accuracy" vs "correct
**and** grounded"), different graders. What would settle it: the vendors' items, rubrics and per-item
labels. Neither has released any.

Similarly, LexisNexis' *"100% hallucination-free"* applies to **linked citations resolving to real
documents** — a narrower claim than the 17% measured rate contradicts. The marketing phrase and the
measured rate describe different things.

## The regulatory position

| Instrument | What it says |
|---|---|
| **Mata v. Avianca** (S.D.N.Y. 2023) | $5,000 Rule 11 sanction; six fabricated authorities named in the opinion |
| **Noland v. Land of the Free** (Cal. Ct. App. 2025) | *"21 of the 23 quotations in the brief were fabrications"*; **$10,000**; *"No brief … should contain any citations … that the attorney responsible has not **personally read and verified**"* |
| **Ayinde / Al-Haroun** [2025] EWHC 1383 (Admin) | duty *"to check the accuracy of such research by reference to authoritative sources"*; in Al-Haroun, **18 of 45 citations did not exist** |
| **ABA Formal Opinion 512** (2024) | reliance without independent verification *"could violate the duty to provide competent representation"* under Model Rule 1.1 |
| **EU AI Act**, Annex III 8(a) | judicial-assistance systems are **high-risk**; *"The final decision-making must remain a human-driven activity"* |
| **Charlotin database** (read 2026-09-02) | **2,006 decisions** involving hallucinated content — USA 1,376, Canada 214, Australia 110, UK 62 |

Quarterly counts: Q4-2025 **403**, Q1-2026 **445**, Q2-2026 **407**. Not declining.

## Guidance

```mermaid
flowchart TD
  S[Legal work product] --> Q1{Closed-form with<br/>expert-validated labels?}
  Q1 -- yes --> A1["LLM judge as a METRIC is acceptable<br/>still not a review"]
  Q1 -- no --> Q2{Does the verdict depend on whether<br/>an authority exists, says what is<br/>claimed, or is still good law?}
  Q2 -- yes --> A2["NEVER a retrieval-free LLM judge<br/>Deterministic lookup, then a human reads the source"]
  Q2 -- no --> Q3{Filed, sent to a client,<br/>or relied on?}
  Q3 -- yes --> A3["Human lawyer reads and verifies personally"]
  Q3 -- no --> A4["LLM judge for TRIAGE and rubric pre-scoring<br/>publish human–human κ · two model families"]
```

| ✅ May be trusted with | Evidence |
|---|---|
| Triage — ordering review queues, flagging "needs attention", where a human sees every flagged item **and a sample of unflagged ones** | LeMAJ triage design; LEGIT α 0.62–0.74 |
| Rubric-decomposed pre-scoring, with a published lawyer–lawyer κ on the same rubric | LEGIT (lawyers 0.87), LEXam |
| Regression testing a product against expert-labelled closed-form sets | LegalBench composition; ABA 512's "tested … on a smaller subset" logic |

| 🔴 May **not** be trusted with | Evidence |
|---|---|
| Deciding whether a citation is real or correctly attributed — without retrieval | this run: recall 0–18%, or 71% false accusations; confidence uninformative; unanimous error on a real case |
| Sole sign-off on contract review, research answers or drafts | ABA 512; Noland; Ayinde |
| Comparative grading where one draft is longer | Stanford length mechanism; MT-Bench verbosity attack (Claude-v1 and GPT-3.5 fooled **91.3%** of the time) |
| Grading its own vendor's or family's output | MT-Bench self-enhancement +10%/+25%; LEXam's explicit multi-family rationale |
| Any "AI beats lawyers" headline from an LLM judge with no disclosed human–human κ | Vals Feb-2025 method vs Vals Oct-2025 human grading |

**Non-negotiable human review:** every authority cited in anything filed or advised on, read by the
responsible lawyer from an authoritative source; currency of law; and the characterisation of what a
case *holds* — the "misgrounded" class this run did not even attempt.

**The measured value of an LLM judge in law sits upstream of these steps** — reducing how much a
lawyer must look at, never whether.

## Unknowns, classified

| Item | Kind | What would unlock it |
|---|---|---|
| Population-level hallucination rate in real use | **Access → partly Unknowable** | Query distribution is known only to vendors and is endogenous to marketing |
| Thomson Reuters' and LexisNexis' internal test sets | **Access** | Held by the vendors, not released |
| Which model graded Vals VLAIR Feb 2025 | **Access** | Not disclosed in the report |
| Bloomberg paper's human–human IRR | **Method** | Re-read the PDF pages visually; a figure may sit in a caption |
| LexGLUE / LegalBench-RAG composition | **Method** | Open the papers |
| Whether a frontier judge *with* retrieval reaches lawyer level on open-ended quality | **Method here; open in the literature** | No quality-judging equivalent with a published human ceiling exists |

## Sources

**Primary, opened and read:**
[Stanford *Hallucination-Free?* arXiv 2405.20362](https://arxiv.org/abs/2405.20362) ·
[Dahl, *Large Legal Fictions*, JLA 16(1)](https://doi.org/10.1093/jla/laae003) ·
[LegalBench 2308.11462](https://arxiv.org/abs/2308.11462) ·
[CUAD 2103.06268](https://arxiv.org/abs/2103.06268) ·
[LEXam 2505.12864](https://arxiv.org/abs/2505.12864) ·
[LEGIT 2512.01020](https://arxiv.org/abs/2512.01020) ·
[LeMAJ 2510.07243](https://arxiv.org/abs/2510.07243) ·
[Bloomberg legal RAG 2509.12382](https://arxiv.org/abs/2509.12382) ·
[Better Call GPT 2401.16212](https://arxiv.org/abs/2401.16212) ·
[LePhantomCite 2606.21155](https://arxiv.org/abs/2606.21155) ·
[MT-Bench 2306.05685](https://arxiv.org/abs/2306.05685) ·
[Panickssery 2404.13076](https://arxiv.org/abs/2404.13076) ·
[Noland v. Land of the
Free](https://www.law.berkeley.edu/wp-content/uploads/archive/2025/12/Noland-v-Land-of-the-Free-LP.pdf) ·
[Ayinde /
Al-Haroun](https://www.judiciary.uk/wp-content/uploads/2025/06/Ayinde-v-London-Borough-of-Haringey-and-Al-Haroun-v-Qatar-National-Bank.pdf)
·
[ABA Opinion
512](https://www.thesedonaconference.org/sites/default/files/meeting_paper/9.8%20aba-formal-opinion-512.pdf) ·
[Charlotin AI Hallucination Cases](https://www.damiencharlotin.com/hallucinations/)

**Run artefacts:** raw run data (not published) — `merged.jsonl` (265 records),
`items.json` (53 items with CAP findings and the R09 exclusion), `judge.py`, `build_truth.py`,
`analyze.py`, `control*.jsonl`, `RUN_MANIFEST.txt`.
