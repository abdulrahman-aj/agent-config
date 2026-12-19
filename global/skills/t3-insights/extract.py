#!/usr/bin/env python3
"""Read one machine's T3 history and print a JSON evidence digest for t3-insights.

Read-only and model-free: it selects evidence, it never judges it. Runs with only
the standard library so a child can fetch it by URL and run it on any machine.
"""

import argparse
import json
import re
import signal
import sqlite3
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

T3 = Path.home() / '.t3/userdata'

# The T3 schema is internal and differs between T3 versions, so check everything
# this script touches up front and fail with a clear message instead of a bad digest.
REQUIRED = {
    'orchestration_v2_projection_messages': ['thread_id', 'role', 'streaming', 'created_at', 'payload_json'],
    'orchestration_v2_projection_threads': ['thread_id', 'project_id', 'title', 'payload_json'],
    'orchestration_v2_projection_runs': ['run_id', 'thread_id', 'provider', 'status', 'requested_at', 'payload_json'],
    'orchestration_v2_projection_turn_items': ['thread_id', 'run_id', 'type', 'updated_at', 'payload_json'],
    'projection_projects': ['project_id', 'title', 'workspace_root'],
}
TEXT_LIMIT = 2000
CONTEXT_LIMIT = 200
SKILL = 't3-insights'
FAILED = ('failed', 'cancelled', 'interrupted')
# Harnesses without a skill tool (Codex) load a skill by reading its SKILL.md.
SKILL_FILE = re.compile(r'skills/([\w.-]+)/SKILL\.md')
READ_COMMAND = re.compile(r'(?:^|[;&|(\'"]\s*|\s)(?:cat|sed|head|less|bat|nl)\s[^;&|]*skills/([\w.-]+)/SKILL\.md')


def parse_time(value, base):
    match = re.fullmatch(r'(\d+)d', value)
    if match:
        return base - timedelta(days=int(match.group(1)))
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def iso(moment):
    # T3 stores UTC timestamps as fixed-width ISO strings with a Z suffix, so string order is time order.
    return moment.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'


def clip(text, limit, keep='head'):
    text = text or ''
    if len(text) <= limit:
        return text
    return text[:limit] + ' […]' if keep == 'head' else '[…] ' + text[-limit:]


def schema_problems(db):
    problems = []
    for table, columns in REQUIRED.items():
        have = {row[1] for row in db.execute(f'PRAGMA table_info({table})')}
        if not have:
            problems.append(f'missing table {table}')
        problems += [f'missing column {table}.{c}' for c in columns if c not in have]
    return problems


def skill_loaded(kind, tool, data):
    """The skill a turn item loaded, if any, across Claude Code, OpenCode and Codex."""
    # json_extract returns an object input as JSON text but a command string as plain text.
    try:
        data = json.loads(data or '{}')
    except ValueError:
        pass
    if kind == 'command_execution':
        match = READ_COMMAND.search(data if isinstance(data, str) else '')
        return match and match.group(1)
    if not isinstance(data, dict):
        return None
    if (tool or '').lower() == 'skill':
        return data.get('skill') or data.get('id')
    if (tool or '').lower() in ('read', 'view'):
        path = data.get('path') or data.get('Path') or data.get('file_path') or data.get('filePath') or ''
        match = SKILL_FILE.search(path)
        return match and match.group(1)
    return None


def load_threads(db):
    threads = {}
    rows = db.execute(
        'SELECT t.thread_id, t.title, p.title, p.workspace_root,'
        " json_extract(t.payload_json, '$.lineage.parentThreadId'),"
        " json_extract(t.payload_json, '$.lineage.rootThreadId')"
        ' FROM orchestration_v2_projection_threads t'
        ' LEFT JOIN projection_projects p ON p.project_id = t.project_id'
    )
    for thread_id, title, project, root_dir, parent, root in rows:
        threads[thread_id] = {'title': title, 'project': project or root_dir, 'parent': parent, 'root': root}
    return threads


def descendants(threads, seeds):
    excluded = set(seeds)
    changed = True
    while changed:
        changed = False
        for thread_id, info in threads.items():
            if thread_id not in excluded and (info['parent'] in excluded or info['root'] in excluded):
                excluded.add(thread_id)
                changed = True
    return excluded


def failure_reason(db, run_id):
    for kind, data in db.execute(
        "SELECT type, payload_json FROM orchestration_v2_projection_turn_items WHERE run_id = ?"
        " AND type IN ('error', 'run_interrupt_request', 'run_interrupt_result')",
        (run_id,),
    ):
        data = json.loads(data)
        failure = data.get('failure') or {}
        message = failure.get('message') or data.get('message')
        if message:
            return {'class': failure.get('class') or kind, 'message': clip(message, CONTEXT_LIMIT)}
    return None


def extract(db, since, until, environment_id, top):
    threads = load_threads(db)
    window = (iso(since), iso(until))

    items = db.execute(
        "SELECT thread_id, type, json_extract(payload_json, '$.toolName'), json_extract(payload_json, '$.input'),"
        " json_extract(payload_json, '$.input.role'), json_extract(payload_json, '$.input.target.model')"
        ' FROM orchestration_v2_projection_turn_items WHERE updated_at >= ? AND updated_at < ?'
        " AND (type = 'dynamic_tool' OR (type = 'command_execution' AND payload_json LIKE '%SKILL.md%'))",
        window,
    ).fetchall()

    # Leave out every thread a t3-insights run touched, so a run never mines itself: threads
    # that loaded the skill, the delegates it titles 't3-insights: …' (on linked machines too,
    # where the skill isn't loaded), and all their descendants. Loads are searched across all
    # time, not just the window, because an insights thread can keep running past it; the
    # LIKE prefilter keeps that scan to a few seconds on a multi-GB database.
    seeds = {t for t, info in threads.items() if (info['title'] or '').startswith(SKILL)}
    seeds |= {
        thread_id
        for thread_id, kind, tool, data in db.execute(
            "SELECT thread_id, type, json_extract(payload_json, '$.toolName'), json_extract(payload_json, '$.input')"
            " FROM orchestration_v2_projection_turn_items WHERE type IN ('dynamic_tool', 'command_execution')"
            ' AND payload_json LIKE ?',
            (f'%{SKILL}%',),
        )
        if skill_loaded(kind, tool, data) == SKILL
    }
    excluded = descendants(threads, seeds)

    # Thread details live once in 'threads'; entries refer to them by id, which keeps
    # the digest small enough for one model context.
    seen = {}

    def where(thread_id):
        if thread_id not in seen:
            info = threads.get(thread_id, {})
            seen[thread_id] = {
                'link': f't3-thread://v2/{environment_id}/{thread_id}',
                'title': info.get('title'),
                'project': info.get('project'),
            }
        return {'thread': thread_id}

    # Only messages a person typed. Agent briefs and follow-ups are also role 'user',
    # but T3 marks them createdBy 'agent'; idle-compaction prompts are T3's own. Some T3
    # versions mark their own quota-reset "Continue where you left off." as createdBy 'user',
    # but always with creationSource 'server'; people type from 'web' or 'mobile'.
    human = []
    for thread_id, created_at, text in db.execute(
        "SELECT thread_id, created_at, json_extract(payload_json, '$.text')"
        ' FROM orchestration_v2_projection_messages'
        " WHERE role = 'user' AND streaming = 0 AND created_at >= ? AND created_at < ?"
        " AND json_extract(payload_json, '$.createdBy') = 'user'"
        " AND COALESCE(json_extract(payload_json, '$.creationSource'), '') != 'server'"
        " AND json_extract(payload_json, '$.idleCompaction') IS NULL"
        ' ORDER BY created_at',
        window,
    ):
        if thread_id in excluded:
            continue
        previous = db.execute(
            "SELECT json_extract(payload_json, '$.text') FROM orchestration_v2_projection_messages"
            " WHERE thread_id = ? AND role = 'assistant' AND created_at < ?"
            ' ORDER BY created_at DESC LIMIT 1',
            (thread_id, created_at),
        ).fetchone()
        human.append({
            **where(thread_id), 'at': created_at, 'text': clip(text, TEXT_LIMIT),
            'previous_assistant': clip(previous[0] if previous else '', CONTEXT_LIMIT, keep='tail'),
        })

    runs = Counter()
    run_outcomes = defaultdict(Counter)
    failures = []
    for run_id, thread_id, provider, status, requested_at, model, options in db.execute(
        "SELECT run_id, thread_id, provider, status, requested_at,"
        " json_extract(payload_json, '$.modelSelection.model'),"
        " json_extract(payload_json, '$.modelSelection.options')"
        ' FROM orchestration_v2_projection_runs WHERE requested_at >= ? AND requested_at < ?'
        ' ORDER BY requested_at',
        window,
    ):
        if thread_id in excluded:
            continue
        effort = next(
            (o.get('value') for o in json.loads(options or '[]')
             if o.get('id') in ('effort', 'reasoningEffort', 'variant', 'thought_level')),
            None,
        )
        run_outcomes[f'{provider} {model or "?"} {effort or "-"}'][status] += 1
        runs[thread_id] += 1
        if status in FAILED:
            failures.append({
                **where(thread_id), 'at': requested_at, 'status': status,
                'provider': provider, 'model': model, 'effort': effort,
                'reason': failure_reason(db, run_id),
            })

    tools = Counter()
    skills = Counter()
    delegations = Counter()
    for thread_id, kind, tool, data, role, target in items:
        if thread_id in excluded:
            continue
        skill = skill_loaded(kind, tool, data)
        if skill:
            skills[skill] += 1
        if kind != 'dynamic_tool' or not tool:
            continue
        tools[tool] += 1
        if tool.endswith('delegate_task'):
            delegations[f'{role or "?"} -> {target or "inherited"}'] += 1

    failed = Counter(f['thread'] for f in failures)
    said = Counter(m['thread'] for m in human)
    # Thread id breaks ties, so the same evidence always yields the same deep dives.
    churn = sorted(set(said) | set(failed), key=lambda t: (-(said[t] + 2 * failed[t]), -runs[t], t))
    candidates = [
        {**where(t), 'human_messages': said[t], 'failed_runs': failed[t], 'runs': runs[t]}
        for t in churn[:top]
    ]
    return {
        'machine': {
            'environment_id': environment_id, 'since': window[0], 'until': window[1],
            'excluded_threads': len(excluded),
        },
        'human_messages': human,
        'failures': failures,
        'stats': {
            'runs_by_model': {k: dict(v) for k, v in sorted(run_outcomes.items())},
            'tool_calls': dict(tools.most_common()),
            'skill_loads': dict(skills.most_common()),
            'delegations': dict(delegations.most_common()),
            'human_messages_by_project': dict(Counter(seen[m['thread']]['project'] for m in human).most_common()),
        },
        'deep_dive_candidates': candidates,
        'threads': seen,
    }


def render(digest):
    """One record per line: compact like plain JSON, but readable and sliceable by line."""
    def dump(value):
        return json.dumps(value, ensure_ascii=False)

    parts = []
    for key, value in digest.items():
        if isinstance(value, list):
            body = ',\n'.join(dump(item) for item in value)
        elif isinstance(value, dict) and key in ('stats', 'threads'):
            body = ',\n'.join(f'{dump(k)}: {dump(v)}' for k, v in value.items())
        else:
            parts.append(f'{dump(key)}: {dump(value)}')
            continue
        brackets = '[]' if isinstance(value, list) else '{}'
        parts.append(f'{dump(key)}: {brackets[0]}\n{body}\n{brackets[1]}')
    return '{\n' + ',\n'.join(parts) + '\n}'


def fit(digest, max_chars):
    """Shrink a digest deterministically to max_chars, so a child can relay it verbatim.

    Drops context first, then shortens messages, then drops the oldest messages and failures.
    The judge can still read any thread in full through T3.
    """
    steps = [
        lambda: [m.pop('previous_assistant', None) for m in digest['human_messages']],
        lambda: [m.update(text=clip(m['text'], 300)) for m in digest['human_messages']],
    ]
    trimmed = {'human_messages': 0, 'failures': 0}

    def size():
        # The printed digest, trailing newline included.
        return len(render(digest)) + 1

    while size() > max_chars:
        digest['machine']['trimmed'] = trimmed
        if steps:
            steps.pop(0)()
        else:
            # Both lists are in time order; drop whichever record is older, so the
            # digest keeps a recent slice of each instead of losing one list entirely.
            lists = [k for k in ('human_messages', 'failures') if digest[k]]
            if not lists:
                sys.exit(f'extract: digest cannot fit in {max_chars} characters even without records')
            oldest = min(lists, key=lambda k: digest[k][0]['at'])
            digest[oldest].pop(0)
            trimmed[oldest] += 1
        referenced = {r['thread'] for key in ('human_messages', 'failures', 'deep_dive_candidates')
                      for r in digest[key]}
        digest['threads'] = {k: v for k, v in digest['threads'].items() if k in referenced}
    return digest


def main():
    # Exit quietly when piped into head and the like.
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--since', default='7d', help='Nd (days before --until) or an ISO timestamp')
    parser.add_argument('--until', help='ISO timestamp, default now')
    parser.add_argument('--db', type=Path, default=T3 / 'statev2.sqlite')
    parser.add_argument('--environment-id', help='default: this machine\'s T3 environment id')
    parser.add_argument('--top', type=int, default=10, help='deep-dive candidates to list')
    parser.add_argument('--max-chars', type=int, help='trim the digest to this size')
    parser.add_argument('--out', type=Path, help='write here instead of stdout')
    args = parser.parse_args()

    # A relative start counts back from the window's end, not this machine's clock, so
    # every machine given the same --until covers the same window.
    now = datetime.now(timezone.utc)
    until = parse_time(args.until, now) if args.until else now
    since = parse_time(args.since, until)
    environment_id = args.environment_id
    if not environment_id:
        id_file = args.db.parent / 'environment-id'
        environment_id = id_file.read_text().strip() if id_file.exists() else 'unknown'

    if not args.db.exists():
        sys.exit(f'extract: no T3 database at {args.db}')
    db = sqlite3.connect(f'file:{args.db}?mode=ro', uri=True)
    problems = schema_problems(db)
    if problems:
        sys.exit('extract: unsupported T3 schema (update extract.py):\n  ' + '\n  '.join(problems))

    digest = extract(db, since, until, environment_id, args.top)
    if args.max_chars is not None:
        digest = fit(digest, args.max_chars)
    text = render(digest)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + '\n')
    else:
        print(text)


if __name__ == '__main__':
    main()
