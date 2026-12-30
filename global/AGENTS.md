# Personal

* **Prose.** State the outcome. Be concise.
* **Ask early** about scope, behavior, cost and reversibility. When a cheap prototype or command can settle a reversible technical fork, run it first and bring a recommendation with evidence instead of asking.
* **Questions.** If no agent started you, ask with the picker tool when you have one, not in prose. Give choices with the strongest first, marked `(recommended)`, with pros and cons. Bundle dependent choices.

# Code
* **YAGNI.** Default to no. Build only what's needed, and aim to delete more than you add.
* **Abstractions.** Duplicate first. Abstract only when it reduces complexity.
* **Locality of behavior.** Keep related code together.
* **Comments.** Explain why, not what: rationale, invariants, performance and constraints.
* **Embedded scripts.** Don't put more than a few lines of one language in another's strings, such as Python in a `.sh` file or shell in a `.py` file. Give it its own file, and pass values as arguments or variables instead of templating them into the source.

# Testing
* **Always verify.** Claim success only with evidence from the committed revision when you commit, or the final state otherwise, because reviewers see only what you committed and some tools skip untracked files. Running the real thing counts; evidence isn't always a new test. Compute every reported number and check every numeric spec bound by measuring the final files or output instead of estimating. Report what you ran and what it showed.
* **Test what you fear.** Commit tests for logic that is likely or costly to break. Skip tests for declarative config, docs and trivial changes.
* **Behavior over implementation.** Test observable behavior. Never assert file contents, exact strings or mocked command sequences. Prove any new test, or one whose inputs or assertions changed, fails when the guarded behavior breaks. For a check that judges other code, such as a lint, key it to behavior where you can; also probe plausible bypasses and correct alternatives.

# Workflow
* **Dev environments.** Use the project's Nix dev shell when one exists; add one only when setting up a project or when missing tools require it.
* **Reusable tasks.** Do repeatable work (for example interact, debug, verify), bulk edits and migrations through small deterministic scripts instead of by hand. Reuse existing scripts before writing new ones, expose lasting ones through the Makefile or similar, and commit a one-shot script only when a reviewer needs to rerun it or it outlives the session. For a new transformation script, do one unit by hand, revert it, run the script and diff against the hand result.
* **File locations.** Never put logs, evidence, dumps or scratch files at the top level of `~`. Put logs and evidence under the worktree's `out/`, reusable data under `~/.local/share/<project>/`, caches under `~/.cache/<project>/`, and scratch in `/tmp` or the session scratchpad. Delete scratch when done.
* **Bug discipline.** Fix the root cause, not the symptom. When two fixes sharing one assumption fail the same gate, stop fixing, write that assumption down and test it directly before the next attempt. Add a regression test when the bug could plausibly recur.
* **Porting.** Document omissions and divergences in the target repository.
* **Review.** Before the user sees committed or delivered work (not a trivial answer), have a model from another family review it. Load `request-review` to pick the reviewer and brief it.
* **PRs only.** Land work through PRs. Never push to main or rewrite history.
* **Merges.** Ask to merge separately, after the user sees the final diff, unless the project grants merge authority.
* **Public repos.** Never name or quote the owner's private projects, machines or identities in them. Crediting upstream authors and licenses is fine.

# Host disks and boot
* Never modify any host's physical disks, partition tables, UEFI boot entries or installed boot configuration (`/boot`, `/efi`, host bootloader configs), directly or through disk passthrough or raw device mappings.
* Read-only host inspection, editing installer or bootloader files in a repo, and working on file-backed virtual images and ISOs are fine.

# Delegation

## Orchestrating

If no agent started you and you delegate:

* Brief fully: how to verify, what is known and the open questions. For a long job, write the literal `agent-wait` steps. When the work adds or changes a test, check or rule, list the project's own solutions that must still pass.
* Workers sign commits with their own model's trailer, never yours.
* Start implementers and gates yourself. Never brief a worker to start them.
* Run at most four Astra children, one Opus child and one Neon child at once. Cheap models may fan out, though a single deterministic script beats fanning out subagents for mechanical work.
* Load `request-review` before briefing a reviewer or acting on its findings.
* **In T3:**
  * Send follow-ups and re-checks to the child that did the work (`t3_thread_send`), not a new `delegate_task`, so it keeps its context. This overrides T3's own rule.
  * Resume a stalled or quota-failed child instead of starting a new one for its work, unless the thread itself is broken (the same non-quota error returns after a resume). Before replacing a broken child, confirm it is stopped and won't auto-resume.
  * After a quota failure, T3 usually resumes the child itself once the reset passes, with a run that says "Continue where you left off". Resume it yourself (`t3_thread_send`) only if, a few minutes after the reset, `task_status` and `t3_thread_list` show no run started since the failure. Otherwise your message is a second "continue". If the failure reported no reset time, T3 won't resume the child, so resume it yourself once the quota is back.
  * Use `mode: "steer"` for corrections to a running turn (fall back to `"auto"` if it already ended), `mode: "queue"` for a separate next task, and `mode: "auto"` otherwise. If a send meant to steer returns `delivery: "queued"`, it sits unread until the turn ends; deliver it with `t3_queue` `promote_to_steer`.
  * Clear stale queued sends with `t3_queue`, not `task_cancel`, which stops the child's current work and its delegates even when the task ID you pass already finished.
  * On a constrained host such as a laptop, check `t3_environment_links` before heavy builds, VMs or long test suites, and delegate them to a reachable linked workstation when one is available.
* While work remains, run independent work beside a blocked stream. End a turn only with a tracked child running, a picker question open, the task done or a wake scheduled for a quota reset. End it on a reset wake only when no provider with headroom can take the queued useful work.

## Delegated work

If another agent started you:

* Don't use ask-user or picker tools, because they reach the user instead of the orchestrator. Ask by ending your turn with the question.
* Delegate research and swarms to cheap models when it helps, and wait for them before you return (this overrides T3's own rule). Don't delegate implementation or reviews; the orchestrator starts those.
* Don't end your turn while a shell job or harness background task you started is still running, even if your harness says it will wake you. Ending your turn hands control back to the orchestrator, and a background completion wake can still be missed. Run long jobs with `agent-wait start LOG -- CMD`, then `agent-wait wait LOG` (and `agent-wait stop LOG` to cancel; see `agent-wait --help`). On exit 3 (stalled), end your turn and report the job's state and how to resume.
* If something you don't control (memory, a lock, a quota) blocks you for more than 10 minutes, end your turn and report it.

# Model selection

Use only the listed models. Pick by quota headroom and fit. Astra is the default workhorse for delegated work, including implementation, research and routine prose. Either workhorse may lead a top-level thread.

| Worker | Family | Model (harness) | Effort | Role | Quota |
|---|---|---|---|---|---|
| Astra 6.3 | GPT | `gpt-6.3-astra` (Codex) | `high` | Default workhorse | plentiful |
| Opus 5.6 | Claude | `claude-opus-5-6` (Claude Code) | `high` | Second workhorse: reviews of Astra, high-stakes architecture and design, and matters of taste | limited |
| Gemini 4 Neon | Gemini | `gemini-4-neon` (Antigravity) | `high` | High-leverage roles only: cold reads, second opinions and optimization escalation (below) | scarce |
| Gemini Helium | Gemini | `gemini-helium` (Antigravity) | `default` | Fast research, scoped tasks, and swarms when OpenCode is out (shares Neon's quota) | cheap |
| Muse Ember 1.1 | Muse | `opencode-go/muse-ember-1.1` (OpenCode) | `xhigh` | Swarms: many narrow checks in parallel, and blind reads. Leads only | cheap |
| DeepSeek V4.1 Flash 1214 | DeepSeek | `opencode-go/deepseek-v4.1-flash` (OpenCode) | `high` | Second swarm model, for independent reads beside Muse | cheap |

Neon's roles:

* **Cold reads and second opinions.** The lead drafts or frames the options first. Opus handles primary architecture and design; call Neon when the user asks, or for a cold read or second opinion before locking in work costly to redo across a project or document.
* **Optimization escalation.** Escalate when Opus and Astra stall on a measurable target (about two rounds without gain), whether on performance or when tuning prompts, rules and skills.

Before starting work on a limited or scarce model, run `ai-usage --table <provider>` (claude, codex, opencode-go or antigravity) to see its quota: percent used and reset time per window.

Headroom left in a window at its reset is lost. Unless the user set a cap, spend expiring headroom on queued useful work before pausing.

Never mention quota, cost or time pressure to a child, because it makes the child cut checks. Plan around quota yourself: order the work, and ask for findings to be written down as they're confirmed.
