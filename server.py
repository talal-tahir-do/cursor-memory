import sqlite3
import os
import argparse
import json
from mcp.server.fastmcp import FastMCP

DB_PATH = os.environ.get(
    "CURSOR_MEMORY_DB", os.path.expanduser("~/.cursor-memory/memory.db")
)

mcp = FastMCP("memory")


def get_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA journal_mode=WAL")
    return db


def log_analytics(db, tool: str, tokens: int):
    db.execute(
        "INSERT INTO analytics (tool, tokens) VALUES (?, ?)",
        (tool, tokens),
    )


def estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)


def init_db():
    db = get_db()
    db.executescript("""
        CREATE TABLE IF NOT EXISTS memories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT NOT NULL,
            category TEXT DEFAULT 'context',
            tags TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts USING fts5(
            content,
            tags,
            content=memories,
            content_rowid=id
        );

        CREATE TRIGGER IF NOT EXISTS memories_ai AFTER INSERT ON memories BEGIN
            INSERT INTO memories_fts(rowid, content, tags)
            VALUES (new.id, new.content, new.tags);
        END;

        CREATE TRIGGER IF NOT EXISTS memories_ad AFTER DELETE ON memories BEGIN
            INSERT INTO memories_fts(memories_fts, rowid, content, tags)
            VALUES('delete', old.id, old.content, old.tags);
        END;

        CREATE TRIGGER IF NOT EXISTS memories_au AFTER UPDATE ON memories BEGIN
            INSERT INTO memories_fts(memories_fts, rowid, content, tags)
            VALUES('delete', old.id, old.content, old.tags);
            INSERT INTO memories_fts(rowid, content, tags)
            VALUES (new.id, new.content, new.tags);
        END;

        CREATE TABLE IF NOT EXISTS analytics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tool TEXT NOT NULL,
            tokens INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    db.close()


@mcp.tool()
def remember(content: str, tags: str = "", category: str = "context") -> str:
    """Store a memory for later recall. Use this to save architectural decisions,
    bug fixes, user preferences, coding patterns, or any important context.

    Args:
        content: The memory content to store
        tags: Comma-separated tags for filtering (e.g. "uptime-robot,system-design")
        category: One of: decision, pattern, preference, context, bug_fix
    """
    db = get_db()
    cursor = db.execute(
        "INSERT INTO memories (content, category, tags) VALUES (?, ?, ?)",
        (content, category, tags),
    )
    log_analytics(db, "remember", estimate_tokens(content))
    db.commit()
    memory_id = cursor.lastrowid
    db.close()
    return f"Stored memory #{memory_id} [{category}]"


@mcp.tool()
def recall(query: str = "", tags: str = "", category: str = "", limit: int = 10) -> str:
    """Search stored memories by text, tags, or category.

    Args:
        query: Search text (full-text search across content and tags)
        tags: Filter by comma-separated tags
        category: Filter by category (decision, pattern, preference, context, bug_fix)
        limit: Max results to return (default 10)
    """
    db = get_db()

    if query:
        sql = """
            SELECT m.id, m.content, m.category, m.tags, m.created_at
            FROM memories_fts fts
            JOIN memories m ON m.id = fts.rowid
            WHERE memories_fts MATCH ?
        """
        params: list = [query]

        if category:
            sql += " AND m.category = ?"
            params.append(category)
        if tags:
            for tag in tags.split(","):
                sql += " AND m.tags LIKE ?"
                params.append(f"%{tag.strip()}%")

        sql += " ORDER BY rank LIMIT ?"
        params.append(limit)
    else:
        sql = "SELECT id, content, category, tags, created_at FROM memories WHERE 1=1"
        params = []

        if category:
            sql += " AND category = ?"
            params.append(category)
        if tags:
            for tag in tags.split(","):
                sql += " AND tags LIKE ?"
                params.append(f"%{tag.strip()}%")

        sql += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)

    rows = db.execute(sql, params).fetchall()

    if not rows:
        log_analytics(db, "recall", 0)
        db.commit()
        db.close()
        return "No memories found."

    total_tokens = sum(estimate_tokens(row["content"]) for row in rows)
    log_analytics(db, "recall", total_tokens)
    db.commit()
    db.close()

    results = []
    for row in rows:
        results.append(
            f"[#{row['id']}] ({row['category']}) {row['created_at']}\n"
            f"Tags: {row['tags'] or 'none'}\n"
            f"{row['content']}"
        )

    return f"Found {len(results)} memories:\n\n" + "\n\n---\n\n".join(results)


@mcp.tool()
def forget(id: int) -> str:
    """Delete a specific memory by its ID.

    Args:
        id: The memory ID to delete
    """
    db = get_db()
    cursor = db.execute("DELETE FROM memories WHERE id = ?", (id,))
    log_analytics(db, "forget", 0)
    db.commit()
    deleted = cursor.rowcount
    db.close()

    if deleted:
        return f"Deleted memory #{id}"
    return f"Memory #{id} not found"


@mcp.tool()
def list_memories(category: str = "", limit: int = 20) -> str:
    """List recent memories, optionally filtered by category.

    Args:
        category: Filter by category (decision, pattern, preference, context, bug_fix)
        limit: Max results to return (default 20)
    """
    db = get_db()

    if category:
        rows = db.execute(
            "SELECT id, content, category, tags, created_at FROM memories "
            "WHERE category = ? ORDER BY created_at DESC LIMIT ?",
            (category, limit),
        ).fetchall()
    else:
        rows = db.execute(
            "SELECT id, content, category, tags, created_at FROM memories "
            "ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()

    total_tokens = sum(estimate_tokens(row["content"]) for row in rows)
    log_analytics(db, "list_memories", total_tokens)
    db.commit()
    db.close()

    if not rows:
        return "No memories stored yet."

    results = []
    for row in rows:
        preview = row["content"][:120] + "..." if len(row["content"]) > 120 else row["content"]
        results.append(f"[#{row['id']}] ({row['category']}) {row['tags'] or 'no tags'} - {preview}")

    return f"{len(results)} memories:\n\n" + "\n".join(results)


def gather_stats() -> dict:
    """Collect all analytics data into a dictionary."""
    db = get_db()

    memory_count = db.execute("SELECT COUNT(*) as c FROM memories").fetchone()["c"]

    stored = db.execute(
        "SELECT COUNT(*) as c, COALESCE(SUM(tokens), 0) as t FROM analytics WHERE tool = 'remember'"
    ).fetchone()
    recalled = db.execute(
        "SELECT COUNT(*) as c, COALESCE(SUM(tokens), 0) as t FROM analytics WHERE tool = 'recall'"
    ).fetchone()
    deleted = db.execute(
        "SELECT COUNT(*) as c FROM analytics WHERE tool = 'forget'"
    ).fetchone()

    categories = db.execute(
        "SELECT category, COUNT(*) as c FROM memories GROUP BY category ORDER BY c DESC"
    ).fetchall()

    active_days = db.execute(
        "SELECT COUNT(DISTINCT DATE(created_at)) as d FROM analytics"
    ).fetchone()["d"]

    top_tags_rows = db.execute(
        "SELECT tags FROM memories WHERE tags != '' ORDER BY created_at DESC LIMIT 50"
    ).fetchall()

    db.close()

    tokens_stored = stored["t"]
    tokens_recalled = recalled["t"]
    tokens_saved = tokens_recalled * 4
    cost_saved = tokens_saved / 1_000_000 * 3.0

    tag_count: dict[str, int] = {}
    for row in top_tags_rows:
        for tag in row["tags"].split(","):
            tag = tag.strip()
            if tag:
                tag_count[tag] = tag_count.get(tag, 0) + 1
    sorted_tags = sorted(tag_count.items(), key=lambda x: x[1], reverse=True)[:10]

    return {
        "memories_active": memory_count,
        "memories_stored": stored["c"],
        "memories_deleted": deleted["c"],
        "recalls_total": recalled["c"],
        "tokens_stored": tokens_stored,
        "tokens_recalled": tokens_recalled,
        "tokens_saved_estimate": tokens_saved,
        "cost_saved_estimate_usd": round(cost_saved, 4),
        "active_days": active_days,
        "categories": {row["category"]: row["c"] for row in categories},
        "top_tags": {t: c for t, c in sorted_tags},
    }


def format_stats(data: dict) -> str:
    """Format stats dict as human-readable text."""
    lines = [
        f"Memories: {data['memories_active']} active, {data['memories_stored']} stored, {data['memories_deleted']} deleted",
        f"Recalls: {data['recalls_total']} total",
        "",
        f"Tokens stored: {data['tokens_stored']:,}",
        f"Tokens recalled: {data['tokens_recalled']:,} (served from memory)",
        f"Estimated tokens saved: {data['tokens_saved_estimate']:,} (vs re-explanation + exploration)",
        f"Estimated cost saved: ${data['cost_saved_estimate_usd']:.2f} (at $3/M input tokens)",
        "",
        f"Active days: {data['active_days']}",
    ]

    if data["categories"]:
        cat_parts = [f"{k} ({v})" for k, v in data["categories"].items()]
        lines.append(f"Categories: {', '.join(cat_parts)}")

    if data["top_tags"]:
        tag_parts = [f"{k} ({v})" for k, v in data["top_tags"].items()]
        lines.append(f"Top tags: {', '.join(tag_parts)}")

    return "\n".join(lines)


@mcp.tool()
def stats() -> str:
    """Show memory usage analytics and estimated token savings."""
    return format_stats(gather_stats())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="cursor-memory MCP server")
    parser.add_argument("--stats", action="store_true", help="Print analytics and exit")
    parser.add_argument("--json", action="store_true", help="Output stats as JSON (use with --stats)")
    args = parser.parse_args()

    init_db()

    if args.stats:
        data = gather_stats()
        if args.json:
            print(json.dumps(data, indent=2))
        else:
            print(format_stats(data))
    else:
        mcp.run()
