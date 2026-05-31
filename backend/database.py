import sqlite3
import json
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).parent / "ecovision.db"


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_conn()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS scans (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp          TEXT    NOT NULL,
            mode               TEXT    NOT NULL,
            image_path         TEXT,
            results_json       TEXT,
            total_items        INTEGER DEFAULT 0,
            organic_count      INTEGER DEFAULT 0,
            recyclable_count   INTEGER DEFAULT 0,
            trash_count        INTEGER DEFAULT 0,
            overall_confidence REAL    DEFAULT 0.0
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS stats (
            id               INTEGER PRIMARY KEY CHECK (id = 1),
            total_scans      INTEGER DEFAULT 0,
            total_organic    INTEGER DEFAULT 0,
            total_recyclable INTEGER DEFAULT 0,
            total_trash      INTEGER DEFAULT 0,
            avg_accuracy     REAL    DEFAULT 0.0
        )
    """)

    # Ensure exactly one stats row always exists
    c.execute("INSERT OR IGNORE INTO stats (id) VALUES (1)")

    c.execute("""
        CREATE TABLE IF NOT EXISTS ewaste_analyses (
            id                   INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp            TEXT    NOT NULL,
            device_type          TEXT,
            city                 TEXT,
            disposal_label       TEXT,
            confidence           REAL    DEFAULT 0.0,
            toxicity_score       REAL    DEFAULT 0.0,
            estimated_resale_pkr INTEGER DEFAULT 0,
            carbon_saved_kg      INTEGER DEFAULT 0
        )
    """)

    conn.commit()
    conn.close()


def save_scan(
    mode: str,
    image_path: str,
    results: dict,
    total_items: int,
    organic_count: int,
    recyclable_count: int,
    trash_count: int,
    overall_confidence: float,
) -> int:
    conn = get_conn()
    c = conn.cursor()

    c.execute("""
        INSERT INTO scans
            (timestamp, mode, image_path, results_json,
             total_items, organic_count, recyclable_count, trash_count, overall_confidence)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        datetime.utcnow().isoformat(),
        mode,
        image_path,
        json.dumps(results),
        total_items,
        organic_count,
        recyclable_count,
        trash_count,
        overall_confidence,
    ))

    scan_id = c.lastrowid

    # Rolling average: new_avg = (old_avg * old_count + new_value) / new_count
    c.execute("""
        UPDATE stats SET
            total_scans      = total_scans + 1,
            total_organic    = total_organic    + ?,
            total_recyclable = total_recyclable + ?,
            total_trash      = total_trash      + ?,
            avg_accuracy     = (avg_accuracy * total_scans + ?) / (total_scans + 1)
        WHERE id = 1
    """, (organic_count, recyclable_count, trash_count, overall_confidence))

    conn.commit()
    conn.close()
    return scan_id


def get_history(
    page: int = 1,
    per_page: int = 20,
    mode: str = None,
) -> tuple[list[dict], int]:
    """
    Return (rows, total_count) for the requested page.
    mode=None means all modes; mode='single'|'dustbin' filters by that mode.
    """
    conn   = get_conn()
    c      = conn.cursor()
    offset = (page - 1) * per_page

    if mode:
        c.execute("SELECT COUNT(*) FROM scans WHERE mode = ?", (mode,))
        total = c.fetchone()[0]
        c.execute(
            "SELECT * FROM scans WHERE mode = ? ORDER BY id DESC LIMIT ? OFFSET ?",
            (mode, per_page, offset),
        )
    else:
        c.execute("SELECT COUNT(*) FROM scans")
        total = c.fetchone()[0]
        c.execute(
            "SELECT * FROM scans ORDER BY id DESC LIMIT ? OFFSET ?",
            (per_page, offset),
        )

    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows, total


def get_stats() -> dict:
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT * FROM stats WHERE id = 1")
    row = dict(c.fetchone())
    conn.close()
    return row


def save_ewaste_analysis(
    device_type: str,
    city: str,
    disposal_label: str,
    confidence: float,
    toxicity_score: float,
    estimated_resale_pkr: int,
    carbon_saved_kg: int,
) -> int:
    conn = get_conn()
    c = conn.cursor()
    c.execute("""
        INSERT INTO ewaste_analyses
            (timestamp, device_type, city, disposal_label,
             confidence, toxicity_score, estimated_resale_pkr, carbon_saved_kg)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        datetime.utcnow().isoformat(),
        device_type, city, disposal_label,
        confidence, toxicity_score, estimated_resale_pkr, carbon_saved_kg,
    ))
    row_id = c.lastrowid
    conn.commit()
    conn.close()
    return row_id


def get_ewaste_history(page: int = 1, per_page: int = 20) -> tuple[list[dict], int]:
    conn   = get_conn()
    c      = conn.cursor()
    offset = (page - 1) * per_page
    c.execute("SELECT COUNT(*) FROM ewaste_analyses")
    total = c.fetchone()[0]
    c.execute(
        "SELECT * FROM ewaste_analyses ORDER BY id DESC LIMIT ? OFFSET ?",
        (per_page, offset),
    )
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows, total


def get_ewaste_count() -> int:
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM ewaste_analyses")
    count = c.fetchone()[0]
    conn.close()
    return count
