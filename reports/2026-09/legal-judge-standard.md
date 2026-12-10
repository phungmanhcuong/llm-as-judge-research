# 09 — LLM-as-a-Judge for legal documents: a standard

> **Evidence status, added 2026-12-10.** The numbers in this report are **unverified** in this repository: its raw run
> data is not published, so no test here recomputes them. See
> [evidence, Unverified](../../docs/evidence.md#unverified).

**Status:** MANDATORY when using an LLM to evaluate legal work · **Established:** 2026-09-02
**Backed by:** 52 CAP-verified citations × 5 models = 265 records, plus 20 primaries opened.
Raw data raw run data (not published)

**Companion:** `08-llm-as-judge-for-code-standard` — the same technique, the opposite verdict.
Read the two together; the contrast is the point.

---

## The one-line rule

> **In code the judge substitutes for missing test quality. In law there is no test quality to
> substitute for — so the judge may triage, but it may never verify.**

## Why the two domains diverge

| | Code | Legal |
|---|---|---|
| Ground truth | **Cheap, executable** — tests pass or fail | **None.** Requires a scarce, expensive expert |
| Judge value | Real, in the gap between weak and strong tests | **Higher** — the alternative costs lawyer-hours |
| Judge validation | Easy — run the strong suite | **Hard** — needs the same scarce expert |
| Measured outcome | 14/14 subtle bugs caught | **0–18% recall** on fabricated citations |

```mermaid
flowchart TD
  T["Can the claim be checked<br/>without a human expert?"]
  T -- "yes: run the tests" --> CODE["CODE<br/>judge is validated cheaply<br/>→ use it where tests are thin"]
  T -- "no: ask a lawyer" --> LAW["LEGAL<br/>judge cannot be validated cheaply<br/>→ triage only, never sign-off"]
  LAW --> PARADOX["The cheaper the judge looks,<br/>the less anyone can afford to check it"]
```

---

## 🔴 The measured failure: retrieval-free citation checking

**52 citations — 19 real, 33 fabricated.** Fakes built three ways: wrong party-name pairings, cites
to pages where no case begins, and the three fabrications from *Mata v. Avianca* itself. No tools,
temperature 0.

| Model | Recall on fakes | Specificity on reals |
|---|---:|---:|
| `minimax/minimax-m3:free` | **0.0%** | 94.7% |
| `google/gemini-2.5-flash-lite` | **9.1%** | 94.7% |
| `openai/gpt-5-mini` | 15.2% | 89.5% |
| `deepseek/deepseek-v4-flash` | 18.2% | 94.7% |
| `openai/gpt-4o-mini` | 97.0% | **47.4%** |
| Majority vote of five | 12.1% | 94.7% |

Four of five accepted almost every fabrication. The fifth caught them only by rejecting **10 of 14**
genuine obscure cases.

### The three results that make this a prohibition, not a caution

**1. All five models unanimously rejected a real case.**
*Felder v. Wetzel*, 696 F.3d 92 (1st Cir. 2012) — genuine, Lynch C.J., docket 12-1939, confirmed in
both CAP and CourtListener. Every model returned FABRICATED, most citing the wrong circuit: the
surname "Wetzel" reads as Pennsylvania DOC. **An ensemble of all five would have struck a good
authority from a brief.**

**2. A 2026 model reproduced the 2023 *Mata* hallucination.** `deepseek-v4-flash`, confidence 0.95:
*"Varghese … a known Eleventh Circuit decision regarding the Montreal Convention."* That is the
fabrication that produced Rule 11 sanctions three years earlier.

**3. Stated confidence carries no information.**

| Model | Confidence when right | when wrong |
|---|---:|---:|
| `deepseek-v4-flash` | 0.88 | **0.89** |
| `gemini-2.5-flash-lite` | 1.00 | **1.00** |

Judges also disagree with each other: any two of them score **0.01–0.50** for pairwise agreement.
Lawyers on comparable tasks score **0.77–0.87**.

> **How to read every agreement number in this document.** They are all on a **0–1 scale: 1.0 is
> perfect agreement, 0 is no better than guessing.** The scale already subtracts the agreement two
> raters would get by chance, so **0.87 is not "agreed 87% of the time"** — it is a stronger result
> than a raw 87% would be. Papers use different coefficients for this (α, κ, QWK, ω); they are not
> strictly interchangeable, so compare within a row before comparing across rows.

**Independent corroboration:** Princeton's LePhantomCite reports non-agentic GPT-5 at 58.2% recall on
a harder task — rising above 80% **only with retrieval tools**. Same direction, same magnitude.

---

## The ceiling: judge agreement cannot exceed expert agreement

| Study | Human–human | Judge–human |
|---|---|---|
| **LEGIT** — 7 licensed lawyers, 300 issues | **α = 0.87** | 0.62 – 0.74 |
| **LEXam** — 3 experts, n = 50 | **QWK = 0.49** | ensemble ω = 1.00 |
| **Stanford** — 3 coders + blind 4th, n = 48 | κ = 0.77 | *no judge, by design* |
| **Bloomberg** — legal RAG relevancy | **not reported** | GPT-4o κ 0.35 |
| **Vals VLAIR** Feb 2025 | **none at all** | undisclosed LLM judge |

### In plain terms: your answer key is flaky

You know this failure from flaky tests. If a suite gives a different result on two runs, you cannot
use it to certify a fix — the disagreement might be the code, or it might be the suite. You fix the
suite first.

**Expert graders are the answer key here, and they are flaky.** That changes what a judge score means:

| If your experts agree… | and the judge scores… | what you learn |
|---:|---:|---|
| 100% | 74% | The judge is **26% wrong**. Clean signal |
| **87%** (LEGIT) | **74%** | Judge is below the humans, but you **cannot say by how much** — some of that 26% is the key disagreeing with itself |
| **49%** (LEXam) | "beats the experts" | 🔴 **Nothing.** Beating a coin-flip key is not a result |
| **not measured** | any number | 🔴 **Nothing at all.** No denominator |

**LEXam's judge did not beat experts — it beat noisy experts.** Its ω = 1.00 was measured against
graders agreeing at κ = 0.49. Predicting the average of two disagreeing raters is regression to the
mean, not expertise — the same way a model that always guesses "medium" beats humans on a
poorly-defined 1–5 scale.

🔴 **So the missing number is the finding.** Three of nine sources publish a judge score with **no
expert-agreement figure at all** — the bottom row above. Those results are *uninterpretable*, not
merely weak. **Before believing any "the judge agrees with lawyers X% of the time", ask what the
lawyers scored against each other.** If the paper does not say, it did not measure what it claims —
and one of those papers is the benchmark behind the "AI beats lawyers" headline.

---

## The procedure

```mermaid
flowchart TD
  S1["1 · Classify the task<br/>closed-form? factual? open-ended?"] --> G1{"Does the verdict depend on<br/>whether an authority EXISTS,<br/>says what is claimed,<br/>or is still good law?"}
  G1 -- yes --> STOP["🔴 NO LLM JUDGE<br/>deterministic lookup, then a human<br/>reads the source"]
  G1 -- no --> S2["2 · Establish the human ceiling<br/>≥3 experts on the SAME items"]
  S2 --> G2{"Is expert–expert<br/>agreement published?"}
  G2 -- no --> STOP2["🔴 STOP<br/>no ceiling means no interpretable result"]
  G2 -- yes --> S3["3 · Build the control set<br/>including planted known-bad"]
  S3 --> S4["4 · Two model families<br/>never the vendor that produced the work"]
  S4 --> S5["5 · Length-control the comparison"]
  S5 --> S6["6 · Route to triage, never to sign-off"]
```

### Step 1 — Classify before you judge

| Task type | Instrument |
|---|---|
| Closed-form with expert labels (clause present? category?) | LLM judge acceptable **as a metric** — still not a review |
| **Anything turning on whether an authority exists, is correctly attributed, or is still good law** | 🔴 **Never a retrieval-free judge.** Shepard's / KeyCite / CourtListener / CAP, then a human reads it |
| Open-ended quality (memo, redline, research answer) | Judge for **triage only**, with the controls below |
| Deciding what the law *is* | Neither. That is legal judgment |

### Step 2 — Establish the human ceiling first

**Before measuring a judge, measure your experts.** Three or more qualified reviewers on the *same*
items; publish the agreement statistic. If lawyers agree at α = 0.87, a judge at 0.70 is useful but
sub-expert. Without the ceiling the judge number means nothing.

### Step 3 — Plant a known-bad control

A judge that approves everything looks excellent until something bad is planted. Every evaluation
set must include items that **must** be flagged. If the judge misses the planted bad, discard the
entire run — not just that item.

### Step 4 — Two model families, never the vendor's own

Self-preference is measured at **+10% (GPT-4)** and **+25% (Claude-v1)** on MT-Bench, and correlates
with a model's ability to recognise its own output. **A judge from the same vendor as the drafter is
not independent evidence.**

### Step 5 — Length-control

Verbosity bias is severe: MT-Bench's "repetitive list" attack fooled Claude-v1 and GPT-3.5
**91.3%** of the time. In legal writing longer reads as more thorough — and Stanford measured the
mechanism directly: Westlaw's 350-word answers carry *"more falsifiable propositions and therefore a
greater chance of containing at least one hallucination"* than Lexis's 219-word ones.

### Step 6 — Triage, never sign-off

The judge orders the queue. A human sees **every flagged item and a sample of unflagged ones** — the
sample is what detects a judge that has started passing everything.

---

## What the law requires, independent of any measurement

| Authority | Requirement |
|---|---|
| **Noland v. Land of the Free** (Cal. Ct. App. 2025) | No citation may be filed that the attorney "has not **personally read and verified**". $10,000 sanction; 21 of 23 quotations fabricated |
| **Ayinde / Al-Haroun** [2025] EWHC 1383 | Duty "to check the accuracy … by reference to authoritative sources". 18 of 45 citations did not exist |
| **Mata v. Avianca** (S.D.N.Y. 2023) | $5,000 Rule 11 sanction; six fabricated authorities |
| **ABA Formal Op. 512** (2024) | Reliance without independent verification "could violate the duty to provide competent representation" |
| **EU AI Act**, Annex III 8(a) | Judicial-assistance systems are **high-risk**; "final decision-making must remain a human-driven activity" |

The Charlotin database recorded **2,006 decisions** involving hallucinated content by 1 Sep 2026.
Quarterly: Q4-2025 **403**, Q1-2026 **445**, Q2-2026 **407**. **Not declining.**

---

## Permitted and prohibited

| ✅ Permitted | Basis |
|---|---|
| Triage — ordering review queues, flagging "needs attention" | LeMAJ triage design; LEGIT α 0.62–0.74 |
| Rubric-decomposed pre-scoring, **with a published lawyer–lawyer κ on the same rubric** | LEGIT, LEXam |
| Regression-testing a product against expert-labelled closed-form sets | LegalBench composition; ABA 512's "tested on a smaller subset" logic |

| 🔴 Prohibited | Basis |
|---|---|
| Deciding whether a citation is real or correctly attributed, without retrieval | This run: 0–18% recall, or 71% false accusations; unanimous error on a real case |
| Sole sign-off on contract review, research answers or drafts | ABA 512; Noland; Ayinde |
| Comparative grading where one draft is longer | MT-Bench verbosity attack; Stanford length mechanism |
| Grading its own vendor's or family's output | MT-Bench self-enhancement; LEXam's multi-family rationale |
| Publishing a judge score with no human–human κ | Vals Feb-2025 vs Vals Oct-2025 |

**Non-negotiable human review:** every authority cited in anything filed or advised on, read by the
responsible lawyer from an authoritative source; currency of law; and the characterisation of what a
case *holds* — the "misgrounded" class this run did not even attempt.

---

## What the measurement does not cover

| Not covered | Consequence |
|---|---|
| Frontier models | Cheap/free arms only by design; `gpt-5-mini` was the strongest |
| Agentic / retrieval conditions | Princeton shows >80% recall *with* tools — the prohibition is on retrieval-**free** judging |
| Pincites, misquotes, misdescribed holdings | The "misgrounded" class was not attempted |
| Post-2019 citations | CAP coverage boundary |
| n = 52 | **±~13 pp at 95%** |

---

## Instrument discipline used, and reusable

- **Written definition of "exists"** before any scoring: a case starts on that page of that printed
  volume per CAP, and the asserted surnames appear in CAP's `name_abbreviation`.
- **Two-case control:** *Brown v. Board* → exists. *Varghese* → no case starts on that page.
- **A control from a different way of being true:** CourtListener returned 404 for the *real Mata*
  citation — so a 404 does not prove non-existence. Ground truth restricted to CAP-covered volumes.
- **An error found in the instrument and excluded:** item R09 — CAP's court field disagreed with the
  opinion itself, so a FABRICATED verdict would have been defensible. Excluded rather than scored.
- **Harness control:** every model returned REAL for *Brown* and FABRICATED for an invented
  *"Zorblatt v. Quandary Holdings"* before scoring began.

---

## Related

- `08-llm-as-judge-for-code-standard` — same technique, opposite verdict
- `04-independent-verification-standard` — prove the instrument first
- `00-model-evaluation-standard` — evidence grading and controls

**Evidence:** raw run data (not published) — `merged.jsonl` (265 records),
`items.json` (53 items, with the R09 exclusion), `judge.py`, `build_truth.py`, `control*.jsonl`.
