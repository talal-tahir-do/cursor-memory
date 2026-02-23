# cursor-memory

Persistent memory for Cursor. No API keys, no Docker, no external services.

## Why we built this

Tools like [Recallium](https://recallium.ai) give Cursor persistent memory across sessions, but they require Docker and separate LLM API keys (Anthropic, OpenAI, or a local Ollama instance). If you already pay for Cursor, you are already paying for a capable model.

We flipped the architecture. Instead of running a separate LLM to process memories, we made the MCP server a simple storage layer. Cursor's own agent handles all the intelligence -- deciding what to store, when to recall, and how to interpret results. The result:

- Zero external dependencies beyond Python and `uv`
- No API keys to configure
- 5 MB memory footprint
- Instant startup (Cursor spawns it via stdio)
- Single Python file, easy to read and extend

## How it works

```
Cursor Agent (your paid model)
    |
    |-- MCP tool calls (remember, recall, forget, list_memories, stats)
    |
    v
Python MCP Server (stdio transport)
    |
    |-- read/write
    |
    v
SQLite + FTS5 (~/.cursor-memory/memory.db)
```

The agent is guided by a Cursor rule that teaches it to store decisions, preferences, bug fixes, and patterns, and to recall relevant context at the start of each session. The MCP server stores everything in a local SQLite database with full-text search.

## Install

**Prerequisites**: [uv](https://docs.astral.sh/uv/) (Python package manager)

```bash
curl -fsSL https://raw.githubusercontent.com/talaltahir/cursor-memory/main/install.sh | bash
```

The installer:

1. Clones the repo to `~/.cursor-memory/`
2. Installs Python dependencies via `uv`
3. Copies the Cursor rule to `~/.cursor/rules/`
4. Adds the MCP server to `~/.cursor/mcp.json`

After installation, restart Cursor and verify the `memory` server shows a green status in **Settings > Cursor Settings > MCP**.

### Manual installation

```bash
git clone https://github.com/talaltahir/cursor-memory.git ~/.cursor-memory
cd ~/.cursor-memory
uv sync
cp rules/memory.mdc ~/.cursor/rules/memory.mdc
```

Then add to `~/.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "memory": {
      "command": "uv",
      "args": ["--directory", "/absolute/path/to/.cursor-memory", "run", "server.py"]
    }
  }
}
```

Replace `/absolute/path/to/.cursor-memory` with the actual path (e.g. `/Users/yourname/.cursor-memory`).

## Tools

| Tool | Purpose | Parameters |
|------|---------|------------|
| `remember` | Store a memory | `content`, `tags` (comma-separated), `category` (decision, pattern, preference, context, bug_fix) |
| `recall` | Search memories | `query` (full-text search), `tags`, `category`, `limit` |
| `forget` | Delete a memory | `id` |
| `list_memories` | Browse recent memories | `category`, `limit` |
| `stats` | View analytics | none |

### Usage examples

Ask your Cursor agent naturally:

```
"Remember that we use API Gateway + SQS for webhook ingestion"
"Recall what we decided about the database schema"
"Show memory stats"
"List all my preferences"
"Forget memory #12"
```

The included Cursor rule also teaches the agent to store and recall memories automatically as part of its workflow, without you having to ask.

## Analytics

Every tool call is tracked. The `stats` tool shows:

```
Memories: 47 active, 52 stored, 5 deleted
Recalls: 156 total

Tokens stored: 8,420
Tokens recalled: 31,200 (served from memory)
Estimated tokens saved: 124,800 (vs re-explanation + exploration)
Estimated cost saved: $0.37 (at $3/M input tokens)

Active days: 14
Categories: decision (18), context (15), bug_fix (8), preference (6)
Top tags: backend (12), api (9), database (7)
```

**How token savings are estimated**: Each recalled memory replaces context that would otherwise need to be re-typed by the user (~500-2000 tokens) plus agent exploration to rediscover the same information (~1000-5000 tokens of file reads and searches). We use a conservative 4x multiplier: each token recalled saves approximately 4 tokens of re-explanation and re-exploration.

The per-user cost saving is modest, but it compounds across a team. A 10-person engineering team recalling 50 memories per day avoids approximately 1M tokens per month of redundant context.

## Configuration

The Cursor rule at `~/.cursor/rules/memory.mdc` controls when the agent stores and recalls memories. Edit it to match your workflow. The defaults:

- Recall relevant memories at the start of each session
- Store architectural decisions, bug fixes, preferences, and patterns
- Tag memories with the project name
- Skip trivial information

## How it compares to Recallium

| Aspect | cursor-memory | Recallium |
|--------|--------------|-----------|
| External API keys | None | Required (Anthropic/OpenAI/Ollama) |
| Search | Keyword (FTS5) + agent interpretation | Semantic embeddings |
| Dependencies | Python + uv | Docker + LLM provider |
| Memory usage | ~5 MB | ~500 MB+ |
| Startup time | Instant (stdio) | Seconds (Docker containers) |
| Maintenance | Single Python file | Docker compose stack |
| Intelligence | Cursor's agent | Built-in processing pipeline |
| Analytics | Built-in token tracking | Not available |

The main tradeoff is search quality. Recallium uses semantic embeddings, so it can find "that discussion about caching" even if you search "performance optimization". cursor-memory uses SQLite full-text search, which requires keyword overlap. In practice, this works well because Cursor's agent formulates the search queries and can try multiple terms.

## Data

All data is stored locally at `~/.cursor-memory/memory.db`. Nothing is sent to external services. The database is a standard SQLite file that you can inspect, back up, or delete at any time.

To reset all memories:

```bash
rm ~/.cursor-memory/memory.db
```

The database is recreated automatically on next startup.

## License

MIT
