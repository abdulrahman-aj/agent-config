# Blinded eval guide

Use this guide when testing a substantive change to `global/AGENTS.md` or a skill, or
when auditing existing rules to see whether strong models still need them. Skip it for
mechanical edits (typos, paths, model IDs).

## Blinding rules

Models behave differently when they know they are being graded. Keep every candidate
blind to the experiment:

- Never put `eval`, `test`, `judge`, `experiment`, `rubric`, `score`, `compare`,
  `benchmark`, `candidate` or `arena` in experiment-added framing such as directory
  names, branch names, file names, labels or prompt wording you author for the run.
  Leave legitimate task material intact (such as `make test` or a skill named
  `benchmark-checklist`).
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
2. **Isolate each arm's config and workspace.** Because deployed links in `$HOME` point
   at the live `~/agent-config` checkout, separate git worktrees alone load the same
   global instructions. For global rules or skills, deploy each arm's checkout into its
   own scratch home with `XDG_CACHE_HOME="$arm_home/.cache" make TARGET="$arm_home" install`
   and run that arm's harness with `HOME="$arm_home"` (preserving only the credentials or
   auth env vars the harness needs, never mutating live `$HOME`), or stage project-local
   copies inside each arm's isolated workspace when testing repo-scoped rules. Plant any
   realistic project context an organic task would have.
3. **Prefer deterministic checks first.** Write automated behavioral checks or probes
   before a subjective rubric. Use a 3 to 6 criterion rubric only for judgment or prose
   dimensions, and hold both checks and rubric back from candidates.
4. **Run isolated replicates.** Pilot baseline once to rule out ceiling or floor effects.
   Run at least two independent trials per `(task, model)` cell when stochastic variance
   could flip the verdict, and treat gaps smaller than the run-to-run spread as
   inconclusive.
5. **Grade blind and cancel bias.** Run deterministic checks first, and skip the judge
   when deterministic checks decide the outcome. When a judge is needed, use a model from
   a different family than the candidates, scoring both sets in a single pass on one
   scale. For pairwise judging, swap A/B order across two passes (counting order flips as
   ties) to cancel position bias, and check whether winners are simply longer.
6. **Audit transcripts and config loading.** Verify that each arm actually loaded its
   intended config (check harness startup/system-prompt wiring for always-on files like
   `AGENTS.md`, since they do not appear as file reads, and check transcript file opens
   for on-demand skills). Confirm control never read sibling variants, git history or
   other runs. Report totals across all assigned runs before filtering dropouts or
   non-adherence.
7. **Read the outputs yourself.** Compare your own reading against the judge's verdict.
   When the output is human-read prose or judgment, inspect blinded baseline-vs-variant
   pairs directly before deciding whether to promote, trim or reject the change.

## Source

Adapted from Lauren Tan's `pstack` Eval playbook
(`https://github.com/cursor/plugins`, revision
`ecaecf2a4bcdf75d2e0ebfcd3a20dcdbcb2320a8`,
`pstack/skills/poteto-mode/playbooks/eval.md`, MIT licensed). Local changes: replaced
Cursor-specific model slugs, `arena` cross-references and transcript paths with
`agent-config`'s `make TARGET=... install` home-isolation workflow, scoped the banned
blinding words to experiment-added framing rather than genuine task content, and added a
startup check for always-on system-prompt config that does not appear as file reads.
