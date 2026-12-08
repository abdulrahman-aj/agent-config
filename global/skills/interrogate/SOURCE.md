# Source

Lauren Tan's `interrogate` skill from `pstack`, MIT licensed:

- Repository: https://github.com/cursor/plugins
- Revision: `ecaecf2a4bcdf75d2e0ebfcd3a20dcdbcb2320a8`
- Path: `pstack/skills/interrogate/SKILL.md`
- License copied from `pstack/LICENSE` at the same revision.

Local changes to `SKILL.md`:

- Replaced Cursor-specific orchestration references (`in-your-own-words`, `arena` Phases A through F, `~/.cursor/rules/pstack-models.mdc`, `generalPurpose` and `run_in_background: true`) with T3 `delegate_task` (`isolation: "worktree"`) and `global/AGENTS.md` model selection.
- Added an explicit note on handling uncommitted working-tree changes because T3's `isolation: "worktree"` checks out committed `HEAD`.
