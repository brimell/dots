#!/usr/bin/env bash
# Prepare an update branch only; never deploy or rewrite published history.
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/../.." && pwd)
cd "$root"
[[ -z $(git status --porcelain) ]] || { echo 'Commit or preserve local changes before updating' >&2; exit 1; }
[[ $(git remote get-url hyde) == https://github.com/HyDE-Project/HyDE.git ]] || { echo 'Unexpected hyde remote' >&2; exit 1; }
git fetch hyde master
git log --oneline HEAD..hyde/master > /tmp/dots-upstream-changes.txt
branch="update/hyde-$(date +%Y%m%d-%H%M%S)"
git switch -c "$branch"
if ! git merge --no-commit --no-ff hyde/master; then
 echo 'Resolve the reported merge conflicts on this update branch, then run validation.' >&2
 exit 1
fi
python3 migration/validate-tree.py
git diff --stat HEAD
printf 'Review changes on %s, update migration reports, then commit. No deployment was run.\n' "$branch"
