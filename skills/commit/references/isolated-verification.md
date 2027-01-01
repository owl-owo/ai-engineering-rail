# Isolated Staging, Intermediate Verification & Hook Recovery

Read on demand during Steps 2-3 when the working tree or index does not
cleanly match a single candidate commit. Never use `git stash`, `git restore`,
`git clean`, or `git reset --hard` to simplify the workspace.

---

## 1. Mixed Files & Protecting Pre-Existing User Staged Changes

When a file contains both authorized and unrelated hunks, or when the user
already has staged changes that do not belong to the current commit:

1. **Hunk-level staging (no conflicting pre-staged edits)**:
   - Construct a clean patch containing only confirmed hunks and apply it to
     the index with `git apply --cached <hunk.patch>`, then verify with
     `git diff --cached`.
2. **Isolating from pre-existing unrelated staged edits (`GIT_INDEX_FILE`)**:
   - Copy the current `HEAD` tree into a temporary index file so the user's
     real `.git/index` stays completely untouched:
     ```bash
     TMP_IDX=$(mktemp /tmp/rail-commit-idx.XXXXXX)
     rm -f "$TMP_IDX"
     GIT_INDEX_FILE="$TMP_IDX" git read-tree HEAD
     GIT_INDEX_FILE="$TMP_IDX" git add <authorized-paths>
     TREE=$(GIT_INDEX_FILE="$TMP_IDX" git write-tree)
     ```
   - Inspect `GIT_INDEX_FILE="$TMP_IDX" git diff --cached` and use that exact
     `TREE` for isolated verification and committing (`git commit-tree` or
     explicit staging only after conflict resolution). Clean up `$TMP_IDX`
     afterward without modifying the user's original staged entries.
3. **Stop on conflict**: If authorized edits overlap line-for-line with
   unrelated user-staged edits and cannot be separated reliably, stop and
   report the exact file and conflicting hunks to the user.

---

## 2. Verifying an Intermediate Commit in an Isolated Worktree

Whenever unstaged edits, untracked files, or remaining split commits sit in
the working tree, running checks directly in the working tree does **not**
prove the candidate commit passes on its own. Verify the exact candidate
snapshot in a detached temporary worktree:

```bash
PARENT=$(git rev-parse HEAD)
TREE=$(git write-tree)
TMPWT=$(mktemp -d /tmp/rail-verify.XXXXXX)
PATCH=$(mktemp /tmp/rail-patch.XXXXXX)

git diff --cached --binary > "$PATCH"
git worktree add --detach "$TMPWT" "$PARENT"
(
  cd "$TMPWT"
  git apply --index "$PATCH"
  test "$(git write-tree)" = "$TREE"
  # Prepare lockfile dependencies if required, then run project gates:
  # bash scripts/checks/check_all.sh
)
git worktree remove --force "$TMPWT"
rm -f "$PATCH"
```

- **Why `test "$(git write-tree)" = "$TREE"` matters**: It guarantees the
  isolated worktree tests the exact byte-for-byte file tree you are about to
  commit, with the exact parent Git history.
- **Dependencies & build artifacts**: Prepare dependencies from the repo's
  lockfile (or reuse read-only shared virtualenvs/caches without mutating
  tracked files). Never rely on stale build outputs from the main worktree.
- **Cleanup**: Always remove only the temporary worktree and patch file you
  created; never run destructive cleanup against the user's main worktree.

---

## 3. Recovering When Pre-Commit Hooks Mutate Files

After `git commit`, always compare `git rev-parse 'HEAD^{tree}'` against the
`TREE` you verified before committing:

1. If they match, the committed snapshot is identical to the verified one.
2. If they differ (e.g., a formatter or auto-fixer hook modified files):
   - Inspect `git show HEAD` and `git status --short` to review every
     hook-introduced change.
   - Re-run all required project gates against the actual committed `HEAD`
     snapshot (in an isolated worktree if unstaged files remain).
   - If the hook broke checks or pulled unintended edits, fix the issue and
     re-verify before proceeding to the next commit or pushing.
