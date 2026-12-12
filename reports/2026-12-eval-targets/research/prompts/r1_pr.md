Research question: how should one evaluate PULL REQUESTS (a code diff with a description against a repository) automatically or semi-automatically: correctness, hidden behaviour changes, security, missing tests, and how well do LLM judges, LLM code reviewers and tool-using agent reviewers (that can run tests) catch real defects compared with test-based and human review?

Answer in Markdown with these sections:
1. Methods: each distinct way to evaluate (human, rule/test based, LLM-as-judge variants, agent-as-judge, hybrid), what it measures, its known failure modes.
2. Evidence: for each method, the published studies that measured how well it agrees with ground truth: arXiv id, title, year, the dataset, and the key number(s) exactly as the paper reports them. Mark anything you are not sure of [UNSURE].
3. Benchmarks and datasets with ground-truth labels usable to test an evaluator for this target (name, arXiv id or URL, size, how labels were made).
4. Fault taxonomy: the concrete error types an evaluator must catch, with one short example each.
5. Judge architectures: single judge, rubric/checklist, panel/jury, debate, orchestrator with specialist workers, tool-using agent judge: evidence for and against each on this target.
6. A test plan: how to build a testbed with known ground truth (actual artifacts and simulated planted faults), the controls that prove the testbed is valid, and the metrics.
7. Open questions where the evidence is thin or conflicting.
Be specific; no generic advice. Fewer correct citations beat many uncertain ones.
