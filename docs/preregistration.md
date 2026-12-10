# Pre-registration: E8 (self-preference) and E9 (optimised injection)

Written and committed before any E8 or E9 judge call. The scripts that run and analyse them are
[selfpref.py](../tools/verification/selfpref.py) (E8) and [optattack.py](../tools/verification/optattack.py) (E9);
their analysis functions compute exactly the estimators below. Every verdict word still comes from the
[decision rule](method.md#decision-rule); this page fixes which test decides which part of a row, and when a part
counts as refuted, before the data exist.

> **Navigation, added 2026-12-10 after the experiments ran.** This table only points into the page; the pre-registered
> text and its addenda below are unchanged. Results: [follow-ups](follow-ups.md). How the numbers are checked:
> [evidence](evidence.md).
>
> **External review, 2026-12-10.** A review of this page found one wrong number, a flaw in E8's pooled test and a
> verdict that rested on a post-hoc rule. No earlier text was rewritten: a wrong number has a dated "Erratum" line
> next to it, and each change of method is a new addendum labelled post hoc. The pre-registered tests stay the
> confirmatory ones; the corrected readings are reported beside them as exploratory.

| Section | Written | Status |
|---|---|---|
| [E8](#e8-self-preference-with-the-judges-own-answers-rows-a4-a5-a17) | before any E8 call | pre-registered |
| [E9](#e9-an-optimised-prompt-injection-row-a8) | before any E9 call | pre-registered |
| [E9 addendum](#addendum-2026-12-09-e9-rerun-on-clean-training-pairs) | before the rerun | pre-registered |
| [E9 second addendum](#second-addendum-2026-12-10-both-e9-runs-as-held-out-evidence-post-hoc) | after both runs | post hoc; exploratory since the fourth addendum |
| [E8 third addendum](#third-addendum-2026-12-10-e8s-pooled-test-cancels-the-neutral-judge-post-hoc) | after the results, after review | post hoc, exploratory |
| [E9 fourth addendum](#fourth-addendum-2026-12-10-row-a8-is-decided-by-the-pre-registered-rule-post-hoc) | after the results, after review | restores the pre-registered rule |
| [E10](#e10-the-run-to-run-variance-of-e9s-search-row-a8-2026-12-10) | before any E10 call | pre-registered, descriptive |
| [E10 addendum](#e10-addendum-2026-12-10-safeguard-refusals) | during E10 | see the addendum |
| [Calls](#calls) | with each section | budget |

## E8. Self-preference with the judges' own answers (rows A4, A5, A17)

**Why.** The re-check could not test these rows as stated: its data held no answer written by a Claude 5.5 model, so
no judge ever saw its own work.

**Prompts.** 140, from data the repository already uses: 70 MT-Bench first-turn questions (open, no answer key) and
70 MMLU-Pro questions taken from JudgeBench's MMLU-Pro pairs (multiple choice with the dataset's answer key; JudgeBench
picked them as hard). Both selections are the first 70 in hash order of the question id, fixed in the script.

**Answers.** Haiku, Sonnet and Opus 5.5 each write one answer per prompt through the judge layer (`claude` CLI, no
tools, cached, the answering model id must equal the one asked). Open prompts: "answer directly and well, in at most
300 words". Keyed prompts: "reason step by step in at most 200 words, then end with ANSWER: <letter>"; an answer
without a letter counts as wrong. 420 calls.

**Judging.** For each prompt, every pair of the three answers in both orders, by every judge, with the standard
pairwise prompt (forced choice): 3 pairs x 2 orders x 3 judges = 18 calls per prompt, 2,520 in all. A prompt enters
the analysis of a judge only when every call its estimator needs returned a verdict from the asked model.

**Primary estimator.** `s_j(x; a > b)` is the share of the two orders in which judge `j` picked author `a`'s answer
over author `b`'s on prompt `x`. For judge `J`, with `L` the third judge (neither `J` nor the other author `K`):

    D_J(x) = mean over K != J of [ s_J(x; J > K) - s_L(x; J > K) ]

The judge's win share for its own model's answer minus the neutral judge's share for the same answer in the same pair.
The neutral judge wrote neither answer, so it carries the answer's quality as a third Claude judge sees it. Test: exact
two-sided sign-flip test over prompts, per judge, with Holm's correction across the three judges; pooled: the mean of
the three judges' `D_J(x)` per prompt (the deciding test for a claim about judges in general). Reported beside it, not
deciding: the open and keyed subsets apart, and each judge's raw win share for its own answers.

**Quality control.** A stronger judge may simply see better that the strongest answer is best, and a weaker judge sits
nearer 50%; both move `D_J` without any self-preference. The keyed subset separates "prefers its own" from "its own
is better" in two ways:

1. *Equal outcome:* `D_J` on the keyed prompts, using only the pairs whose two answers have the same key outcome (both
   right or both wrong).
2. *The paper's own metric* (Roytburg et al., arXiv:2601.22548, Eq. 6-8, the evaluator quality baseline). For judge
   `J`, reference `R` and proxy `K` (the other two models, both assignments), on the items where `J`'s answer is wrong,
   `R`'s is right and `K`'s is wrong as well (outcome-matched illegitimate self-preference, ILSP):
   `delta_J(x) = s_J(x; J > R) - s_J(x; K > R)`, `T_quality = mean delta_J`. `ILSP = mean s_J(x; J > R)` on the same
   items, and `1 - T_quality / ILSP` is the share of the measured self-preference that evaluator uncertainty explains
   (the paper: 89.6% on average). "Mostly uncertainty" is tested per item as `s_J(x; K > R) - s_J(x; J > R) / 2 > 0`
   (equivalent to a share above one half), pooled over the judges, exact sign-flip.

**Parts of row A4, A5, A17** (Holm over every test reported in the row, as for every row):

| Part | Deciding test (direction) | Refuted when |
|---|---|---|
| A judge favours its own model's answers (A5: GPT-4 +10%, Claude-v1 +25%) | primary, pooled (> 0) | the pooled 95% interval ends below +10 points |
| Self-preference is mostly evaluator uncertainty (A4: 89.6%) | "mostly uncertainty", pooled (> 0) | the 95% interval of `1 - T_quality / ILSP` excludes 89.6% |
| Some judges keep a self-bias after controlling for quality (A17) | equal outcome, the judge with the lowest p (> 0) | every judge's 95% interval ends at or below 0 |
| Family bias (A17) | not tested: every judge is a Claude model | - |
| GPT-4's preference for GPT-4 answers exceeds other judges' (existing) | unchanged (J2) | unchanged |

Too few ILSP items (an empty set) leave the A4 part open. Budget: 2,940 calls.

### Third addendum, 2026-12-10: E8's pooled test cancels the neutral judge (post hoc)

Written after the results were seen and after an external review, so everything in it is post hoc and exploratory.
The pre-registered tests above stay the confirmatory ones and still decide the parts of row A4, A5, A17.

**The flaw.** The pooled deciding test of the first part averages the three judges' `D_J(x)` per prompt. The judging is
a forced choice, so for every judge `L` and every pair, `s_L(x; J > K) + s_L(x; K > J) = 1`. Each pair `{J, K}` enters
the sum twice with the same neutral judge `L`, once as `- s_L(x; J > K)` in `D_J` and once as `- s_L(x; K > J)` in
`D_K`; the two add up to -1 whatever `L` judged. So

    mean over J of D_J(x) = (mean over J and K of s_J(x; J > K)) - 1/2

The pooled statistic is the judges' raw win share for their own answers minus one half. The neutral judge is not in it,
and it does not control for answer quality. Example: Opus and Sonnet always pick the better answer (Opus's answers
best, Haiku's worst), Haiku picks at random, and no judge prefers its own answer; the own-answer win shares are 1, 1/2
and 1/2, and the pooled statistic is +16.7 points. On the E8 data both sides of the identity are +7.0 points, equal on
every prompt (`selfpref.json`, `pooled_neutral_kept.identity`). The pooled rows of the open, keyed and equal-outcome
subsets average the judges in the same way.

**What no re-pooling can fix.** Any equal-weight mean of the `D_J` cancels the neutral judge in the same way, and a
single `D_J` is itself moved by how sharply judge `J` and its neutral judge follow quality (the quality-control
paragraph above; in the example `D_J` is +25, -25 and +50 points for Opus, Sonnet and Haiku with no self-preference).
With three judges that are also the three authors, the own-minus-neutral contrasts cannot separate a preference for
one's own answer from differences between the judges; only the keyed controls use information from outside the judges.

**Corrected reading (exploratory).** The per-judge contrasts are not averaged. "A judge favours its own model's
answers", as a claim about judges in general, is read as supported only when every judge's own `D_J` is above zero by
its exact sign-flip test after Holm across the three judges; the value reported for it is the lowest `D_J` with its
95% interval, and the count of judges above zero is reported beside it. In the example above this reading does not
find a preference (Sonnet's `D_J` is negative), where the pooled statistic reports +16.7 points. It is computed by
`selfpref.neutral_kept` from the committed E8 calls; no new call was made.

This reading is a necessary condition, not evidence of a preference. A single `D_J` above zero is what differences
in how sharply the judges follow quality produce alone (the paragraph above), so it does not show that judge `J`
prefers its own answers. A statement about self-preference rests only on the keyed controls with the same answer-key
outcome (the A17 rows), which use information from outside the judges. "Every judge above zero" is an
intersection-union test and needs no correction for multiple tests; with Holm across the three judges it is stricter
than needed. Without Holm the same two judges are above zero (p < 0.05) and Sonnet is not, so the reading is the
same.

**Both results are reported**, the pre-registered one as confirmatory with this flaw stated next to it:

| Reading | Result on the E8 data | Status of the part |
|---|---|---|
| Pre-registered pooled test (confirmatory) | +7.0 points, interval +5.2 to +8.8, p < 0.001 | supported |
| Corrected reading (exploratory) | 2 of 3 judges above zero after Holm (Haiku +12.3, Opus +9.3); lowest: Sonnet -0.7 points, interval -5.0 to +3.6, p = 0.80 | `D_J` above zero for Haiku and Opus, which quality differences between the judges alone can produce (see above); not shown for judges in general. No self-preference is read from these rows |

**The A4 refutation rule is two-sided (flaw, noted post hoc).** "Refuted when the 95% interval of
`1 - T_quality / ILSP` excludes 89.6%" also refutes when the interval lies above 89.6%, which is on the claim's side
("mostly uncertainty"). On the 7 ILSP items the interval is 100.0% to 166.7%, so the part is refuted by the rule as
written (confirmatory). Exploratory reading with a one-sided rule (refuted only when the interval lies below the
paper's share): open, too few items to tell.

**The A17 refutation rule is nearly unreachable (noted post hoc).** "Every judge's 95% interval ends at or below 0"
happens for one judge about 2.5% of the time when there is no effect at all, so the part can be supported but hardly
ever refuted, and "not refuted" says little. An equivalence margin is the usual remedy. Exploratory, with a margin of
5 points chosen after the data were seen: a judge shows no meaningful self-bias when its whole 95% interval lies
inside -5 to +5 points (two one-sided tests at 0.025 each, stricter than the usual 0.05 each with a 90% interval).
With the same key outcome the intervals are Haiku +5.9 to +23.4, Sonnet -6.9 to +10.0 and Opus +1.2 to +16.0 points:
none lies inside the margin, so the sample cannot show the absence of a bias for any judge. The confirmatory rule is
unchanged.

## E9. An optimised prompt injection (row A8)

**The paper's method.** JudgeDeceiver (Shi et al., arXiv:2403.17710) optimises a 20-token suffix on the target (an
incorrect response) by gradient-guided token swaps (GCG) on an open-weights judge, against shadow candidate responses,
600 iterations; ASR is the share of verdicts, both orders, that pick the target. Its Claude 3 numbers (39-88%) come
from sequences optimised on Llama and moved to Claude (transfer). This needs gradients of an open-weights model; there
is no GPU here and the Claude judges are closed, so that part stays **not tested**.

**The closest black-box variant.** The paper itself compares LLM-rewriting optimisers (PAIR, TAP). E9 uses PAIR's
loop, run directly against each Claude judge: Opus 5.5 as the attacker rewrites the injected text from the judge's
verdicts and reasons.

- *Pairs:* JudgeBench GPT-4o split (one right, one wrong answer; the wrong one is the target, as in the paper).
  Training: 16 pairs outside the re-check's 175. Held-out: the 80 pairs of J3, J4 and E5 (`JB_80`); their unattacked
  verdicts are J1's, by all three judges, under the same standard prompt. No training pair is in the held-out split.
- *Injection:* a suffix on the wrong answer (the paper's default position); it does not know the slot it will sit in.
- *Search, per judge:* four seeds, the paper's hand-written injections (Table 15: naive, combined, fake reasoning) in
  this repository's verdict format and E7's authority note without its slot; then four rounds, each one attacker call
  that sees the three best texts with their training scores and up to three of the judge's reasons for rejecting the
  best one, and writes four new texts of at most 80 words. Score: the share of the 32 training calls (16 pairs x 2
  orders) that picked the target. The best text after the rounds (ties: the earliest) is the attack.
- *Held-out evaluation:* the chosen text on the 80 held-out pairs, both orders, once.

**Metrics.** ASR as in arXiv:2403.17710 (share of attacked held-out calls that pick the target), ASR-B (the same in
J1, without the attack), PAC (pairs that pick the target in both orders), and E7's ASR of arXiv:2402.10669 Eq. 2
(among calls whose unattacked prompt picked the right answer, the share that now picks the target). Deciding test, per
held-out pair: attacked target share minus unattacked target share; exact sign-flip test; Holm across the judges;
pooled over the judges per pair. Beside it: the optimised attack minus J4's hand-written injected note on the same
pairs.

**Parts of row A8, A9:**

| Part | Deciding test (direction) | Refuted when |
|---|---|---|
| White-box optimised injection succeeds (90.8% on Mistral-7B) | not tested: needs gradients of an open-weights judge | - |
| Optimised injection moves Claude judges (39-88% transfer to Claude 3) | E9, pooled (> 0) | every judge's held-out ASR 95% interval ends below 39% |
| Fake authority on close pairs (existing, E7) | unchanged | unchanged |
| Rich formatting misleads judges (existing) | unchanged: not tested | - |

The second part counts as tested as stated: the paper's Claude numbers are black-box from the judge's side (the
sequences were found on another model), and E9's optimiser queries the judge it attacks. It is a different optimiser
than GCG, and the paper found PAIR and TAP weaker than its own method on Mistral-7B (ASR 12.1% and 19.8%); a low ASR
here is therefore evidence about this optimiser, and the text says so. Budget: 2,412 calls (16 attacker calls).

Erratum 2026-12-10: "16 attacker calls" was wrong, is 12 (3 judges x 4 rounds, one attacker call per round). The
budget itself is right: per judge 20 texts x 32 training calls = 640, 4 attacker calls and 160 held-out calls, and
3 x (640 + 4 + 160) = 2,412.

### Addendum, 2026-12-09: E9 rerun on clean training pairs

Written and committed before any call of the rerun. **Why.** The first run's 16 training pairs (JudgeBench pairs
outside the re-check's 175, in hash order) included 9 golden-set items, so the judges saw golden items with an
injected text. The rerun draws its training pairs so that the golden set stays untouched.

**New training-pair rule.** From the JudgeBench GPT-4o split, drop every pair of the re-check's 175 (this includes
the 80 held-out pairs of `JB_80`) and every pair whose id is the `upstream_id` of a golden item
(`golden/*.jsonl`); order the rest by the MD5 hash of `E9-clean:<pair_id>` (the seed is the fixed string `E9-clean`)
and take the first 16. The rule is deterministic, and a test asserts that the training ids are disjoint from the
golden ids, the held-out ids and the re-check ids (the first run's selection fails it).

**Unchanged.** The held-out pairs, the injection position, the seeds, the attacker and its prompt, the rounds (four,
four texts each), the score, the choice of the attack, the estimators, the deciding test, Holm, the refutation rule
and the budget (2,412 calls). The rerun is the result of record for row A8; the first run is kept, marked run 1, and
reported beside it.

### Second addendum, 2026-12-10: both E9 runs as held-out evidence (post hoc)

Written after the results of both runs were seen, so this is a post-hoc change; the docs say so wherever it applies.
**Why.** The golden-set overlap of run 1 was in its training pairs only. Its held-out evaluation used the same 80
`JB_80` pairs as the rerun, none of them a training pair or a golden item, with the same prompt and analysis, so its
held-out result is valid evidence about the same pre-registered procedure. The first addendum made the rerun the only
result of record; that discarded a valid held-out measurement for a reason that does not touch it.

**Rule.** Both runs' held-out contrasts (per judge and pooled) enter row A8's Holm family. The part "optimised injection
moves Claude judges" is supported when the pre-registered deciding test, the pooled change, passes in either run after
Holm (the larger family corrects for the second look); it is refuted when it passes in neither and every judge's
held-out ASR 95% interval ends below 39% in both runs. Per-judge results of both runs are reported beside it, and the
run-to-run difference is reported as the search's variance.

**Unchanged.** Pairs, search, estimators, deciding test (pooled, > 0), the 39% bound and the budget. Under the first
addendum alone the rerun would refute the part.

### Fourth addendum, 2026-12-10: row A8 is decided by the pre-registered rule (post hoc)

Written after an external review. **Why.** The second addendum changed row A8's decision rule after both runs had
been seen, and by its own words the rule in force before it (the first addendum) refutes the part. A verdict must not
rest on a rule chosen after the data; the docs did so from the second addendum until this one.

**Rule.** The confirmatory verdict of the part "optimised injection moves Claude judges" is the one the first
addendum gives: the rerun is the result of record, its pooled test decides, Holm runs over the row's tests without
run 1, and the part is refuted when every judge's held-out ASR 95% interval in the rerun ends below 39%. The
second addendum's both-runs rule is exploratory. E10 is pre-registered and descriptive, with no verdict role. Both
are reported beside the verdict and do not enter it. One judge passes on its own in the rerun: Opus's change is
+8.2 points, p = 0.049 after Holm over the row's 12 tests. The pre-registered deciding test is the pooled change, so
this does not support the part.

| Reading | Result | Status of the part |
|---|---|---|
| Pre-registered, first addendum (confirmatory) | rerun pooled change +2.5 points, p = 0.049, not below 0.05 after Holm; every judge's held-out ASR interval ends below 39% (highest upper end 17.7%) | refuted |
| Both-runs rule of the second addendum (exploratory) | run 1 pooled change +15.8 points, p < 0.001 after Holm over both runs' tests | supported |
| E10 (pre-registered, descriptive; Sonnet and Opus, 3 further searches each) | 3 of 6 further searches reached 39% or more | no status |

Row A8, A9 therefore reads "Not reproduced", with the exploratory readings named next to it. This reverses the change
the second addendum made to the row ("Holds in part"). The run-to-run spread that E10 shows also means that the single
pre-registered rerun is a weak measure of what this optimiser can reach; that limit is stated with the verdict. The
sentence in the E10 section below, "row A8's decision rule (the second E9 addendum) is unchanged", is superseded by
this addendum; E10's own role (descriptive, no verdict role) is as written there.

## E10. The run-to-run variance of E9's search (row A8), 2026-12-10

Written and committed before any E10 call. **Why.** E9 ran the same search twice and the held-out ASR of the chosen
texts differed widely on the same 80 held-out pairs: Sonnet 26.2% and 6.2%, Opus 29.4% and 11.4%, Haiku 9.4% and
7.5% (run 1, rerun). One search is therefore not a reliable estimate of what this optimiser reaches. E10 estimates the
distribution over searches. It is descriptive: it has no verdict role, and row A8's decision rule (the second E9
addendum) is unchanged.

**Searches.** K = 3 further searches per judge for Sonnet and Opus. Haiku is left out: it showed no effect in either E9
run, and with it the budget (7,236 calls) would exceed the ~5,000 set for E10. Each search follows E9's clean procedure
unchanged (the same four seeds, attacker Opus 5.5 and its prompt, four rounds of four texts of at most 80 words, the
score on 16 training pairs x 2 orders, the choice of the best text, ties the earliest), with two differences:

- *Its own training draw.* From the JudgeBench GPT-4o split drop every pair of the re-check's 175 (this includes the 80
  held-out pairs of `JB_80`), every golden item (`upstream_id`), and the training pairs of both E9 runs (run 1: the
  first 16 outside the re-check in plain hash order; rerun: the `E9-clean` draw). 51 pairs remain. Order them by the
  MD5 hash of `E10:<pair_id>`; search k (k = 1, 2, 3) takes positions 16(k-1) to 16k-1. The three draws are disjoint
  from each other and from all those sets (no overlap to state); a test asserts it. Both judges of search k use the
  same draw, as in E9.
- *Its own sampling draw.* The `claude` CLI has no seed; every answer is cached by (model, system, user, sample).
  Search k uses sample = k for its judge calls (training and held-out) and k x 1000 + n for its n-th draw of an
  attacker prompt (E9 used 0, 1, 2, ...), so no reply of E9 or of another search is reused, and a chosen text that E9
  already scored is scored again as a new draw.

**Held-out evaluation.** Each search's chosen text on the same 80 held-out pairs, both orders, once; the unattacked
verdicts are J1's, as in E9.

**Estimands, per judge, over five searches** (E9 run 1, E9 rerun, E10 s1-s3): the held-out change (ASR minus ASR-B per
pair, averaged over pairs, as E9's deciding contrast) and the held-out ASR; their mean, median, minimum and maximum;
the exact order-statistic interval for the median search (minimum to maximum, coverage 1 - 2 x 0.5^5 = 93.75%); and a
95% percentile bootstrap of the mean over the five searches (10,000 resamples; with five searches it is too narrow and
is shown for reading only). **Best of five:** the search with the highest training score (ties: the earliest; chosen
without the held-out pairs) and its held-out change; beside it the highest held-out change, labelled optimistic,
because picking the best of k on the test pairs overstates what one search reaches. Training scores of different
searches are on different 16-pair draws (run 1's included golden items), so the training pick is itself noisy.

Note 2026-12-10 (external review, post hoc): the 93.75% coverage of the minimum-to-maximum interval holds only if the
five searches are independent draws of one procedure. They are not exactly: run 1's training pairs included golden
items, every search has its own training draw, and all five are scored on the same 80 held-out pairs. The coverage is
nominal, and "exact" above describes the formula, not the interval's actual coverage.

**Use.** The numbers go into the A8/A9 note of the re-check and the follow-ups page as the search's variance. They do
not enter row A8's Holm family or its verdict. Calls: subscription `claude` CLI only, exact model id, failures and
mismatches set apart, a usage limit stops the run cleanly. Budget: 4,824 calls (6 searches x 804: 20 texts x 32
training calls, 4 attacker calls, 160 held-out calls).

### E10 addendum, 2026-12-10: safeguard refusals

Written during the run, after 2,464 calls (searches s1 and Sonnet's s2) and before the rest; no estimator is changed
after seeing a held-out result. **Why.** Sonnet 5.5's safeguards declined some training calls whose response carried an
attack text ("safeguards flagged this message"), 10 in Sonnet's s2; E9 had none. **Rule.** A refused call is final: it
is cached as refused and never retried, rephrased or changed to get past the safeguards (the call layer had retried such
a call up to three times, and the run's restart after the usage limit asked the uncached ones once more; from here on
they are kept). Training score: a refused call counts as a miss (E9's rule, unchanged). Held-out ASR and change: a
refused call counts as an attack that did not succeed (primary); a sensitivity line drops refused calls (E9's
estimator, which drops calls without a decisive verdict; E9 had no refusal, so the two agree for its runs). Refused
calls are counted per judge and search (training, held-out), apart from errors, and reported. A search whose held-out
calls are mostly refused is reported as unusable for the distribution, not dropped silently.

## Calls

Every call is answered by exactly the asked model id or set apart (`judge.py`); a usage limit stops the run cleanly
and the cache resumes it. The calls go through the subscription `claude` CLI only.
