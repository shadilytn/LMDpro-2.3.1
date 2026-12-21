-- LMDpro Open-Source Database Schema (SQLite / PostgreSQL compatible)

CREATE TABLE agent_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    action TEXT NOT NULL,
                    provider TEXT,
                    status TEXT NOT NULL,
                    details_json TEXT DEFAULT '{}',
                    created_at TEXT
                );

CREATE TABLE blog_posts (
            id INTEGER PRIMARY KEY,
            url TEXT UNIQUE NOT NULL,
            title TEXT NOT NULL,
            meta_description TEXT,
            meta_keywords TEXT,
            synced_at TEXT
        );

CREATE TABLE courses (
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

CREATE TABLE lms_sources (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                url TEXT,
                license TEXT,
                category TEXT,
                standards_json TEXT,
                strengths TEXT,
                crawled_title TEXT,
                crawled_excerpt TEXT,
                bloom_json TEXT,
                last_researched_at TEXT
            );

CREATE TABLE notebooks (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                sources_json TEXT NOT NULL,
                studio_json TEXT NOT NULL,
                created_at TEXT
            );

CREATE TABLE researched_paths (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                major TEXT,
                source_ids_json TEXT,
                package_json TEXT,
                created_at TEXT
            );

CREATE TABLE skills (
                    name TEXT PRIMARY KEY,
                    description TEXT,
                    install_command TEXT,
                    updated_at TEXT
                );

CREATE TABLE system_capabilities (
            key TEXT PRIMARY KEY,
            category TEXT NOT NULL,
            summary TEXT NOT NULL,
            details_json TEXT DEFAULT '{}',
            updated_at TEXT
        );
