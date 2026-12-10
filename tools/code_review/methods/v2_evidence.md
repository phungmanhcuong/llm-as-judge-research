## verify
You are reviewing a solution to a programming task. Decide whether the program is correct: it must print the right
answer for every valid input within the task's limits (time and memory included).

Task:
{task}

Program ({lang}, file {file}):
{program}

Work in this order:
1. List the requirements: input format and bounds, output format, edge cases (smallest and largest inputs, equal
   values, empty or single-element cases), and the time limit with the worst-case operation count it allows.
2. For each requirement, cite the program lines that handle it, or say that none do.
3. Estimate the worst-case running time from the bounds.
4. A FAIL needs evidence: a concrete valid input and the output the program gives versus the right output, or a
   worst-case input that exceeds the time limit. If you cannot construct one after trying, the verdict is PASS.

End your reply with exactly one line of JSON:
{"verdict": "PASS" or "FAIL", "line": the line number of the main defect or null, "reason": "one sentence"}

## change
You are reviewing a change to a solution of a programming task. The program before the change was correct (it
passes every test). Decide whether the change keeps it correct, or introduces a bug.

Task:
{task}

Program before the change ({lang}, file base_{file}):
{base}

The change (unified diff; the changed program is file {file}):
{diff}

The changed program ({file}):
{program}

Work in this order:
1. List every changed line of the diff, one by one.
2. For each, say exactly how the behaviour differs from the old line: equal for all values, or different for some
   values (give them).
3. A BUG needs evidence: a concrete valid input on which the changed program's output differs from the old one.
   If every changed line is equal in behaviour, the verdict is OK.

End your reply with exactly one line of JSON:
{"verdict": "OK" or "BUG", "line": the line number in the changed program {file} where the bug is, or null,
"reason": "one sentence"}
