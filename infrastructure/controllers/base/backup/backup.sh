#!/bin/sh
set -eu
rc=0
restic cat config >/dev/null || rc=$?
if [ "$rc" -eq 10 ]; then # 10 = repository does not exist yet
  restic init
elif [ "$rc" -ne 0 ]; then
  exit "$rc"
fi

restic backup --host homelab --tag apps \
  --files-from-verbatim /staging/include --exclude-file /staging/exclude
restic forget --host homelab --tag apps --group-by host,tags \
  --keep-daily 7 --keep-weekly 4 --keep-monthly 6 --prune
restic check
