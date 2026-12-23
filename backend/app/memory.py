import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path("chat_memory.db")


def _conn():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with _conn() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS sessions (
            session_id TEXT PRIMARY KEY,
            created_at TEXT NOT NULL,
            summary TEXT
        );
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (session_id) REFERENCES sessions(session_id)
        );
        """)


def ensure_session(session_id: str) -> None:
    init_db()
    now = datetime.now(timezone.utc).isoformat()
    with _conn() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO sessions (session_id, created_at) VALUES (?, ?)",
            (session_id, now),
        )


def append_message(session_id: str, role: str, content: str) -> None:
    ensure_session(session_id)
    now = datetime.now(timezone.utc).isoformat()
    with _conn() as conn:
        conn.execute(
            "INSERT INTO messages (session_id, role, content, created_at) VALUES (?, ?, ?, ?)",
            (session_id, role, content, now),
        )


def get_messages(session_id: str, limit: int | None = None) -> list[dict]:
    init_db()
    with _conn() as conn:
        if limit:
            rows = conn.execute(
                "SELECT role, content FROM messages WHERE session_id = ? "
                "ORDER BY id DESC LIMIT ?",
                (session_id, limit),
            ).fetchall()
            rows = list(reversed(rows))
        else:
            rows = conn.execute(
                "SELECT role, content FROM messages WHERE session_id = ? ORDER BY id",
                (session_id,),
            ).fetchall()
        return [{"role": r["role"], "content": r["content"]} for r in rows]


def get_summary(session_id: str) -> str | None:
    init_db()
    with _conn() as conn:
        row = conn.execute(
            "SELECT summary FROM sessions WHERE session_id = ?", (session_id,)
        ).fetchone()
        return row["summary"] if row else None


def set_summary(session_id: str, summary: str) -> None:
    ensure_session(session_id)
    with _conn() as conn:
        conn.execute(
            "UPDATE sessions SET summary = ? WHERE session_id = ?",
            (summary, session_id),
        )


def build_history(session_id: str, window: int = 8, query: str | None = None, use_retrieval: bool = False) -> list[dict]:
    """История для LLM: summary + последние window + (опц.) top-M из истории по семантике."""
    msgs = get_messages(session_id)
    summary = get_summary(session_id)
    result: list[dict] = []
    if summary:
        result.append({"role": "system", "content": f"Краткое содержание прошлого диалога:\n{summary}"})
    if use_retrieval and query:
        try:
            from app.rag.history_store import search_history
            hits = search_history(session_id, query, top_k=3)
            if hits:
                text = "\n".join(f"{h['role']}: {h['text']}" for h in hits)
                result.append({"role": "system", "content": f"Релевантные фрагменты прошлого диалога:\n{text}"})
        except Exception:
            pass
    result.extend(msgs[-window:])
    return result


async def maybe_summarize(session_id: str, llm_call, threshold: int = 16, keep: int = 8) -> None:
    """Если сообщений больше threshold — сжимает старые в summary через LLM."""
    msgs = get_messages(session_id)
    if len(msgs) <= threshold:
        return
    old = msgs[:-keep]
    text = "\n".join(f"{m['role']}: {m['content']}" for m in old)
    summary = await llm_call(
        "Сожми диалог ниже в 3–5 предложениях, сохрани факты и решения:\n\n" + text
    )
    if summary:
        set_summary(session_id, summary)