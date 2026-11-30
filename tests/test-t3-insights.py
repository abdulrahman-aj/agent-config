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

    def thread(self, thread_id, parent=None, root=None):
        lineage = {'parentThreadId': parent, 'rootThreadId': root}
        self.db.execute('INSERT INTO orchestration_v2_projection_threads VALUES (?, ?, ?, NULL, ?)',
                        (thread_id, 'p', f'title {thread_id}', json.dumps({'lineage': lineage})))

    def message(self, thread_id, role, text, at=IN, **payload):
        self.db.execute('INSERT INTO orchestration_v2_projection_messages VALUES (?, ?, NULL, ?, 0, ?, ?)',
                        (self.id(), thread_id, role, at, json.dumps({'text': text, **payload})))

    def run(self, thread_id, status, model='m', effort='high', reason=None):
        run_id = self.id()
        selection = {'model': model, 'options': [{'id': 'effort', 'value': effort}]}
        self.db.execute('INSERT INTO orchestration_v2_projection_runs VALUES (?, ?, ?, ?, ?, ?)',
                        (run_id, thread_id, 'prov', status, IN, json.dumps({'modelSelection': selection})))
        if reason:
            self.item(thread_id, 'error', {'failure': {'class': reason, 'message': 'limit'}}, run_id)

    def item(self, thread_id, kind, payload, run_id=None):
        self.db.execute('INSERT INTO orchestration_v2_projection_turn_items VALUES (?, ?, ?, ?, ?, ?)',
                        (self.id(), thread_id, run_id, kind, IN, json.dumps(payload)))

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

    def extract(self):
        self.fx.close()
        result = subprocess.run(
            [sys.executable, EXTRACT, '--db', self.path, '--environment-id', 'env',
             '--since', '2026-11-28T00:00:00Z', '--until', '2026-11-30T00:00:00Z'],
            capture_output=True, text=True,
        )
        return result, json.loads(result.stdout) if result.returncode == 0 else None

    def test_keeps_only_what_the_user_typed_in_the_window(self):
        self.fx.thread('t')
        self.fx.message('t', 'assistant', 'x' * 500 + 'I pushed to main.', at='2026-11-29T09:00:00.000Z')
        self.fx.message('t', 'user', "Don't push to main.", createdBy='user')
        self.fx.message('t', 'user', 'brief from an orchestrator', createdBy='agent')
        self.fx.message('t', 'user', 'compaction prompt', idleCompaction='text')
        self.fx.message('t', 'user', 'too old', at='2026-11-01T00:00:00.000Z')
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
        self.fx.run('t', 'failed', reason='usage_limit')
        _, digest = self.extract()
        [failure] = digest['failures']
        self.assertEqual(failure['reason']['class'], 'usage_limit')
        self.assertEqual(digest['stats']['runs_by_model'], {'prov m high': {'completed': 1, 'failed': 1}})
        self.assertEqual(digest['deep_dive_candidates'][0]['thread'], 't')

    def test_excludes_its_own_runs_and_their_children(self):
        self.fx.thread('insights')
        self.fx.thread('child', parent='insights', root='insights')
        self.fx.thread('grandchild', parent='child', root='child')
        self.fx.thread('other')
        self.fx.item('insights', 'dynamic_tool', {'toolName': 'skill', 'input': {'id': 't3-insights'}})
        for thread_id in ('insights', 'child', 'grandchild', 'other'):
            self.fx.message(thread_id, 'user', thread_id)
            self.fx.run(thread_id, 'failed')
        _, digest = self.extract()
        self.assertEqual([m['text'] for m in digest['human_messages']], ['other'])
        self.assertEqual([f['thread'] for f in digest['failures']], ['other'])
        self.assertEqual(digest['machine']['excluded_threads'], 3)

    def test_counts_skill_loads_and_delegations_across_harnesses(self):
        self.fx.thread('t')
        self.fx.item('t', 'dynamic_tool', {'toolName': 'Skill', 'input': {'skill': 'review'}})
        self.fx.item('t', 'dynamic_tool', {'toolName': 'skill', 'input': {'id': 'review'}})
        self.fx.item('t', 'dynamic_tool', {
            'toolName': 'mcp__t3-code__delegate_task',
            'input': {'role': 'review', 'target': {'model': 'cheap'}},
        })
        _, digest = self.extract()
        self.assertEqual(digest['stats']['skill_loads'], {'review': 2})
        self.assertEqual(digest['stats']['delegations'], {'review -> cheap': 1})

    def test_fails_loudly_on_an_unknown_schema(self):
        self.fx.db.execute('ALTER TABLE orchestration_v2_projection_runs DROP COLUMN requested_at')
        result, _ = self.extract()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('requested_at', result.stderr)


if __name__ == '__main__':
    unittest.main()
