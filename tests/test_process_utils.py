"""Job processes must launch and stop on Windows as well as POSIX.

Windows refuses any non-None Popen(preexec_fn=...) and has no os.nice or
os.killpg; POSIX wants start_new_session/killpg. The helpers in process_utils
are the one place that knows the difference.
"""
import subprocess

import process_utils


class _Proc:
    pid = 4242

    def __init__(self, exited=False):
        self.exited = exited
        self.killed = False

    def poll(self):
        return 0 if self.exited else None

    def kill(self):
        self.killed = True


def test_process_group_kwargs_by_platform(monkeypatch):
    monkeypatch.setattr(process_utils.os, "name", "posix")
    assert process_utils.process_group_kwargs() == {"start_new_session": True}

    monkeypatch.setattr(process_utils.os, "name", "nt")
    assert process_utils.process_group_kwargs() == {
        "creationflags": getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    }


def test_nice_preexec_only_on_posix(monkeypatch):
    monkeypatch.setattr(process_utils.os, "name", "nt")
    assert process_utils.nice_preexec(10) is None

    monkeypatch.setattr(process_utils.os, "name", "posix")
    assert process_utils.nice_preexec(0) is None
    called = []
    monkeypatch.setattr(process_utils.os, "nice", lambda n: called.append(n), raising=False)
    process_utils.nice_preexec(7)()
    assert called == [7]


def test_terminate_process_tree_windows_uses_taskkill(monkeypatch):
    monkeypatch.setattr(process_utils.os, "name", "nt")
    proc = _Proc()
    calls = []
    monkeypatch.setattr(process_utils.subprocess, "run",
                        lambda cmd, **kw: calls.append((cmd, kw)))
    process_utils.terminate_process_tree(proc)
    assert calls and calls[0][0][:2] == ["taskkill", "/PID"]
    assert "4242" in calls[0][0]
    assert not proc.killed

    process_utils.terminate_process_tree(_Proc(exited=True))
    assert len(calls) == 1


def test_terminate_process_tree_posix_uses_killpg(monkeypatch):
    monkeypatch.setattr(process_utils.os, "name", "posix")
    proc = _Proc()
    calls = []
    monkeypatch.setattr(process_utils.os, "killpg",
                        lambda pid, sig: calls.append((pid, sig)), raising=False)
    process_utils.terminate_process_tree(proc)
    assert calls and calls[0][0] == 4242
    assert not proc.killed
