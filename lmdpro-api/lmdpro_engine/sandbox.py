"""Hardened isolated Python execution sandbox for LMDpro learning labs.

Defense-in-depth layers:
1. Static AST policy rejecting forbidden imports and dangerous builtins
2. Isolated subprocess (`python3 -I -S`) in an ephemeral temp directory
3. Minimal sanitized environment (zero secret/API-key inheritance)
4. OS resource caps (CPU seconds, address-space memory, file descriptors, file size)
5. Hard wall-clock timeout with process-group termination
6. Bounded stdout/stderr capture

For multi-tenant production, run `sandbox_server/app.py` inside the locked-down
`Dockerfile.sandbox` container (`network: none/internal`, `read_only: true`,
`cap_drop: [ALL]`, `no-new-privileges`, `pids_limit: 64`).
"""

from __future__ import annotations

import ast
import os
import resource
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from typing import Any, Dict, List, Optional, Set

ALLOWED_IMPORTS: Set[str] = {
    "math", "statistics", "random", "decimal", "fractions",
    "collections", "itertools", "functools", "heapq", "bisect",
    "re", "string", "json", "csv", "datetime", "time", "typing",
    "dataclasses", "enum", "copy", "textwrap", "pprint", "hashlib",
}

FORBIDDEN_CALLS: Set[str] = {
    "eval", "exec", "compile", "__import__", "open", "input",
    "breakpoint", "globals", "locals", "vars", "getattr", "setattr", "delattr",
}

MAX_CODE_BYTES = 16_384
MAX_OUTPUT_BYTES = 16_384


def validate_code_ast(code: str) -> List[str]:
    """Validate untrusted Python source code against the static sandbox policy."""
    violations: List[str] = []
    if len(code.encode("utf-8")) > MAX_CODE_BYTES:
        return [f"Code exceeds max allowed size ({MAX_CODE_BYTES} bytes)."]
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return [f"SyntaxError: {exc.msg} (line {exc.lineno})"]

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root not in ALLOWED_IMPORTS:
                    violations.append(f"Disallowed import: '{root}'")
        elif isinstance(node, ast.ImportFrom):
            root = (node.module or "").split(".")[0]
            if root not in ALLOWED_IMPORTS:
                violations.append(f"Disallowed import-from: '{root}'")
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_CALLS:
                violations.append(f"Disallowed builtin call: '{node.func.id}()'")
        elif isinstance(node, ast.Attribute) and node.attr.startswith("__") and node.attr.endswith("__"):
            if node.attr not in {"__name__", "__init__", "__str__", "__repr__", "__len__"}:
                violations.append(f"Disallowed dunder attribute access: '{node.attr}'")
    return violations


def _apply_rlimits(cpu_seconds: int, memory_mb: int) -> None:
    try:
        resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds))
    except Exception:
        pass
    try:
        mem_bytes = memory_mb * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (mem_bytes, mem_bytes))
    except Exception:
        pass
    try:
        resource.setrlimit(resource.RLIMIT_NOFILE, (32, 32))
    except Exception:
        pass
    try:
        resource.setrlimit(resource.RLIMIT_FSIZE, (1024 * 1024, 1024 * 1024))
    except Exception:
        pass


def sandbox_status() -> Dict[str, Any]:
    return {
        "status": "ok",
        "isolation_mode": "ast-policy + isolated-subprocess + rlimits",
        "docker_binary_present": bool(shutil.which("docker")),
        "unshare_binary_present": bool(shutil.which("unshare")),
        "remote_sandbox_url": os.getenv("SANDBOX_SERVER_URL") or None,
        "allowed_imports": sorted(ALLOWED_IMPORTS),
        "max_code_bytes": MAX_CODE_BYTES,
        "max_output_bytes": MAX_OUTPUT_BYTES,
        "default_timeout_sec": 5,
        "default_memory_mb": 128,
    }


def execute_python_sandboxed(
    code: str,
    timeout_sec: float = 5.0,
    memory_mb: int = 128,
    cpu_seconds: int = 4,
) -> Dict[str, Any]:
    """Execute Python code inside an AST-checked, resource-capped, secret-free subprocess."""
    timeout_sec = max(0.5, min(15.0, float(timeout_sec)))
    memory_mb = max(32, min(512, int(memory_mb)))
    cpu_seconds = max(1, min(10, int(cpu_seconds)))

    violations = validate_code_ast(code)
    if violations:
        return {
            "status": "blocked",
            "policy_violations": violations,
            "stdout": "",
            "stderr": "Blocked by LMDpro sandbox AST security policy.",
            "exit_code": -1,
            "duration_ms": 0,
        }

    start = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="lmdpro_sbx_") as tdir:
        script_path = os.path.join(tdir, "main.py")
        with open(script_path, "w", encoding="utf-8") as fh:
            fh.write(code)

        # Strictly sanitized environment — zero API keys, zero host tokens
        safe_env = {
            "PYTHONNOUSERSITE": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONUNBUFFERED": "1",
            "HOME": tdir,
            "TMPDIR": tdir,
            "LANG": "C.UTF-8",
        }

        proc = subprocess.Popen(
            [sys.executable, "-I", "-S", script_path],
            cwd=tdir,
            env=safe_env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
            preexec_fn=lambda: _apply_rlimits(cpu_seconds, memory_mb),
        )
        timed_out = False
        try:
            stdout, stderr = proc.communicate(timeout=timeout_sec)
        except subprocess.TimeoutExpired:
            timed_out = True
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except Exception:
                proc.kill()
            stdout, stderr = proc.communicate()

    elapsed_ms = round((time.monotonic() - start) * 1000, 1)
    stdout = (stdout or "")[:MAX_OUTPUT_BYTES]
    stderr = (stderr or "")[:MAX_OUTPUT_BYTES]

    if timed_out:
        return {
            "status": "timeout",
            "stdout": stdout,
            "stderr": f"Execution exceeded wall-clock timeout ({timeout_sec}s).",
            "exit_code": -9,
            "duration_ms": elapsed_ms,
        }

    return {
        "status": "ok" if proc.returncode == 0 else "error",
        "stdout": stdout,
        "stderr": stderr,
        "exit_code": proc.returncode,
        "duration_ms": elapsed_ms,
    }
