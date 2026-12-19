import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

EXTRACT = Path(__file__).resolve().parents[1] / 'global/skills/t3-insights/extract.py'

SCHEMA = """
CREATE TABLE orchestration_v2_projection_messages (message_id TEXT PRIMARY KEY, thread_id TEXT, run_id TEXT,
  role TEXT, streaming INTEGER, created_at TEXT, payload_json TEXT);
CREATE TABLE orchestration_v2_projection_threads (thread_id TEXT PRIMARY KEY, project_id TEXT, title TEXT,
  deleted_at TEXT, payload_json TEXT);
CREATE TABLE orchestration_v2_projection_runs (run_id TEXT PRIMARY KEY, thread_id TEXT, provider TEXT,
  status TEXT, requested_at TEXT, payload_json TEXT);
CREATE TABLE orchestration_v2_projection_turn_items (turn_item_id TEXT PRIMARY KEY, thread_id TEXT, run_id TEXT,
  type TEXT, updated_at TEXT, payload_json TEXT);
CREATE TABLE projection_projects (project_id TEXT PRIMARY KEY, title TEXT, workspace_root TEXT);
"""
IN = '2026-11-29T10:00:00.000Z'


class Fixture:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.executescript(SCHEMA)
        self.db.execute("INSERT INTO projection_projects VALUES ('p', 'agent-config', '/src')")
        self.n = 0

    def id(self):
        self.n += 1
        return str(self.n)

    def thread(self, thread_id, parent=None, root=None, model=None):
        payload = {'lineage': {'parentThreadId': parent, 'rootThreadId': root}}
        if model:
            payload['modelSelection'] = {'model': model}
        self.db.execute('INSERT INTO orchestration_v2_projection_threads VALUES (?, ?, ?, NULL, ?)',
                        (thread_id, 'p', thread_id, json.dumps(payload)))

    def message(self, thread_id, role, text, at=IN, **payload):
        self.db.execute('INSERT INTO orchestration_v2_projection_messages VALUES (?, ?, NULL, ?, 0, ?, ?)',
                        (self.id(), thread_id, role, at, json.dumps({'text': text, **payload})))

    def run(self, thread_id, status, model='m', effort='high', reason=None, option_id='effort'):
        run_id = self.id()
        selection = {'model': model, 'options': [{'id': option_id, 'value': effort}]}
        self.db.execute('INSERT INTO orchestration_v2_projection_runs VALUES (?, ?, ?, ?, ?, ?)',
                        (run_id, thread_id, 'prov', status, IN, json.dumps({'modelSelection': selection})))
        if reason:
            self.item(thread_id, 'error', {'failure': {'class': reason, 'message': 'limit'}}, run_id)
        return run_id

    def item(self, thread_id, kind, payload, run_id=None, at=IN):
        self.db.execute('INSERT INTO orchestration_v2_projection_turn_items VALUES (?, ?, ?, ?, ?, ?)',
                        (self.id(), thread_id, run_id, kind, at, json.dumps(payload)))

    def close(self):
        self.db.commit()
        self.db.close()


class Extract(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'statev2.sqlite'
        self.fx = Fixture(self.path)

    def tearDown(self):
        self.tmp.cleanup()

    def extract(self, *extra):
        self.fx.close()
        result = subprocess.run(
            [sys.executable, EXTRACT, '--db', self.path, '--environment-id', 'env',
             '--since', '2026-11-28T00:00:00Z', '--until', '2026-11-30T00:00:00Z', *extra],
            capture_output=True, text=True,
        )
        return result, json.loads(result.stdout) if result.returncode == 0 else None

    def test_keeps_only_what_the_user_typed_in_the_window(self):
        self.fx.thread('t')
        self.fx.message('t', 'assistant', 'x' * 500 + 'I pushed to main.', at='2026-11-29T09:00:00.000Z')
        self.fx.message('t', 'user', "Don't push to main.", createdBy='user')
        self.fx.message('t', 'user', 'brief from an orchestrator', createdBy='agent')
        self.fx.message('t', 'user', 'compaction prompt', createdBy='user', idleCompaction='text')
        self.fx.message('t', 'user', 'unknown origin')
        self.fx.message('t', 'user', 'Continue where you left off.', createdBy='user', creationSource='server')
        self.fx.message('t', 'user', 'too old', at='2026-11-01T00:00:00.000Z', createdBy='user')
        _, digest = self.extract()
        [message] = digest['human_messages']
        self.assertEqual(message['text'], "Don't push to main.")
        self.assertTrue(message['previous_assistant'].endswith('I pushed to main.'))
        self.assertLess(len(message['previous_assistant']), 500)
        self.assertEqual(digest['threads']['t']['link'], 't3-thread://v2/env/t')
        self.assertEqual(digest['threads']['t']['project'], 'agent-config')

    def test_reports_failed_runs_with_reason_and_counts_by_model(self):
        self.fx.thread('t')
        self.fx.run('t', 'completed')
        self.fx.run('t', 'completed', model='n', effort='high', option_id='thought_level')
        self.fx.run('t', 'failed', reason='usage_limit')
        interrupted = self.fx.run('t', 'interrupted')
        self.fx.item('t', 'run_interrupt_request', {'message': 'Stopped by user'}, interrupted)
        cancelled = self.fx.run('t', 'cancelled')
        self.fx.item('t', 'system_notice', {'message': 'Cancelled after server restart'}, cancelled)
        _, digest = self.extract()
        reasons = [f['reason']['message'] for f in digest['failures']]
        self.assertEqual(reasons, ['limit', 'Stopped by user', 'Cancelled after server restart'])
        self.assertEqual(digest['stats']['runs_by_model'], {
            'prov m high': {'completed': 1, 'failed': 1, 'interrupted': 1, 'cancelled': 1},
            'prov n high': {'completed': 1},
        })
        self.assertEqual(digest['deep_dive_candidates'][0]['thread'], 't')

    def test_excludes_its_own_runs_and_their_children(self):
        self.fx.thread('insights')
        self.fx.thread('child', parent='insights', root='insights')
        self.fx.thread('grandchild', parent='child', root='child')
        self.fx.thread('codex-run')
        self.fx.thread('multi-read')
        self.fx.thread('chained-read')
        self.fx.thread('continued-read')
        self.fx.thread('t3-insights: gather worker-a')
        self.fx.thread('other')
        # Loaded before the window opens; the thread keeps running into it.
        self.fx.item('insights', 'dynamic_tool', {'toolName': 'skill', 'input': {'id': 't3-insights'}},
                     at='2026-11-01T00:00:00.000Z')
        self.fx.item('codex-run', 'command_execution',
                     {'input': "/bin/bash -lc 'sed -n 1,200p ~/.agents/skills/t3-insights/SKILL.md'"})
        self.fx.item('multi-read', 'command_execution',
                     {'input': 'cat ~/.agents/skills/t3-insights/SKILL.md ~/.agents/skills/prose/SKILL.md'})
        self.fx.item('chained-read', 'command_execution',
                     {'input': 'cat ~/.agents/skills/prose/SKILL.md && cat ~/.agents/skills/t3-insights/SKILL.md'})
        self.fx.item('continued-read', 'command_execution',
                     {'input': 'cat ~/.agents/skills/review/SKILL.md \\\n  ~/.agents/skills/t3-insights/SKILL.md'})
        threads = ('insights', 'child', 'grandchild', 'codex-run', 'multi-read', 'chained-read',
                   'continued-read', 't3-insights: gather worker-a', 'other')
        for thread_id in threads:
            self.fx.message(thread_id, 'user', thread_id, createdBy='user')
            self.fx.run(thread_id, 'failed')
        _, digest = self.extract()
        self.assertEqual([m['text'] for m in digest['human_messages']], ['other'])
        self.assertEqual([f['thread'] for f in digest['failures']], ['other'])
        self.assertEqual(digest['machine']['excluded_threads'], 8)

    def test_counts_skill_loads_and_delegations_across_harnesses(self):
        self.fx.thread('t')
        self.fx.thread('native-child', parent='t', root='t', model='haiku')
        self.fx.item('t', 'dynamic_tool', {'toolName': 'Skill', 'input': {'skill': 'review'}})
        self.fx.item('t', 'dynamic_tool', {'toolName': 'skill', 'input': {'id': 'review'}})
        self.fx.item('t', 'dynamic_tool', {'toolName': 'Read', 'input': {'Path': '/u/.gemini/config/skills/review/SKILL.md'}})
        self.fx.item('t', 'command_execution',
                     {'input': 'cat ~/.agents/skills/review/SKILL.md ~/.agents/skills/prose/SKILL.md'})
        self.fx.item('t', 'command_execution', {'input': 'wc -l global/skills/fleet/SKILL.md'})
        self.fx.item('t', 'dynamic_tool', {
            'toolName': 'mcp__t3-code__delegate_task',
            'input': {'role': 'review', 'target': {'model': 'cheap'}},
        })
        self.fx.item('t', 'subagent', {
            'origin': 'provider_native', 'driver': 'claudeAgent', 'childThreadId': 'native-child',
        })
        self.fx.item('t', 'subagent', {
            'origin': 'app_owned', 'driver': 'codex', 'childThreadId': 't',
        })
        _, digest = self.extract()
        self.assertEqual(digest['stats']['skill_loads'], {'review': 4, 'prose': 1})
        self.assertEqual(digest['stats']['delegations'], {'review -> cheap': 1, 'native -> haiku': 1})

    def test_trims_to_size_keeping_recent_messages_and_failures(self):
        self.fx.thread('t')
        for hour in range(10, 20):
            at = f'2026-11-29T{hour}:00:00.000Z'
            self.fx.message('t', 'user', 'x' * 1500, at=at, createdBy='user')
            self.fx.db.execute('INSERT INTO orchestration_v2_projection_runs VALUES (?, ?, ?, ?, ?, ?)',
                               (f'r{hour}', 't', 'prov', 'failed', at, json.dumps({'modelSelection': {'model': 'm'}})))
        result, digest = self.extract('--max-chars', '3000')
        self.assertLessEqual(len(result.stdout), 3000)
        self.assertTrue(digest['human_messages'] and digest['failures'])
        self.assertEqual(digest['human_messages'][-1]['at'], '2026-11-29T19:00:00.000Z')
        self.assertGreater(digest['machine']['trimmed']['human_messages'], 0)

    def test_fails_when_the_digest_cannot_fit(self):
        self.fx.thread('t')
        self.fx.message('t', 'user', 'hi', createdBy='user')
        result, _ = self.extract('--max-chars', '50')
        self.assertNotEqual(result.returncode, 0)

    def test_relative_start_counts_back_from_the_window_end(self):
        result = subprocess.run(
            [sys.executable, EXTRACT, '--db', self.path, '--environment-id', 'env',
             '--since', '7d', '--until', '2026-11-30T00:00:00Z'],
            capture_output=True, text=True,
        )
        self.assertEqual(json.loads(result.stdout)['machine']['since'], '2026-11-23T00:00:00.000Z')

    def test_fails_loudly_on_an_unknown_schema(self):
        self.fx.db.execute('ALTER TABLE orchestration_v2_projection_runs DROP COLUMN requested_at')
        result, _ = self.extract()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('requested_at', result.stderr)

    def test_fails_loudly_on_json_payload_schema_drift(self):
        self.fx.thread('t')
        self.fx.db.execute(
            'INSERT INTO orchestration_v2_projection_messages VALUES (?, ?, NULL, ?, 0, ?, ?)',
            ('m1', 't', 'user', IN, json.dumps({'body': 'renamed field', 'createdBy': 'user'})),
        )
        result, _ = self.extract()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('$.text', result.stderr)

    def test_fails_loudly_on_nested_model_schema_drift(self):
        self.fx.thread('t')
        self.fx.db.execute(
            'INSERT INTO orchestration_v2_projection_runs VALUES (?, ?, ?, ?, ?, ?)',
            ('r1', 't', 'prov', 'completed', IN, json.dumps({'modelSelection': {'modelId': 'm'}})),
        )
        result, _ = self.extract()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('$.modelSelection.model', result.stderr)


if __name__ == '__main__':
    unittest.main()
