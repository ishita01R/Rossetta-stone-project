"""Run generated Python in a subprocess and capture what it prints."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

# Project root so `from c2py.runtime import printf` works when we exec the file.
ROOT = Path(__file__).resolve().parents[1]

DEFAULT_TIMEOUT = 5.0


def run_python_source(source: str, timeout: float = DEFAULT_TIMEOUT) -> tuple[str, str, int]:
    """
    Write *source* to a temp file, run it with the project on PYTHONPATH.
    Returns (stdout, stderr, exit_code). On timeout, exit_code is -1.
    """
    fd, path = tempfile.mkstemp(suffix=".py", text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(source)
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT)
        try:
            proc = subprocess.run(
                [sys.executable, path],
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=str(ROOT),
                env=env,
            )
            return proc.stdout, proc.stderr, proc.returncode
        except subprocess.TimeoutExpired:
            return "", f"Program stopped after {int(timeout)} seconds (time limit).", -1
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass
