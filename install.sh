#!/usr/bin/env bash
set -euo pipefail

INSTALL_DIR="$HOME/.cursor-memory"
RULES_DIR="$HOME/.cursor/rules"
MCP_CONFIG="$HOME/.cursor/mcp.json"
REPO_URL="https://github.com/talal-tahir-do/cursor-memory.git"

echo "cursor-memory installer"
echo "======================"
echo ""

# Check uv
if ! command -v uv &> /dev/null; then
    echo "Error: uv is required but not installed."
    echo ""
    echo "Install uv:"
    echo "  curl -LsSf https://astral.sh/uv/install.sh | sh"
    echo ""
    echo "Then re-run this script."
    exit 1
fi

echo "[1/5] Cloning cursor-memory to $INSTALL_DIR ..."

if [ -d "$INSTALL_DIR/.git" ]; then
    echo "  Existing installation found. Pulling latest ..."
    git -C "$INSTALL_DIR" pull --quiet
else
    if [ -d "$INSTALL_DIR" ]; then
        # Directory exists but is not a git repo (e.g. from manual setup).
        # Preserve the database, replace everything else.
        BACKUP_DB=""
        if [ -f "$INSTALL_DIR/memory.db" ]; then
            BACKUP_DB="$(mktemp)"
            cp "$INSTALL_DIR/memory.db" "$BACKUP_DB"
            echo "  Backed up existing memory.db"
        fi
        rm -rf "$INSTALL_DIR"
        git clone --quiet "$REPO_URL" "$INSTALL_DIR"
        if [ -n "$BACKUP_DB" ]; then
            cp "$BACKUP_DB" "$INSTALL_DIR/memory.db"
            rm "$BACKUP_DB"
            echo "  Restored memory.db"
        fi
    else
        git clone --quiet "$REPO_URL" "$INSTALL_DIR"
    fi
fi

echo "[2/5] Installing dependencies ..."
cd "$INSTALL_DIR"
uv sync --quiet

echo "[3/5] Setting up Cursor rule ..."
mkdir -p "$RULES_DIR"
cp "$INSTALL_DIR/rules/memory.mdc" "$RULES_DIR/memory.mdc"
echo "  Copied to $RULES_DIR/memory.mdc"

echo "[4/5] Configuring Cursor MCP server ..."

ABSOLUTE_DIR="$INSTALL_DIR"
python3 - "$MCP_CONFIG" "$ABSOLUTE_DIR" << 'PYEOF'
import json, sys, os

config_path = sys.argv[1]
install_dir = sys.argv[2]

memory_entry = {
    "command": "uv",
    "args": ["--directory", install_dir, "run", "server.py"]
}

if os.path.exists(config_path):
    with open(config_path) as f:
        config = json.load(f)
else:
    config = {"mcpServers": {}}

if "mcpServers" not in config:
    config["mcpServers"] = {}

config["mcpServers"]["memory"] = memory_entry

with open(config_path, "w") as f:
    json.dump(config, f, indent=2)
    f.write("\n")

print(f"  Updated {config_path}")
PYEOF

echo "[5/5] Verifying installation ..."
if uv --directory "$INSTALL_DIR" run python3 -c "from mcp.server.fastmcp import FastMCP; print('  MCP SDK loaded successfully')" 2>/dev/null; then
    true
else
    echo "  Warning: could not verify MCP SDK import"
fi

echo ""
echo "Installation complete."
echo ""
echo "Next steps:"
echo "  1. Restart Cursor (or reload the window)"
echo "  2. Go to Settings > Cursor Settings > MCP"
echo "  3. Verify the 'memory' server shows a green status"
echo "  4. Ask your agent: 'remember that I prefer tabs over spaces'"
echo "  5. In a new session, ask: 'recall my preferences'"
echo ""
echo "Your memories are stored at: $INSTALL_DIR/memory.db"
echo "To view analytics, ask your agent: 'show memory stats'"
