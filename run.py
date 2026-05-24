"""
EcoVision single-command launcher.
Starts Flask backend, waits for it to be ready, then starts Streamlit frontend.
Handles Ctrl+C by shutting down both servers cleanly.

Usage:
    python run.py
"""
import subprocess
import sys
import time
import signal
import urllib.request
from pathlib import Path

ROOT       = Path(__file__).parent
HEALTH_URL = "http://localhost:5000/api/health"
MAX_WAIT   = 30   # seconds to poll for Flask readiness

_flask_proc     = None
_streamlit_proc = None


# ── Helpers ───────────────────────────────────────────────────────────────────

def _terminate(proc):
    """Terminate a subprocess, escalating to kill if it doesn't stop in 5 s."""
    if proc and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def _shutdown(sig=None, frame=None):
    print("\n\nShutting down EcoVision...", flush=True)
    _terminate(_streamlit_proc)
    _terminate(_flask_proc)
    print("Both servers stopped. Goodbye!")
    sys.exit(0)


def _flask_ready() -> bool:
    try:
        with urllib.request.urlopen(HEALTH_URL, timeout=1) as resp:
            return resp.status == 200
    except Exception:
        return False


# ── Signal handlers ───────────────────────────────────────────────────────────

signal.signal(signal.SIGINT, _shutdown)
if hasattr(signal, "SIGTERM"):
    signal.signal(signal.SIGTERM, _shutdown)


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    global _flask_proc, _streamlit_proc

    # On Windows, give child processes their own process group so that our
    # signal handler (not the OS) controls shutdown order.
    _popen_kwargs = {}
    if sys.platform == "win32":
        _popen_kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP

    # ── 1. Start Flask ────────────────────────────────────────────────────────
    print("Starting Flask backend...", flush=True)
    _flask_proc = subprocess.Popen(
        [sys.executable, "-u", "app.py"],
        cwd=str(ROOT / "backend"),
        **_popen_kwargs,
    )

    # ── 2. Wait until Flask health check passes ───────────────────────────────
    print(f"Waiting for Flask (up to {MAX_WAIT}s)", end="", flush=True)
    for elapsed in range(1, MAX_WAIT + 1):
        time.sleep(1)
        if _flask_proc.poll() is not None:
            print(f"\n[ERROR] Flask exited unexpectedly (exit code {_flask_proc.returncode})")
            sys.exit(1)
        if _flask_ready():
            print(f"  ready in {elapsed}s!", flush=True)
            break
        print(".", end="", flush=True)
    else:
        print(f"\n[ERROR] Flask did not respond within {MAX_WAIT}s.")
        _terminate(_flask_proc)
        sys.exit(1)

    # ── 3. Start Streamlit ────────────────────────────────────────────────────
    print("Starting Streamlit frontend...", flush=True)
    _streamlit_proc = subprocess.Popen(
        [
            sys.executable, "-m", "streamlit", "run", "app.py",
            "--server.port",              "8501",
            "--browser.gatherUsageStats", "false",
        ],
        cwd=str(ROOT / "frontend"),
        **_popen_kwargs,
    )

    # Let Streamlit print its own startup banner before we print ours
    time.sleep(2)

    sep = "=" * 54
    print(
        f"\n{sep}\n"
        f"  EcoVision is running!\n"
        f"  Flask     ->  http://localhost:5000\n"
        f"  Streamlit ->  http://localhost:8501\n"
        f"{sep}\n"
        f"  Open http://localhost:8501 in your browser.\n"
        f"  Press Ctrl+C to stop both servers.\n"
        f"{sep}",
        flush=True,
    )

    # ── 4. Monitor — restart neither; just report and exit on crash ───────────
    while True:
        time.sleep(1)
        if _flask_proc.poll() is not None:
            print(
                f"\n[ERROR] Flask server crashed "
                f"(exit code {_flask_proc.returncode}).",
                flush=True,
            )
            _terminate(_streamlit_proc)
            sys.exit(1)
        if _streamlit_proc.poll() is not None:
            print(
                f"\n[ERROR] Streamlit server crashed "
                f"(exit code {_streamlit_proc.returncode}).",
                flush=True,
            )
            _terminate(_flask_proc)
            sys.exit(1)


if __name__ == "__main__":
    main()
