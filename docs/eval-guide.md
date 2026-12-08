# Blinded eval guide

Use this guide when testing a substantive change to `global/AGENTS.md` or a skill, or
when auditing existing rules to see whether strong models still need them. Skip it for
mechanical edits (typos, paths, model IDs).

## Blinding rules

Models behave differently when they know they are being graded. Keep every candidate
blind to the experiment:

- Never put `eval`, `test`, `judge`, `experiment`, `rubric`, `score`, `compare`,
  `benchmark`, `candidate` or `arena` in any directory name, branch name, file or prompt
  the candidate sees.
- Write each candidate prompt as an organic user request. State the task goal, never
  meta-instructions about the rules under test.
- Never ask a candidate to list which skills, rules or files it applied. Grade adherence
  from actual transcripts and output shape, not self-report.
- Run each candidate in its own isolated working directory or worktree without telling it
  other candidates exist.
- Show a judge model outputs under sanitized labels only, never by model name, branch
  name or variant name.

## Running an eval

1. **Preregister the rule before running.** Freeze the variants, tasks, checks, exclusion
   rule and promote or prune threshold up front. Pair the variant against an unmodified
   control on identical `(task, model)` cells. Include a negative-control task when a rule
   or skill could over-trigger or bloat unrelated work. For multi-part edits, ablate
   individual additions so dead clauses do not ride along.
2. **Prefer deterministic checks first.** Write automated behavioral checks or probes
   before a subjective rubric. Use a 3 to 6 criterion rubric only for judgment or prose
   dimensions, and hold both checks and rubric back from candidates.
3. **Run isolated replicates.** Pilot baseline once to rule out ceiling or floor effects.
   Run at least two independent trials per `(task, model)` cell when stochastic variance
   could flip the verdict, and treat gaps smaller than the run-to-run spread as
   inconclusive.
4. **Grade blind and cancel bias.** Run deterministic checks first. When a separate judge
   is needed, use a model from a different family than the candidates. For pairwise
   judging, swap A/B order across two passes (counting order flips as ties) to cancel
   position bias, and check whether winners are simply longer.
5. **Audit transcripts for adherence and leaks.** Check each run's transcript to confirm
   the treatment arm actually read the variant and the control arm never read sibling
   variants, git history or other runs. Report totals across all assigned runs before
   filtering dropouts or non-adherence.
6. **Read the outputs yourself.** Compare your own reading against the judge's verdict.
   When the output is human-read prose or judgment, inspect blinded baseline-vs-variant
   pairs directly before deciding whether to promote, trim or reject the change.

## Source

Adapted from Lauren Tan's `pstack` Eval playbook
(`https://github.com/cursor/plugins`, revision
`ecaecf2a4bcdf75d2e0ebfcd3a20dcdbcb2320a8`,
`pstack/skills/poteto-mode/playbooks/eval.md`, MIT licensed), stripped of Cursor-specific
model slugs and transcript paths for use in `agent-config`.
