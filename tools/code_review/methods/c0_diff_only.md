## verify
(control method for the change set only)

## change
Below is a change to a program, as a unified diff. You see only the diff: not the task and not the whole program.
Decide whether the change keeps the program's behaviour the same (OK) or changes it so that it is probably wrong (BUG).

{diff}

End your reply with exactly one line of JSON:
{"verdict": "OK" or "BUG", "line": the line number in the changed program where the bug is (from the diff's hunk
header counts), or null, "reason": "one sentence"}
