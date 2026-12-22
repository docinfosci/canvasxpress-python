"""
Tests for stopping a platform test app together with the processes it started.
"""

import subprocess
import sys

import psutil

from tests.functional.platform.server import stop_process_tree

# A parent that starts a long-sleeping child, reports the child's PID and then sleeps:
# a stand-in for a framework that serves from a child process.
PARENT_CODE = (
    "import subprocess, sys, time\n"
    "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'])\n"
    "print(child.pid, flush=True)\n"
    "time.sleep(120)\n"
)


def _gone(pid: int) -> bool:
    try:
        return psutil.Process(pid).status() == psutil.STATUS_ZOMBIE
    except psutil.NoSuchProcess:
        return True


def test_stop_process_tree_stops_parent_and_children():
    parent = subprocess.Popen(
        [sys.executable, "-c", PARENT_CODE], stdout=subprocess.PIPE, text=True
    )
    try:
        child_pid = int(parent.stdout.readline())
        assert psutil.pid_exists(child_pid)

        stop_process_tree(parent.pid, timeout=10)
        parent.wait(timeout=10)

        assert parent.returncode is not None
        assert _gone(child_pid)
    finally:
        parent.stdout.close()
        if parent.poll() is None:
            parent.kill()
            parent.wait()


def test_stop_process_tree_ignores_a_process_that_has_exited():
    process = subprocess.Popen([sys.executable, "-c", "pass"])
    process.wait()
    stop_process_tree(process.pid, timeout=1)


def test_stop_process_tree_kills_a_process_that_ignores_terminate():
    # On POSIX, terminate sends SIGTERM, which this process ignores; on Windows,
    # terminate already ends it outright. Either way it must be gone afterwards.
    code = (
        "import signal, sys, time\n"
        "if hasattr(signal, 'SIGTERM'): signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
        "print('ready', flush=True)\n"
        "time.sleep(120)\n"
    )
    process = subprocess.Popen(
        [sys.executable, "-c", code], stdout=subprocess.PIPE, text=True
    )
    try:
        assert process.stdout.readline().strip() == "ready"
        stop_process_tree(process.pid, timeout=0.5)
        process.wait(timeout=10)
        assert process.returncode is not None
    finally:
        process.stdout.close()
        if process.poll() is None:
            process.kill()
            process.wait()
