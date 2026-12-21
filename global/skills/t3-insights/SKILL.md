---
name: t3-insights
description: Mine the user's T3 thread history across this machine and linked machines for friction and unused capabilities, then propose up to five workflow, repo or config fixes and land accepted ones as PRs. Use when the user asks for insights, a retro over their T3 history, or how to improve their setup.
---

# T3 insights

Find the few changes across the user's repos, tools and agent config that would most improve their
productivity, backed by evidence from their own T3 history. Fewer, stronger findings beat coverage,
because a weak proposal costs attention and grows the rules the user has to maintain.

You are the judge. Do every judgment yourself: what counts as a pattern, which fix fits, whether config
already covers it, and what it pays. Delegates only gather evidence.

## 1. Window

The marker file `~/.local/share/t3-insights/last-run.json` maps each machine's T3 environment id to the
end of the last window collected from it. Ask with the picker: **7 days**, **14 days**, or **since last
run** (offer it only when the marker exists). For since last run, each machine starts from its own entry,
or 7 days back if it has none.

Fix the window's end once as the current UTC ISO timestamp and pass it as `--until` to every extractor,
so all machines cover the same window. Write it in the form the extractor echoes back
(`YYYY-MM-DDTHH:MM:SS.mmmZ`), so step 2 can compare it exactly.

## 2. Collect

Put this run's files in `~/.cache/t3-insights/<UTC date>/`. Title every delegate you start
`t3-insights: <purpose>`. The extractor leaves out threads with that prefix, so later runs do not mine
this one.

* **This machine.** Run
  `python3 <this skill's dir>/extract.py --since <start> --until <end> --out <run dir>/local.json`.
  `--since` takes `7d` or `14d` (counted back from `--until`) or the machine's marker timestamp.
* **Linked machines.** Call `t3_environment_links`. For each reachable machine, start one child with
  `delegate_task` (`target.environmentId` set, title `t3-insights: gather <label>`) on a low-cost model
  from your configured lineup (or the cheapest model `orchestrator_capabilities` reports). If the machine
  has no project for the current repo, `delegate_task` refuses, so pass `target.projectId` of any project
  there (`t3_project_list` with that `environmentId`), since the child only runs a command. On a quota
  failure, retry on a low-cost model from a different provider or quota pool; if none can start, skip the
  machine and say so in the report. Never move up to a frontier or scarce model just for gathering. A
  linked machine on a different T3 version can take several minutes to relay the result; wait for it while
  reading the digests you already have.
* **Remote script.** Prefer a pinned raw GitHub URL so every machine runs the exact same revision of
  `extract.py`: derive `<owner>/<repo>` from `git -C <this skill's dir> remote get-url origin`, `<sha>`
  from `git -C <this skill's dir> rev-parse HEAD`, and `<prefix>` from
  `git -C <this skill's dir> rev-parse --show-prefix`, then build
  `https://raw.githubusercontent.com/<owner>/<repo>/<sha>/<prefix>extract.py`. Confirm
  `git -C <this skill's dir> branch -r --contains <sha>` shows an `origin` branch first. If the skill is
  not at a pushed public GitHub commit, fall back to an installed copy on the linked machine. If that
  machine has none either, skip it and tell the user why (for example, push the commit or install the
  skill there).
* **Child brief.** Tell the child to run this exact command when using a pinned URL and reply with its
  stdout verbatim in one fenced `json` block, or with the error, without filtering, summarizing or judging
  it:
  `script=$(curl -fsSL <url>) && python3 -c "$script" --since <start> --until <end> --max-chars 60000`.
  When falling back to an installed copy, tell the child to locate `t3-insights/extract.py` under its
  harness skill directories (such as `~/.agents/skills`, `~/.claude/skills`, `~/.config/opencode/skills`
  or `~/.gemini/config/skills`) and run
  `python3 <path> --since <start> --until <end> --max-chars 60000` with the same relay rule, or report
  that it is missing. A failed download stops the command and leaves nothing on disk. `--max-chars` makes
  the extractor trim its own output (oldest records first, counted under `machine.trimmed`) so the child
  can relay it whole. Save each reply to `<run dir>/<label>.json`.
* **Verify relayed digests.** A low-cost child can invent a plausible digest without running the
  extractor, so check each reply before you trust it. Its `machine.environment_id` must match the
  machine's id from `t3_environment_links`, and its `machine.until` must match the `--until` you passed
  exactly. If either differs or the digest looks synthetic or inconsistent, read the child's thread with
  `t3_thread_read` to confirm it ran `extract.py`. That read also makes a quick spot check when nothing
  looks wrong. If the child made up its output, retry on another low-cost model (from a different
  provider if one is available), or skip the machine and say why in the report.
* **Schema errors.** The extractor exits non-zero with `unsupported T3 schema` when T3's database changed.
  Report it for that machine and carry on with the others; fixing `extract.py` is a separate task.

The digest includes user-typed messages (each with the tail of the prior assistant turn), failed,
cancelled and interrupted runs with their reasons, and the highest-friction threads. Under `stats`, it
counts runs by model and effort, tool calls, skill loads (including file reads of a `SKILL.md`), and
delegations (both `delegate_task` roles and native subagents) by model. Threads that loaded `t3-insights`
or carry its title prefix, along with their descendants, are already excluded. Each record names its
thread, and `threads` provides the title, project and `t3-thread://` link.

## 3. Read the config first

Before reading the digests, read what is already in place so you never propose an existing rule or
skill.

* **Global instructions.** The user's global `AGENTS.md` or `CLAUDE.md`.
* **Installed skills.** The list of installed skills and their descriptions.
* **Project instructions.** The `AGENTS.md` or `CLAUDE.md` of each project the digests mention most.
* **Ledger.** `~/.local/share/t3-insights/ledger.md`, if it exists.

## 4. Find candidates

Read the digests in slices (they are one record per line). Look for:

* **Corrections.** The user redirects, repeats, reverts or pushes back. The assistant excerpt shows what
  provoked it. Subtle pushback counts ("hmm", "not quite", restating the ask).
* **Violated rules.** A correction that maps to an existing rule means the rule is not working. Find out
  why before proposing more words.
* **Delegation failures.** Quota failures, interrupted or cancelled children, reviews or research sent to
  expensive models when a low-cost option fits, or one provider carrying the load while its quota keeps
  running out.
* **Repeated manual work.** The same multi-step request across threads that a script, Makefile target or
  skill could do.
* **Unused capabilities.** Installed skills, T3 tools or configured models that never appear in the stats
  although the user's work called for them. Compare `skill_loads`, `tool_calls` and `runs_by_model` with
  what is installed and configured.

For up to five candidates where the quotes are not enough, read the thread with `t3_thread_read`
(`environmentId` for a linked machine). A long thread may go to a low-cost child that returns the
relevant passages verbatim.

## 5. Keep only what earns it

Keep a candidate only if all of these hold:

* It shows up in at least two distinct threads. One sighting goes to the ledger as *watching*.
* Fixing it changes what an agent or the user does next time. Drop no-ops: rules a model follows anyway,
  or restatements of what the environment already enforces.
* Config does not already cover it, and it is not rejected in the ledger. If config covers it and it still
  happens, the finding is that the existing rule fails.
* It will still matter in six months, not just for this week's task.

Pick the fix at the highest level that works:

1. Code, types, a script or a Makefile target, so the mistake is impossible or stops being manual.
2. A check, test or hook that catches the mistake mechanically.
3. A skill edit, so the guidance loads only where it applies.
4. A global instruction line (`AGENTS.md` or `CLAUDE.md`), last, because it costs context in every session.

Deleting a stale, redundant or no-op rule is a valid proposal and often the best one. When a finding
needs a deeper single-repo refactor or prose audit than one small PR should cover, propose running a
matching installed skill in that repo instead of patching around it. For example, when installed,
recommend `/correct` for a repeated mistake class or `/no-prose` for bloated or ignored instruction
files, with the evidence attached, and let the user run it there rather than executing it from
`t3-insights`.

## 6. Report

Write the report as one self-contained HTML page at `<run dir>/retro.html` instead of a long chat
message. Use inline CSS and inline SVG or CSS bars for charts, with no external scripts, stylesheets or
fonts, so the page renders offline. Follow the reader's light or dark setting with
`prefers-color-scheme`. The page's stats and charts replace a stats summary in chat. The page has these
sections, in order:

1. **Summary.** The main outcome, key stats (window, machines, threads, runs) and a bar chart of runs
   by model.
2. **Proposals.** At most five, numbered, strongest first. Each gets:
   * **Friction:** what keeps happening, in one sentence.
   * **Evidence:** two or more threads, each named by title with a short quote.
   * **Fix:** the target repo, the file and the concrete change (or the script to add, or the
     follow-up skill and target to run in that repo).
   * **Payoff:** what it saves: turns, corrections, failed runs or minutes.
3. **What went well and what went badly.** A few lines each.
4. **Breakdowns.** Charts of runs by machine, delegations by role and model, why runs ended early, and
   messages by project and thread. The extractor computes `stats` before `--max-chars` trims records,
   so a chart built from `human_messages`, `failures` or `threads` can miss older records. When a
   machine's `machine.trimmed` counts dropped records, label each chart built from those records as
   partial and give the dropped counts. Also say that its thread counts cover only the threads left in
   the digest, not every active thread.
5. **Watching and coverage.** A table of the candidates that went to *watching*, with their count in
   the heading, then the machines covered and the machines skipped, with why.

In T3, show the page to the user with `html_preview` and then `html_render`. Outside T3, link the saved
file. Keep the chat message short: one line that points to the report and says how many candidates went
to *watching*. Then list each proposal with two or more clickable thread links, because the rendered
page cannot open them. Then ask one picker question per proposal: **apply**, **watch** or **reject** for
a direct fix, and **accept**, **watch** or **reject** for a follow-up skill recommendation.

## 7. Apply and record

* **Ledger.** Update `~/.local/share/t3-insights/ledger.md`: put rejected proposals under `## Rejected`,
  proposals the user chose to watch plus single sightings under `## Watching`, and accepted follow-up
  skill recommendations under `## Handed off`. Give each entry a one-line summary, target repo (for
  handed-off items), thread links and the dates it was seen. Propose a watching entry again once it has
  new evidence and meets step 5; skip a handed-off entry unless the same friction still recurs in a later
  window. Applied direct fixes need no entry, since the PR records them.
* **PRs.** Group applied direct-fix proposals by repo. For each repo, start from a fresh worktree off its
  default branch on GitHub (clone it if there is no local checkout), make the edits, run that repo's test
  gate, get a review per your global review rules (if any) before opening the PR, and open and link one
  PR per repo. Leave accepted follow-up skill recommendations for the user to run in their target repos.
* **Marker.** In `~/.local/share/t3-insights/last-run.json`, set the window's end for each machine whose
  digest you collected. Leave skipped machines' entries alone, so their next run covers the gap.

## Sources

Adapted, not copied, from MIT-licensed work: Matt Pocock's `retro` and `writing-for-agents`
(github.com/mattpocock/skills), Lauren Tan's `reflect`, `correct` and `automate-me` (pstack in
github.com/cursor/plugins), and `ruminate` (github.com/poteto/brainmaxxing). Claude Code's `/insights`
showed the failure mode to avoid: suggestions that ignore the config already in place.
