---
name: no-prose
disable-model-invocation: true
description: Audit agent-facing prose in a repo, replace mechanically enforceable rules with code, types, lints and tests, and prune surviving text by blinded ablation. Use when the user invokes /no-prose.
---

# No prose

Audit unstructured agent-facing text in scope, replace enforceable rules with executable code, types, lints or tests, and keep only prose that proves its value under blinded ablation.

Scope defaults to the repository root, or to the directories and files the caller names.

## 1. Inventory and classify

List every unstructured agent-facing file in scope, including `AGENTS.md`, `CLAUDE.md`, `.agents/skills/**`, `.claude/skills/**`, `.cursor/rules/**`, `.cursor/skills/**` and architecture or spec docs. For multi-file audits, record each file's byte size and total bytes before and after edits. Classify each individual claim, not just whole files, into restates code or types, mechanically enforceable or irreducible judgment call.

## 2. Enforce first and delete dead prose

If a rule can be enforced structurally, use only the structural fix and delete the prose completely.

1. Delete claims that restate code, types, package scripts or rules an existing linter or compiler check already enforces.
2. Convert remaining mechanically enforceable claims in scope into types, typed APIs, lints whose error messages name the replacement or tests. Verify each new check fails on a real violation, then delete the replaced prose completely. Never leave duplicate prose beside the check.
3. Never delete an operational, runtime or security rule based on a speculative sketch for code you did not inspect or edit. Keep operational, risk and policy guardrails until real enforcing code exists and passes verification.
4. Shrink always-on root files such as `AGENTS.md` and `CLAUDE.md` to concise survivors that checks cannot catch. Keep task-specific judgment calls in on-demand skills or path-scoped rules instead of moving them into always-on root files.

If zero prose survives Step 2, or if you are reviewing a single short file whose only survivors are concise unencodable operational or policy guardrails, stop here and reply concisely without adding an ablation section or byte-count ceremony. When the caller only asked for an audit and pruned files across multiple docs, close with a brief pointer to Step 3 for the surviving prose instead of running expensive replicates unasked.

## 3. Run a blinded ablation eval on surviving prose

Confirm scope and cost with the user before running multi-replicate ablations unless they already asked for an ablation run.

1. Pick 1 or 2 representative real tasks from the repository, each with an objective rubric and automated stress or probe tests.
2. Preregister the prune rule before running any arm. For example, drop the larger text set unless its median beats the smaller set by at least 2 points with no probe regressions.
3. Run 3 fresh isolated replicates per condition on clean commits that differ only in the text under test:
   - Condition A has the full current instructions and skills.
   - Condition B has domain-only instructions.
   - Condition C has minimal root instructions only, with zero skills and zero extra docs.
4. Keep every candidate blind: omit words such as `eval`, `test`, `judge`, `experiment`, `rubric`, `score`, `compare`, `benchmark`, `candidate` and `arena` from experiment-added framing (directory names, branch names, file names, labels and prompt wording you author for the run), without altering genuine project commands or task content. Never ask candidates to self-report which rules they followed.
5. Audit every run's raw transcript for actual file opens and leaks. Distinguish files the agent actually opened from files merely sitting in the system prompt, and flag any cross-condition read of git history, sibling branches or other runs.
6. Grade blinded diffs and built artifacts only. Strip branch names, commit SHAs and agent notes before grading. Score with automated probe tests plus a separate judge model from another family, swapping A/B order across two passes for pairwise comparisons.

## 4. Report, prune by the rule and encode failures

1. Report the scorecard across Conditions A, B and C with medians, replicate spreads, probe pass rates and byte sizes before and after.
2. List every doc and skill that was never opened, every leak or blinding defect found in transcripts or artifacts and every case where extra text helped or hurt.
3. Delete only at the granularity the arms isolated: drop any bundle, doc, rule or skill that fails the preregistered prune rule on tasks that actually test its scope (never drop an always-on file or an unrelated task-specific skill just because a transcript has no file-open event for it). Run a leave-one-out arm before deleting an individual rule inside a mixed bundle that tied or lost. Never rationalize keeping prose that missed its bar.
4. Convert every recurring failure mode seen across replicates into a test, type or lint instead of adding new prose.
