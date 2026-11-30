#!/usr/bin/env python3
"""Behavior tests for home/.local/bin/ai-usage.

Parsers run on small redacted payloads; codex and agy are faked as real
processes on PATH; HTTP readers talk to a local server. Nothing here reaches a
real account.
"""

import http.server
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest

HERE = Path(__file__).resolve().parent
AI_USAGE = str(HERE.parent / "home/.local/bin/ai-usage")

# No bytecode: it would land in home/.local/bin/__pycache__ and get stowed.
sys.dont_write_bytecode = True
loader = importlib.machinery.SourceFileLoader("ai_usage", AI_USAGE)
spec = importlib.util.spec_from_loader("ai_usage", loader)
ai = importlib.util.module_from_spec(spec)
loader.exec_module(ai)

# Recorded from `agy -p /usage --output-format json` (descriptions trimmed).
AGY_USAGE = {"status": "SUCCESS", "command": {"name": "usage", "data": {"groups": [
    {"name": "Gemini Models", "buckets": [
        {"id": "gemini-weekly", "window": "weekly", "remaining_fraction": 0.75, "reset_time": "2026-12-03T13:52:33Z"},
        {"id": "gemini-5h", "window": "5h", "remaining_fraction": 0.875, "reset_time": "2026-11-26T23:52:33Z"}]},
    {"name": "Claude and GPT models", "buckets": [
        {"id": "3p-weekly", "window": "weekly", "remaining_fraction": 0.5, "reset_time": "2026-12-03T18:59:03Z"},
        {"id": "3p-5h", "window": "5h", "remaining_fraction": 0.0, "reset_time": "2026-11-26T23:59:03Z"}]},
]}}}


def pairs(windows):
    return [(w["window"], w["usedPercent"]) for w in windows]


class Server:
    """Local HTTP server answering every GET with one canned response."""

    def __init__(self, status=200, body=b"{}", headers=None):
        seen = self.seen = []

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                seen.append(dict(self.headers))
                self.send_response(status)
                for name, value in (headers or {}).items():
                    self.send_header(name, value)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        self.httpd = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.httpd.server_port}/usage"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


class Sandbox(unittest.TestCase):
    """An empty HOME, XDG_DATA_HOME and PATH (python3 only) per test."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.home = self.root / "home"
        self.bin = self.root / "bin"
        self.home.mkdir()
        self.bin.mkdir()
        (self.bin / "python3").symlink_to(sys.executable)
        self.env = {"HOME": str(self.home), "XDG_DATA_HOME": str(self.root / "data"),
                    "PATH": str(self.bin), "LANG": "C.UTF-8"}
        saved = os.environ.copy()
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(saved)))
        os.environ.clear()
        os.environ.update(self.env)

    def fake(self, name, mode):
        (self.bin / name).symlink_to(HERE / f"fake-{name}")
        key = "FAKE_" + name.upper()
        os.environ[key] = self.env[key] = mode

    def run_cli(self, *args, env=None):
        done = subprocess.run([sys.executable, AI_USAGE, *args], env={**self.env, **(env or {})},
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def claude_signed_in(self):
        creds = self.home / ".claude/.credentials.json"
        creds.parent.mkdir()
        creds.write_text(json.dumps({"claudeAiOauth": {"accessToken": "tok-claude"}}))

    def go_key_stored(self):
        db_path = self.root / "data/opencode/opencode.db"
        db_path.parent.mkdir(parents=True)
        with sqlite3.connect(db_path) as db:
            db.execute("CREATE TABLE credential (integration_id TEXT, value TEXT, time_updated INTEGER)")
            db.execute("INSERT INTO credential VALUES ('opencode-go', ?, 1)", (json.dumps({"key": "old"}),))
            db.execute("INSERT INTO credential VALUES ('opencode-go', ?, 2)", (json.dumps({"key": "tok-go"}),))
        db.close()
        return db_path

    def serve(self, module_url, **kwargs):
        server = Server(**kwargs)
        self.addCleanup(server.close)
        original = getattr(ai, module_url)
        setattr(ai, module_url, server.url)
        self.addCleanup(setattr, ai, module_url, original)
        return server


class ParserTest(unittest.TestCase):
    def test_claude_windows_clamp_and_include_per_model_weekly(self):
        payload = {
            "five_hour": {"utilization": 140.5, "resets_at": "2026-11-10T21:39:59Z"},
            "seven_day": {"utilization": 3.0, "resets_at": "2026-11-16T21:59:59Z"},
            "limits": [
                {"kind": "weekly_all", "percent": 3},
                {"kind": "weekly_scoped", "percent": 12, "resets_at": "2026-11-16T21:59:59Z",
                 "scope": {"model": {"display_name": "Fable"}}},
                {"kind": "weekly_scoped", "percent": None, "scope": {"model": {"display_name": "X"}}},
            ],
        }
        windows = ai.claude_windows(payload)
        self.assertEqual(pairs(windows), [("5-hour", 100.0), ("Weekly", 3.0), ("Weekly · Fable", 12.0)])
        self.assertEqual(windows[0]["resetsAt"], "2026-11-10T21:39:59Z")

    def test_claude_null_windows_stay_as_unknown(self):
        windows = ai.claude_windows({"five_hour": {"utilization": None, "resets_at": None},
                                     "seven_day": None, "limits": []})
        self.assertEqual(windows, [{"window": "5-hour", "usedPercent": None, "resetsAt": None},
                                   {"window": "Weekly", "usedPercent": None, "resetsAt": None}])
        self.assertEqual(ai.claude_windows(None), [])

    def test_codex_classifies_by_duration_not_slot(self):
        weekly_only = {"rateLimits": {"primary": {"usedPercent": 41, "windowDurationMins": 10080,
                                                  "resetsAt": 1794568941}, "secondary": None}}
        self.assertEqual(pairs(ai.codex_windows(weekly_only)), [("Weekly", 41.0)])
        swapped = {"rateLimits": {
            "primary": {"usedPercent": 12, "windowDurationMins": 43200, "resetsAt": 1797000000},
            "secondary": {"usedPercent": 55, "windowDurationMins": 300, "resetsAt": "junk"}}}
        windows = ai.codex_windows(swapped)
        self.assertEqual(pairs(windows), [("5-hour", 55.0), ("Monthly", 12.0)])
        self.assertIsNone(windows[0]["resetsAt"])
        for bad in ({}, None, {"rateLimits": {"primary": {"usedPercent": 5}}}):
            self.assertEqual(ai.codex_windows(bad), [], bad)

    def test_codex_labels_and_orders_other_durations_after_known_ones(self):
        result = {"rateLimits": {
            "primary": {"usedPercent": 30, "windowDurationMins": 1440, "resetsAt": 1794568941},
            "secondary": {"usedPercent": 20, "windowDurationMins": 10080, "resetsAt": 1794568941}},
            # A malformed by-id map falls back to the top-level limits.
            "rateLimitsByLimitId": ["unexpected"]}
        self.assertEqual(pairs(ai.codex_windows(result)), [("Weekly", 20.0), ("1d", 30.0)])

    def test_reset_times_with_trailing_z_parse(self):
        now = ai.dt.datetime(2026, 11, 10, 20, 0, tzinfo=ai.dt.timezone.utc)
        self.assertEqual(ai.until("2026-11-10T21:30:00.000Z", now), "in 1h30m")
        self.assertEqual(ai.until(None, now), "")

    def test_codex_rpc_deadline_survives_partial_line(self):
        # With the write end held open (no EOF), only the deadline can end the wait.
        r, w = os.pipe()
        self.addCleanup(os.close, r)
        self.addCleanup(os.close, w)
        os.write(w, b'{"id":9,')
        stdin = type("Stdin", (), {"write": lambda self, data: None, "flush": lambda self: None})()
        stdout = type("Stdout", (), {"fileno": lambda self: r})()
        proc = type("Proc", (), {"stdin": stdin, "stdout": stdout})()
        start = time.monotonic()
        with self.assertRaises(TimeoutError):
            ai.rpc(proc, 9, "x", timeout=0.6)
        self.assertGreaterEqual(time.monotonic() - start, 0.5)

    def test_go_rate_limited_window_counts_as_exhausted(self):
        payload = {"usage": {
            "rolling": {"status": "rate-limited", "resetsAt": "2026-11-10T21:52:35.000Z"},
            "weekly": {"status": "ok", "percent": 88},
            "monthly": {"status": "ok"}}}
        self.assertEqual(pairs(ai.go_windows(payload)), [("Rolling 5h", 100.0), ("Weekly", 88.0)])
        self.assertEqual(ai.go_windows({}), [])

    def test_antigravity_pools_report_used_percent_five_hour_first(self):
        windows = ai.antigravity_windows(AGY_USAGE)
        self.assertEqual(pairs(windows), [("5-hour · Gemini", 12.5), ("Weekly · Gemini", 25.0),
                                          ("5-hour · Claude and GPT", 100.0),
                                          ("Weekly · Claude and GPT", 50.0)])
        self.assertEqual(windows[2]["resetsAt"], "2026-11-26T23:59:03Z")

    def test_antigravity_skips_disabled_unknown_and_malformed_buckets(self):
        doc = json.loads(json.dumps(AGY_USAGE))
        gemini, third_party = doc["command"]["data"]["groups"]
        # Weekly exhausted: agy disables the pool's 5-hour bucket; not a 100% burnout.
        third_party["buckets"][1]["disabled"] = True
        gemini["buckets"][0]["window"] = "daily"
        gemini["buckets"][1]["remaining_fraction"] = None
        self.assertEqual(pairs(ai.antigravity_windows(doc)), [("Weekly · Claude and GPT", 50.0)])
        gemini["name"] = third_party["name"] = None
        # Unnamed groups keep apart by their bucket id prefix.
        self.assertEqual(pairs(ai.antigravity_windows(doc)), [("Weekly · 3p", 50.0)])
        third_party["buckets"] = 5
        gemini["buckets"][0]["window"] = []
        self.assertEqual(ai.antigravity_windows(doc), [])
        self.assertEqual(ai.antigravity_windows({"status": "SUCCESS"}), [])


class ReaderTest(Sandbox):
    def test_claude_sends_token_and_reads_windows(self):
        self.claude_signed_in()
        server = self.serve("CLAUDE_URL", body=json.dumps(
            {"five_hour": {"utilization": 17, "resets_at": "2026-11-10T21:39:59Z"}}).encode())
        self.assertEqual(pairs(ai.claude()["windows"]), [("5-hour", 17.0), ("Weekly", None)])
        self.assertEqual(server.seen[0]["Authorization"], "Bearer tok-claude")

    def test_http_errors_map_to_one_line_hints(self):
        self.claude_signed_in()
        self.go_key_stored()
        cases = [
            ("CLAUDE_URL", ai.claude, {"status": 401}, "expired"),
            ("CLAUDE_URL", ai.claude, {"status": 429, "headers": {"Retry-After": "90"}}, "retry after 90s"),
            ("GO_URL", ai.opencode_go, {"status": 403}, "no Go plan"),
            ("GO_URL", ai.opencode_go, {"status": 500}, "unreachable"),
            # A redirect must fail rather than carry the token to another URL.
            ("GO_URL", ai.opencode_go, {"status": 302, "headers": {"Location": "/elsewhere"}}, "unreachable"),
        ]
        for url, reader, response, expected in cases:
            with self.subTest(url=url, response=response):
                server = self.serve(url, **response)
                result = reader()
                self.assertNotIn("windows", result)
                self.assertIn(expected, result["error"])
                self.assertEqual(len(server.seen), 1)

    def test_success_without_a_usable_window_is_an_error(self):
        self.claude_signed_in()
        self.go_key_stored()
        for url, name, body in (("CLAUDE_URL", "claude", b"{}"), ("GO_URL", "opencode-go", b'{"usage": []}')):
            with self.subTest(name=name):
                self.serve(url, body=body)
                self.assertIn("no quota windows", ai.read(name)["error"])

    def test_go_reads_newest_key_without_writing_the_db(self):
        db_path = self.go_key_stored()
        before = db_path.stat().st_mtime_ns
        server = self.serve("GO_URL", body=json.dumps(
            {"usage": {"weekly": {"percent": 40, "resetsAt": "2026-11-16T00:00:00.000Z"}}}).encode())
        self.assertEqual(pairs(ai.opencode_go()["windows"]), [("Weekly", 40.0)])
        self.assertEqual(server.seen[0]["Authorization"], "Bearer tok-go")
        self.assertEqual(db_path.stat().st_mtime_ns, before)

    def test_codex_outcomes(self):
        self.fake("codex", "ok")
        self.assertEqual(pairs(ai.codex()["windows"]), [("5-hour", 8.0), ("Weekly", 100.0)])
        for mode, expected in (("signed-out", "codex login"), ("broken", "unreachable")):
            os.environ["FAKE_CODEX"] = mode
            self.assertIn(expected, ai.codex()["error"])

    def test_antigravity_outcomes(self):
        usage = self.root / "usage.json"
        usage.write_text(json.dumps(AGY_USAGE))
        self.fake("agy", str(usage))
        self.assertEqual(len(ai.antigravity()["windows"]), 4)
        usage.write_text("not json")
        self.assertIn("unreachable", ai.antigravity()["error"])
        # agy exits 2 when it runs on an API key, which has no plan quota.
        for mode, expected in (("apikey", "isn't signed in"), ("fail", "unreachable")):
            os.environ["FAKE_AGY"] = mode
            self.assertIn(expected, ai.antigravity()["error"])

    def test_antigravity_signed_out_prompt_is_reported_as_sign_in(self):
        self.fake("agy", "signed-out")
        original = ai.TIMEOUT
        ai.TIMEOUT = 1
        self.addCleanup(setattr, ai, "TIMEOUT", original)
        self.assertIn("isn't signed in", ai.antigravity()["error"])


class CliTest(Sandbox):
    def test_missing_providers_fail_alone(self):
        # A machine with only codex: every other provider reports its own error.
        self.fake("codex", "ok")
        report = json.loads(self.run_cli())
        by_provider = {entry["provider"]: entry for entry in report}
        self.assertEqual(list(by_provider), ["claude", "codex", "opencode-go", "antigravity"])
        self.assertEqual(pairs(by_provider["codex"]["windows"]), [("5-hour", 8.0), ("Weekly", 100.0)])
        for name in ("claude", "opencode-go", "antigravity"):
            self.assertNotIn("windows", by_provider[name])
            self.assertTrue(by_provider[name]["error"])

    def test_unexpected_payload_fails_only_its_provider(self):
        self.claude_signed_in()
        self.serve("CLAUDE_URL", body=json.dumps(
            {"limits": [{"kind": "weekly_scoped", "percent": 5, "scope": "odd"}]}).encode())
        self.fake("codex", "ok")
        by_provider = {entry["provider"]: entry for entry in ai.collect(["claude", "codex"])}
        self.assertIn("failed", by_provider["claude"]["error"])
        self.assertEqual(len(by_provider["codex"]["windows"]), 2)

    def test_odd_labels_keep_json_valid_under_any_encoding(self):
        usage = self.root / "usage.json"
        self.fake("agy", str(usage))
        self.fake("codex", "ok")
        for name in ("\ud800", "Café 🚀"):
            doc = json.loads(json.dumps(AGY_USAGE))
            doc["command"]["data"]["groups"][0]["name"] = name
            usage.write_text(json.dumps(doc))  # ASCII-escaped, so a lone surrogate survives the file
            with self.subTest(name=name):
                raw = self.run_cli("codex", "antigravity", env={"PYTHONIOENCODING": "ascii"})
                # Python's json accepts a lone "\ud800" escape; jq and strict parsers don't.
                self.assertNotIn("\\ud800", raw)
                report = json.loads(raw)
                self.assertEqual(len(report[0]["windows"]), 2)
                self.assertEqual(len(report[1]["windows"]), 4)
                table = self.run_cli("--table", "codex", "antigravity", env={"PYTHONIOENCODING": "ascii"})
                self.assertIn("Claude and GPT", table)
        self.assertEqual(report[1]["windows"][0]["window"], "5-hour · Café 🚀")

    def test_table_names_each_window_and_error(self):
        self.fake("codex", "ok")
        lines = self.run_cli("--table", "codex", "antigravity").splitlines()
        self.assertEqual(len(lines), 4)
        self.assertEqual(lines[1].split()[:3], ["codex", "5-hour", "8%"])
        self.assertEqual(lines[3].split()[:2], ["antigravity", "error"])

    def test_unknown_provider_is_a_usage_error(self):
        done = subprocess.run([sys.executable, AI_USAGE, "nope"], env=self.env,
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 2)


if __name__ == "__main__":
    unittest.main()
