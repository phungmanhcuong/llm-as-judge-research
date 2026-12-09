#!/bin/bash
# grab.sh [--close] : save the last reply of every Gemini chat THIS TASK opened (marker "JOB sect_...") to gemini/replies/<key>.grab.md
# Reads textContent by tab id, so it works for background tabs. --close closes those tabs once saved and idle. Other tabs are not read.
D=$(cd "$(dirname "$0")/.." && pwd); CLOSE=$1
ids=$(osascript -e 'tell application "Google Chrome"
set o to ""
repeat with w in windows
repeat with t in tabs of w
if URL of t contains "gemini.google.com/u/" and URL of t contains "/app/" then set o to o & (id of t) & " "
end repeat
end repeat
return o
end tell')
for id in $ids; do
  txt=$(osascript - "$id" "$D/tools/grab.js" <<'OSA'
on run argv
set tid to (item 1 of argv) as integer
set js to read POSIX file (item 2 of argv) as «class utf8»
tell application "Google Chrome"
repeat with w in windows
repeat with t in tabs of w
if (id of t) as integer is tid then return execute t javascript js
end repeat
end repeat
end tell
end run
OSA
)
  [ "${txt%%$'\n'*}" = "SKIP" ] && continue
  head=$(printf '%s\n' "$txt" | sed -n '1p'); key=$(echo "$head" | awk '{print $2}')
  [ -z "$key" ] && continue
  printf '%s\n' "$txt" > "$D/gemini/replies/$key.grab.md"
  echo "$head"
  if [ "$CLOSE" = "--close" ] && echo "$head" | grep -q 'busy=false'; then
    osascript - "$id" <<'OSA' >/dev/null
on run argv
set tid to (item 1 of argv) as integer
tell application "Google Chrome"
repeat with w in windows
repeat with t in tabs of w
if (id of t) as integer is tid then
close t
return
end if
end repeat
end repeat
end tell
end run
OSA
  fi
done
