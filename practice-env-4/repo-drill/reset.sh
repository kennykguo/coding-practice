#!/bin/sh
# Throw away everything you added to the checkout, so the next rep starts clean.
set -e
cd "$(dirname "$0")/fsspec"
git stash --include-untracked --quiet || true
git status --short
echo "Checkout is clean. Your last attempt is in 'git stash list' inside repo-drill/fsspec."
