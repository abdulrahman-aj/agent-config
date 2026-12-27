# agent-config

Personal instructions, skills, and OpenCode config for T3.

## Install

Install Git, GNU Make, GNU Stow and Python 3 first, plus
[mise](https://mise.jdx.dev), Node.js and npm for `make setup`.
Run everything as a regular user, because `make test` fails as root. The
`study-book` skill also needs Nix with the `nix-command` and `flakes` features
enabled.

```bash
git clone https://github.com/abdulrahman-aj/agent-config.git ~/agent-config
make -C ~/agent-config
# The prefix keeps ccusage out of the root-owned global npm directory.
npm_config_prefix="$HOME/.local" make -C ~/agent-config setup
make -C ~/agent-config test
```

`make` links helpers such as `agent-wait` and `ai-usage` into `~/.local/bin`,
so put that directory and mise's shims on `PATH`. `make setup` installs or
updates Claude Code, Codex, Antigravity, OpenCode and ccusage.
This repo holds no credentials, so sign in to each CLI where it needs an account.

`mise use -g` and `mise unuse -g` can edit this repo through the `agents.toml` link.
For personal pins, use `--path ~/.config/mise/config.toml` instead of `-g`.

The links point into the checkout you run `make` from (`~/agent-config`), so
edits there are live for every agent. Edit in a git worktree when a change
shouldn't go live yet.

## One source

Edit `global/AGENTS.md` for personal instructions, `global/skills/<name>/SKILL.md` for skills,
and `home/` for files stowed 1:1.
Fan-outs (one source, many homes) are linked by `scripts/link-shared.sh` instead. Anything 1:1 lives under `home/`.

| Installed path | Source |
| --- | --- |
| `~/.agents/AGENTS.md` | `global/AGENTS.md` |
| `~/.codex/AGENTS.md` | `global/AGENTS.md` |
| `~/.claude/CLAUDE.md` | `global/AGENTS.md` |
| `~/.config/opencode/AGENTS.md` | `global/AGENTS.md` |
| `~/.gemini/AGENTS.md` | `global/AGENTS.md` |
| `~/.agents/skills/<name>` | `global/skills/<name>/` |
| `~/.claude/skills/<name>` | `global/skills/<name>/` |
| `~/.config/opencode/skills/<name>` | `global/skills/<name>/` |
| `~/.gemini/config/skills/<name>` | `global/skills/<name>/` |
| `~/<path>` | `home/<path>` |

Native directories remain real, so separately installed skills coexist.

`~/.claude/settings.json` is plain JSON, so its reasons live here. It compacts at 400k (about 367k in practice)
instead of the ~967k default, because every request re-reads the whole context, and pins the 1-hour prompt cache.
Leave `subagentPromptCacheTtl` unset: T3 would apply it to delegate children, whose cache would then expire during
build waits. It keeps conversations for a year instead of 30 days, so that old threads can still be
continued. Claude Code writes `/autocompact` and `/config` changes through the link into this repo, and under T3
a change applies when T3 next starts the Claude process. Evidence:
[PR #13](https://github.com/abdulrahman-aj/agent-config/pull/13).

Restart the harness or refresh the skill catalog to see edited instructions or
newly deployed skills.

Run `make help` for targets.
