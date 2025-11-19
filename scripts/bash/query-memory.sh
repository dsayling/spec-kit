#!/bin/bash
# Query the memory database for relevant information
# This script helps agents retrieve information from the database

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
DB_PATH="$PROJECT_ROOT/memory/spec-kit.db"

# Function to query recent decisions
query_decisions() {
    local feature_num="${1:-}"
    local decision_type="${2:-}"

    python3 -c "
import sqlite3
import json
import sys

db_path = '$DB_PATH'
feature_num = '$feature_num'
decision_type = '$decision_type'

conn = sqlite3.connect(db_path)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

query = '''
    SELECT id, feature_number, decision_type, title, description,
           rationale, alternatives_considered, status, created_at
    FROM decisions
    WHERE status = 'active'
'''
params = []

if feature_num:
    query += ' AND feature_number = ?'
    params.append(int(feature_num))

if decision_type:
    query += ' AND decision_type = ?'
    params.append(decision_type)

query += ' ORDER BY created_at DESC LIMIT 10'

cursor.execute(query, params)
results = []

for row in cursor.fetchall():
    results.append({
        'id': row['id'],
        'feature_number': row['feature_number'],
        'decision_type': row['decision_type'],
        'title': row['title'],
        'description': row['description'],
        'rationale': row['rationale'],
        'status': row['status'],
        'created_at': row['created_at']
    })

conn.close()
print(json.dumps(results, indent=2))
"
}

# Function to query patterns
query_patterns() {
    local category="${1:-}"

    python3 -c "
import sqlite3
import json

db_path = '$DB_PATH'
category = '$category'

conn = sqlite3.connect(db_path)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

query = '''
    SELECT id, name, category, description, problem, solution,
           example_code, usage_count, success_rate
    FROM patterns
'''
params = []

if category:
    query += ' WHERE category = ?'
    params.append(category)

query += ' ORDER BY usage_count DESC, success_rate DESC LIMIT 20'

cursor.execute(query, params)
results = []

for row in cursor.fetchall():
    results.append({
        'id': row['id'],
        'name': row['name'],
        'category': row['category'],
        'description': row['description'],
        'problem': row['problem'],
        'solution': row['solution'],
        'example_code': row['example_code'],
        'usage_count': row['usage_count'],
        'success_rate': row['success_rate']
    })

conn.close()
print(json.dumps(results, indent=2))
"
}

# Function to query reflections
query_reflections() {
    local reflection_type="${1:-}"
    local limit="${2:-10}"

    python3 -c "
import sqlite3
import json

db_path = '$DB_PATH'
reflection_type = '$reflection_type'
limit = int('$limit')

conn = sqlite3.connect(db_path)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

query = '''
    SELECT id, feature_number, reflection_type, title, description,
           context, outcome, action_items, tags, created_at
    FROM reflections
'''
params = []

if reflection_type:
    query += ' WHERE reflection_type = ?'
    params.append(reflection_type)

query += ' ORDER BY created_at DESC LIMIT ?'
params.append(limit)

cursor.execute(query, params)
results = []

for row in cursor.fetchall():
    action_items = json.loads(row['action_items']) if row['action_items'] else None
    tags = json.loads(row['tags']) if row['tags'] else None

    results.append({
        'id': row['id'],
        'feature_number': row['feature_number'],
        'reflection_type': row['reflection_type'],
        'title': row['title'],
        'description': row['description'],
        'context': row['context'],
        'outcome': row['outcome'],
        'action_items': action_items,
        'tags': tags,
        'created_at': row['created_at']
    })

conn.close()
print(json.dumps(results, indent=2))
"
}

# Function to get constitution
query_constitution() {
    local section="${1:-}"

    python3 -c "
import sqlite3
import json

db_path = '$DB_PATH'
section = '$section'

conn = sqlite3.connect(db_path)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

query = '''
    SELECT id, section, title, content, priority, version
    FROM constitution
    WHERE active = 1
'''
params = []

if section:
    query += ' AND section = ?'
    params.append(section)

query += ' ORDER BY section, priority DESC, title'

cursor.execute(query, params)
results = []

for row in cursor.fetchall():
    results.append({
        'id': row['id'],
        'section': row['section'],
        'title': row['title'],
        'content': row['content'],
        'priority': row['priority'],
        'version': row['version']
    })

conn.close()
print(json.dumps(results, indent=2))
"
}

# Function to search
search() {
    local query="$1"
    local limit="${2:-20}"

    python3 -c "
import sqlite3
import json

db_path = '$DB_PATH'
search_query = '''$query'''
limit = int('$limit')

conn = sqlite3.connect(db_path)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

cursor.execute('''
    SELECT source_table, source_id, title,
           snippet(content_search, 2, '<mark>', '</mark>', '...', 64) as snippet,
           rank
    FROM content_search
    WHERE content_search MATCH ?
    ORDER BY rank
    LIMIT ?
''', (search_query, limit))

results = []

for row in cursor.fetchall():
    results.append({
        'source_table': row['source_table'],
        'source_id': row['source_id'],
        'title': row['title'],
        'snippet': row['snippet'],
        'rank': row['rank']
    })

conn.close()
print(json.dumps(results, indent=2))
"
}

# Function to get technology stack
query_tech_stack() {
    local category="${1:-}"

    python3 -c "
import sqlite3
import json

db_path = '$DB_PATH'
category = '$category'

conn = sqlite3.connect(db_path)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

query = '''
    SELECT DISTINCT category, name, version, purpose,
           COUNT(*) as usage_count,
           MAX(last_used_at) as last_used
    FROM technology_stack
'''
params = []

if category:
    query += ' WHERE category = ?'
    params.append(category)

query += ' GROUP BY category, name ORDER BY category, usage_count DESC'

cursor.execute(query, params)
results = []

for row in cursor.fetchall():
    results.append({
        'category': row['category'],
        'name': row['name'],
        'version': row['version'],
        'purpose': row['purpose'],
        'usage_count': row['usage_count'],
        'last_used': row['last_used']
    })

conn.close()
print(json.dumps(results, indent=2))
"
}

# Main command dispatcher
case "${1:-help}" in
    decisions)
        query_decisions "${2:-}" "${3:-}"
        ;;
    patterns)
        query_patterns "${2:-}"
        ;;
    reflections)
        query_reflections "${2:-}" "${3:-10}"
        ;;
    constitution)
        query_constitution "${2:-}"
        ;;
    search)
        if [ -z "${2:-}" ]; then
            echo "Error: search query required"
            exit 1
        fi
        search "$2" "${3:-20}"
        ;;
    tech-stack)
        query_tech_stack "${2:-}"
        ;;
    help|*)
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
        ;;
esac
