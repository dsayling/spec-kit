#!/bin/bash
# Query the memory database for relevant information
# This is a thin wrapper around the Python query script

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
PYTHON_SCRIPT="$PROJECT_ROOT/src/specify_cli/query_memory.py"

# Check if Python script exists
if [ ! -f "$PYTHON_SCRIPT" ]; then
    echo "Error: Python query script not found at $PYTHON_SCRIPT" >&2
    exit 1
fi

# Show help if no arguments or help requested
if [ $# -eq 0 ] || [ "$1" = "help" ] || [ "$1" = "--help" ] || [ "$1" = "-h" ]; then
    cat <<EOF
Usage: query-memory.sh <command> [options]

Commands:
  decisions [feature_num] [type]  - Query architectural decisions
  patterns [category]              - Query implementation patterns
  reflections [type] [limit]       - Query lessons learned
  constitution [section]           - Query project constitution
  search <query> [limit]           - Full-text search
  tech-stack [category]            - Query technology stack
  help                             - Show this help

Examples:
  ./query-memory.sh decisions                    # All active decisions
  ./query-memory.sh decisions 5                  # Decisions for feature 5
  ./query-memory.sh decisions "" architecture    # All architecture decisions
  ./query-memory.sh patterns code                # Code patterns
  ./query-memory.sh reflections lesson_learned   # Lessons learned
  ./query-memory.sh constitution principles      # Project principles
  ./query-memory.sh search "authentication"      # Search all content
  ./query-memory.sh tech-stack framework         # All frameworks used

Output: JSON to stdout
EOF
    exit 0
fi

# Pass all arguments to the Python script
python3 "$PYTHON_SCRIPT" "$@"
