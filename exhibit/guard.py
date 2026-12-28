"""Runtime proof of the read-only rule.

While an investigation runs, a Python audit hook sees every file open, delete,
rename, process launch and network connection the interpreter makes, and refuses
anything that is not on the allow list. The agent has no tool that could try,
so this is a second lock on a door that has no handle.

It is not a sandbox for hostile native code. The agent never executes code from
evidence, so that is not a path an incident can reach.
"""
from __future__ import annotations

import hashlib
import os
import sys
from contextlib import contextmanager
from pathlib import Path


class ReadOnlyViolation(PermissionError):
    pass


_active: list["_Policy"] = []
_installed = False
_MUTATORS = {"os.remove", "os.rename", "os.rmdir", "os.mkdir", "os.link", "os.symlink", "os.truncate",
             "os.chmod", "os.chown", "shutil.rmtree", "shutil.move", "shutil.copyfile"}
_PROCESS = {"subprocess.Popen", "os.system", "os.exec", "os.posix_spawn", "os.spawn", "os.startfile",
            "_winapi.CreateProcess"}


class _Policy:
    def __init__(self, network: bool, programs: tuple[str, ...]):
        self.network, self.programs = network, tuple(os.path.normcase(p) for p in programs)
        self.denied: list[str] = []
        self.launches = 0  # allowed launches Windows has yet to start

    def refuse(self, what: str):
        self.denied.append(what)
        raise ReadOnlyViolation(f"blocked during investigation: {what}")


def _hook(event: str, args) -> None:
    if not _active:
        return
    p = _active[-1]
    if event == "open":
        path, mode, flags = args
        writing = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (
            isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))
        if writing and isinstance(path, (str, bytes)):
            s = os.fsdecode(path)
            # Interpreter byte-code caches and the null device are not platform state.
            if "__pycache__" not in s and s.lower() not in ("nul", os.devnull):
                p.refuse(f"write to {s}")
    elif event in _MUTATORS:
        if not any("__pycache__" in str(a) for a in args):
            p.refuse(f"{event} {args[:2]}")
    elif event in _PROCESS:
        if event == "_winapi.CreateProcess" and p.launches:
            # Windows reports each launch twice, and the second report garbles the command line.
            p.launches -= 1
            return
        command = args[1] if event == "subprocess.Popen" else args[0]
        first = command if isinstance(command, str) else str(command[0]) if isinstance(command, (list, tuple)) and command else ""
        if event != "subprocess.Popen" or not os.path.normcase(first).lstrip('"').startswith(p.programs or ("\0",)):
            p.refuse(f"process launch {str(command)[:120]!r}")
        p.launches += os.name == "nt"
    elif event == "socket.connect" and not p.network:
        p.refuse(f"network connection {args[1:]}")


@contextmanager
def read_only(network: bool = False, programs: tuple[str, ...] = ()):
    """Everything inside the block may read and compute, and nothing else."""
    global _installed
    if not _installed:
        sys.addaudithook(_hook)
        _installed = True
    policy = _Policy(network, programs)
    _active.append(policy)
    try:
        yield policy
    finally:
        _active.pop()


def fingerprint(folder: Path) -> str:
    """One hash over every file name and byte, taken before and after a run."""
    h = hashlib.sha256()
    for f in sorted(p for p in Path(folder).rglob("*") if p.is_file()):
        h.update(f.relative_to(folder).as_posix().encode() + b"\0" + hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()
