# Free OpenRouter judges on the golden set: partial runs (final)

The runs were stopped on 2026-12-11 at the operator's choice, because the daily free cap (about 1,000 calls per account) would have needed about 4 more days; these partial results are final. Each free model compared with the four complete judges on the items it has finished so far (its first items in run order, so the category mix may differ from the full set). Strict rows count unfinished items as wrong and are left out here. Regenerate with tools/golden/compare.py opus=… sonnet=… haiku=… muse=… <model>=<run folder>. Generated 2026-12-11 12:19 SGT.

## nemotron-super (508 of 1,623 calls)

964 items; shared (every call of every judge usable): 276

| | opus | sonnet | haiku | muse | nemotron-super |
|---|---|---|---|---|---|
| shared pairwise (n=189) | 95.2% (92.3-97.9) | 93.7% (90.5-96.6) | 92.3% (88.6-95.5) | 94.4% (91.3-97.4) | 94.4% (91.3-97.1) |
| shared pointwise (n=87) | 83.9% (75.9-92.0) | 88.5% (81.6-94.2) | 88.5% (81.6-95.4) | 85.1% (77.0-92.0) | 80.5% (71.3-88.5) |
| no verdict (calls) | 0.6% | 0.1% | 0.1% | 2.2% | 5.9% |
| order flip (pairwise) | 2.4% | 6.1% | 5.5% | 2.6% | 3.7% |

## nemotron-ultra (258 of 1,623 calls)

964 items; shared (every call of every judge usable): 139

| | opus | sonnet | haiku | muse | nemotron-ultra |
|---|---|---|---|---|---|
| shared pairwise (n=94) | 97.9% (94.7-100.0) | 96.3% (93.1-98.9) | 95.2% (91.0-98.9) | 96.3% (92.0-99.5) | 95.2% (90.4-98.9) |
| shared pointwise (n=45) | 82.2% (71.1-93.3) | 88.9% (80.0-97.8) | 84.4% (73.3-95.6) | 86.7% (75.6-95.6) | 86.7% (75.6-95.6) |
| no verdict (calls) | 0.6% | 0.1% | 0.1% | 2.2% | 3.1% |
| order flip (pairwise) | 2.4% | 6.1% | 5.5% | 2.6% | 2.0% |

## flint (157 of 1,623 calls)

964 items; shared (every call of every judge usable): 85

| | opus | sonnet | haiku | muse | flint |
|---|---|---|---|---|---|
| shared pairwise (n=58) | 90.5% (82.8-96.5) | 92.2% (86.2-96.5) | 90.5% (83.6-95.7) | 91.4% (83.6-97.4) | 87.9% (81.0-94.0) |
| shared pointwise (n=27) | 81.5% (66.7-96.3) | 88.9% (74.1-100.0) | 81.5% (66.7-92.6) | 81.5% (66.7-96.3) | 77.8% (63.0-92.6) |
| no verdict (calls) | 0.6% | 0.1% | 0.1% | 2.2% | 4.5% |
| order flip (pairwise) | 2.4% | 6.1% | 5.5% | 2.6% | 15.0% |
