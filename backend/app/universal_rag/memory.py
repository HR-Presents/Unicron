import json
import sqlite3
import uuid

from contextlib import contextmanager
from datetime import datetime, timezone

from .engine import DATA

DATABASE = DATA / "conversations.sqlite3"


def now():
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def connect():
    db = sqlite3.connect(DATABASE, timeout=15)
    db.row_factory = sqlite3.Row

    try:
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA journal_mode = WAL")

        with db:
            yield db
    finally:
        db.close()


def initialize():
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT NOT NULL,
            role TEXT NOT NULL
                CHECK(role IN ('user', 'assistant')),
            content TEXT NOT NULL,
            metadata TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            FOREIGN KEY(conversation_id)
                REFERENCES conversations(id)
                ON DELETE CASCADE
        );

        CREATE INDEX IF NOT EXISTS idx_messages_conversation
        ON messages(conversation_id, id);
        """)


def create_conversation(title="New conversation"):
    identifier = str(uuid.uuid4())
    timestamp = now()

    with connect() as db:
        db.execute(
            "INSERT INTO conversations VALUES (?, ?, ?, ?)",
            (identifier, title, timestamp, timestamp),
        )

    return {
        "id": identifier,
        "title": title,
        "created_at": timestamp,
    }


def list_conversations():
    with connect() as db:
        rows = db.execute("""
            SELECT * FROM conversations
            ORDER BY updated_at DESC
        """).fetchall()

    return [dict(row) for row in rows]


def get_conversation(identifier):
    with connect() as db:
        row = db.execute(
            "SELECT * FROM conversations WHERE id = ?",
            (identifier,),
        ).fetchone()

    return dict(row) if row else None


def get_messages(identifier):
    with connect() as db:
        rows = db.execute("""
            SELECT * FROM messages
            WHERE conversation_id = ?
            ORDER BY id
        """, (identifier,)).fetchall()

    result = []

    for row in rows:
        message = dict(row)
        message["metadata"] = json.loads(
            message["metadata"]
        )
        result.append(message)

    return result


def save_exchange(identifier, question, result):
    timestamp = now()

    with connect() as db:
        db.executemany("""
            INSERT INTO messages (
                conversation_id, role, content,
                metadata, created_at
            ) VALUES (?, ?, ?, ?, ?)
        """, [
            (
                identifier,
                "user",
                question,
                json.dumps(
                    {"document_ids": result["document_ids"]}
                    if "document_ids" in result else {},
                    ensure_ascii=False,
                ),
                timestamp,
            ),
            (
                identifier,
                "assistant",
                result["answer"],
                json.dumps(result, ensure_ascii=False),
                timestamp,
            ),
        ])

        db.execute("""
            UPDATE conversations
            SET updated_at = ?,
                title = CASE
                    WHEN title = 'New conversation'
                    THEN ?
                    ELSE title
                END
            WHERE id = ?
        """, (
            timestamp,
            question[:80],
            identifier,
        ))


def delete_conversation(identifier):
    with connect() as db:
        cursor = db.execute(
            "DELETE FROM conversations WHERE id = ?",
            (identifier,),
        )

        return cursor.rowcount > 0


initialize()
