#!/usr/bin/env python3
"""
Query the memory database from the command line.

This script provides a simple interface to query the database without
requiring the full specify CLI installation.
"""

import sys
import json
import sqlite3
from pathlib import Path
from typing import Optional, List, Dict, Any


def get_db_path() -> Path:
    """Get the database path."""
    # Try to find the database relative to this script
    script_dir = Path(__file__).parent
    project_root = script_dir.parent.parent
    db_path = project_root / "memory" / "spec-kit.db"

    # If not found, try current directory
    if not db_path.exists():
        db_path = Path.cwd() / "memory" / "spec-kit.db"

    return db_path


def query_decisions(
    db_path: Path,
    feature_num: Optional[int] = None,
    decision_type: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Query architectural decisions."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    query = """
        SELECT id, feature_number, decision_type, title, description,
               rationale, alternatives_considered, status, created_at
        FROM decisions
        WHERE status = 'active'
    """
    params = []

    if feature_num is not None:
        query += " AND feature_number = ?"
        params.append(feature_num)

    if decision_type:
        query += " AND decision_type = ?"
        params.append(decision_type)

    query += " ORDER BY created_at DESC LIMIT 10"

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
    return results


def query_patterns(
    db_path: Path,
    category: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Query implementation patterns."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    query = """
        SELECT id, name, category, description, problem, solution,
               example_code, usage_count, success_rate
        FROM patterns
    """
    params = []

    if category:
        query += " WHERE category = ?"
        params.append(category)

    query += " ORDER BY usage_count DESC, success_rate DESC LIMIT 20"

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
    return results


def query_reflections(
    db_path: Path,
    reflection_type: Optional[str] = None,
    limit: int = 10
) -> List[Dict[str, Any]]:
    """Query reflections and lessons learned."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    query = """
        SELECT id, feature_number, reflection_type, title, description,
               context, outcome, action_items, tags, created_at
        FROM reflections
    """
    params = []

    if reflection_type:
        query += " WHERE reflection_type = ?"
        params.append(reflection_type)

    query += " ORDER BY created_at DESC LIMIT ?"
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
    return results


def query_constitution(
    db_path: Path,
    section: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Query project constitution."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    query = """
        SELECT id, section, title, content, priority, version
        FROM constitution
        WHERE active = 1
    """
    params = []

    if section:
        query += " AND section = ?"
        params.append(section)

    query += " ORDER BY section, priority DESC, title"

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
    return results


def search(
    db_path: Path,
    query: str,
    limit: int = 20
) -> List[Dict[str, Any]]:
    """Full-text search across all content."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT source_table, source_id, title,
               snippet(content_search, 2, '<mark>', '</mark>', '...', 64) as snippet,
               rank
        FROM content_search
        WHERE content_search MATCH ?
        ORDER BY rank
        LIMIT ?
    """, (query, limit))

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
    return results


def query_tech_stack(
    db_path: Path,
    category: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Query technology stack."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    query = """
        SELECT DISTINCT category, name, version, purpose,
               COUNT(*) as usage_count,
               MAX(last_used_at) as last_used
        FROM technology_stack
    """
    params = []

    if category:
        query += " WHERE category = ?"
        params.append(category)

    query += " GROUP BY category, name ORDER BY category, usage_count DESC"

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
    return results


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: query_memory.py <command> [options]", file=sys.stderr)
        print("\nCommands:", file=sys.stderr)
        print("  decisions [feature_num] [type]  - Query architectural decisions", file=sys.stderr)
        print("  patterns [category]              - Query implementation patterns", file=sys.stderr)
        print("  reflections [type] [limit]       - Query lessons learned", file=sys.stderr)
        print("  constitution [section]           - Query project constitution", file=sys.stderr)
        print("  search <query> [limit]           - Full-text search", file=sys.stderr)
        print("  tech-stack [category]            - Query technology stack", file=sys.stderr)
        sys.exit(1)

    db_path = get_db_path()

    if not db_path.exists():
        print(f"Error: Database not found at {db_path}", file=sys.stderr)
        print("Run 'specify sync' to create the database.", file=sys.stderr)
        sys.exit(1)

    command = sys.argv[1]
    results = None

    try:
        if command == "decisions":
            feature_num = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2] else None
            decision_type = sys.argv[3] if len(sys.argv) > 3 else None
            results = query_decisions(db_path, feature_num, decision_type)

        elif command == "patterns":
            category = sys.argv[2] if len(sys.argv) > 2 else None
            results = query_patterns(db_path, category)

        elif command == "reflections":
            reflection_type = sys.argv[2] if len(sys.argv) > 2 else None
            limit = int(sys.argv[3]) if len(sys.argv) > 3 else 10
            results = query_reflections(db_path, reflection_type, limit)

        elif command == "constitution":
            section = sys.argv[2] if len(sys.argv) > 2 else None
            results = query_constitution(db_path, section)

        elif command == "search":
            if len(sys.argv) < 3:
                print("Error: search query required", file=sys.stderr)
                sys.exit(1)
            query_str = sys.argv[2]
            limit = int(sys.argv[3]) if len(sys.argv) > 3 else 20
            results = search(db_path, query_str, limit)

        elif command == "tech-stack":
            category = sys.argv[2] if len(sys.argv) > 2 else None
            results = query_tech_stack(db_path, category)

        else:
            print(f"Error: Unknown command '{command}'", file=sys.stderr)
            sys.exit(1)

        # Output results as JSON
        print(json.dumps(results, indent=2))

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
