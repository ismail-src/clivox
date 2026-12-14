"""Cross-platform helpers for launching and stopping job subprocesses.

Windows has neither ``preexec_fn`` nor ``os.nice`` nor POSIX process groups:
passing a non-None ``preexec_fn`` to Popen raises ValueError there. A job is
therefore started in its own process group on both platforms (``start_new_session``
on POSIX, ``CREATE_NEW_PROCESS_GROUP`` on Windows) so cancelling or terminating
a job can stop ffmpeg/ASR children with it, not just the Python parent.
"""
import os
import signal
import subprocess


def is_windows():
    """Read at call time so tests can exercise the Windows branch on POSIX."""
    return os.name == "nt"


def process_group_kwargs():
    """Popen kwargs putting a child in its own process group, per platform."""
    if is_windows():
        # CREATE_NEW_PROCESS_GROUP exists only on Windows; taskkill /T below
        # follows the tree that starts under it.
        return {"creationflags": getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)}
    return {"start_new_session": True}


def nice_preexec(level):
    """A preexec_fn lowering a child's priority on POSIX, else None.

    Windows refuses any non-None preexec_fn and has no os.nice, so JOB_NICE is
    a POSIX-only niceness there; the job runs at normal priority.
    """
    try:
        level = int(level or 0)
    except (TypeError, ValueError):
        level = 0
    if is_windows() or level <= 0 or not hasattr(os, "nice"):
        return None

    def _lower():
        os.nice(level)

    return _lower


def terminate_process_tree(proc):
    """Stop ``proc`` and everything it started, on Windows and POSIX alike."""
    if proc is None:
        return
    try:
        if proc.poll() is not None:
            return
    except Exception:
        pass
    if is_windows():
        try:
            subprocess.run(
                ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
                timeout=10,
            )
            return
        except Exception:
            pass
    else:
        try:
            # SIGKILL is absent from Windows' signal module; simulated-POSIX
            # tests and unusual platforms still get a hard stop.
            os.killpg(proc.pid, getattr(signal, "SIGKILL", signal.SIGTERM))
            return
        except (AttributeError, OSError):
            pass
    # Last resort (and the only one on a POSIX host without killpg): the
    # parent alone. Never let a cancellation failure keep a job alive.
    try:
        proc.kill()
    except Exception:
        pass
