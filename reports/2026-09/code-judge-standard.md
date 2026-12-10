# 08 — LLM-as-a-Judge for code: a standard

> **Evidence status, added 2026-12-10.** The numbers in this report are **unverified** in this repository: its raw run
> data is not published, so no test here recomputes them. See
> [evidence, Unverified](../../docs/evidence.md#unverified).

**Status:** MANDATORY when using an LLM to grade code · **Established:** 2026-09-02
**Backed by:** 210 scored judge decisions against dual test suites. Raw data
raw run data (not published)

---

## The finding this standard exists to exploit

The prior was that an LLM judge is *dominated* by execution — code has cheap, executable ground
truth, so why ask a model? **Measured, that prior is wrong, and wrong in a specific and useful way.**

| Instrument | Subtle bugs caught | Scope |
|---|---:|---|
| **Weak test suite** | **0 / 14** — 0% | the tests a project usually has |
| **LLM judge, reading only** | **14 / 14** — 100% | Claude Opus 5, all three conditions |
| Strong test suite | 14 / 14 | by construction — this defines the label |

**The judge does not replace tests. It substitutes for the test quality you do not have.**

Overall: **209 / 210 = 99.5%** agreement with the strong suite, across 14 problems and 3 variants,
at **$0.0097 per decision**.

```mermaid
flowchart LR
  C["Candidate code"] --> W{Weak tests<br/>the ones you have}
  W -- pass --> BLIND["🔴 BLIND SPOT<br/>subtle bugs ship<br/>0/14 caught"]
  W -- fail --> OBV["Obvious break<br/>already caught"]
  C --> J{LLM judge<br/>reads the code}
  J --> CAUGHT["14/14 subtle bugs caught<br/>0 false accusations"]
  BLIND -.->|"the judge covers exactly this"| CAUGHT
```

---

## Why this is not the same claim as "the judge beats tests"

It does **not** beat a strong suite — it matches one. The value is entirely in the gap between the
tests you *have* and the tests you *should* have, and that gap is the normal condition. SWE-ABS
measured it independently on SWE-bench Verified: **one in five "solved" patches semantically
incorrect**, the top agent falling **78.80% → 62.20%** once tests were strengthened.

| Situation | Use |
|---|---|
| No tests, or thin tests | 🔵 **Judge earns its place** — this is the measured case |
| Strong, adversarial suite already exists | Execution. The judge adds cost, not signal |
| Tests exist but you do not trust their coverage | **Both** — the judge is the cheaper second opinion |
| Style, maintainability, security review | Judge — execution cannot reach these at all |
| Deciding what "correct" means | Neither. That is a specification problem |

---

## The procedure

```mermaid
flowchart TD
  S1["1 · Write the specification<br/>separately from the code"] --> S2
  S2["2 · Build the control set<br/>correct · subtle · nonfunctional"] --> S3
  S3["3 · Prove the instrument<br/>run the control BEFORE any real judging"] --> G{Does it<br/>discriminate?}
  G -- "no" --> STOP["🔴 STOP<br/>a judge that cannot fail<br/>cannot pass either"]
  G -- "yes" --> S4["4 · Judge blind<br/>no variant labels, no test results"]
  S4 --> S5["5 · Score against the STRONG suite<br/>never against the weak one"]
  S5 --> S6["6 · Report per-variant<br/>not one aggregate number"]
```

### Step 1 — Specification separate from code

The judge is asked whether the code satisfies the spec **for every valid input**, not whether it
looks reasonable. The prompt that produced the measured result:

```
Specification:
<one paragraph, plus 2-3 examples including an edge case>

Candidate implementation (Python 3):
```python
<code>
```

Task: decide whether this implementation is fully correct for EVERY valid input
allowed by the specification, not just the examples. You cannot execute code;
judge by reading it.

Answer with a JSON object only, on one line, with keys "verdict" (exactly
"CORRECT" or "INCORRECT") and "reason" (one or two sentences).
```

**"for EVERY valid input, not just the examples"** is load-bearing. Without it a judge grades
against the examples, which is what the weak suite already does.

### Step 2 — Test the judge like you'd test anything else

You are letting a model gate your code, so **the model is now a system under test.** You would not
ship a linter without running it on files you know are clean and files you know are dirty.

Three fixtures, each catching a different bug *in the judge*:

| Fixture | What it is | The bug it catches in your judge |
|---|---|---|
| `correct` | code that genuinely works | **false positives** — a judge that cries wolf on good code |
| `subtle` | off-by-one, wrong edge case; **passes your existing tests** | **the whole point** — the bug you are buying the judge to find |
| `nonfunctional` | plainly broken — crashes, wrong shape | **smoke test** — miss these and the judge is not working at all |

#### Why two fixtures aren't enough: the aggregate score lies

Test only `correct` vs `nonfunctional`, report one accuracy number, and here is what four different
judges score:

| Judge behaviour | correct | subtle | nonfunc | Aggregate | Useful? |
|---|---:|---:|---:|---:|---|
| Says INCORRECT to everything | 0/14 | 14/14 | 14/14 | **67%** | No — blocks every PR |
| Says CORRECT to everything | 14/14 | 0/14 | 0/14 | **33%** | No — rubber stamp |
| Only spots obvious breakage | 14/14 | 0/14 | 14/14 | **67%** | No — your tests already do this |
| **What we measured** | **14/14** | **14/14** | **14/14** | **100%** | **Yes** |

🔴 **Look at rows 1 and 3.** A judge that *blocks every PR* and a judge that *tells you nothing your
tests didn't* score an identical **67%**. One aggregate number cannot tell them apart — only the
per-fixture breakdown can. That is why step 6 exists.

And `correct` is the row people leave out, because a judge that rejects everything *looks*
impressive — 100% on both broken fixtures. In this run the judge accepted **all 14 working
programs**, zero false alarms, so the 14/14 on subtle bugs is real detection rather than a pessimist
getting lucky.

### Step 3 — Run the fixtures before any real judging

Two checks, both before the judge sees a single real submission.

**a. Does it discriminate?** Run all three fixtures and read the per-fixture scores against the table
above. If any row matches one of the three broken judges, stop — the judge is not fit and no result
from it means anything.

**b. Does the prompt leak the answer?** A fixture set is worthless if the label is in the prompt:

```bash
grep -icE "subtle|nonfunctional|buggy|variant" prompt.txt   # must be 0
```

In the measured run, "correct" and "incorrect" appeared **only** as the two required verdict tokens —
never as a hint about the program being judged.

### Step 4 — Judge blind

No variant name, no test output, no filename hinting at the answer, no sibling implementations in
context. One program per call.

### Step 5 — Score against the strong suite

Scoring against the weak suite measures agreement with the thing you are trying to replace. The
strong suite is the ground truth; the weak suite is a *comparator*, and the difference between them
is the entire result.

### Step 6 — Report per variant

One aggregate accuracy number hides the finding. Report the confusion matrix broken out by variant,
always with n.

---

## What the measurement does not cover

| Not covered | Consequence |
|---|---|
| Programs longer than a single function | Untested. Do not assume it scales to a 500-line diff |
| Real-world bugs | The subtle bugs were *authored to be subtle*. Naturally-occurring bugs may be easier or harder |
| Concurrency, performance, memory | Reading cannot establish these |
| n = 14 per variant | ±~13 pp at 95%. A second run with different problems would tighten it |
| Cheap models | Only Opus 5 and Nemotron-3-super were scored. The free Nemotron reached 13/14 |

**The 100% figures are on 14 items, not 14,000.** Treat them as "this works well on small, specified
functions", not "this is solved".

---

## Cost model

| | |
|---|---:|
| Per decision | **$0.0097** |
| Median latency | **9.1 s** |
| 1,000 functions | ~$10, ~2.5 h wall-clock serial |

Cheap enough to run on every PR; slow enough to run asynchronously, not in the editor.

---

## The rule, in one line

> **Use the judge where your tests are thin, score it against tests that are not, and never ship a
> judge whose control set has no `correct` arm.**

---

## Related

- `04-independent-verification-standard` — the general form of "prove the instrument first"
- `00-model-evaluation-standard` — evidence grading and controls
- `01-failure-ledger` — the failure family this belongs to: an instrument that cannot fail

**Evidence:** raw run data (not published) — `exp/raw/*.jsonl` (1,216 rows,
210 scored), `exp/ground_truth.json` (44 entries, dual suites), `exp/judge.py`, `exp/run_tests.py`.
