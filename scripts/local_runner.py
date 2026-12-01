#!/usr/bin/env python3
"""Unified live-logging supervisor for TariffFlow AI local development stack."""

from __future__ import annotations

import argparse
import ctypes
from datetime import datetime
import json
import os
import re
import shutil
import signal
import sqlite3
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

ANSI_ESCAPE_RE = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07]*\x07")
SECRET_ENV_KEYS = ("KEY", "SECRET", "TOKEN", "PASSWORD")

RESET = "\x1b[0m"
DIM = "\x1b[2m"
BOLD = "\x1b[1m"
RED = "\x1b[91m"
YELLOW = "\x1b[93m"
GREEN = "\x1b[92m"
BLUE = "\x1b[94m"
MAGENTA = "\x1b[95m"
CYAN = "\x1b[96m"

SERVICE_COLORS = {
    "SUPERVISOR": CYAN,
    "SETUP": CYAN,
    "CHROMADB": MAGENTA,
    "AI-API": YELLOW,
    "BACKEND": GREEN,
    "FRONTEND": BLUE,
}


def enable_windows_ansi() -> bool:
    """Enable VT100 ANSI color processing on Windows consoles."""
    if os.name != "nt":
        return True
    try:
        kernel32 = ctypes.windll.kernel32
        for handle_id in (-11, -12):  # STD_OUTPUT_HANDLE, STD_ERROR_HANDLE
            handle = kernel32.GetStdHandle(handle_id)
            mode = ctypes.c_uint32()
            if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                kernel32.SetConsoleMode(handle, mode.value | 0x0004)
        return True
    except Exception:
        return False


def strip_ansi(text: str) -> str:
    cleaned = ANSI_ESCAPE_RE.sub("", text)
    if "\r" in cleaned:
        cleaned = cleaned.split("\r")[-1]
    return cleaned.rstrip("\r\n")


def parse_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        values[key.strip()] = val.strip()
    return values


def mask_env_dict(env_map: dict[str, str]) -> dict[str, str]:
    masked: dict[str, str] = {}
    for k, v in env_map.items():
        if any(word in k.upper() for word in SECRET_ENV_KEYS) and v:
            masked[k] = f"{v[:4]}...{v[-4:]} (len={len(v)})" if len(v) > 10 else "***"
        else:
            masked[k] = v or "<empty>"
    return masked


class RollingLogger:
    """Thread-safe dual writer: aligned ANSI console stream + clean timestamped log file."""

    def __init__(self, log_path: Path, use_color: bool = True) -> None:
        self.log_path = log_path
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self._fp = self.log_path.open("a", encoding="utf-8", errors="replace", buffering=1)
        self._lock = threading.Lock()
        self._use_color = use_color
        self.total_lines = 0
        self.error_lines = 0
        self.warn_lines = 0

    def log(self, service: str, message: str, *, level: str | None = None) -> None:
        clean = strip_ansi(message)
        if not clean.strip():
            return

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        tag = f"{service:<10}"
        upper = clean.upper()
        is_error = level == "ERROR" or "[ERROR]" in upper or "[ERR_" in upper or "TRACEBACK" in upper or "HTTP 5" in upper
        is_warn = not is_error and (level == "WARN" or "[WARN" in upper or "[LLM_RETRY]" in upper or "[LLM_FALLBK]" in upper)

        plain_line = f"{now} | {tag} | {clean}"

        with self._lock:
            self.total_lines += 1
            if is_error:
                self.error_lines += 1
            elif is_warn:
                self.warn_lines += 1

            self._fp.write(plain_line + "\n")
            self._fp.flush()

            if self._use_color:
                svc_color = SERVICE_COLORS.get(service, CYAN)
                msg_color = RED if is_error else (YELLOW if is_warn else "")
                msg_end = RESET if msg_color else ""
                console_line = f"{DIM}{now}{RESET} | {BOLD}{svc_color}{tag}{RESET} | {msg_color}{clean}{msg_end}"
            else:
                console_line = plain_line

            try:
                sys.stdout.write(console_line + "\n")
                sys.stdout.flush()
            except UnicodeEncodeError:
                sys.stdout.write(console_line.encode("ascii", errors="replace").decode("ascii") + "\n")
                sys.stdout.flush()

    def close(self) -> None:
        with self._lock:
            self._fp.flush()
            self._fp.close()


class ServiceSupervisor:
    def __init__(self, root: Path, py_exe: Path, logger: RollingLogger, open_browser: bool = True) -> None:
        self.root = root
        self.py_exe = py_exe
        self.logger = logger
        self.open_browser = open_browser
        self.ai_dir = root / "aiml_capstone-ai_v4"
        self.be_dir = root / "aiml_capstone-backend_v4"
        self.fe_dir = root / "aiml_capstone-frontend_v4"
        self.data_dir = root / "02_processed_data"
        self.processes: list[tuple[str, subprocess.Popen[str]]] = []
        self.reader_threads: list[threading.Thread] = []
        self._stop_event = threading.Event()
        self._shutdown_lock = threading.Lock()
        self._shutting_down = False
        self.started_at = datetime.now()

    def build_env(self) -> dict[str, str]:
        env = os.environ.copy()
        py_home = str(self.py_exe.parent)
        extra_paths = [
            py_home,
            os.path.join(py_home, "Library", "mingw-w64", "bin"),
            os.path.join(py_home, "Library", "usr", "bin"),
            os.path.join(py_home, "Library", "bin"),
            os.path.join(py_home, "Scripts"),
        ]
        env["PATH"] = os.pathsep.join(extra_paths + [env.get("PATH", "")])
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        env["FORCE_COLOR"] = "0"
        env["NO_COLOR"] = "1"
        return env

    def log_preflight(self) -> None:
        self.logger.log("SUPERVISOR", "=" * 88)
        self.logger.log("SUPERVISOR", "TariffFlow AI v4 - Unified Local Stack & Live Inter-Server Wiretrace")
        self.logger.log("SUPERVISOR", f"Session Start : {self.started_at.strftime('%Y-%m-%d %H:%M:%S')}")
        self.logger.log("SUPERVISOR", f"Workspace     : {self.root}")
        self.logger.log("SUPERVISOR", f"Python EXE    : {self.py_exe}")
        self.logger.log("SUPERVISOR", f"Rolling Log   : {self.logger.log_path}")
        self.logger.log("SUPERVISOR", "=" * 88)

        # Verify all 3 child service repositories are present under the orchestrator root
        missing_repos = [
            f"{label} ({d.name})"
            for label, d in (("AI-API", self.ai_dir), ("BACKEND", self.be_dir), ("FRONTEND", self.fe_dir))
            if not d.exists()
        ]
        if missing_repos:
            raise RuntimeError(
                f"Missing child repository directories: {', '.join(missing_repos)}. "
                "Clone all 3 v4 service repos into the TariffFlow AI orchestrator root first."
            )

        # Ensure root & per-repo .env files exist from .env.example if missing
        for label, d in (
            ("ORCHESTRATOR", self.root),
            ("AI-API", self.ai_dir),
            ("BACKEND", self.be_dir),
            ("FRONTEND", self.fe_dir),
        ):
            env_file = d / ".env"
            example_file = d / ".env.example"
            if not env_file.exists() and example_file.exists():
                shutil.copyfile(example_file, env_file)
                self.logger.log(
                    "SETUP",
                    f"[{label}] Created missing .env from .env.example — fill in your keys before use.",
                    level="WARN",
                )
            parsed = mask_env_dict(parse_env_file(env_file))
            self.logger.log("SETUP", f"[{label} .env] {json.dumps(parsed, ensure_ascii=False)}")

        # Inspect ChromaDB v0.80 metadata & match embedding dimension
        db_sqlite = self.data_dir / "chroma_db_m3_8_v0.80" / "chroma.sqlite3"
        root_env = parse_env_file(self.root / ".env")
        ai_env = {**root_env, **parse_env_file(self.ai_dir / ".env")}
        gemini_key = (ai_env.get("GEMINI_API_KEY") or "").strip()
        if not gemini_key or gemini_key.startswith(("your-", "your_", "put-")):
            self.logger.log(
                "SETUP",
                "[WARN] GEMINI_API_KEY in aiml_capstone-ai_v4/.env is still a placeholder; Gemini calls will use offline fallback until configured.",
                level="WARN",
            )
        embed_model = ai_env.get("EMBEDDING_MODEL_NAME", "BAAI/bge-m3")
        expected_cols = {
            ai_env.get("COLL_DOCUMENT_CHUNKS", "itc_document_chunks"),
            ai_env.get("COLL_GRIS", "itc_gris"),
            ai_env.get("COLL_RULINGS", "itc_rulings"),
        }
        if db_sqlite.exists():
            try:
                conn = sqlite3.connect(str(db_sqlite))
                cols = conn.execute("SELECT name, dimension FROM collections").fetchall()
                cnt = conn.execute("SELECT count(*) FROM embeddings").fetchone()[0]
                conn.close()
                self.logger.log(
                    "SETUP",
                    f"[CHROMADB SQLite] path=02_processed_data\\chroma_db_m3_8_v0.80 collections={cols} total_vectors={cnt}",
                )
                found_names = {c[0] for c in cols}
                missing_cols = sorted(expected_cols - found_names)
                if missing_cols:
                    self.logger.log(
                        "SETUP",
                        f"[WARN] Missing expected v0.80 collections: {missing_cols}",
                        level="WARN",
                    )
                for col_name, dim in cols:
                    if dim == 1024 and "bge-m3" in embed_model.lower():
                        self.logger.log(
                            "SETUP",
                            f"[OK] Collection '{col_name}' ({dim}-dim) matches EMBEDDING_MODEL_NAME='{embed_model}'",
                        )
                    elif dim == 384 and ("bge-m3" in embed_model.lower() or "large" in embed_model.lower()):
                        self.logger.log(
                            "SETUP",
                            f"[WARN] Collection '{col_name}' is {dim}-dim but EMBEDDING_MODEL_NAME='{embed_model}' (1024-dim)!",
                            level="WARN",
                        )
            except Exception as exc:
                self.logger.log("SETUP", f"[WARN] Could not inspect chroma.sqlite3: {exc}", level="WARN")
        else:
            self.logger.log("SETUP", f"[ERROR] Missing ChromaDB v0.80 SQLite at {db_sqlite}", level="ERROR")

        # Verify v0.80 / V1.7 runtime packages (avoiding torch import)
        import importlib.util as _imp_util
        pkg_status = {
            pkg: bool(_imp_util.find_spec(pkg))
            for pkg in ("onnxruntime", "tokenizers", "google.genai", "pypdf", "PIL", "ddgs")
        }
        self.logger.log("SETUP", f"[PACKAGES] {pkg_status}")
        missing_pkgs = [k for k, v in pkg_status.items() if not v]
        if missing_pkgs:
            self.logger.log("SETUP", f"[WARN] Missing optional/runtime packages: {missing_pkgs}", level="WARN")

    def ensure_node_deps(self, env: dict[str, str]) -> None:
        checks = [
            ("BACKEND", self.be_dir, self.be_dir / "node_modules" / "google-auth-library"),
            ("FRONTEND", self.fe_dir, self.fe_dir / "node_modules" / "@react-oauth" / "google"),
        ]
        npm_cmd = shutil.which("npm.cmd") or shutil.which("npm") or "npm"
        for label, project_dir, marker in checks:
            if (project_dir / "node_modules").exists() and marker.exists():
                self.logger.log("SETUP", f"[{label}] npm packages verified ({marker.name} present)")
                continue
            self.logger.log("SETUP", f"[{label}] Missing updated dependencies; running `npm install`...")
            proc = subprocess.Popen(
                [npm_cmd, "install"],
                cwd=str(project_dir),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            assert proc.stdout is not None
            for line in proc.stdout:
                self.logger.log("SETUP", f"[{label} npm] {line}")
            code = proc.wait()
            if code != 0:
                raise RuntimeError(f"{label} npm install failed with exit code {code}")
            self.logger.log("SETUP", f"[{label}] npm install complete")

    def cleanup_ports(self) -> None:
        ports = (8000, 8001, 4000, 5173)
        ps_cmd = (
            "Get-NetTCPConnection -LocalPort 8000,8001,4000,5173 -State Listen -ErrorAction SilentlyContinue "
            "| Select-Object LocalPort, OwningProcess -Unique | ConvertTo-Json -Compress"
        )
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        raw = res.stdout.strip()
        if not raw:
            self.logger.log("SETUP", f"Ports {ports} are clean (no stale listeners)")
            return

        try:
            items = json.loads(raw)
            if isinstance(items, dict):
                items = [items]
        except Exception:
            items = []

        killed: set[int] = set()
        for entry in items:
            pid = int(entry.get("OwningProcess", 0))
            port = entry.get("LocalPort")
            if pid and pid != os.getpid() and pid not in killed:
                killed.add(pid)
                self.logger.log("SETUP", f"Stopping stale listener on port {port} (PID {pid})")
                subprocess.run(
                    ["taskkill", "/PID", str(pid), "/T", "/F"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
        time.sleep(0.6)

    def _stream_output(self, service: str, pipe) -> None:
        try:
            for line in iter(pipe.readline, ""):
                self.logger.log(service, line)
        except Exception as exc:
            if not self._stop_event.is_set():
                self.logger.log("SUPERVISOR", f"[{service}] Stream reader error: {exc}", level="WARN")
        finally:
            try:
                pipe.close()
            except Exception:
                pass

    def spawn_service(self, service: str, cmd: list[str], cwd: Path, env: dict[str, str]) -> subprocess.Popen[str]:
        self.logger.log("SUPERVISOR", f"Starting [{service}] cwd={cwd} cmd={' '.join(cmd)}")
        flags = subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
        proc = subprocess.Popen(
            cmd,
            cwd=str(cwd),
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            creationflags=flags,
        )
        assert proc.stdout is not None
        self.processes.append((service, proc))
        t = threading.Thread(target=self._stream_output, args=(service, proc.stdout), daemon=True)
        t.start()
        self.reader_threads.append(t)
        return proc

    def wait_for_health(self, service: str, url: str, proc: subprocess.Popen[str], timeout_sec: float = 45.0) -> bool:
        t0 = time.perf_counter()
        deadline = t0 + timeout_sec
        self.logger.log("SUPERVISOR", f"Health check [{service}] -> {url} (timeout={int(timeout_sec)}s)")
        while time.perf_counter() < deadline and not self._stop_event.is_set():
            if proc.poll() is not None:
                self.logger.log(
                    "SUPERVISOR",
                    f"[{service}] Process exited prematurely with code {proc.returncode} during startup!",
                    level="ERROR",
                )
                return False
            try:
                with urllib.request.urlopen(url, timeout=2.0) as resp:
                    if 200 <= resp.status < 400:
                        elapsed = time.perf_counter() - t0
                        self.logger.log(
                            "SUPERVISOR",
                            f"[{service}] READY -> HTTP {resp.status} at {url} ({elapsed:.2f}s)",
                        )
                        return True
            except (urllib.error.URLError, TimeoutError, OSError):
                time.sleep(0.5)
        self.logger.log("SUPERVISOR", f"[{service}] Timed out waiting for {url}", level="WARN")
        return False

    def shutdown(self, reason: str = "Shutdown requested") -> None:
        with self._shutdown_lock:
            if self._shutting_down:
                return
            self._shutting_down = True
        self._stop_event.set()

        self.logger.log("SUPERVISOR", "=" * 88)
        self.logger.log("SUPERVISOR", f"Stopping all services ({reason})...")
        for service, proc in reversed(self.processes):
            if proc.poll() is None:
                self.logger.log("SUPERVISOR", f"Terminating [{service}] (PID {proc.pid})...")
                if os.name == "nt":
                    subprocess.run(
                        ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                else:
                    proc.terminate()
            else:
                self.logger.log("SUPERVISOR", f"[{service}] already exited with code {proc.returncode}")

        for t in self.reader_threads:
            t.join(timeout=1.5)

        duration = (datetime.now() - self.started_at).total_seconds()
        self.logger.log("SUPERVISOR", "-" * 88)
        self.logger.log(
            "SUPERVISOR",
            f"Session Finished | Duration={duration:.1f}s | Lines={self.logger.total_lines} "
            f"| Warnings={self.logger.warn_lines} | Errors={self.logger.error_lines}",
        )
        self.logger.log("SUPERVISOR", f"Full log saved to: {self.logger.log_path}")
        self.logger.log("SUPERVISOR", "=" * 88)
        self.logger.close()

    def run(self) -> int:
        env = self.build_env()
        npm_cmd = shutil.which("npm.cmd") or shutil.which("npm") or "npm"

        self.log_preflight()
        self.ensure_node_deps(env)
        self.cleanup_ports()

        # 1. ChromaDB (port 8000) -> v0.80 3-collection BGE-M3 store
        chroma_proc = self.spawn_service(
            "CHROMADB",
            [
                str(self.py_exe),
                "-u",
                "-c",
                "import sys; from chromadb.cli.cli import app; sys.argv = ['chroma', 'run', '--path', 'chroma_db_m3_8_v0.80', '--host', '127.0.0.1', '--port', '8000']; app()",
            ],
            self.data_dir,
            env,
        )
        chroma_ready = self.wait_for_health("CHROMADB", "http://127.0.0.1:8000/api/v2/heartbeat", chroma_proc, timeout_sec=45)

        # 2. AI RAG API (port 8001)
        ai_proc = self.spawn_service(
            "AI-API",
            [str(self.py_exe), "-u", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"],
            self.ai_dir,
            env,
        )
        ai_ready = self.wait_for_health("AI-API", "http://127.0.0.1:8001/api/v1/health", ai_proc, timeout_sec=45)

        # 3. Express Backend (port 4000)
        be_proc = self.spawn_service("BACKEND", [npm_cmd, "run", "dev"], self.be_dir, env)
        be_ready = self.wait_for_health("BACKEND", "http://127.0.0.1:4000/health", be_proc, timeout_sec=45)

        # 4. Vite Frontend (port 5173)
        fe_proc = self.spawn_service("FRONTEND", [npm_cmd, "run", "dev", "--", "--host"], self.fe_dir, env)
        fe_ready = self.wait_for_health("FRONTEND", "http://127.0.0.1:5173", fe_proc, timeout_sec=45)

        all_ready = chroma_ready and ai_ready and be_ready and fe_ready
        self.logger.log("SUPERVISOR", "=" * 88)
        if all_ready:
            self.logger.log("SUPERVISOR", "ALL SERVICES LIVE — ROLLING TRACE STREAM ACTIVE")
        else:
            failed = [name for name, ok in (("CHROMADB", chroma_ready), ("AI-API", ai_ready), ("BACKEND", be_ready), ("FRONTEND", fe_ready)) if not ok]
            self.logger.log("SUPERVISOR", f"DEGRADED STARTUP — Services not ready: {', '.join(failed)}", level="ERROR")
        self.logger.log("SUPERVISOR", "  UI Frontend : http://localhost:5173  (aiml_capstone-frontend_v4, proxying /api -> http://127.0.0.1:4000)")
        self.logger.log("SUPERVISOR", "  Backend API : http://localhost:4000/health  (aiml_capstone-backend_v4)")
        self.logger.log("SUPERVISOR", "  AI RAG API  : http://localhost:8001/api/v1/health  (aiml_capstone-ai_v4)")
        self.logger.log("SUPERVISOR", "  ChromaDB    : http://127.0.0.1:8000/api/v2/heartbeat  (02_processed_data\\chroma_db_m3_8_v0.80 - 3 collections, 2,515 vectors, BGE-M3 1024-dim)")
        self.logger.log("SUPERVISOR", "  Demo Login  : demo@example.com / Demo@123")
        self.logger.log("SUPERVISOR", f"  Live Log    : {self.logger.log_path}")
        self.logger.log("SUPERVISOR", "  Flow Trace  : [BROWSER] -> [FRONTEND:5173] -> [BACKEND:4000] -> [AI-API/AGENT:8001] -> [CHROMADB v0.80:8000] -> [GEMINI / TOOLS]")
        self.logger.log("SUPERVISOR", "  Press Ctrl+C in this window to stop all servers and save the final log footer.")
        self.logger.log("SUPERVISOR", "=" * 88)

        if self.open_browser and fe_ready:
            try:
                webbrowser.open("http://localhost:5173")
            except Exception:
                pass

        reported_exit: set[str] = set()
        while not self._stop_event.is_set():
            for service, proc in self.processes:
                code = proc.poll()
                if code is not None and service not in reported_exit:
                    reported_exit.add(service)
                    self.logger.log(
                        "SUPERVISOR",
                        f"Service [{service}] exited unexpectedly with code {code}",
                        level="ERROR" if code != 0 else "WARN",
                    )
            time.sleep(0.4)
        return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Run TariffFlow AI local stack with unified live logging.")
    parser.add_argument("--root", required=True, help="Workspace root directory")
    parser.add_argument("--log-file", required=True, help="Output log file path")
    parser.add_argument("--no-open", action="store_true", help="Do not auto-open browser window")
    args = parser.parse_args()

    use_color = enable_windows_ansi()
    logger = RollingLogger(Path(args.log_file), use_color=use_color)
    supervisor = ServiceSupervisor(
        root=Path(args.root).resolve(),
        py_exe=Path(sys.executable).resolve(),
        logger=logger,
        open_browser=not args.no_open,
    )

    def handle_signal(signum, _frame):
        sig_name = signal.Signals(signum).name if signum in signal.Signals._value2member_map_ else str(signum)
        supervisor.shutdown(reason=f"Received {sig_name}")

    signal.signal(signal.SIGINT, handle_signal)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, handle_signal)
    if hasattr(signal, "SIGBREAK"):
        signal.signal(signal.SIGBREAK, handle_signal)

    try:
        return supervisor.run()
    except KeyboardInterrupt:
        supervisor.shutdown(reason="KeyboardInterrupt (Ctrl+C)")
        return 0
    except Exception as exc:
        logger.log("SUPERVISOR", f"Fatal error: {exc}", level="ERROR")
        supervisor.shutdown(reason=f"Fatal error: {exc}")
        return 1
    finally:
        supervisor.shutdown(reason="Process exit")


if __name__ == "__main__":
    raise SystemExit(main())
