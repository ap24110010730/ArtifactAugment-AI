"""Small SQLite metadata store for sources, variations and processing jobs."""
import sqlite3
from pathlib import Path


def connect(database: str | Path) -> sqlite3.Connection:
    connection = sqlite3.connect(str(database), timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize(database: str | Path) -> None:
    Path(database).parent.mkdir(parents=True, exist_ok=True)
    with connect(database) as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS images (
            id TEXT PRIMARY KEY,
            filename TEXT NOT NULL,
            source_filename TEXT NOT NULL DEFAULT '',
            relative_path TEXT NOT NULL,
            kind TEXT NOT NULL CHECK(kind IN ('original', 'augmented')),
            original_id TEXT REFERENCES images(id),
            category TEXT NOT NULL,
            transformation TEXT NOT NULL DEFAULT 'original',
            parameters_json TEXT NOT NULL DEFAULT '{}',
            width INTEGER NOT NULL,
            height INTEGER NOT NULL,
            size_bytes INTEGER NOT NULL,
            sha256 TEXT NOT NULL,
            seed INTEGER,
            quality_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS images_kind_idx ON images(kind);
        CREATE INDEX IF NOT EXISTS images_original_idx ON images(original_id);
        CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY,
            status TEXT NOT NULL,
            current_stage TEXT NOT NULL,
            completed INTEGER NOT NULL DEFAULT 0,
            total INTEGER NOT NULL,
            started_at TEXT NOT NULL,
            finished_at TEXT,
            duration_seconds REAL,
            logs_json TEXT NOT NULL DEFAULT '[]',
            result_json TEXT NOT NULL DEFAULT '{}',
            config_json TEXT NOT NULL DEFAULT '{}',
            stages_json TEXT NOT NULL DEFAULT '{}'
        );
        """)
        columns = {row["name"] for row in db.execute("PRAGMA table_info(images)").fetchall()}
        if "source_filename" not in columns:
            db.execute("ALTER TABLE images ADD COLUMN source_filename TEXT NOT NULL DEFAULT ''")
        job_columns = {row["name"] for row in db.execute("PRAGMA table_info(jobs)").fetchall()}
        if "stages_json" not in job_columns:
            db.execute("ALTER TABLE jobs ADD COLUMN stages_json TEXT NOT NULL DEFAULT '{}'")

