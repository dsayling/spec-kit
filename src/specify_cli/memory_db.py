"""
SQLite-based memory and knowledge management system for spec-kit.

This module provides a persistent database for storing:
- Artifacts (spec.md, plan.md, tasks.md, etc.)
- Architectural and design decisions
- Reflections and lessons learned
- Implementation patterns
- Full-text search capabilities using SQLite FTS5

The database serves as the source of truth, while markdown files remain
human-editable and can be synced back to the database.
"""

import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any
from contextlib import contextmanager
import hashlib


class MemoryDB:
    """Manages the SQLite database for spec-kit memory and knowledge."""

    # Database schema version for migrations
    SCHEMA_VERSION = 1

    def __init__(self, db_path: Optional[Path] = None):
        """
        Initialize the MemoryDB.

        Args:
            db_path: Path to the SQLite database file.
                    If None, uses default location in memory/ directory.
        """
        if db_path is None:
            # Default to memory/spec-kit.db in the project root
            db_path = Path.cwd() / "memory" / "spec-kit.db"

        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        # Initialize database
        self._init_database()

    @contextmanager
    def _get_connection(self):
        """Context manager for database connections."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row  # Enable column access by name
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_database(self):
        """Initialize the database schema if it doesn't exist."""
        with self._get_connection() as conn:
            cursor = conn.cursor()

            # Metadata table for schema versioning
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS _metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Check schema version
            cursor.execute("SELECT value FROM _metadata WHERE key = 'schema_version'")
            result = cursor.fetchone()

            if result is None:
                # Fresh database - create all tables
                self._create_schema(cursor)
                cursor.execute(
                    "INSERT INTO _metadata (key, value) VALUES ('schema_version', ?)",
                    (str(self.SCHEMA_VERSION),)
                )
            else:
                # Existing database - check for migrations
                current_version = int(result[0])
                if current_version < self.SCHEMA_VERSION:
                    self._migrate_schema(cursor, current_version)

    def _create_schema(self, cursor):
        """Create the complete database schema."""

        # ==================== ARTIFACTS ====================
        cursor.execute("""
            CREATE TABLE artifacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                feature_number INTEGER NOT NULL,
                feature_name TEXT NOT NULL,
                artifact_type TEXT NOT NULL,  -- 'spec', 'plan', 'tasks', 'research', etc.
                content TEXT NOT NULL,
                file_path TEXT NOT NULL,
                content_hash TEXT NOT NULL,   -- SHA-256 hash for change detection
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                metadata TEXT,  -- JSON field for additional metadata
                UNIQUE(feature_number, artifact_type)
            )
        """)

        cursor.execute("""
            CREATE INDEX idx_artifacts_feature ON artifacts(feature_number)
        """)

        cursor.execute("""
            CREATE INDEX idx_artifacts_type ON artifacts(artifact_type)
        """)

        # ==================== DECISIONS ====================
        cursor.execute("""
            CREATE TABLE decisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                feature_number INTEGER,
                decision_type TEXT NOT NULL,  -- 'architecture', 'technology', 'design', etc.
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                rationale TEXT,
                alternatives_considered TEXT,  -- JSON array
                consequences TEXT,
                status TEXT DEFAULT 'active',  -- 'active', 'deprecated', 'superseded'
                superseded_by INTEGER,  -- References another decision ID
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                metadata TEXT,  -- JSON field
                FOREIGN KEY (superseded_by) REFERENCES decisions(id)
            )
        """)

        cursor.execute("""
            CREATE INDEX idx_decisions_feature ON decisions(feature_number)
        """)

        cursor.execute("""
            CREATE INDEX idx_decisions_type ON decisions(decision_type)
        """)

        cursor.execute("""
            CREATE INDEX idx_decisions_status ON decisions(status)
        """)

        # ==================== REFLECTIONS ====================
        cursor.execute("""
            CREATE TABLE reflections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                feature_number INTEGER,
                reflection_type TEXT NOT NULL,  -- 'lesson_learned', 'challenge', 'recommendation', etc.
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                context TEXT,  -- What was happening
                outcome TEXT,  -- What resulted
                action_items TEXT,  -- JSON array of actionable takeaways
                tags TEXT,  -- JSON array for categorization
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                metadata TEXT  -- JSON field
            )
        """)

        cursor.execute("""
            CREATE INDEX idx_reflections_feature ON reflections(feature_number)
        """)

        cursor.execute("""
            CREATE INDEX idx_reflections_type ON reflections(reflection_type)
        """)

        # ==================== PATTERNS ====================
        cursor.execute("""
            CREATE TABLE patterns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                category TEXT NOT NULL,  -- 'code', 'architecture', 'process', etc.
                description TEXT NOT NULL,
                problem TEXT,  -- What problem does it solve
                solution TEXT,  -- How to apply the pattern
                example_code TEXT,  -- Optional code example
                use_cases TEXT,  -- JSON array of when to use
                anti_patterns TEXT,  -- JSON array of when NOT to use
                related_patterns TEXT,  -- JSON array of related pattern IDs
                usage_count INTEGER DEFAULT 0,
                success_rate REAL DEFAULT 0.0,  -- 0.0 to 1.0
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                metadata TEXT  -- JSON field
            )
        """)

        cursor.execute("""
            CREATE INDEX idx_patterns_category ON patterns(category)
        """)

        cursor.execute("""
            CREATE INDEX idx_patterns_usage ON patterns(usage_count DESC)
        """)

        # ==================== PATTERN APPLICATIONS ====================
        cursor.execute("""
            CREATE TABLE pattern_applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pattern_id INTEGER NOT NULL,
                feature_number INTEGER NOT NULL,
                applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                success BOOLEAN,  -- Whether application was successful
                notes TEXT,
                FOREIGN KEY (pattern_id) REFERENCES patterns(id)
            )
        """)

        cursor.execute("""
            CREATE INDEX idx_pattern_apps_pattern ON pattern_applications(pattern_id)
        """)

        cursor.execute("""
            CREATE INDEX idx_pattern_apps_feature ON pattern_applications(feature_number)
        """)

        # ==================== CONSTITUTION ====================
        cursor.execute("""
            CREATE TABLE constitution (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                section TEXT NOT NULL,  -- 'principles', 'governance', 'constraints', etc.
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                priority INTEGER DEFAULT 0,  -- Higher = more important
                version INTEGER DEFAULT 1,
                active BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(section, title)
            )
        """)

        cursor.execute("""
            CREATE INDEX idx_constitution_section ON constitution(section)
        """)

        cursor.execute("""
            CREATE INDEX idx_constitution_active ON constitution(active)
        """)

        # ==================== TECHNOLOGY STACK ====================
        cursor.execute("""
            CREATE TABLE technology_stack (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                feature_number INTEGER,
                category TEXT NOT NULL,  -- 'language', 'framework', 'database', 'library', etc.
                name TEXT NOT NULL,
                version TEXT,
                purpose TEXT,  -- Why it was chosen
                first_used_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_used_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE INDEX idx_tech_feature ON technology_stack(feature_number)
        """)

        cursor.execute("""
            CREATE INDEX idx_tech_category ON technology_stack(category)
        """)

        # ==================== FULL-TEXT SEARCH ====================
        # FTS5 virtual table for searching all content
        cursor.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS content_search USING fts5(
                source_table,  -- 'artifacts', 'decisions', 'reflections', 'patterns'
                source_id,     -- ID in the source table
                title,
                content,
                tags,
                tokenize = 'porter unicode61'
            )
        """)

        # ==================== TRIGGERS ====================
        # Auto-update FTS index when artifacts change
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS artifacts_ai AFTER INSERT ON artifacts
            BEGIN
                INSERT INTO content_search(source_table, source_id, title, content, tags)
                VALUES ('artifacts', NEW.id, NEW.artifact_type, NEW.content, NEW.feature_name);
            END
        """)

        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS artifacts_au AFTER UPDATE ON artifacts
            BEGIN
                DELETE FROM content_search WHERE source_table = 'artifacts' AND source_id = OLD.id;
                INSERT INTO content_search(source_table, source_id, title, content, tags)
                VALUES ('artifacts', NEW.id, NEW.artifact_type, NEW.content, NEW.feature_name);
            END
        """)

        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS artifacts_ad AFTER DELETE ON artifacts
            BEGIN
                DELETE FROM content_search WHERE source_table = 'artifacts' AND source_id = OLD.id;
            END
        """)

        # Auto-update FTS index when decisions change
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS decisions_ai AFTER INSERT ON decisions
            BEGIN
                INSERT INTO content_search(source_table, source_id, title, content, tags)
                VALUES ('decisions', NEW.id, NEW.title,
                        NEW.description || ' ' || COALESCE(NEW.rationale, ''),
                        NEW.decision_type);
            END
        """)

        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS decisions_au AFTER UPDATE ON decisions
            BEGIN
                DELETE FROM content_search WHERE source_table = 'decisions' AND source_id = OLD.id;
                INSERT INTO content_search(source_table, source_id, title, content, tags)
                VALUES ('decisions', NEW.id, NEW.title,
                        NEW.description || ' ' || COALESCE(NEW.rationale, ''),
                        NEW.decision_type);
            END
        """)

        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS decisions_ad AFTER DELETE ON decisions
            BEGIN
                DELETE FROM content_search WHERE source_table = 'decisions' AND source_id = OLD.id;
            END
        """)

        # Auto-update FTS index when reflections change
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS reflections_ai AFTER INSERT ON reflections
            BEGIN
                INSERT INTO content_search(source_table, source_id, title, content, tags)
                VALUES ('reflections', NEW.id, NEW.title,
                        NEW.description || ' ' || COALESCE(NEW.context, '') || ' ' || COALESCE(NEW.outcome, ''),
                        NEW.tags);
            END
        """)

        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS reflections_au AFTER UPDATE ON reflections
            BEGIN
                DELETE FROM content_search WHERE source_table = 'reflections' AND source_id = OLD.id;
                INSERT INTO content_search(source_table, source_id, title, content, tags)
                VALUES ('reflections', NEW.id, NEW.title,
                        NEW.description || ' ' || COALESCE(NEW.context, '') || ' ' || COALESCE(NEW.outcome, ''),
                        NEW.tags);
            END
        """)

        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS reflections_ad AFTER DELETE ON reflections
            BEGIN
                DELETE FROM content_search WHERE source_table = 'reflections' AND source_id = OLD.id;
            END
        """)

        # Auto-update FTS index when patterns change
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS patterns_ai AFTER INSERT ON patterns
            BEGIN
                INSERT INTO content_search(source_table, source_id, title, content, tags)
                VALUES ('patterns', NEW.id, NEW.name,
                        NEW.description || ' ' || COALESCE(NEW.problem, '') || ' ' || COALESCE(NEW.solution, ''),
                        NEW.category);
            END
        """)

        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS patterns_au AFTER UPDATE ON patterns
            BEGIN
                DELETE FROM content_search WHERE source_table = 'patterns' AND source_id = OLD.id;
                INSERT INTO content_search(source_table, source_id, title, content, tags)
                VALUES ('patterns', NEW.id, NEW.name,
                        NEW.description || ' ' || COALESCE(NEW.problem, '') || ' ' || COALESCE(NEW.solution, ''),
                        NEW.category);
            END
        """)

        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS patterns_ad AFTER DELETE ON patterns
            BEGIN
                DELETE FROM content_search WHERE source_table = 'patterns' AND source_id = OLD.id;
            END
        """)

    def _migrate_schema(self, cursor, from_version: int):
        """Migrate schema from an older version."""
        # Future migrations will go here
        pass

    # ==================== UTILITY METHODS ====================

    def _compute_hash(self, content: str) -> str:
        """Compute SHA-256 hash of content for change detection."""
        return hashlib.sha256(content.encode('utf-8')).hexdigest()

    def _to_json(self, data: Any) -> str:
        """Convert data to JSON string."""
        if data is None:
            return None
        return json.dumps(data)

    def _from_json(self, json_str: Optional[str]) -> Any:
        """Parse JSON string to data."""
        if json_str is None:
            return None
        return json.loads(json_str)

    # ==================== ARTIFACT METHODS ====================

    def store_artifact(
        self,
        feature_number: int,
        feature_name: str,
        artifact_type: str,
        content: str,
        file_path: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> int:
        """
        Store or update an artifact in the database.

        Args:
            feature_number: The feature number (e.g., 1, 2, 3)
            feature_name: The feature name (e.g., 'add-user-auth')
            artifact_type: Type of artifact ('spec', 'plan', 'tasks', etc.)
            content: The markdown content
            file_path: Path to the markdown file
            metadata: Optional metadata dictionary

        Returns:
            The artifact ID
        """
        content_hash = self._compute_hash(content)

        with self._get_connection() as conn:
            cursor = conn.cursor()

            # Check if artifact exists
            cursor.execute("""
                SELECT id, content_hash FROM artifacts
                WHERE feature_number = ? AND artifact_type = ?
            """, (feature_number, artifact_type))

            result = cursor.fetchone()

            if result:
                # Update existing artifact only if content changed
                artifact_id, existing_hash = result
                if existing_hash != content_hash:
                    cursor.execute("""
                        UPDATE artifacts
                        SET content = ?, content_hash = ?, file_path = ?,
                            updated_at = CURRENT_TIMESTAMP, metadata = ?
                        WHERE id = ?
                    """, (content, content_hash, file_path, self._to_json(metadata), artifact_id))
                return artifact_id
            else:
                # Insert new artifact
                cursor.execute("""
                    INSERT INTO artifacts
                    (feature_number, feature_name, artifact_type, content, file_path, content_hash, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (feature_number, feature_name, artifact_type, content, file_path, content_hash, self._to_json(metadata)))
                return cursor.lastrowid

    def get_artifact(self, feature_number: int, artifact_type: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve an artifact from the database.

        Args:
            feature_number: The feature number
            artifact_type: Type of artifact

        Returns:
            Dictionary with artifact data or None if not found
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, feature_number, feature_name, artifact_type, content,
                       file_path, created_at, updated_at, metadata
                FROM artifacts
                WHERE feature_number = ? AND artifact_type = ?
            """, (feature_number, artifact_type))

            row = cursor.fetchone()
            if row:
                return {
                    'id': row[0],
                    'feature_number': row[1],
                    'feature_name': row[2],
                    'artifact_type': row[3],
                    'content': row[4],
                    'file_path': row[5],
                    'created_at': row[6],
                    'updated_at': row[7],
                    'metadata': self._from_json(row[8])
                }
            return None

    def get_all_artifacts(self, feature_number: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Get all artifacts, optionally filtered by feature number.

        Args:
            feature_number: Optional feature number to filter by

        Returns:
            List of artifact dictionaries
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()

            if feature_number is not None:
                cursor.execute("""
                    SELECT id, feature_number, feature_name, artifact_type, content,
                           file_path, created_at, updated_at, metadata
                    FROM artifacts
                    WHERE feature_number = ?
                    ORDER BY created_at DESC
                """, (feature_number,))
            else:
                cursor.execute("""
                    SELECT id, feature_number, feature_name, artifact_type, content,
                           file_path, created_at, updated_at, metadata
                    FROM artifacts
                    ORDER BY feature_number DESC, created_at DESC
                """)

            return [
                {
                    'id': row[0],
                    'feature_number': row[1],
                    'feature_name': row[2],
                    'artifact_type': row[3],
                    'content': row[4],
                    'file_path': row[5],
                    'created_at': row[6],
                    'updated_at': row[7],
                    'metadata': self._from_json(row[8])
                }
                for row in cursor.fetchall()
            ]

    # ==================== DECISION METHODS ====================

    def store_decision(
        self,
        title: str,
        description: str,
        decision_type: str,
        feature_number: Optional[int] = None,
        rationale: Optional[str] = None,
        alternatives_considered: Optional[List[str]] = None,
        consequences: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> int:
        """
        Store an architectural or design decision.

        Args:
            title: Decision title
            description: Detailed description
            decision_type: Type ('architecture', 'technology', 'design', etc.)
            feature_number: Optional feature number this applies to
            rationale: Why this decision was made
            alternatives_considered: List of alternatives that were considered
            consequences: Expected consequences of this decision
            metadata: Additional metadata

        Returns:
            The decision ID
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO decisions
                (feature_number, decision_type, title, description, rationale,
                 alternatives_considered, consequences, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                feature_number, decision_type, title, description, rationale,
                self._to_json(alternatives_considered), consequences, self._to_json(metadata)
            ))
            return cursor.lastrowid

    def get_decisions(
        self,
        feature_number: Optional[int] = None,
        decision_type: Optional[str] = None,
        status: str = 'active'
    ) -> List[Dict[str, Any]]:
        """
        Retrieve decisions from the database.

        Args:
            feature_number: Optional feature number filter
            decision_type: Optional decision type filter
            status: Status filter (default 'active')

        Returns:
            List of decision dictionaries
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()

            query = """
                SELECT id, feature_number, decision_type, title, description,
                       rationale, alternatives_considered, consequences, status,
                       superseded_by, created_at, updated_at, metadata
                FROM decisions
                WHERE status = ?
            """
            params = [status]

            if feature_number is not None:
                query += " AND feature_number = ?"
                params.append(feature_number)

            if decision_type is not None:
                query += " AND decision_type = ?"
                params.append(decision_type)

            query += " ORDER BY created_at DESC"

            cursor.execute(query, params)

            return [
                {
                    'id': row[0],
                    'feature_number': row[1],
                    'decision_type': row[2],
                    'title': row[3],
                    'description': row[4],
                    'rationale': row[5],
                    'alternatives_considered': self._from_json(row[6]),
                    'consequences': row[7],
                    'status': row[8],
                    'superseded_by': row[9],
                    'created_at': row[10],
                    'updated_at': row[11],
                    'metadata': self._from_json(row[12])
                }
                for row in cursor.fetchall()
            ]

    def supersede_decision(self, old_decision_id: int, new_decision_id: int):
        """Mark an old decision as superseded by a new one."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE decisions
                SET status = 'superseded', superseded_by = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (new_decision_id, old_decision_id))

    # ==================== REFLECTION METHODS ====================

    def store_reflection(
        self,
        title: str,
        description: str,
        reflection_type: str,
        feature_number: Optional[int] = None,
        context: Optional[str] = None,
        outcome: Optional[str] = None,
        action_items: Optional[List[str]] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> int:
        """
        Store a reflection (lesson learned, challenge, recommendation).

        Args:
            title: Reflection title
            description: Detailed description
            reflection_type: Type ('lesson_learned', 'challenge', 'recommendation', etc.)
            feature_number: Optional feature number
            context: Context in which this occurred
            outcome: What resulted
            action_items: List of actionable takeaways
            tags: Tags for categorization
            metadata: Additional metadata

        Returns:
            The reflection ID
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO reflections
                (feature_number, reflection_type, title, description, context,
                 outcome, action_items, tags, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                feature_number, reflection_type, title, description, context,
                outcome, self._to_json(action_items), self._to_json(tags), self._to_json(metadata)
            ))
            return cursor.lastrowid

    def get_reflections(
        self,
        feature_number: Optional[int] = None,
        reflection_type: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve reflections from the database.

        Args:
            feature_number: Optional feature number filter
            reflection_type: Optional reflection type filter
            tags: Optional tags filter

        Returns:
            List of reflection dictionaries
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()

            query = """
                SELECT id, feature_number, reflection_type, title, description,
                       context, outcome, action_items, tags, created_at, metadata
                FROM reflections
                WHERE 1=1
            """
            params = []

            if feature_number is not None:
                query += " AND feature_number = ?"
                params.append(feature_number)

            if reflection_type is not None:
                query += " AND reflection_type = ?"
                params.append(reflection_type)

            query += " ORDER BY created_at DESC"

            cursor.execute(query, params)

            reflections = [
                {
                    'id': row[0],
                    'feature_number': row[1],
                    'reflection_type': row[2],
                    'title': row[3],
                    'description': row[4],
                    'context': row[5],
                    'outcome': row[6],
                    'action_items': self._from_json(row[7]),
                    'tags': self._from_json(row[8]),
                    'created_at': row[9],
                    'metadata': self._from_json(row[10])
                }
                for row in cursor.fetchall()
            ]

            # Filter by tags if specified
            if tags:
                reflections = [
                    r for r in reflections
                    if r['tags'] and any(tag in r['tags'] for tag in tags)
                ]

            return reflections

    # ==================== PATTERN METHODS ====================

    def store_pattern(
        self,
        name: str,
        category: str,
        description: str,
        problem: Optional[str] = None,
        solution: Optional[str] = None,
        example_code: Optional[str] = None,
        use_cases: Optional[List[str]] = None,
        anti_patterns: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> int:
        """
        Store an implementation pattern.

        Args:
            name: Pattern name
            category: Category ('code', 'architecture', 'process', etc.)
            description: Pattern description
            problem: What problem it solves
            solution: How to apply it
            example_code: Optional code example
            use_cases: When to use this pattern
            anti_patterns: When NOT to use this pattern
            metadata: Additional metadata

        Returns:
            The pattern ID
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()

            # Check if pattern exists
            cursor.execute("SELECT id FROM patterns WHERE name = ?", (name,))
            result = cursor.fetchone()

            if result:
                # Update existing pattern
                pattern_id = result[0]
                cursor.execute("""
                    UPDATE patterns
                    SET category = ?, description = ?, problem = ?, solution = ?,
                        example_code = ?, use_cases = ?, anti_patterns = ?,
                        updated_at = CURRENT_TIMESTAMP, metadata = ?
                    WHERE id = ?
                """, (
                    category, description, problem, solution, example_code,
                    self._to_json(use_cases), self._to_json(anti_patterns),
                    self._to_json(metadata), pattern_id
                ))
                return pattern_id
            else:
                # Insert new pattern
                cursor.execute("""
                    INSERT INTO patterns
                    (name, category, description, problem, solution, example_code,
                     use_cases, anti_patterns, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    name, category, description, problem, solution, example_code,
                    self._to_json(use_cases), self._to_json(anti_patterns), self._to_json(metadata)
                ))
                return cursor.lastrowid

    def get_patterns(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Retrieve patterns from the database.

        Args:
            category: Optional category filter

        Returns:
            List of pattern dictionaries
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()

            if category:
                cursor.execute("""
                    SELECT id, name, category, description, problem, solution,
                           example_code, use_cases, anti_patterns, usage_count,
                           success_rate, created_at, updated_at, metadata
                    FROM patterns
                    WHERE category = ?
                    ORDER BY usage_count DESC, name
                """, (category,))
            else:
                cursor.execute("""
                    SELECT id, name, category, description, problem, solution,
                           example_code, use_cases, anti_patterns, usage_count,
                           success_rate, created_at, updated_at, metadata
                    FROM patterns
                    ORDER BY usage_count DESC, name
                """)

            return [
                {
                    'id': row[0],
                    'name': row[1],
                    'category': row[2],
                    'description': row[3],
                    'problem': row[4],
                    'solution': row[5],
                    'example_code': row[6],
                    'use_cases': self._from_json(row[7]),
                    'anti_patterns': self._from_json(row[8]),
                    'usage_count': row[9],
                    'success_rate': row[10],
                    'created_at': row[11],
                    'updated_at': row[12],
                    'metadata': self._from_json(row[13])
                }
                for row in cursor.fetchall()
            ]

    def record_pattern_application(
        self,
        pattern_id: int,
        feature_number: int,
        success: bool,
        notes: Optional[str] = None
    ):
        """
        Record that a pattern was applied to a feature.

        Args:
            pattern_id: The pattern ID
            feature_number: Feature number
            success: Whether the application was successful
            notes: Optional notes about the application
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()

            # Record the application
            cursor.execute("""
                INSERT INTO pattern_applications
                (pattern_id, feature_number, success, notes)
                VALUES (?, ?, ?, ?)
            """, (pattern_id, feature_number, success, notes))

            # Update pattern usage statistics
            cursor.execute("""
                UPDATE patterns
                SET usage_count = usage_count + 1,
                    success_rate = (
                        SELECT CAST(SUM(CASE WHEN success THEN 1 ELSE 0 END) AS REAL) / COUNT(*)
                        FROM pattern_applications
                        WHERE pattern_id = ?
                    ),
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (pattern_id, pattern_id))

    # ==================== CONSTITUTION METHODS ====================

    def store_constitution_item(
        self,
        section: str,
        title: str,
        content: str,
        priority: int = 0
    ) -> int:
        """
        Store or update a constitution item.

        Args:
            section: Section name ('principles', 'governance', 'constraints', etc.)
            title: Item title
            content: Item content
            priority: Priority (higher = more important)

        Returns:
            The constitution item ID
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()

            # Check if item exists
            cursor.execute("""
                SELECT id FROM constitution
                WHERE section = ? AND title = ?
            """, (section, title))

            result = cursor.fetchone()

            if result:
                # Update existing item
                item_id = result[0]
                cursor.execute("""
                    UPDATE constitution
                    SET content = ?, priority = ?, version = version + 1,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (content, priority, item_id))
                return item_id
            else:
                # Insert new item
                cursor.execute("""
                    INSERT INTO constitution
                    (section, title, content, priority)
                    VALUES (?, ?, ?, ?)
                """, (section, title, content, priority))
                return cursor.lastrowid

    def get_constitution(self, section: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Retrieve constitution items.

        Args:
            section: Optional section filter

        Returns:
            List of constitution item dictionaries
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()

            if section:
                cursor.execute("""
                    SELECT id, section, title, content, priority, version,
                           created_at, updated_at
                    FROM constitution
                    WHERE section = ? AND active = 1
                    ORDER BY priority DESC, title
                """, (section,))
            else:
                cursor.execute("""
                    SELECT id, section, title, content, priority, version,
                           created_at, updated_at
                    FROM constitution
                    WHERE active = 1
                    ORDER BY section, priority DESC, title
                """)

            return [
                {
                    'id': row[0],
                    'section': row[1],
                    'title': row[2],
                    'content': row[3],
                    'priority': row[4],
                    'version': row[5],
                    'created_at': row[6],
                    'updated_at': row[7]
                }
                for row in cursor.fetchall()
            ]

    # ==================== TECHNOLOGY STACK METHODS ====================

    def store_technology(
        self,
        feature_number: int,
        category: str,
        name: str,
        version: Optional[str] = None,
        purpose: Optional[str] = None
    ):
        """
        Store technology usage information.

        Args:
            feature_number: Feature number
            category: Category ('language', 'framework', 'database', 'library', etc.)
            name: Technology name
            version: Version string
            purpose: Why it was chosen
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO technology_stack
                (feature_number, category, name, version, purpose)
                VALUES (?, ?, ?, ?, ?)
            """, (feature_number, category, name, version, purpose))

    def get_technology_stack(
        self,
        feature_number: Optional[int] = None,
        category: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve technology stack information.

        Args:
            feature_number: Optional feature number filter
            category: Optional category filter

        Returns:
            List of technology dictionaries
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()

            query = """
                SELECT id, feature_number, category, name, version, purpose,
                       first_used_at, last_used_at
                FROM technology_stack
                WHERE 1=1
            """
            params = []

            if feature_number is not None:
                query += " AND feature_number = ?"
                params.append(feature_number)

            if category is not None:
                query += " AND category = ?"
                params.append(category)

            query += " ORDER BY last_used_at DESC"

            cursor.execute(query, params)

            return [
                {
                    'id': row[0],
                    'feature_number': row[1],
                    'category': row[2],
                    'name': row[3],
                    'version': row[4],
                    'purpose': row[5],
                    'first_used_at': row[6],
                    'last_used_at': row[7]
                }
                for row in cursor.fetchall()
            ]

    # ==================== SEARCH METHODS ====================

    def search(self, query: str, limit: int = 20) -> List[Dict[str, Any]]:
        """
        Full-text search across all content.

        Args:
            query: Search query
            limit: Maximum number of results

        Returns:
            List of search result dictionaries with source information
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()

            # FTS5 MATCH query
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
                source_table = row[0]
                source_id = row[1]

                # Fetch full record from source table
                if source_table == 'artifacts':
                    cursor.execute("""
                        SELECT feature_number, feature_name, artifact_type, file_path
                        FROM artifacts WHERE id = ?
                    """, (source_id,))
                    source_row = cursor.fetchone()
                    source_info = {
                        'feature_number': source_row[0],
                        'feature_name': source_row[1],
                        'artifact_type': source_row[2],
                        'file_path': source_row[3]
                    }
                elif source_table == 'decisions':
                    cursor.execute("""
                        SELECT decision_type, status
                        FROM decisions WHERE id = ?
                    """, (source_id,))
                    source_row = cursor.fetchone()
                    source_info = {
                        'decision_type': source_row[0],
                        'status': source_row[1]
                    }
                elif source_table == 'reflections':
                    cursor.execute("""
                        SELECT reflection_type, tags
                        FROM reflections WHERE id = ?
                    """, (source_id,))
                    source_row = cursor.fetchone()
                    source_info = {
                        'reflection_type': source_row[0],
                        'tags': self._from_json(source_row[1])
                    }
                elif source_table == 'patterns':
                    cursor.execute("""
                        SELECT category, usage_count, success_rate
                        FROM patterns WHERE id = ?
                    """, (source_id,))
                    source_row = cursor.fetchone()
                    source_info = {
                        'category': source_row[0],
                        'usage_count': source_row[1],
                        'success_rate': source_row[2]
                    }
                else:
                    source_info = {}

                results.append({
                    'source_table': source_table,
                    'source_id': source_id,
                    'title': row[2],
                    'snippet': row[3],
                    'rank': row[4],
                    **source_info
                })

            return results
