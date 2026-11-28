import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))
os.environ.setdefault("AGENTGUARD_DB", str(ROOT / "tests" / "_test_runtime.db"))
os.environ.setdefault("AGNTID_ENABLED", "false")

from app import db


def pytest_sessionstart(session):
    db.initialize()


def pytest_sessionfinish(session, exitstatus):
    path = Path(os.environ["AGENTGUARD_DB"])
    for suffix in ("", "-wal", "-shm"):
        candidate = Path(str(path) + suffix)
        if candidate.exists():
            candidate.unlink()
