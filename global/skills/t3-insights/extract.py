#!/usr/bin/env python3
"""Read one machine's T3 history and print a JSON evidence digest for t3-insights.

Read-only and model-free: it selects evidence, it never judges it. Runs with only
the standard library so a child can fetch it by URL and run it on any machine.
"""

import argparse
import json
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

T3 = Path.home() / '.t3/userdata'

# The T3 schema is internal and differs between T3 versions, so check everything
# this script touches up front and fail with a clear message instead of a bad digest.
REQUIRED = {
    'orchestration_v2_projection_messages': ['thread_id', 'run_id', 'role', 'streaming', 'created_at', 'payload_json'],
    'orchestration_v2_projection_threads': ['thread_id', 'project_id', 'title', 'deleted_at', 'payload_json'],
    'orchestration_v2_projection_runs': ['run_id', 'thread_id', 'provider', 'status', 'requested_at', 'payload_json'],
    'orchestration_v2_projection_turn_items': ['thread_id', 'run_id', 'type', 'updated_at', 'payload_json'],
    'projection_projects': ['project_id', 'title', 'workspace_root'],
}
TEXT_LIMIT = 2000
CONTEXT_LIMIT = 200
SKILL = 't3-insights'


def parse_since(value, now):
    match = re.fullmatch(r'(\d+)d', value)
    if match:
        return now - timedelta(days=int(match.group(1)))
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def iso(moment):
    # T3 stores UTC timestamps as ISO strings with a Z suffix, so string order is time order.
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


def excluded_threads(db, threads):
    """Threads where t3-insights ran, plus all their descendants, so a run never mines itself.

    Claude Code's Skill tool names the skill in input.skill; OpenCode's skill tool uses input.id.
    """
    roots = {
        row[0]
        for row in db.execute(
            "SELECT DISTINCT thread_id FROM orchestration_v2_projection_turn_items"
            " WHERE type = 'dynamic_tool' AND lower(json_extract(payload_json, '$.toolName')) = 'skill'"
            " AND ? IN (json_extract(payload_json, '$.input.skill'), json_extract(payload_json, '$.input.id'))",
            (SKILL,),
        )
    }
    excluded = set(roots)
    changed = True
    while changed:
        changed = False
        for thread_id, info in threads.items():
            if thread_id not in excluded and (info['parent'] in excluded or info['root'] in excluded):
                excluded.add(thread_id)
                changed = True
    return excluded


def load_threads(db):
    threads = {}
    rows = db.execute(
        'SELECT t.thread_id, t.title, p.title, p.workspace_root,'
        " json_extract(t.payload_json, '$.lineage.parentThreadId'),"
        " json_extract(t.payload_json, '$.lineage.rootThreadId'),"
        " json_extract(t.payload_json, '$.createdBy')"
        ' FROM orchestration_v2_projection_threads t'
        ' LEFT JOIN projection_projects p ON p.project_id = t.project_id'
    )
    for thread_id, title, project, root_dir, parent, root, created_by in rows:
        threads[thread_id] = {
            'title': title, 'project': project or root_dir, 'parent': parent,
            'root': root, 'created_by': created_by,
        }
    return threads


def extract(db, since, until, environment_id, top):
    threads = load_threads(db)
    excluded = excluded_threads(db, threads)
    window = (iso(since), iso(until))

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
    # but T3 marks them createdBy 'agent'; idle-compaction prompts are T3's own.
    human = []
    for thread_id, created_at, text in db.execute(
        "SELECT thread_id, created_at, json_extract(payload_json, '$.text')"
        ' FROM orchestration_v2_projection_messages'
        " WHERE role = 'user' AND streaming = 0 AND created_at >= ? AND created_at < ?"
        " AND COALESCE(json_extract(payload_json, '$.createdBy'), 'user') = 'user'"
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
    reasons = {}
    for run_id, kind, message in db.execute(
        "SELECT run_id, json_extract(payload_json, '$.failure.class'),"
        " json_extract(payload_json, '$.failure.message')"
        " FROM orchestration_v2_projection_turn_items WHERE type = 'error' AND updated_at >= ? AND updated_at < ?",
        window,
    ):
        reasons[run_id] = {'class': kind, 'message': clip(message, CONTEXT_LIMIT)}
    for run_id, thread_id, provider, status, requested_at, model, options in db.execute(
        "SELECT run_id, thread_id, provider, status, requested_at,"
        " json_extract(payload_json, '$.modelSelection.model'),"
        " json_extract(payload_json, '$.modelSelection.options')"
        ' FROM orchestration_v2_projection_runs WHERE requested_at >= ? AND requested_at < ?',
        window,
    ):
        if thread_id in excluded:
            continue
        effort = next(
            (o.get('value') for o in json.loads(options or '[]')
             if o.get('id') in ('effort', 'reasoningEffort', 'variant')),
            None,
        )
        key = f'{provider} {model or "?"} {effort or "-"}'
        run_outcomes[key][status] += 1
        runs[thread_id] += 1
        if status in ('failed', 'cancelled', 'interrupted'):
            failures.append({
                **where(thread_id), 'at': requested_at, 'status': status,
                'provider': provider, 'model': model, 'effort': effort,
                'reason': reasons.get(run_id),
            })

    tools = Counter()
    skills = Counter()
    delegations = Counter()
    for thread_id, tool, skill, role, target in db.execute(
        "SELECT thread_id, json_extract(payload_json, '$.toolName'),"
        " CASE WHEN lower(json_extract(payload_json, '$.toolName')) = 'skill' THEN"
        " COALESCE(json_extract(payload_json, '$.input.skill'), json_extract(payload_json, '$.input.id')) END,"
        " json_extract(payload_json, '$.input.role'),"
        " json_extract(payload_json, '$.input.target.model')"
        " FROM orchestration_v2_projection_turn_items WHERE type = 'dynamic_tool'"
        ' AND updated_at >= ? AND updated_at < ?',
        window,
    ):
        if thread_id in excluded or not tool:
            continue
        tools[tool] += 1
        if skill:
            skills[skill] += 1
        if tool.endswith('delegate_task'):
            delegations[f'{role or "?"} -> {target or "inherited"}'] += 1

    failed = Counter(f['thread'] for f in failures)
    said = Counter(m['thread'] for m in human)
    churn = sorted(
        set(said) | set(failed),
        key=lambda t: (said[t] + 2 * failed[t], runs[t]),
        reverse=True,
    )[:top]

    candidates = [
        {**where(t), 'human_messages': said[t], 'failed_runs': failed[t], 'runs': runs[t]}
        for t in churn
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
            'human_messages_by_project': dict(
                Counter(seen[m['thread']]['project'] for m in human).most_common()
            ),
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--since', default='7d', help='Nd (days back) or an ISO timestamp')
    parser.add_argument('--until', help='ISO timestamp, default now')
    parser.add_argument('--db', type=Path, default=T3 / 'statev2.sqlite')
    parser.add_argument('--environment-id', help='default: this machine\'s T3 environment id')
    parser.add_argument('--top', type=int, default=10, help='deep-dive candidates to list')
    parser.add_argument('--out', type=Path, help='write here instead of stdout')
    args = parser.parse_args()

    now = datetime.now(timezone.utc)
    since = parse_since(args.since, now)
    until = parse_since(args.until, now) if args.until else now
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

    digest = render(extract(db, since, until, environment_id, args.top))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(digest + '\n')
    else:
        print(digest)


if __name__ == '__main__':
    main()
