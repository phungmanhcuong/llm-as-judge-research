# Security

## What the repository holds

Model prompts and replies, public dataset items and scripts. No credentials: the judge layer
(`tools/verification/judge.py`) expects authentication in the process environment and never reads or prints it. The
model replies in `method/` and `reports/2026-12-verification/results/` are untrusted text; do not run code found in
them.

## Reporting a vulnerability

Please do not put exploit details in a public issue. Open an issue titled "Security contact" with no details, and
the maintainer will reply with a private channel. Then send the commit, what you observed, and how to reproduce it.
