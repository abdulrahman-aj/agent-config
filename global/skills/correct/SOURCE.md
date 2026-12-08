# Source

Lauren Tan's `correct` skill from `pstack`, MIT licensed:

- Repository: https://github.com/cursor/plugins
- Revision: `ecaecf2a4bcdf75d2e0ebfcd3a20dcdbcb2320a8`
- Path: `pstack/skills/correct/SKILL.md`
- License copied from `pstack/LICENSE` at the same revision.

Local changes to `SKILL.md`:

- Removed *"Repeat this each time the operator corrects you"* from the description so explicit-only invocation stays consistent with `disable-model-invocation: true`.
- Added a scope-confirmation gate before editing or committing so `/correct` matches the `Ask early` and commit-on-request rules in `global/AGENTS.md` (unless the user already asked to fix a named class directly).
- Replaced the hand-synced rule-to-enforcer table in `AGENTS.md` with deleting superseded prose once a structural check is in place (pairing with `/no-prose`).
- Dropped mandatory expiry dates on inline exceptions; kept requiring an inline reason and human approval.
