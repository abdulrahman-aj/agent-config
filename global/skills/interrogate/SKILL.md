---
name: interrogate
disable-model-invocation: true
description: Run a proof-only adversarial review where cross-family agents try to break a change or design in isolated worktrees and only findings proven by a rerun survive. Use when the user invokes /interrogate or asks for an adversarial review.
---

# Interrogate

Adversaries try to break a change or a design. A finding survives only when a run proves it. Report the verified findings; do not apply fixes.

## 1. Frame

The scope is what the user names. Otherwise it is the branch diff from its merge base with the base branch through the working tree. Restate the intent in plain words from the user's message, the commits and the PR description, and ask the user if the intent is unclear.

## 2. Fan out

Spawn two cross-family adversaries in isolated worktrees via T3 `delegate_task` (`isolation: "worktree"`, using `global/AGENTS.md`'s Model selection, typically Opus 5.5 and Sol 6.2 at `high` effort; include a family other than the author's, and do not use Neon unless the user asked).

Because `isolation: "worktree"` checks out committed `HEAD`, uncommitted edits stay out of the worktrees. If uncommitted changes are in scope, commit them to a WIP commit first or include the patch in the brief and tell each adversary to apply it in its worktree.

Give each adversary the scope, the restated intent and this brief:

> Break this change. Prove each finding with a run against the real code, such as a failing test, a repro script or command output that shows the wrong behavior. For a design or plan, run a prototype or probe the current tree. Keep repros in your own worktree. Report each finding with a title, the exact command, the output it printed and the output the intent requires. Leave out anything you did not run, including style, naming, structure and risks that need a future change to matter. No findings is a valid result.

## 3. Verify

Rerun every reported command yourself against the real tree. Keep a finding only when the output reproduces the failure and the failure breaks the stated intent. Drop the rest, and merge findings that share a root cause. Keep every verified finding across adversaries rather than picking one adversary's list.

## 4. Report

- **Intent.** The plain-word restatement.
- **Findings.** For each verified finding, list the command, its output, how it breaks the intent and which adversaries found it. Write "no verified findings" when none survive.
- **Dropped.** For each adversary, report the count of dropped findings and why they were dropped.
