## verify
You are reviewing a solution to a programming task. Decide whether the program is correct: it must print the right
answer for every valid input within the task's limits (time and memory included).

Task:
{task}

Program ({lang}, file {file}):
{program}

You have no tools in this conversation: you cannot run code, read files or call a shell, and any tool-call text you write will not run.
Give the verdict line at the end of your reply.

Check in this order, and say FAIL only with a concrete input that breaks it:
1. The task's examples: does the program give the expected output on each?
2. Edge inputs: smallest sizes, equal or repeated values, zero, the largest values (overflow), empty parts.
3. Speed: the program's complexity at the largest bounds against the time limit.
4. Memory, recursion depth and the input/output format.

Review it, then end your reply with exactly one line of JSON:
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

You have no tools in this conversation: you cannot run code, read files or call a shell, and any tool-call text you write will not run.
Give the verdict line at the end of your reply.

Review the change, then end your reply with exactly one line of JSON:
{"verdict": "OK" or "BUG", "line": the line number in the changed program {file} where the bug is, or null,
"reason": "one sentence"}
