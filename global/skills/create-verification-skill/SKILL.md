---
name: create-verification-skill
disable-model-invocation: true
description: Generate a project-local verification skill that drives an app the way a user does (any language, framework or platform). Use when the user invokes /create-verification-skill or asks to build a verification skill for a repo.
---

# Create a verification skill

Generate a project-local `verify-<app>` skill tailored to the repository so a cold agent can launch the real app, exercise a feature as a user would and capture proof. Write the generated skill for an agent reading it cold mid-task, not for a human.

## 1. Interview the repo, not the user

Answer these from the codebase and ask the user only what you cannot observe:

- **Surface.** What does a user touch: a web UI, a CLI or TUI, a desktop app, an API, a mobile app or a library? If a repo has several, pick the primary one and note the rest.
- **Run.** How does the app start locally? Prefer the repo's documented dev command (Makefile, Nix dev shell, package scripts, README quickstart). Note ports, env vars, seed data and auth.
- **Drive.** How can an agent interact with it programmatically? Prefer existing harnesses first (Playwright or Cypress specs, expect scripts, PTY helpers, curl endpoints, debug ports), then pick a generic recipe (browser/CDP for web and Electron, tmux/PTY for CLI/TUI, plain HTTP for services).
- **Observe.** What evidence can be captured: screenshots, terminal transcripts, response bodies, logs, exit codes or database state?
- **Isolate.** Can two instances run side by side (ports, data dirs, profiles)? If not, state that explicitly in the generated skill so agents refuse to double-drive a shared instance.

If the checkout does not build or start as-is, fix that first (or report it precisely) before generating; a skill written against a broken base teaches wrong steps. When an irrelevant missing asset blocks startup (an unused static dir or sample config), the generated skill may create it, marked clearly as verification scaffolding, and remove it during cleanup.

## 2. Generate the skill

Pick one canonical project-local skills directory for the repository and keep every harness in use pointing at it:

- Reuse an existing `.agents/skills/`, `.claude/skills/` or `.cursor/skills/` directory when one is present. If none exists yet, default to `.agents/skills/verify-<app>/` (or `.claude/skills/verify-<app>/` in a Claude-only repo).
- Add a relative symlink from every other project-local skills directory whose harness is used in the repo (`.agents/skills/` for Codex, OpenCode and Antigravity; `.claude/skills/` for Claude Code; `.cursor/skills/` for Cursor) so every active harness discovers one source of truth.

Write `<skills-dir>/verify-<app>/SKILL.md` with YAML frontmatter (`name: verify-<app>` and a `description` naming the app, surface and when to use it; without frontmatter the skill never registers) and these sections, grounded in real findings with no placeholders:

- **Launch.** The exact command that starts the app for verification and how to tell it is ready (a log line or prompt). Launch must reach a usable state from an empty data dir, including migrations and seed data. Ready means usable, not just that a process answers (for example, a database health check can pass while init scripts still run). Include teardown. For a short-lived CLI or TUI, launch means building the binary or installing deps once, then starting each drive in an isolated PTY or tmux session.
- **Doctor.** One read-only check that answers whether this instance is worth driving (process up, right build, expected port, valid auth). Agents run this first whenever anything looks off.
- **Drive.** The harness recipe with real selectors or commands from this repo, not generic examples. Prefer stable handles (ARIA labels, data attributes, prompt strings, route paths) over coordinates or tab order.
- **Evidence.** What to capture and where it goes (default to the worktree's `out/verify-<app>/`, keeping scratch in `/tmp`). State the proof standards: exercise the real user path rather than internal setters or test-only endpoints, capture both the action and the resulting state, verify side effects alongside what is visible and use mocks only at production external boundaries. When relying on a dry-run or test mode, observe what it actually skips (files, network, git refs) rather than trusting its flag name.
- **Cleanup.** How to tear down instances the run created. Never kill by process name; kill only what you started. Cleanup removes instances and scratch state, never proof artifacts.
- **Helpers.** Any bundled script must be executable, with its exact invocation shown in `SKILL.md`.

## 3. Seed the feature map

Create `<skills-dir>/verify-<app>/features/README.md` plus one file per user-facing feature (aim for the top 3 to 5 from routes, commands, menus or docs).

- In `features/README.md`, list baseline preconditions, driving conventions, proof and skip reporting rules (never report a skipped entry point as verified through a different path) and an index linking each feature file.
- Give each feature file an H1 title, one paragraph describing the user-visible behavior and four H2 sections in order: `Sub-features`, `How to get to it (user POV)` (listing every user entry point), `Driving it with <harness>` (starting with `Preconditions:` and pairing each action with its literal command and observable result) and `Gotchas`.
- Keep implementation details out of the map. If seed data lacks a precondition a journey needs, report a failure and record the reason under `Gotchas`. Never weaken a journey to make it pass. The map is the repo's maintained verification source: a proof that drives one convenient entry point is incomplete when the map lists others.

## 4. Prove the generated skill end to end

Run the generated skill's own instructions once before handing it over: launch, run doctor, drive one mapped feature, capture evidence and run cleanup. After cleanup, confirm the evidence still exists at the named `out/` path. Run cleanup after failed attempts too so broken tries do not strand processes or ports.

If you proved the skill in a stand-in for the real target (a container in place of a fresh VM, or a local stack in place of a remote one), list every setup step the stand-in provided that the real target will not. Those steps stay unverified until a run on the real target covers them. Note in the handoff to update the generated skill and feature map whenever user flows or entry points change.
