# Source

Lauren Tan's `no-prose` skill from `pstack`, MIT licensed:

- Repository: https://github.com/cursor/plugins
- Revision: `ecaecf2a4bcdf75d2e0ebfcd3a20dcdbcb2320a8`
- Path: `pstack/skills/no-prose/SKILL.md`
- License copied from `pstack/LICENSE` at the same revision.

Local changes to `SKILL.md`:

- Expanded the Step 1 inventory paths beyond `.cursor/**` to cover multi-harness layouts (`.agents/skills/**` and `.claude/skills/**`).
- Replaced cross-references to `principle-encode-lessons-in-structure` and `poteto-mode/playbooks/eval.md` with self-contained inline instructions (blinding hygiene scoped to experiment-added framing and A/B order swapping).
- Added a scope and cost confirmation gate before launching 3-replicate ablations unless the user explicitly asked for an ablation run.
- Restricted Step 4 deletions to the granularity isolated by the arms (require a leave-one-out arm before deleting an individual rule from a mixed bundle) so useful clauses are not dropped on a tied bundle score.
