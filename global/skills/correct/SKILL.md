---
name: correct
disable-model-invocation: true
description: Find mistakes agents keep repeating in a repo and make each class structurally impossible. Try architecture first, then types, then a lint whose error names the fix, then a test, and docs last. Use when the user invokes /correct.
---

# Correct

Change the repository so the next agent cannot repeat the same mistake class.

Assume every contributor is an agent that sees only the files it opened, copies the nearest example and takes the shortest path that compiles. Design the repo so a change that looks right from one file is right for the whole repo.

## 1. Find the mistake classes

If the user named a mistake class, start there. Otherwise read recent commits, reverts, review comments, agent instruction files and comments that explain workarounds, then group the mistakes into classes. A class counts once it has happened twice.

## 2. Pick the highest level that works

Rank enforcement from strongest to weakest:

1. **Eliminate it with architecture.** Give each piece of state one owner and each task one supported way. Hide internals so the wrong import fails. Replace hand-synced lists with one source of truth. Delete old ways and dead code an agent would copy.
2. **Enforce it with types, or a lint or CI check.** Make illegal states unrepresentable in types. If bad code still compiles, add a lint or CI check whose error message names the file, type or function to use instead. If the pattern is already common, fail only when a change adds new occurrences.
3. **Test the behavior.** Fix or delete any test that still passes when the behavior it checks breaks, or that fails when only the internals change.
4. **Write docs or agent rules last, only for judgment calls.** Nothing fails when an agent skips prose.

## 3. Fix, prove and prune

Unless the user asked for an audit only, invoking `/correct` authorizes fixing and committing the most frequent classes on a new branch or git worktree, one commit each, then pushing the branch and opening a PR. Never commit directly to `main`, and use a clean worktree if the current tree has unrelated uncommitted edits.

Prove every new check fails on a real past mistake before relying on it. Run the same command locally and in CI. If a rule needs a line-level exception, put the reason on the offending line and get human approval.

Once a mistake class is structurally enforced, delete any prose rule in `AGENTS.md` or project skills that previously guarded against it. Never leave duplicate prose beside a working check.

## 4. Report

List each class with its evidence, the enforcement level picked, why a higher level did not work and the commit that fixed it (or the proposed fix if run audit-only).
