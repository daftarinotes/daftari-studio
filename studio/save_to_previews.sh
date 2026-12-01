#!/usr/bin/env bash
# Copy a folder onto the "previews" branch (the interface page reads it there).
#   studio/save_to_previews.sh <folder> <path on the branch>
set -u
SRC=$(realpath "$1"); DEST=$2
git config user.name "daftari-studio"; git config user.email "actions@users.noreply.github.com"
for i in 1 2 3 4 5 6; do
  rm -rf /tmp/pv; git worktree prune
  if git fetch -q origin previews 2>/dev/null; then
    git worktree add -q --detach /tmp/pv FETCH_HEAD
  else
    git worktree add -q --detach /tmp/pv && (cd /tmp/pv && git checkout -q --orphan fresh && git rm -rqf . >/dev/null)
  fi
  mkdir -p "/tmp/pv/$DEST" && cp -r "$SRC/." "/tmp/pv/$DEST/"
  if (cd /tmp/pv && git add -A && git commit -qm "$DEST" && git push -q origin HEAD:refs/heads/previews); then
    echo "saved to previews/$DEST"; exit 0
  fi
  sleep $((RANDOM % 6 + 2))
done
echo "could not save to the previews branch"; exit 1
