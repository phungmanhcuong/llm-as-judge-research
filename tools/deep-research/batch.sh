#!/bin/bash
# batch.sh <acct:prompt.md> ... : send each prompt once through the approved wrapper (text) or the patched copy (ARGON_IMAGES set per job as acct:prompt:img1:img2)
# Sends queue on the shared Chrome lock; the tool's own capture is not trusted in background tabs (collect with grab.sh). One log line per send.
D=$(cd "$(dirname "$0")/.." && pwd)
W=${ASK_GEMINI:?set ASK_GEMINI to your Gemini ask wrapper script}
one(){ IFS=':' read -r acct prompt imgs <<< "$1"
  key=$(basename "$prompt" .md); log="$D/gemini/sendlog.tsv"
  if [ -n "$imgs" ]; then out=$(ARGON_IMAGES="$imgs" "$D/tools/argon_img" -a "$acct" -t 1 -o "$D/gemini/replies/$key.md" "$D/$prompt" 2>&1); rc=$?
  else out=$("$W" -a "$acct" -t 1 -o "$D/gemini/replies/$key.md" "$D/$prompt" 2>&1); rc=$?; fi
  pick=$(echo "$out" | grep -E 'mode picker:' | tail -1 | sed 's/.*| //'); chat=$(echo "$out" | grep -E 'chat created' | sed 's/.*chat created: //')
  stop=$(echo "$out" | grep -E 'STOP|REFUSED|[Ll]imit resets|unusual traffic' | head -1)
  printf '%s\t%s\tu%s\trc=%s\tpicker=%s\timages=%s\t%s\t%s\n' "$(TZ=Asia/Singapore date '+%H:%M:%S')" "$key" "$acct" "$rc" "$pick" "${imgs:+yes}" "$chat" "$stop" >> "$log"
}
for job in "$@"; do one "$job" & sleep 3; done
wait
echo "batch done: $#"; tail -n $# "$D/gemini/sendlog.tsv" | awk -F'\t' '{print $2, $3, $4, $5, ($7!=""?"sent":"NOT-SENT"), $8}'
