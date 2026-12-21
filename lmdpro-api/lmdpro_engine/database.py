"""Open-source relational database layer for LMDpro (SQLite built-in + PostgreSQL via DATABASE_URL).

Provides mcpservers.org-style schema introspection, course catalog storage,
audit logging for autonomous agentic runs, and safe read-only SQL querying.
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "lmdpro.db"

_FORBIDDEN_SQL = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|TRUNCATE|ATTACH|DETACH|VACUUM|REINDEX|PRAGMA)\b",
    re.IGNORECASE,
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class OpenSourceDatabase:
    """Connects to SQLite (default open-source embedded DB) or PostgreSQL when DATABASE_URL is set."""

    def __init__(self, db_path: Optional[str | Path] = None, database_url: Optional[str] = None):
        self.database_url = database_url if database_url is not None else os.getenv("DATABASE_URL", "")
        if self.database_url.startswith(("postgres://", "postgresql://")):
            self.backend = "postgresql"
            self.db_path = None
        else:
            self.backend = "sqlite"
            raw_path = db_path or (
                self.database_url.removeprefix("sqlite:///")
                if self.database_url.startswith("sqlite:///")
                else DEFAULT_DB_PATH
            )
            self.db_path = Path(raw_path)
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    def _connect_sqlite(self) -> sqlite3.Connection:
        assert self.db_path is not None
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _connect_pg(self):
        try:
            import psycopg  # type: ignore
            return psycopg.connect(self.database_url)
        except ImportError:
            try:
                import psycopg2  # type: ignore
                return psycopg2.connect(self.database_url)
            except ImportError as exc:
                raise RuntimeError(
                    "PostgreSQL DATABASE_URL set, but neither 'psycopg' nor 'psycopg2' is installed."
                ) from exc

    def init_schema(self) -> None:
        if self.backend == "postgresql":
            with self._connect_pg() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        CREATE TABLE IF NOT EXISTS courses (
                            id INTEGER PRIMARY KEY,
                            name TEXT NOT NULL,
                            description TEXT,
                            website_url TEXT,
                            total_slides INTEGER DEFAULT 0,
                            total_time DOUBLE PRECISION DEFAULT 0,
                            is_published BOOLEAN DEFAULT TRUE,
                            tags_json TEXT DEFAULT '[]',
                            synced_at TEXT
                        );
                        CREATE TABLE IF NOT EXISTS skills (
                            name TEXT PRIMARY KEY,
                            description TEXT,
                            install_command TEXT,
                            updated_at TEXT
                        );
                        CREATE TABLE IF NOT EXISTS agent_runs (
                            id SERIAL PRIMARY KEY,
                            action TEXT NOT NULL,
                            provider TEXT,
                            status TEXT NOT NULL,
                            details_json TEXT DEFAULT '{}',
                            created_at TEXT
                        );
                        """
                    )
                conn.commit()
            return

        with self._connect_sqlite() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS courses (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT,
                    website_url TEXT,
                    total_slides INTEGER DEFAULT 0,
                    total_time REAL DEFAULT 0,
                    is_published INTEGER DEFAULT 1,
                    tags_json TEXT DEFAULT '[]',
                    synced_at TEXT
                );
                CREATE TABLE IF NOT EXISTS skills (
                    name TEXT PRIMARY KEY,
                    description TEXT,
                    install_command TEXT,
                    updated_at TEXT
                );
                CREATE TABLE IF NOT EXISTS agent_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    action TEXT NOT NULL,
                    provider TEXT,
                    status TEXT NOT NULL,
                    details_json TEXT DEFAULT '{}',
                    created_at TEXT
                );
                """
            )
            conn.commit()

    def upsert_courses(self, courses: List[Dict[str, Any]]) -> int:
        now = _utc_now()
        if self.backend == "postgresql":
            with self._connect_pg() as conn:
                with conn.cursor() as cur:
                    for c in courses:
                        cur.execute(
                            """
                            INSERT INTO courses (id, name, description, website_url, total_slides, total_time, is_published, tags_json, synced_at)
                            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                            ON CONFLICT (id) DO UPDATE SET
                                name=EXCLUDED.name, description=EXCLUDED.description,
                                website_url=EXCLUDED.website_url, total_slides=EXCLUDED.total_slides,
                                total_time=EXCLUDED.total_time, is_published=EXCLUDED.is_published,
                                tags_json=EXCLUDED.tags_json, synced_at=EXCLUDED.synced_at
                            """,
                            (
                                int(c["id"]),
                                str(c.get("name", "")),
                                str(c.get("description") or ""),
                                str(c.get("website_url") or ""),
                                int(c.get("total_slides") or 0),
                                float(c.get("total_time") or 0.0),
                                bool(c.get("is_published", True)),
                                json.dumps(c.get("tag_ids") or []),
                                now,
                            ),
                        )
                conn.commit()
            return len(courses)

        with self._connect_sqlite() as conn:
            for c in courses:
                conn.execute(
                    """
                    INSERT INTO courses (id, name, description, website_url, total_slides, total_time, is_published, tags_json, synced_at)
                    VALUES (?,?,?,?,?,?,?,?,?)
                    ON CONFLICT(id) DO UPDATE SET
                        name=excluded.name, description=excluded.description,
                        website_url=excluded.website_url, total_slides=excluded.total_slides,
                        total_time=excluded.total_time, is_published=excluded.is_published,
                        tags_json=excluded.tags_json, synced_at=excluded.synced_at
                    """,
                    (
                        int(c["id"]),
                        str(c.get("name", "")),
                        str(c.get("description") or ""),
                        str(c.get("website_url") or ""),
                        int(c.get("total_slides") or 0),
                        float(c.get("total_time") or 0.0),
                        1 if c.get("is_published", True) else 0,
                        json.dumps(c.get("tag_ids") or []),
                        now,
                    ),
                )
            conn.commit()
        return len(courses)

    def upsert_skills(self, skills: List[Dict[str, Any]]) -> int:
        now = _utc_now()
        if self.backend == "postgresql":
            with self._connect_pg() as conn:
                with conn.cursor() as cur:
                    for s in skills:
                        cur.execute(
                            """
                            INSERT INTO skills (name, description, install_command, updated_at)
                            VALUES (%s,%s,%s,%s)
                            ON CONFLICT (name) DO UPDATE SET
                                description=EXCLUDED.description,
                                install_command=EXCLUDED.install_command,
                                updated_at=EXCLUDED.updated_at
                            """,
                            (s["name"], s.get("description", ""), s.get("install_hint", ""), now),
                        )
                conn.commit()
            return len(skills)

        with self._connect_sqlite() as conn:
            for s in skills:
                conn.execute(
                    """
                    INSERT INTO skills (name, description, install_command, updated_at)
                    VALUES (?,?,?,?)
                    ON CONFLICT(name) DO UPDATE SET
                        description=excluded.description,
                        install_command=excluded.install_command,
                        updated_at=excluded.updated_at
                    """,
                    (s["name"], s.get("description", ""), s.get("install_hint", ""), now),
                )
            conn.commit()
        return len(skills)

    def log_agent_run(self, action: str, provider: str, status: str, details: Optional[Dict[str, Any]] = None) -> None:
        now = _utc_now()
        payload = json.dumps(details or {}, ensure_ascii=False)
        if self.backend == "postgresql":
            with self._connect_pg() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "INSERT INTO agent_runs (action, provider, status, details_json, created_at) VALUES (%s,%s,%s,%s,%s)",
                        (action, provider, status, payload, now),
                    )
                conn.commit()
            return
        with self._connect_sqlite() as conn:
            conn.execute(
                "INSERT INTO agent_runs (action, provider, status, details_json, created_at) VALUES (?,?,?,?,?)",
                (action, provider, status, payload, now),
            )
            conn.commit()

    def list_courses(self, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        if self.backend == "postgresql":
            with self._connect_pg() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT id, name, description, website_url, total_slides, total_time, is_published, tags_json, synced_at FROM courses ORDER BY id LIMIT %s OFFSET %s",
                        (limit, offset),
                    )
                    cols = [d[0] for d in cur.description]
                    return [dict(zip(cols, row)) for row in cur.fetchall()]
        with self._connect_sqlite() as conn:
            rows = conn.execute(
                "SELECT id, name, description, website_url, total_slides, total_time, is_published, tags_json, synced_at FROM courses ORDER BY id LIMIT ? OFFSET ?",
                (limit, offset),
            ).fetchall()
            return [dict(r) for r in rows]

    def search_courses(self, query: str, limit: int = 25) -> List[Dict[str, Any]]:
        pattern = f"%{query.strip()}%"
        if self.backend == "postgresql":
            with self._connect_pg() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT id, name, description, website_url, total_slides, total_time FROM courses WHERE name ILIKE %s OR description ILIKE %s ORDER BY total_slides DESC LIMIT %s",
                        (pattern, pattern, limit),
                    )
                    cols = [d[0] for d in cur.description]
                    return [dict(zip(cols, row)) for row in cur.fetchall()]
        with self._connect_sqlite() as conn:
            rows = conn.execute(
                "SELECT id, name, description, website_url, total_slides, total_time FROM courses WHERE name LIKE ? OR description LIKE ? ORDER BY total_slides DESC LIMIT ?",
                (pattern, pattern, limit),
            ).fetchall()
            return [dict(r) for r in rows]

    def list_tables(self) -> List[str]:
        if self.backend == "postgresql":
            with self._connect_pg() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename")
                    return [r[0] for r in cur.fetchall()]
        with self._connect_sqlite() as conn:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()
            return [r[0] for r in rows]

    def read_only_query(self, sql: str, limit: int = 50) -> Dict[str, Any]:
        """Execute a strictly read-only SELECT query (mcpservers.org DB server safety pattern)."""
        cleaned = sql.strip().rstrip(";")
        if not cleaned.lower().startswith(("select", "with")):
            raise ValueError("Only read-only SELECT/WITH queries are allowed.")
        if ";" in cleaned or _FORBIDDEN_SQL.search(cleaned):
            raise ValueError("Query rejected by read-only safety policy.")

        if self.backend == "postgresql":
            with self._connect_pg() as conn:
                with conn.cursor() as cur:
                    cur.execute(cleaned)
                    cols = [d[0] for d in cur.description]
                    rows = [dict(zip(cols, r)) for r in cur.fetchmany(limit)]
            return {"backend": self.backend, "row_count": len(rows), "rows": rows}

        with self._connect_sqlite() as conn:
            cur = conn.execute(cleaned)
            rows = [dict(r) for r in cur.fetchmany(limit)]
        return {"backend": self.backend, "row_count": len(rows), "rows": rows}

    def stats(self) -> Dict[str, Any]:
        if self.backend == "postgresql":
            with self._connect_pg() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT COUNT(*), COALESCE(SUM(total_slides),0), COALESCE(SUM(total_time),0) FROM courses")
                    c_cnt, s_cnt, hrs = cur.fetchone()
                    cur.execute("SELECT COUNT(*) FROM skills")
                    sk_cnt = cur.fetchone()[0]
                    cur.execute("SELECT COUNT(*) FROM agent_runs")
                    ar_cnt = cur.fetchone()[0]
        else:
            with self._connect_sqlite() as conn:
                c_cnt, s_cnt, hrs = conn.execute(
                    "SELECT COUNT(*), COALESCE(SUM(total_slides),0), COALESCE(SUM(total_time),0) FROM courses"
                ).fetchone()
                sk_cnt = conn.execute("SELECT COUNT(*) FROM skills").fetchone()[0]
                ar_cnt = conn.execute("SELECT COUNT(*) FROM agent_runs").fetchone()[0]
        return {
            "backend": self.backend,
            "location": str(self.db_path) if self.db_path else "postgresql (DATABASE_URL)",
            "tables": self.list_tables(),
            "courses_count": int(c_cnt),
            "total_slides_indexed": int(s_cnt),
            "total_study_hours": round(float(hrs), 2),
            "skills_count": int(sk_cnt),
            "agent_runs_count": int(ar_cnt),
        }
