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

### Prerequisites

| Requirement | Version | Check | Install |
|-------------|---------|-------|---------|
| Python | 3.10 or higher | `python3 --version` | [python.org](https://www.python.org/downloads/) or `brew install python` |
| uv | any | `uv --version` | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| Git | any | `git --version` | `brew install git` or [git-scm.com](https://git-scm.com/) |
| Cursor | any | -- | [cursor.com](https://www.cursor.com/) |

### Quick install (recommended)

```bash
curl -fsSL https://raw.githubusercontent.com/talaltahir/cursor-memory/main/install.sh | bash
```

The script handles everything:

1. Checks that `uv` is installed (exits with instructions if not)
2. Clones the repo to `~/.cursor-memory/`
3. Installs Python dependencies via `uv sync`
4. Copies the Cursor rule to `~/.cursor/rules/memory.mdc`
5. Adds the MCP server entry to `~/.cursor/mcp.json` (creates the file if missing, merges if it already exists)

If you already have a `~/.cursor-memory/` directory from a previous install, the script pulls the latest version and preserves your existing `memory.db`.

### After installation

1. Restart Cursor (or reload the window with `Cmd+Shift+P` > `Developer: Reload Window`)
2. Go to **Settings > Cursor Settings > MCP**
3. Verify the `memory` server shows a green dot
4. Open a new agent session and ask: `"remember that I installed cursor-memory today"`
5. In another session, ask: `"recall what I stored recently"` to confirm it works

### Manual installation

If you prefer to set things up yourself:

```bash
# 1. Clone the repo
git clone https://github.com/talal-tahir-do/cursor-memory.git ~/.cursor-memory

# 2. Install dependencies
cd ~/.cursor-memory
uv sync

# 3. Copy the Cursor rule
mkdir -p ~/.cursor/rules
cp rules/memory.mdc ~/.cursor/rules/memory.mdc

# 4. Add MCP server config
```

Add the following to `~/.cursor/mcp.json` (create the file if it does not exist):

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

Replace `/absolute/path/to/.cursor-memory` with the actual expanded path on your machine (e.g. `/Users/yourname/.cursor-memory`). The `~` shorthand does not work here -- use the full path.

If you already have other MCP servers in `mcp.json`, add the `"memory"` entry inside the existing `"mcpServers"` object.

### Troubleshooting

**Server shows red/error status in Cursor MCP settings**

Check that `uv` is on your PATH and the path in `mcp.json` is correct:

```bash
uv --directory ~/.cursor-memory run server.py --stats
```

If this prints stats output, the server works and the issue is the path in `mcp.json`.

**`uv: command not found`**

Install uv:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Then restart your terminal so the PATH update takes effect.

**Python version too old**

uv will automatically download and use a compatible Python version. If you see Python-related errors, try:

```bash
cd ~/.cursor-memory
uv python install 3.13
uv sync
```

### Updating

Pull the latest version:

```bash
cd ~/.cursor-memory
git pull
uv sync
```

Your memories in `memory.db` are preserved across updates.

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

Every tool call is tracked. View stats in three ways:

**In-session** (ask your agent): `"show memory stats"`

**CLI** (terminal):

```bash
uv --directory ~/.cursor-memory run server.py --stats
```

**JSON export** (for dashboards or sharing):

```bash
uv --directory ~/.cursor-memory run server.py --stats --json
```

Example output:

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

## Benchmarks

Run the benchmark yourself:

```bash
uv --directory ~/.cursor-memory run benchmark.py
```

Results on Apple M-series, SQLite 3.50, Python 3.13:

### Response time

| Scale | Avg | P50 | P95 | P99 |
|-------|-----|-----|-----|-----|
| 1K memories | 0.13ms | 0.12ms | 0.23ms | 0.25ms |
| 10K memories | 0.62ms | 0.38ms | 1.74ms | 1.77ms |
| 100K memories | 5.08ms | 2.56ms | 17.25ms | 18.17ms |

At typical usage (hundreds to low thousands of memories), search is sub-millisecond. Even at 100K memories, the average query completes in ~5ms.

### Insert time

| Scale | Avg per insert | Total | DB Size |
|-------|---------------|-------|---------|
| 1K | 0.02ms | 0.02s | < 1 MB |
| 10K | 0.02ms | 0.20s | < 1 MB |
| 100K | 0.02ms | 2.07s | 21.3 MB |

### Search accuracy

| Query type | Matched | Total | Accuracy |
|------------|---------|-------|----------|
| Exact keyword | 8 | 8 | 100% |
| Partial keyword | 6 | 6 | 100% |
| Paraphrased (no keyword overlap) | 0 | 4 | 0% |
| Unrelated (correctly returns 0) | 2 | 2 | 100% |

**What this means**: When the search query shares keywords with the stored memory, FTS5 finds it 100% of the time. When the query is paraphrased with completely different words (e.g. searching "database choice for reports" to find a memory about "PostgreSQL vs MySQL for analytics"), FTS5 will miss it.

In practice, this is less of a problem than it looks. Cursor's agent formulates the search queries, and it has full conversation context. It naturally uses relevant keywords and can retry with different terms if the first query returns nothing. The Cursor rule instructs the agent to do this.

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
