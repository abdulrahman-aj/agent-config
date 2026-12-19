---
name: interrogate
disable-model-invocation: true
description: Run a proof-only adversarial review where cross-family agents try to break a change or design in isolated worktrees and only findings proven by a rerun survive. Use when the user invokes /interrogate or asks for an adversarial review.
---

# Interrogate

Adversaries try to break a change or a design. A finding survives only when a run proves it. Report the verified findings; do not apply fixes.

When invoked, this workflow's fixed adversary brief and report format override `request-review` and `review` for this run.

## 1. Frame

The scope is what the user names. Otherwise it is the branch diff from its merge base with the base branch through the working tree. Restate the intent in plain words from the user's message, the commits and the PR description, and ask the user if the intent is unclear.

## 2. Fan out

In T3, spawn two workhorse adversaries from different families in isolated worktrees via `delegate_task` (`isolation: "worktree"`, picking models and effort from the Model selection in the user's global instructions, including a family other than the author's, and skipping scarce models unless the user asked). Outside T3, use the harness's native subagents in separate read-only probes or isolated scratch worktrees; if cross-family delegation is unavailable, say so and run a single-family adversarial pass.

Because T3's `isolation: "worktree"` checks out committed `HEAD`, uncommitted edits stay out of the worktrees. If uncommitted changes are in scope, include the patch in the brief and tell each adversary to apply it in its worktree (commit first only if the user approves).

Give each adversary the scope, the restated intent and this brief:

> Break this change. Prove each finding with a run against the real code, such as a failing test, a repro script or command output that shows the wrong behavior. For a design or plan, run a prototype or probe the current tree. Keep repros in your own worktree. Report each finding with a title, the exact command, the output it printed and the output the intent requires. Leave out anything you did not run, including style, naming, structure and risks that need a future change to matter. No findings is a valid result.

## 3. Verify

Rerun every reported command yourself against the real tree. Keep a finding only when the output reproduces the failure and the failure breaks the stated intent. Drop the rest, and merge findings that share a root cause. Keep every verified finding across adversaries rather than picking one adversary's list.

## 4. Report

- **Intent.** The plain-word restatement.
- **Findings.** For each verified finding, list the command, its output, how it breaks the intent and which adversaries found it. Write "no verified findings" when none survive.
- **Dropped.** For each adversary, report the count of dropped findings and why they were dropped.
