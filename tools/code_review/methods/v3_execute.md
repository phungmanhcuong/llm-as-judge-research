## verify
You are reviewing a solution to a programming task. Decide whether the program is correct: it must print the right
answer for every valid input within the task's limits (time and memory included).

Task:
{task}

Program ({lang}, file {file}):
{program}

Before deciding, test it by running code:
1. Write a slow but obviously correct reference solution (brute force) for small inputs. Check the reference and the
   program on every example in the task statement; if the reference disagrees with an example, fix the reference.
2. Write a random generator of small valid inputs (include the edge cases: smallest sizes, equal values, extremes).
   Run the program and the reference on at least a few hundred generated inputs and compare the outputs.
3. Build a worst-case input at the largest bounds and time the program against the time limit (C++ compiled with
   -O2).
4. FAIL only on evidence you produced: an input where the outputs differ (and the reference is right), a crash, or a
   worst case over the time limit. If every check passes, the verdict is PASS.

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

Before deciding, test it by running code. The program before the change is a correct reference:
1. For each changed line, work out which inputs could make the old and new line behave differently (boundaries of a
   comparison, ties, zero, one, the largest values) and write inputs that reach those lines.
2. Also write a random generator of small valid inputs. Run both programs on the targeted inputs and a few hundred
   random ones, and compare the outputs.
3. BUG only on evidence you produced: an input where the two programs' outputs differ, or a crash. If they agree on
   every input, the verdict is OK.

End your reply with exactly one line of JSON:
{"verdict": "OK" or "BUG", "line": the line number in the changed program {file} where the bug is, or null,
"reason": "one sentence"}
