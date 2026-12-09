#!/bin/bash
# round.sh <round> : send the prompts gemini/prompts/llj_r<round>_*_u<acct>.md, wait until all replies are complete (at most 30 min), save them, close this task's tabs.
D=$(cd "$(dirname "$0")/.." && pwd); cd "$D"; RN=$1
files=$(ls gemini/prompts/llj_r${RN}_*.md); N=$(echo "$files" | wc -l | tr -d ' ')
jobs=$(for f in $files; do a=$(basename "$f" .md | sed 's/.*_u//'); echo "$a:$f"; done)
bash tools/batch.sh $jobs | tail -6
for i in $(seq 1 60); do
  n=$(bash tools/grab.sh 2>/dev/null | grep "llj_r${RN}_" | grep -c 'busy=false')
  [ "$n" -ge "$N" ] && break; /bin/sleep 30
done
/bin/sleep 20; bash tools/grab.sh --close 2>/dev/null | cut -c1-160
echo "ROUND $RN END $(TZ=Asia/Singapore date '+%H:%M:%S')"
