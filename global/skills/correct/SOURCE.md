# Source

Lauren Tan's `correct` skill from `pstack`, MIT licensed:

- Repository: https://github.com/cursor/plugins
- Revision: `ecaecf2a4bcdf75d2e0ebfcd3a20dcdbcb2320a8`
- Path: `pstack/skills/correct/SKILL.md`
- License copied from `pstack/LICENSE` at the same revision.

Local changes to `SKILL.md`:

- Removed *"Repeat this each time the operator corrects you"* from the description so explicit-only invocation stays consistent with `disable-model-invocation: true`.
- Added starting directly from a mistake class named by the user instead of always mining history first.
- Scoped upstream's *"fix the most frequent classes now, one commit each"* to a new branch or clean git worktree that ends in a pushed branch and an open PR (never `main`, and supporting an audit-only opt-out) to match `PRs only` in `global/AGENTS.md`. Merging is left to `Merges` there.
- Removed the hand-synced rule-to-enforcer table in `AGENTS.md` and its repeat-detection loop; instead, delete superseded prose once a structural check is in place (pairing with `/no-prose`).
- Dropped mandatory expiry dates on inline exceptions; kept requiring an inline reason and human approval.
