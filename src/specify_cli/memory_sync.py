"""
Synchronization utilities for syncing markdown documents to the database.

This module provides functionality to:
- Scan specs/ directory for artifacts
- Parse and store artifacts in the database
- Extract and store decisions, patterns, and reflections
- Sync constitution.md to the database
"""

import os
from pathlib import Path
from typing import Optional, List, Dict, Any
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.panel import Panel
from rich.table import Table

from .memory_db import MemoryDB
from .memory_parser import (
    MarkdownParser,
    ConstitutionParser,
    parse_feature_path,
    extract_metadata_from_plan
)

console = Console()


class MemorySync:
    """Handles synchronization of markdown documents to the database."""

    def __init__(self, db_path: Optional[Path] = None, project_root: Optional[Path] = None):
        """
        Initialize the sync manager.

        Args:
            db_path: Optional path to the database
            project_root: Optional project root (default: current directory)
        """
        self.db = MemoryDB(db_path)
        self.project_root = project_root or Path.cwd()
        self.parser = MarkdownParser()
        self.constitution_parser = ConstitutionParser()

    def sync_all(self, force: bool = False) -> Dict[str, int]:
        """
        Sync all artifacts, constitution, and extract knowledge.

        Args:
            force: Force re-sync even if content hasn't changed

        Returns:
            Dictionary with counts of synced items
        """
        stats = {
            'artifacts': 0,
            'decisions': 0,
            'reflections': 0,
            'patterns': 0,
            'constitution_items': 0,
            'technologies': 0
        }

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            console=console
        ) as progress:
            # Sync constitution
            task1 = progress.add_task("Syncing constitution...", total=1)
            stats['constitution_items'] = self.sync_constitution()
            progress.update(task1, completed=1)

            # Scan and sync all specs
            specs_path = self.project_root / "specs"
            if specs_path.exists():
                spec_dirs = [d for d in specs_path.iterdir() if d.is_dir()]
                task2 = progress.add_task(
                    f"Syncing {len(spec_dirs)} feature directories...",
                    total=len(spec_dirs)
                )

                for spec_dir in spec_dirs:
                    feature_info = parse_feature_path(spec_dir)
                    if feature_info:
                        result = self.sync_feature(feature_info[0], feature_info[1], spec_dir, force)
                        for key in result:
                            stats[key] = stats.get(key, 0) + result[key]
                    progress.update(task2, advance=1)

        return stats

    def sync_constitution(self) -> int:
        """
        Sync constitution.md to the database.

        Returns:
            Number of constitution items stored
        """
        constitution_path = self.project_root / "memory" / "constitution.md"
        if not constitution_path.exists():
            console.print(f"[yellow]Constitution file not found at {constitution_path}[/yellow]")
            return 0

        content = constitution_path.read_text(encoding='utf-8')
        items = self.constitution_parser.parse(content)

        count = 0
        for item in items:
            self.db.store_constitution_item(
                section=item['section'],
                title=item['title'],
                content=item['content'],
                priority=item['priority']
            )
            count += 1

        console.print(f"[green]Synced {count} constitution items[/green]")
        return count

    def sync_feature(
        self,
        feature_number: int,
        feature_name: str,
        feature_dir: Path,
        force: bool = False
    ) -> Dict[str, int]:
        """
        Sync all artifacts for a specific feature.

        Args:
            feature_number: The feature number
            feature_name: The feature name
            feature_dir: Path to the feature directory
            force: Force re-sync

        Returns:
            Dictionary with counts
        """
        stats = {
            'artifacts': 0,
            'decisions': 0,
            'reflections': 0,
            'patterns': 0,
            'technologies': 0
        }

        artifact_types = ['spec', 'plan', 'tasks', 'research', 'data-model', 'quickstart']

        for artifact_type in artifact_types:
            artifact_path = feature_dir / f"{artifact_type}.md"
            if artifact_path.exists():
                content = artifact_path.read_text(encoding='utf-8')

                # Store artifact
                self.db.store_artifact(
                    feature_number=feature_number,
                    feature_name=feature_name,
                    artifact_type=artifact_type,
                    content=content,
                    file_path=str(artifact_path),
                    metadata=None
                )
                stats['artifacts'] += 1

                # Extract type-specific information
                if artifact_type == 'plan':
                    plan_stats = self._extract_from_plan(feature_number, content)
                    for key in plan_stats:
                        stats[key] = stats.get(key, 0) + plan_stats[key]

                elif artifact_type == 'spec':
                    spec_stats = self._extract_from_spec(feature_number, content)
                    for key in spec_stats:
                        stats[key] = stats.get(key, 0) + spec_stats[key]

        return stats

    def _extract_from_plan(self, feature_number: int, content: str) -> Dict[str, int]:
        """Extract decisions and technologies from a plan document."""
        stats = {'decisions': 0, 'technologies': 0, 'patterns': 0}

        parsed = self.parser.parse_plan(content)

        # Store decisions
        for decision in parsed['decisions']:
            self.db.store_decision(
                title=decision['title'],
                description=decision['description'],
                decision_type='architecture',
                feature_number=feature_number,
                rationale=decision.get('rationale'),
                alternatives_considered=decision.get('alternatives'),
                consequences=None
            )
            stats['decisions'] += 1

        # Store technologies
        for tech in parsed['technologies']:
            self.db.store_technology(
                feature_number=feature_number,
                category=tech['category'],
                name=tech['name'],
                version=None,
                purpose=None
            )
            stats['technologies'] += 1

        # Extract code patterns
        patterns = self.parser.extract_code_patterns(content)
        for pattern in patterns:
            # Generate a pattern name from the description
            pattern_name = pattern['description'][:100]
            self.db.store_pattern(
                name=pattern_name,
                category=pattern['type'],
                description=pattern['description'],
                problem=None,
                solution=None,
                example_code=pattern['code'],
                use_cases=None,
                anti_patterns=None
            )
            stats['patterns'] += 1

        return stats

    def _extract_from_spec(self, feature_number: int, content: str) -> Dict[str, int]:
        """Extract reflections from a spec document."""
        stats = {'reflections': 0}

        # Look for lessons learned
        lessons = self.parser.extract_lessons_learned(content)
        for lesson in lessons:
            self.db.store_reflection(
                title=lesson['text'][:100],
                description=lesson['text'],
                reflection_type=lesson['type'],
                feature_number=feature_number,
                context=None,
                outcome=None,
                action_items=None,
                tags=None
            )
            stats['reflections'] += 1

        return stats

    def sync_single_file(self, file_path: Path) -> bool:
        """
        Sync a single markdown file to the database.

        Args:
            file_path: Path to the markdown file

        Returns:
            True if successful
        """
        if not file_path.exists():
            console.print(f"[red]File not found: {file_path}[/red]")
            return False

        # Determine what type of file this is
        if file_path.name == 'constitution.md':
            self.sync_constitution()
            return True

        # Check if it's in a feature directory
        feature_info = parse_feature_path(file_path)
        if not feature_info:
            console.print(f"[yellow]Could not determine feature info from {file_path}[/yellow]")
            return False

        feature_number, feature_name = feature_info
        artifact_type = file_path.stem  # e.g., 'spec', 'plan', 'tasks'

        content = file_path.read_text(encoding='utf-8')

        # Store artifact
        self.db.store_artifact(
            feature_number=feature_number,
            feature_name=feature_name,
            artifact_type=artifact_type,
            content=content,
            file_path=str(file_path)
        )

        # Extract additional information based on type
        if artifact_type == 'plan':
            self._extract_from_plan(feature_number, content)
        elif artifact_type == 'spec':
            self._extract_from_spec(feature_number, content)

        console.print(f"[green]Synced {file_path}[/green]")
        return True

    def generate_report(self) -> None:
        """Generate and display a report of database contents."""
        console.print(Panel.fit(
            "[bold cyan]Memory Database Report[/bold cyan]",
            border_style="cyan"
        ))

        # Count artifacts by type
        artifacts = self.db.get_all_artifacts()
        artifact_counts = {}
        for artifact in artifacts:
            atype = artifact['artifact_type']
            artifact_counts[atype] = artifact_counts.get(atype, 0) + 1

        # Create artifacts table
        artifacts_table = Table(title="Artifacts", show_header=True, header_style="bold magenta")
        artifacts_table.add_column("Type", style="cyan")
        artifacts_table.add_column("Count", justify="right", style="green")

        for atype, count in sorted(artifact_counts.items()):
            artifacts_table.add_row(atype, str(count))

        console.print(artifacts_table)
        console.print()

        # Decisions
        decisions = self.db.get_decisions()
        console.print(f"[bold]Decisions:[/bold] {len(decisions)}")

        # Reflections
        reflections = self.db.get_reflections()
        console.print(f"[bold]Reflections:[/bold] {len(reflections)}")

        # Patterns
        patterns = self.db.get_patterns()
        console.print(f"[bold]Patterns:[/bold] {len(patterns)}")

        # Constitution
        constitution = self.db.get_constitution()
        console.print(f"[bold]Constitution Items:[/bold] {len(constitution)}")

        # Technologies
        tech_stack = self.db.get_technology_stack()
        console.print(f"[bold]Technologies:[/bold] {len(tech_stack)}")


def export_to_markdown(db: MemoryDB, output_dir: Path) -> None:
    """
    Export database contents to markdown files.

    Args:
        db: The memory database
        output_dir: Directory to write markdown files
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    # Export constitution
    constitution_items = db.get_constitution()
    if constitution_items:
        constitution_path = output_dir / "constitution.md"
        with constitution_path.open('w', encoding='utf-8') as f:
            f.write("# Project Constitution\n\n")

            # Group by section
            sections = {}
            for item in constitution_items:
                section = item['section']
                if section not in sections:
                    sections[section] = []
                sections[section].append(item)

            for section_name, items in sorted(sections.items()):
                f.write(f"## {section_name.title()}\n\n")
                for item in sorted(items, key=lambda x: -x['priority']):
                    f.write(f"### {item['title']}\n\n")
                    f.write(f"{item['content']}\n\n")

        console.print(f"[green]Exported constitution to {constitution_path}[/green]")

    # Export decisions
    decisions = db.get_decisions()
    if decisions:
        decisions_path = output_dir / "decisions.md"
        with decisions_path.open('w', encoding='utf-8') as f:
            f.write("# Architectural Decisions\n\n")

            for decision in decisions:
                f.write(f"## {decision['title']}\n\n")
                f.write(f"**Type:** {decision['decision_type']}\n\n")
                f.write(f"**Status:** {decision['status']}\n\n")
                f.write(f"{decision['description']}\n\n")

                if decision['rationale']:
                    f.write(f"**Rationale:** {decision['rationale']}\n\n")

                if decision['alternatives_considered']:
                    f.write("**Alternatives Considered:**\n\n")
                    for alt in decision['alternatives_considered']:
                        f.write(f"- {alt}\n")
                    f.write("\n")

                if decision['consequences']:
                    f.write(f"**Consequences:** {decision['consequences']}\n\n")

                f.write("---\n\n")

        console.print(f"[green]Exported decisions to {decisions_path}[/green]")

    # Export patterns
    patterns = db.get_patterns()
    if patterns:
        patterns_path = output_dir / "patterns.md"
        with patterns_path.open('w', encoding='utf-8') as f:
            f.write("# Implementation Patterns\n\n")

            for pattern in patterns:
                f.write(f"## {pattern['name']}\n\n")
                f.write(f"**Category:** {pattern['category']}\n\n")
                f.write(f"**Usage Count:** {pattern['usage_count']}\n\n")
                f.write(f"**Success Rate:** {pattern['success_rate']:.1%}\n\n")
                f.write(f"{pattern['description']}\n\n")

                if pattern['problem']:
                    f.write(f"**Problem:** {pattern['problem']}\n\n")

                if pattern['solution']:
                    f.write(f"**Solution:** {pattern['solution']}\n\n")

                if pattern['example_code']:
                    f.write("**Example:**\n\n")
                    f.write(f"```\n{pattern['example_code']}\n```\n\n")

                f.write("---\n\n")

        console.print(f"[green]Exported patterns to {patterns_path}[/green]")

    # Export reflections
    reflections = db.get_reflections()
    if reflections:
        reflections_path = output_dir / "reflections.md"
        with reflections_path.open('w', encoding='utf-8') as f:
            f.write("# Reflections and Lessons Learned\n\n")

            # Group by type
            by_type = {}
            for reflection in reflections:
                rtype = reflection['reflection_type']
                if rtype not in by_type:
                    by_type[rtype] = []
                by_type[rtype].append(reflection)

            for rtype, items in sorted(by_type.items()):
                f.write(f"## {rtype.replace('_', ' ').title()}\n\n")
                for item in items:
                    f.write(f"### {item['title']}\n\n")
                    f.write(f"{item['description']}\n\n")

                    if item['context']:
                        f.write(f"**Context:** {item['context']}\n\n")

                    if item['outcome']:
                        f.write(f"**Outcome:** {item['outcome']}\n\n")

                    if item['action_items']:
                        f.write("**Action Items:**\n\n")
                        for action in item['action_items']:
                            f.write(f"- {action}\n")
                        f.write("\n")

                    f.write("---\n\n")

        console.print(f"[green]Exported reflections to {reflections_path}[/green]")
