#!/usr/bin/env python3
"""Behavior tests for home/.local/bin/agent-wait: real processes, exit codes only."""

import contextlib
import json
import os
import resource
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor

AGENT_WAIT = os.path.join(os.path.dirname(__file__), "..", "home", ".local", "bin", "agent-wait")
EXITED, BAD_INPUT, STALLED, JOB_FAILED, STILL_RUNNING = 0, 2, 3, 4, 124

# Appends a line to stdout every 0.2 s for the given number of seconds.
WRITER = """
import sys, time
end = time.monotonic() + float(sys.argv[1])
while time.monotonic() < end:
    print("progress", flush=True)
    time.sleep(0.2)
"""

# Runs agent-wait with module constants overridden from a JSON object, so timeout
# paths are exercised without waiting out the production values.
PATCHED = """
import json, sys, types
m = types.ModuleType("agent_wait")
m.__file__ = sys.argv[1]
exec(compile(open(m.__file__).read(), m.__file__, "exec"), m.__dict__)
m.__dict__.update(json.loads(sys.argv[2]))
sys.exit(m.main(sys.argv[3:]))
"""


def agent_wait(overrides=None):
    if overrides is None:
        return [sys.executable, AGENT_WAIT]
    return [sys.executable, "-c", PATCHED, AGENT_WAIT, json.dumps(overrides)]


def has_systemd_user():
    if not shutil.which("systemd-run"):
        return False
    return subprocess.run(["systemd-run", "--user", "--scope", "--quiet", "true"],
                          capture_output=True).returncode == 0


def proc_alive(pid):
    try:
        with open(f"/proc/{pid}/stat") as f:
            return f.read().rsplit(")", 1)[1].split()[0] not in ("Z", "X")
    except OSError:
        return False


class AgentWaitTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.log = os.path.join(self.tmp.name, "job.log")
        self.jobs = []
        self.started_logs = []

    def tearDown(self):
        for log in self.started_logs:
            subprocess.run([sys.executable, AGENT_WAIT, "stop", log],
                           capture_output=True, timeout=30)
        for job in self.jobs:
            job.kill()
            job.wait()
        self.tmp.cleanup()

    def run_aw(self, *args, cwd=None, env=None, overrides=None):
        return subprocess.run([*agent_wait(overrides), *args],
                              cwd=cwd, env=env, capture_output=True, text=True, timeout=60)

    def start_job(self, *command, log=None, cwd=None, env=None, overrides=None):
        """Start a job from its own process group, then kill that group.

        Simulates harnesses that kill the calling shell's process group when a
        tool call returns.
        """
        target = self.log if log is None else log
        launcher = subprocess.Popen(
            [*agent_wait(overrides), "start", target, "--", *command],
            cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, start_new_session=True)
        out, err = launcher.communicate(timeout=30)
        self.assertEqual(launcher.returncode, EXITED, err)
        resolved = out.strip()
        self.started_logs.append(resolved)
        try:
            os.killpg(launcher.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        return resolved

    def read_job(self, log=None):
        with open((self.log if log is None else log) + ".job") as f:
            return json.load(f)

    def wait_until_gone(self, pid):
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if not proc_alive(pid):
                return
            time.sleep(0.1)
        self.fail(f"pid {pid} still running")

    def test_succeeding_job_returns_exited(self):
        log = self.start_job("sh", "-c", "echo started; sleep 1")
        self.assertEqual(self.run_aw("wait", log).returncode, EXITED)

    def test_failing_job_returns_failed(self):
        log = self.start_job("sh", "-c", "sleep 2; exit 42")
        self.assertEqual(self.run_aw("wait", log, "--max-seconds", "0").returncode, STILL_RUNNING)
        self.assertEqual(self.run_aw("wait", log).returncode, JOB_FAILED)

    def test_status_of_job_that_ended_before_wait(self):
        log = self.start_job("sh", "-c", "exit 42")
        self.wait_until_gone(self.read_job(log)["pid"])
        self.assertEqual(self.run_aw("wait", log).returncode, JOB_FAILED)

    def test_missing_command_ends_as_failed(self):
        log = self.start_job("no-such-command-agent-wait")
        self.assertEqual(self.run_aw("wait", log).returncode, JOB_FAILED)

    def test_stall_returns_stalled(self):
        log = self.start_job("sleep", "60")
        result = self.run_aw("wait", log, "--stall-minutes", "0.03")
        self.assertEqual(result.returncode, STALLED)

    def test_growing_log_returns_still_running(self):
        log = self.start_job(sys.executable, "-c", WRITER, "60")
        result = self.run_aw("wait", log, "--stall-minutes", "0.05", "--max-seconds", "3")
        self.assertEqual(result.returncode, STILL_RUNNING)

    def test_started_job_survives_its_launcher(self):
        log = self.start_job("sleep", "60")
        self.assertEqual(self.run_aw("wait", log, "--max-seconds", "2").returncode, STILL_RUNNING)

    def test_wait_on_path_with_no_record_returns_bad_input(self):
        plain = os.path.join(self.tmp.name, "plain.log")
        open(plain, "w").close()
        self.assertEqual(self.run_aw("wait", plain).returncode, BAD_INPUT)
        self.assertEqual(self.run_aw("wait", os.path.join(self.tmp.name, "missing.log")).returncode,
                         BAD_INPUT)

    def test_stop_on_path_with_no_record_returns_bad_input(self):
        plain = os.path.join(self.tmp.name, "plain.log")
        open(plain, "w").close()
        self.assertEqual(self.run_aw("stop", plain).returncode, BAD_INPUT)
        self.assertEqual(self.run_aw("stop", os.path.join(self.tmp.name, "missing.log")).returncode,
                         BAD_INPUT)

    def test_second_start_on_running_log_returns_bad_input_and_preserves_first(self):
        log = self.start_job("sh", "-c", "echo first; sleep 60")
        first_job = self.read_job(log)
        second = self.run_aw("start", log, "--", "sh", "-c", "echo second")
        self.assertEqual(second.returncode, BAD_INPUT)
        self.assertEqual(self.read_job(log)["pid"], first_job["pid"])
        self.assertEqual(self.run_aw("wait", log, "--max-seconds", "1").returncode, STILL_RUNNING)
        with open(log) as f:
            content = f.read()
        self.assertIn("first", content)
        self.assertNotIn("second", content)

    def test_reused_log_after_job_ends_is_emptied(self):
        log = self.start_job("sh", "-c", "echo first-run")
        self.assertEqual(self.run_aw("wait", log).returncode, EXITED)
        log2 = self.start_job("sh", "-c", "echo second-run", log=log)
        self.assertEqual(self.run_aw("wait", log2).returncode, EXITED)
        with open(log2) as f:
            content = f.read()
        self.assertNotIn("first-run", content)
        self.assertIn("second-run", content)

    @unittest.skipUnless(has_systemd_user(), "needs a systemd user manager")
    def test_stop_kills_setsid_descendant(self):
        pid_file = os.path.join(self.tmp.name, "child.pid")
        spawner = (
            "import os, signal, subprocess, sys, time\n"
            "p = subprocess.Popen([sys.executable, '-c', "
            "'import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)'], "
            "start_new_session=True)\n"
            f"open({pid_file!r}, 'w').write(str(p.pid))\n"
            "time.sleep(60)\n"
        )
        # The descendant ignores SIGTERM, so stop waits out the scope's stop
        # timeout before SIGKILL; shorten it from 5s to 1s.
        log = self.start_job(sys.executable, "-c", spawner, overrides={"STOP_TIMEOUT": 1.0})
        deadline = time.monotonic() + 10
        while not os.path.exists(pid_file) and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertTrue(os.path.exists(pid_file), "descendant never wrote its pid")
        with open(pid_file) as f:
            child_pid = int(f.read())
        self.assertTrue(proc_alive(child_pid))
        self.assertEqual(self.run_aw("stop", log).returncode, EXITED)
        self.wait_until_gone(child_pid)
        self.assertEqual(self.run_aw("wait", log).returncode, JOB_FAILED)

    def test_stop_fallback_without_systemd_kills_process_group(self):
        env = dict(os.environ, DBUS_SESSION_BUS_ADDRESS="unix:path=/nonexistent",
                   XDG_RUNTIME_DIR=self.tmp.name)
        log = self.start_job("sleep", "60", env=env)
        job = self.read_job(log)
        self.assertEqual(job["unit"], "")
        self.assertEqual(self.run_aw("stop", log, env=env).returncode, EXITED)
        self.wait_until_gone(job["pid"])
        self.assertEqual(self.run_aw("wait", log, env=env).returncode, JOB_FAILED)

    def test_stop_fallback_after_killed_supervisor_does_not_claim_exited_while_worker_lives(self):
        env = dict(os.environ, DBUS_SESSION_BUS_ADDRESS="unix:path=/nonexistent",
                   XDG_RUNTIME_DIR=self.tmp.name)
        log = self.start_job("sh", "-c", "sleep 60", env=env)
        pid = self.read_job(log)["pid"]
        try:
            os.kill(pid, signal.SIGKILL)
            deadline = time.monotonic() + 10
            while os.path.exists(f"/proc/{pid}") and time.monotonic() < deadline:
                time.sleep(0.05)
            res = self.run_aw("stop", log, env=env)
            if res.returncode == EXITED:
                # If the supervisor stayed a zombie, stop verified its identity and killed the group.
                with self.assertRaises(ProcessLookupError):
                    os.killpg(pid, 0)
            else:
                self.assertEqual(res.returncode, JOB_FAILED)
        finally:
            try:
                os.killpg(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

    def test_old_supervisor_on_deleted_files_does_not_clobber_new_job_record(self):
        log = self.start_job("sh", "-c", "sleep 2")
        pid1 = self.read_job(log)["pid"]
        os.unlink(log)
        os.unlink(log + ".job")
        log2 = self.start_job("sleep", "60", log=log)
        pid2 = self.read_job(log2)["pid"]
        # Once job 1's supervisor is gone, any write it would make has happened.
        self.wait_until_gone(pid1)
        self.assertEqual(self.read_job(log2)["pid"], pid2)
        self.assertEqual(self.run_aw("wait", log2, "--max-seconds", "1").returncode, STILL_RUNNING)

    def test_wait_does_not_report_replacement_jobs_status(self):
        log = self.start_job("sh", "-c", "sleep 1.3; exit 42")
        pid1 = self.read_job(log)["pid"]
        waiter = subprocess.Popen([sys.executable, AGENT_WAIT, "wait", log],
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.jobs.append(waiter)
        # Wait until job 1 finishes (while waiter is between 1s polls), then
        # immediately reuse the log for `true` before waiter polls again.
        self.wait_until_gone(pid1)
        log2 = self.start_job("true", log=log)
        self.assertEqual(self.run_aw("wait", log2).returncode, EXITED)
        waiter.communicate(timeout=10)
        self.assertEqual(waiter.returncode, JOB_FAILED)

    def test_timed_out_start_never_runs_command(self):
        # Fake systemd-run: passes the scopes_work probe, then delays past the
        # start deadline (shortened from 10s to 1s) in a detached helper holding
        # fd 3 before running --supervise, and records when that run ends.
        fake_bin = os.path.join(self.tmp.name, "fake-bin")
        os.mkdir(fake_bin)
        marker = os.path.join(self.tmp.name, "ran")
        supervised = os.path.join(self.tmp.name, "supervised")
        shim = os.path.join(fake_bin, "systemd-run")
        with open(shim, "w") as f:
            f.write(
                "#!/bin/sh\n"
                "for a in \"$@\"; do last=\"$a\"; done\n"
                "if [ \"$last\" = \"true\" ]; then exit 0; fi\n"
                "while [ \"$#\" -gt 0 ]; do\n"
                "  if [ \"$1\" = \"--\" ]; then shift; break; fi\n"
                "  shift\n"
                "done\n"
                f"(sleep 2; \"$@\"; touch {supervised!r}) &\n"
                "sleep 3\n"
            )
        os.chmod(shim, 0o755)
        env = dict(os.environ, PATH=f"{fake_bin}:{os.environ.get('PATH', '')}")
        res = self.run_aw("start", self.log, "--", "sh", "-c", f"touch {marker}", env=env,
                          overrides={"START_TIMEOUT": 1.0})
        self.assertEqual(res.returncode, JOB_FAILED)
        # Wait for the delayed --supervise to finish to prove it aborted on fd 3 EOF.
        deadline = time.monotonic() + 10
        while not os.path.exists(supervised) and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertTrue(os.path.exists(supervised), "delayed supervisor never ran")
        self.assertFalse(os.path.exists(marker))
        self.assertEqual(self.run_aw("wait", self.log).returncode, BAD_INPUT)

    def test_rejects_log_path_ending_in_job_suffix(self):
        bad = os.path.join(self.tmp.name, "build.job")
        self.assertEqual(self.run_aw("start", bad, "--", "true").returncode, BAD_INPUT)
        self.assertEqual(self.run_aw("wait", bad).returncode, BAD_INPUT)
        self.assertEqual(self.run_aw("stop", bad).returncode, BAD_INPUT)

    def test_fifo_sidecar_does_not_block_any_subcommand(self):
        open(self.log, "w").close()
        os.mkfifo(self.log + ".job")
        self.assertEqual(self.run_aw("wait", self.log).returncode, JOB_FAILED)
        self.assertEqual(self.run_aw("stop", self.log).returncode, JOB_FAILED)
        # start replaces the corrupt FIFO sidecar atomically without blocking.
        res = self.run_aw("start", self.log, "--", "true")
        self.assertEqual(res.returncode, EXITED, res.stderr)
        self.assertEqual(self.run_aw("wait", self.log).returncode, EXITED)

    def test_start_succeeds_with_closed_stdio_and_manual_supervise_fails(self):
        # Reproduces closed 0/1/2 where log_fd and socketpair land on low fds.
        res = subprocess.run(
            [sys.executable, AGENT_WAIT, "start", self.log, "--", "true"],
            preexec_fn=lambda: [os.close(fd) for fd in (0, 1, 2)],
            timeout=30)
        self.assertEqual(res.returncode, EXITED)
        self.assertEqual(self.run_aw("wait", self.log).returncode, EXITED)
        # Direct --supervise without fd 3 handshake must fail, not exit 0.
        manual = self.run_aw("--supervise", self.log, "", "--", "true")
        self.assertEqual(manual.returncode, JOB_FAILED)

    def test_closed_stdout_keeps_the_path_out_of_the_job_log(self):
        res = subprocess.run([sys.executable, AGENT_WAIT, "start", self.log, "--", "echo", "ok"],
                             preexec_fn=lambda: os.close(1), timeout=30)
        self.assertEqual(res.returncode, EXITED)
        self.assertEqual(self.run_aw("wait", self.log).returncode, EXITED)
        with open(self.log) as f:
            self.assertEqual(f.read(), "ok\n")

    def test_start_accepts_a_non_utf8_log_name(self):
        log = os.fsencode(self.tmp.name) + b"/log-\xff"
        res = subprocess.run([sys.executable, AGENT_WAIT, "start", log, "--", "true"],
                             capture_output=True, timeout=30)
        self.assertEqual(res.returncode, EXITED, res.stderr)

    def test_start_with_full_stdout_commits_job_and_keeps_record(self):
        with open("/dev/full", "wb") as full:
            res = subprocess.run(
                [sys.executable, AGENT_WAIT, "start", self.log, "--", "sh", "-c", "echo ok"],
                stdout=full, stderr=subprocess.PIPE, text=True, timeout=30)
        self.assertEqual(res.returncode, EXITED, res.stderr)
        self.assertEqual(self.run_aw("wait", self.log).returncode, EXITED)

    def test_rejects_symlink_pointing_to_job_suffix(self):
        alias = os.path.join(self.tmp.name, "alias")
        os.symlink(os.path.join(self.tmp.name, "build.job"), alias)
        self.assertEqual(self.run_aw("start", alias, "--", "true").returncode, BAD_INPUT)
        self.assertEqual(self.run_aw("wait", alias).returncode, BAD_INPUT)
        self.assertEqual(self.run_aw("stop", alias).returncode, BAD_INPUT)

    def test_stop_returns_exited_if_job_ends_during_failed_systemctl_stop(self):
        log = self.start_job("true")
        self.assertEqual(self.run_aw("wait", log).returncode, EXITED)
        job = self.read_job(log)
        if not job["unit"]:
            # Synthesize a valid scope unit name when running without systemd.
            job["unit"] = f"agent-wait-{job['pid']}-{job['start_time']}.scope"
            with open(log + ".job", "w") as f:
                json.dump(job, f)
        fake_bin = os.path.join(self.tmp.name, "fake-systemctl")
        os.mkdir(fake_bin)
        stamp = os.path.join(self.tmp.name, "saw-active")
        shim = os.path.join(fake_bin, "systemctl")
        with open(shim, "w") as f:
            f.write(
                "#!/bin/sh\n"
                "case \"$*\" in\n"
                "  *show*)\n"
                f"    if [ ! -e {stamp!r} ]; then touch {stamp!r}; echo active; else echo inactive; fi\n"
                "    exit 0 ;;\n"
                "  *stop*) exit 5 ;;\n"
                "esac\n"
            )
        os.chmod(shim, 0o755)
        env = dict(os.environ, PATH=f"{fake_bin}:{os.environ.get('PATH', '')}")
        self.assertEqual(self.run_aw("stop", log, env=env).returncode, EXITED)

    def test_start_succeeds_with_socket_fd_above_1024(self):
        soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
        if hard < 1100:
            self.skipTest("RLIMIT_NOFILE hard limit below 1100")

        def fill_fds():
            if soft < 1200:
                resource.setrlimit(resource.RLIMIT_NOFILE, (min(1200, hard), hard))
            dn = os.open(os.devnull, os.O_RDONLY)
            for _ in range(1030):
                os.set_inheritable(os.dup(dn), True)

        res = subprocess.run(
            [sys.executable, AGENT_WAIT, "start", self.log, "--", "true"],
            preexec_fn=fill_fds, close_fds=False, capture_output=True, text=True, timeout=30)
        self.assertEqual(res.returncode, EXITED, res.stderr)
        self.assertEqual(self.run_aw("wait", self.log).returncode, EXITED)

    def test_stop_on_already_ended_job_returns_exited(self):
        log = self.start_job("true")
        self.assertEqual(self.run_aw("wait", log).returncode, EXITED)
        self.assertEqual(self.run_aw("stop", log).returncode, EXITED)

    def test_faked_mismatched_identity_is_never_waited_on_or_killed(self):
        target = subprocess.Popen(["sleep", "60"], start_new_session=True)
        self.jobs.append(target)
        with open("/proc/sys/kernel/random/boot_id") as f:
            real_boot = f.read().strip()
        with open(f"/proc/{target.pid}/stat") as f:
            real_st = f.read().rsplit(")", 1)[1].split()[19]

        cases = [
            ("wrong_start_time", {"pid": target.pid, "start_time": "1",
                                  "boot_id": real_boot, "unit": "", "exit": None}),
            ("wrong_boot_id", {"pid": target.pid, "start_time": real_st,
                               "boot_id": "00000000-0000-0000-0000-000000000000",
                               "unit": "", "exit": None}),
        ]
        for name, record in cases:
            with self.subTest(case=name):
                fake_log = os.path.join(self.tmp.name, f"{name}.log")
                open(fake_log, "w").close()
                with open(fake_log + ".job", "w") as f:
                    json.dump(record, f)
                # wait must not block on target, and must report unknown (4)
                t0 = time.monotonic()
                res = self.run_aw("wait", fake_log, "--max-seconds", "10")
                self.assertLess(time.monotonic() - t0, 5)
                self.assertEqual(res.returncode, JOB_FAILED)
                # stop must return 0 (already ended) without killing target
                self.assertEqual(self.run_aw("stop", fake_log).returncode, EXITED)
                self.assertIsNone(target.poll())
                self.assertTrue(proc_alive(target.pid))

    @unittest.skipUnless(has_systemd_user(), "needs a systemd user manager")
    def test_tampered_start_time_does_not_kill_live_scope(self):
        log = self.start_job("sleep", "60")
        job = self.read_job(log)
        tampered = dict(job, start_time="1")
        with open(log + ".job", "w") as f:
            json.dump(tampered, f)
        self.assertEqual(self.run_aw("stop", log).returncode, EXITED)
        self.assertTrue(proc_alive(job["pid"]))
        # Restore real record so tearDown stops it cleanly.
        with open(log + ".job", "w") as f:
            json.dump(job, f)

    @unittest.skipUnless(has_systemd_user(), "needs a systemd user manager")
    def test_started_job_survives_stopping_the_callers_scope(self):
        unit = f"agent-wait-test-{os.getpid()}-{time.monotonic_ns()}.scope"
        agent = subprocess.Popen(
            ["systemd-run", "--user", "--scope", "--quiet", "--collect", f"--unit={unit}", "--",
             "sh", "-c", '"$0" "$1" start "$2" -- sleep 60 && exec sleep 60',
             sys.executable, AGENT_WAIT, self.log],
            stdout=subprocess.PIPE, text=True)
        self.jobs.append(agent)
        started_log = agent.stdout.readline().strip()
        agent.stdout.close()
        self.started_logs.append(started_log)
        subprocess.run(["systemctl", "--user", "stop", unit], capture_output=True, timeout=30)
        agent.wait(timeout=10)
        self.assertEqual(self.run_aw("wait", started_log, "--max-seconds", "2").returncode,
                         STILL_RUNNING)

    @unittest.skipUnless(has_systemd_user(), "needs a systemd user manager")
    def test_scoped_job_runs_with_a_log_name_that_starts_with_a_dash(self):
        result = self.run_aw("start", "--", "-job.log", "--", "true", cwd=self.tmp.name)
        self.assertEqual(result.returncode, EXITED, result.stderr)
        log = result.stdout.strip()
        self.started_logs.append(log)
        self.assertEqual(log, os.path.join(self.tmp.name, "-job.log"))
        self.assertEqual(self.run_aw("wait", log).returncode, EXITED)

    def test_relative_log_prints_absolute_path_usable_from_elsewhere(self):
        sub = os.path.join(self.tmp.name, "sub")
        os.mkdir(sub)
        log = self.start_job("sh", "-c", "echo hi; sleep 60", log="rel.log", cwd=sub)
        self.assertTrue(os.path.isabs(log))
        self.assertEqual(log, os.path.join(sub, "rel.log"))
        self.assertEqual(self.run_aw("wait", log, "--max-seconds", "1", cwd="/").returncode,
                         STILL_RUNNING)
        self.assertEqual(self.run_aw("stop", log, cwd="/").returncode, EXITED)

    def test_killed_supervisor_never_reports_success(self):
        log = self.start_job("sleep", "60")
        pid = self.read_job(log)["pid"]
        os.kill(pid, signal.SIGKILL)
        self.wait_until_gone(pid)
        self.assertEqual(self.run_aw("wait", log).returncode, JOB_FAILED)

    def test_malformed_job_record_never_reports_success(self):
        log = self.start_job("true")
        self.assertEqual(self.run_aw("wait", log).returncode, EXITED)
        for content in [b"--1", "²".encode(), b"\xff", b'{"exit": false}']:
            with self.subTest(content=content):
                with open(log + ".job", "wb") as f:
                    f.write(content)
                self.assertEqual(self.run_aw("wait", log).returncode, JOB_FAILED)

    def test_start_rejects_unwritable_log_directory_without_truncating(self):
        directory = os.path.join(self.tmp.name, "locked")
        os.mkdir(directory)
        log = os.path.join(directory, "job.log")
        with open(log, "w") as f:
            f.write("keep-me\n")
        os.chmod(directory, 0o500)
        try:
            result = self.run_aw("start", log, "--", "true")
        finally:
            os.chmod(directory, 0o700)
        self.assertEqual(result.returncode, BAD_INPUT)
        with open(log) as f:
            self.assertEqual(f.read(), "keep-me\n")

    def test_rejects_non_regular_log(self):
        fifo = os.path.join(self.tmp.name, "fifo")
        os.mkfifo(fifo)
        self.assertEqual(self.run_aw("start", fifo, "--", "true").returncode, BAD_INPUT)

    def test_log_deleted_mid_wait_counts_as_no_progress(self):
        log = self.start_job("sleep", "60")
        threading.Timer(0.5, os.remove, [log]).start()
        result = self.run_aw("wait", log, "--stall-minutes", "0.04")
        self.assertEqual(result.returncode, STALLED)

    def test_rejects_bad_arguments_and_misplaced_flags(self):
        log = self.start_job("sleep", "60")
        bad_calls = [
            ("start", log, "--max-seconds", "10", "--", "true"),
            ("start", "--max-seconds", "10", log, "--", "true"),
            ("start", log, "--"),
            ("start", log, "true"),
            ("wait", log, "--max-seconds", "inf"),
            ("wait", log, "--max-seconds", "nan"),
            ("wait", log, "--max-seconds", "-1"),
            ("wait", log, "--stall-minutes", "nan"),
            ("stop", "--max-seconds", "5", log),
            ("--supervise",),
        ]
        for call in bad_calls:
            with self.subTest(call=call):
                self.assertEqual(self.run_aw(*call).returncode, BAD_INPUT)


def flatten_ids(suite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from flatten_ids(test)
        else:
            yield f"{type(test).__name__}.{test._testMethodName}"


def processes_with_tmpdir(tmpdir):
    entry = b"TMPDIR=" + os.fsencode(tmpdir)
    for name in os.listdir("/proc"):
        if name.isdigit():
            with contextlib.suppress(OSError), open(f"/proc/{name}/environ", "rb") as f:
                if entry in f.read().split(b"\0"):
                    yield int(name)


def kill_everything_under(tmpdir):
    """SIGKILL the worker and every process it started, wherever it went.

    Each process inherits the worker's unique TMPDIR in /proc/PID/environ, even
    through setsid and systemd-run --scope, so this finds jobs whose record is
    gone or tampered and launchers still starting. A transient scope ends once
    its processes are gone. Only a matching process can start another, but a
    scan can miss a child forked by a parent that exits mid-scan, so stop only
    after two empty scans in a row.
    """
    empty = 0
    for _ in range(100):
        pids = list(processes_with_tmpdir(tmpdir))
        for pid in pids:
            with contextlib.suppress(ProcessLookupError):
                os.kill(pid, signal.SIGKILL)
        empty = 0 if pids else empty + 1
        if empty == 2:
            return
        time.sleep(0.1)


def stop_scopes_under(root, settle):
    """Stop scopes whose systemd-run was killed while registering them.

    Such a scope can stay active with no tasks, so killing processes never
    ends it. systemd-run names its command line, which holds a log path under
    root, in the unit description. A launcher killed mid-start may register
    its scope a moment later, so an unclean run checks again after a pause.
    """
    if not shutil.which("systemctl"):
        return
    for attempt in range(2 if settle else 1):
        if attempt:
            time.sleep(0.3)
        res = subprocess.run(["systemctl", "--user", "list-units", "--type=scope", "--plain",
                              "--no-legend", "--full", "agent-wait-*"],
                             capture_output=True, text=True, timeout=30)
        units = [line.split()[0] for line in res.stdout.splitlines() if root + "/" in line]
        if units:
            subprocess.run(["systemctl", "--user", "stop", *units], capture_output=True, timeout=30)


def run_one(test_id, result_path):
    """Run one test and write its outcome as JSON for the parallel runner."""
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromName(test_id, sys.modules[__name__]))
    with open(result_path, "w") as f:
        json.dump({"ok": result.wasSuccessful(), "skipped": len(result.skipped)}, f)
    return 0 if result.wasSuccessful() else 1


def run_in_parallel():
    """Run every test at once, each in its own process.

    Most tests spend their time waiting on real jobs, so running them together
    bounds the suite by its slowest test. Separate processes keep each test's
    forks, fds, signals and preexec_fn calls away from the others' threads.
    Workers write output to a file rather than a pipe, because a detached job
    that inherits a pipe would hold it open after the worker dies.
    """
    ids = list(flatten_ids(unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])))
    script = os.path.abspath(__file__)
    lock, workers, stopping = threading.Lock(), [], threading.Event()
    timeout = 120

    def run(test_id, root):
        tmp = tempfile.mkdtemp(dir=root)
        output, result_path = os.path.join(tmp, "output"), os.path.join(tmp, "result.json")
        try:
            with lock, open(output, "w") as out:
                if stopping.is_set():
                    return test_id, False, 0, "not run: interrupted"
                # A session of its own, so a terminal's Ctrl-C reaches only the
                # runner, which then kills and sweeps every worker.
                worker = subprocess.Popen(
                    [sys.executable, script, "--run-one", test_id, result_path],
                    env=dict(os.environ, TMPDIR=tmp), stdin=subprocess.DEVNULL,
                    stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
                workers.append(worker)
            note = ""
            try:
                worker.wait(timeout)
            except subprocess.TimeoutExpired:
                note = f"\ntimed out after {timeout}s"
        finally:
            kill_everything_under(tmp)
        worker.wait()
        try:
            with open(result_path) as f:
                result = json.load(f)
        except (OSError, ValueError):
            result = {"ok": False, "skipped": 0}
        with open(output, errors="replace") as f:
            text = f.read() + note
        return test_id, worker.returncode == 0 and result["ok"], result["skipped"], text

    def interrupt(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, interrupt)
    started, results = time.monotonic(), None
    with tempfile.TemporaryDirectory() as root:
        try:
            # The pool exits after every worker has finished and been swept.
            with ThreadPoolExecutor(len(ids)) as pool:
                futures = [pool.submit(run, test_id, root) for test_id in ids]
                try:
                    results = [future.result() for future in futures]
                except BaseException:
                    # Let the sweep finish rather than be cut short by a second signal.
                    signal.signal(signal.SIGINT, signal.SIG_IGN)
                    signal.signal(signal.SIGTERM, signal.SIG_IGN)
                    with lock:
                        stopping.set()
                        for worker in workers:
                            worker.kill()
                    raise
        finally:
            # Only a killed worker can leave a launcher mid-start.
            stop_scopes_under(root, settle=results is None or not all(r[1] for r in results))

    failed = [(test_id, text) for test_id, ok, _, text in results if not ok]
    for test_id, text in failed:
        print(f"{'=' * 70}\n{test_id}\n{text}", file=sys.stderr)
    print(f"Ran {len(results)} tests in {time.monotonic() - started:.1f}s, {len(failed)} failed, "
          f"{sum(skipped for _, _, skipped, _ in results)} skipped", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--run-one"]:
        sys.exit(run_one(*sys.argv[2:4]))
    # Other arguments (test names, -v) select the serial unittest runner.
    sys.exit(run_in_parallel() if len(sys.argv) == 1 else unittest.main())
