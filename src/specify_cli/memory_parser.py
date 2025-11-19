"""
Utilities for parsing markdown documents and extracting structured information.

This module provides functions to:
- Parse spec.md, plan.md, tasks.md files
- Extract architectural decisions from planning documents
- Identify implementation patterns
- Extract technology stack information
- Generate structured data for database storage
"""

import re
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path


class MarkdownParser:
    """Parse markdown documents and extract structured information."""

    @staticmethod
    def parse_spec(content: str) -> Dict[str, Any]:
        """
        Parse a spec.md file and extract structured data.

        Args:
            content: The markdown content

        Returns:
            Dictionary with extracted information
        """
        result = {
            'user_stories': [],
            'requirements': [],
            'success_criteria': [],
            'edge_cases': []
        }

        # Extract user stories (format: "As a... I want... So that...")
        user_story_pattern = r'(?:^|\n)(?:-|\*|\d+\.)\s*(?:\*\*)?As\s+a[n]?\s+(.+?)(?:\*\*)?,?\s+I\s+want\s+(.+?)(?:,|\.)?\s+(?:so\s+that|to)\s+(.+?)(?:\.|$)'
        for match in re.finditer(user_story_pattern, content, re.IGNORECASE | re.MULTILINE):
            result['user_stories'].append({
                'actor': match.group(1).strip(),
                'action': match.group(2).strip(),
                'benefit': match.group(3).strip()
            })

        # Extract requirements (lines starting with priority markers)
        req_pattern = r'(?:^|\n)(?:-|\*|\d+\.)\s*(?:\[)?(?:P[0-3]|HIGH|MEDIUM|LOW)(?:\])?\s*[:\-]?\s*(.+?)(?:\n|$)'
        for match in re.finditer(req_pattern, content, re.MULTILINE):
            req_text = match.group(1).strip()
            if req_text and not req_text.startswith('As a'):  # Skip user stories
                result['requirements'].append(req_text)

        # Extract success criteria (usually in a dedicated section)
        success_section = re.search(
            r'##\s*Success\s+Criteria\s*\n(.*?)(?:\n##|\Z)',
            content,
            re.IGNORECASE | re.DOTALL
        )
        if success_section:
            criteria_text = success_section.group(1)
            for match in re.finditer(r'(?:^|\n)(?:-|\*|\d+\.)\s*(.+?)(?:\n|$)', criteria_text, re.MULTILINE):
                criterion = match.group(1).strip()
                if criterion:
                    result['success_criteria'].append(criterion)

        return result

    @staticmethod
    def parse_plan(content: str) -> Dict[str, Any]:
        """
        Parse a plan.md file and extract structured data.

        Args:
            content: The markdown content

        Returns:
            Dictionary with decisions, technologies, and architecture info
        """
        result = {
            'decisions': [],
            'technologies': [],
            'architecture': {},
            'research_findings': []
        }

        # Extract technology stack
        # Look for patterns like "Language: Python", "Framework: React", etc.
        tech_patterns = [
            (r'(?:Language|Programming\s+Language)[:\s]+([^\n]+)', 'language'),
            (r'(?:Framework|Web\s+Framework)[:\s]+([^\n]+)', 'framework'),
            (r'(?:Database|Data\s+Store)[:\s]+([^\n]+)', 'database'),
            (r'(?:Library|Libraries)[:\s]+([^\n]+)', 'library'),
            (r'(?:Tool|Tools)[:\s]+([^\n]+)', 'tool'),
        ]

        for pattern, category in tech_patterns:
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                tech_name = match.group(1).strip()
                # Clean up common formatting
                tech_name = re.sub(r'\*\*|\*|`', '', tech_name)
                tech_name = tech_name.split('(')[0].strip()  # Remove explanations in parentheses

                if tech_name and tech_name.lower() not in ['tbd', 'n/a', 'none']:
                    result['technologies'].append({
                        'category': category,
                        'name': tech_name
                    })

        # Extract architectural decisions
        # Look for sections with "Decision:", "Choice:", "Approach:", etc.
        decision_patterns = [
            r'(?:^|\n)#+\s*(?:Decision|Choice|Approach)[:\s]+(.+?)\n(.*?)(?=\n#+|\Z)',
            r'(?:^|\n)(?:\*\*)?(?:Decision|Choice|Approach)[:\s]?(?:\*\*)?\s+(.+?)\n(.*?)(?=\n(?:\*\*)?(?:Decision|Choice|Approach)|\Z)',
        ]

        for pattern in decision_patterns:
            matches = re.finditer(pattern, content, re.IGNORECASE | re.DOTALL)
            for match in matches:
                title = match.group(1).strip()
                description = match.group(2).strip()

                # Try to extract rationale
                rationale_match = re.search(
                    r'(?:Rationale|Reason|Why)[:\s]+(.*?)(?=\n\n|\Z)',
                    description,
                    re.IGNORECASE | re.DOTALL
                )
                rationale = rationale_match.group(1).strip() if rationale_match else None

                # Try to extract alternatives
                alternatives_match = re.search(
                    r'(?:Alternatives|Options|Other\s+Choices)[:\s]+(.*?)(?=\n\n|\Z)',
                    description,
                    re.IGNORECASE | re.DOTALL
                )
                alternatives = []
                if alternatives_match:
                    alt_text = alternatives_match.group(1)
                    alternatives = [
                        alt.strip() for alt in re.findall(r'(?:-|\*|\d+\.)\s*(.+?)(?:\n|$)', alt_text)
                    ]

                result['decisions'].append({
                    'title': title,
                    'description': description,
                    'rationale': rationale,
                    'alternatives': alternatives
                })

        return result

    @staticmethod
    def parse_tasks(content: str) -> Dict[str, Any]:
        """
        Parse a tasks.md file and extract task information.

        Args:
            content: The markdown content

        Returns:
            Dictionary with tasks and phases
        """
        result = {
            'phases': [],
            'tasks': []
        }

        # Extract phases (usually ## headers)
        phase_pattern = r'##\s+(?:Phase\s+\d+[:\s]+)?(.+?)\n(.*?)(?=\n##|\Z)'
        for match in re.finditer(phase_pattern, content, re.DOTALL):
            phase_name = match.group(1).strip()
            phase_content = match.group(2).strip()

            # Extract tasks within phase
            task_pattern = r'(?:-|\*)\s*\[[ x]\]\s*(?:\(([^)]+)\))?\s*(.+?)(?:\n|$)'
            tasks = []
            for task_match in re.finditer(task_pattern, phase_content):
                task_id = task_match.group(1)
                task_text = task_match.group(2).strip()
                tasks.append({
                    'id': task_id,
                    'text': task_text
                })

            result['phases'].append({
                'name': phase_name,
                'tasks': tasks
            })

        return result

    @staticmethod
    def extract_code_patterns(content: str) -> List[Dict[str, Any]]:
        """
        Extract code patterns from markdown content.

        Args:
            content: The markdown content

        Returns:
            List of identified patterns
        """
        patterns = []

        # Look for code blocks with descriptions
        code_block_pattern = r'(?:^|\n)([^\n]+?)\n```(\w+)?\n(.*?)```'
        for match in re.finditer(code_block_pattern, content, re.DOTALL):
            description = match.group(1).strip()
            language = match.group(2) or 'text'
            code = match.group(3).strip()

            # Only consider it a pattern if there's a meaningful description
            if len(description) > 10 and len(code) > 20:
                # Try to identify pattern type
                pattern_type = 'code'
                if any(keyword in description.lower() for keyword in ['class', 'interface', 'type']):
                    pattern_type = 'structure'
                elif any(keyword in description.lower() for keyword in ['function', 'method', 'helper']):
                    pattern_type = 'function'
                elif any(keyword in description.lower() for keyword in ['pattern', 'approach', 'strategy']):
                    pattern_type = 'pattern'

                patterns.append({
                    'description': description,
                    'language': language,
                    'code': code,
                    'type': pattern_type
                })

        return patterns

    @staticmethod
    def extract_lessons_learned(content: str) -> List[Dict[str, Any]]:
        """
        Extract lessons learned and reflections from content.

        Args:
            content: The markdown content

        Returns:
            List of lessons/reflections
        """
        lessons = []

        # Look for explicit sections
        lesson_section_patterns = [
            r'#+\s*(?:Lessons?\s+Learned|Takeaways?|Reflections?)\s*\n(.*?)(?=\n#+|\Z)',
            r'#+\s*(?:What\s+We\s+Learned|Key\s+Insights?)\s*\n(.*?)(?=\n#+|\Z)',
        ]

        for pattern in lesson_section_patterns:
            matches = re.finditer(pattern, content, re.IGNORECASE | re.DOTALL)
            for match in matches:
                section_content = match.group(1)

                # Extract individual lessons (bullet points)
                for lesson_match in re.finditer(r'(?:-|\*|\d+\.)\s*(.+?)(?=\n(?:-|\*|\d+\.)|\Z)', section_content, re.DOTALL):
                    lesson_text = lesson_match.group(1).strip()
                    if len(lesson_text) > 10:
                        lessons.append({
                            'text': lesson_text,
                            'type': 'lesson_learned'
                        })

        # Look for challenge patterns
        challenge_patterns = [
            r'#+\s*(?:Challenges?|Issues?|Problems?)\s*\n(.*?)(?=\n#+|\Z)',
            r'(?:Challenge|Issue|Problem)[:\s]+(.+?)(?=\n\n|\Z)',
        ]

        for pattern in challenge_patterns:
            matches = re.finditer(pattern, content, re.IGNORECASE | re.DOTALL)
            for match in matches:
                challenge_text = match.group(1).strip()
                if len(challenge_text) > 10:
                    lessons.append({
                        'text': challenge_text,
                        'type': 'challenge'
                    })

        return lessons


class ConstitutionParser:
    """Parse constitution.md file into structured data."""

    @staticmethod
    def parse(content: str) -> List[Dict[str, Any]]:
        """
        Parse constitution.md and extract items.

        Args:
            content: The markdown content

        Returns:
            List of constitution items
        """
        items = []
        current_section = 'general'

        # Split by headers
        sections = re.split(r'\n##\s+(.+?)\n', content)

        # First section is usually the preamble (before any ## headers)
        if sections[0].strip():
            preamble = sections[0].strip()
            items.append({
                'section': 'preamble',
                'title': 'Preamble',
                'content': preamble,
                'priority': 100
            })

        # Process remaining sections
        for i in range(1, len(sections), 2):
            if i + 1 < len(sections):
                section_title = sections[i].strip()
                section_content = sections[i + 1].strip()

                # Determine section type
                section_type = 'general'
                if any(keyword in section_title.lower() for keyword in ['principle', 'value']):
                    section_type = 'principles'
                elif any(keyword in section_title.lower() for keyword in ['governance', 'rule', 'policy']):
                    section_type = 'governance'
                elif any(keyword in section_title.lower() for keyword in ['constraint', 'requirement', 'must']):
                    section_type = 'constraints'

                # Extract individual items (bullet points)
                item_pattern = r'(?:-|\*|\d+\.)\s*(.+?)(?=\n(?:-|\*|\d+\.)|\Z)'
                item_matches = list(re.finditer(item_pattern, section_content, re.DOTALL))

                if item_matches:
                    # Section has bullet points - each is an item
                    for match in item_matches:
                        item_text = match.group(1).strip()
                        if len(item_text) > 5:
                            # Try to extract a title from the first line
                            first_line = item_text.split('\n')[0].strip()
                            if len(first_line) < 100:
                                item_title = first_line
                                item_content = item_text
                            else:
                                item_title = first_line[:100] + '...'
                                item_content = item_text

                            items.append({
                                'section': section_type,
                                'title': item_title,
                                'content': item_content,
                                'priority': 50
                            })
                else:
                    # Entire section is one item
                    items.append({
                        'section': section_type,
                        'title': section_title,
                        'content': section_content,
                        'priority': 50
                    })

        return items


def parse_feature_path(file_path: Path) -> Optional[Tuple[int, str]]:
    """
    Extract feature number and name from a file path.

    Args:
        file_path: Path to a file in specs/NUMBER-NAME/ structure

    Returns:
        Tuple of (feature_number, feature_name) or None if not a valid path
    """
    # Look for pattern: specs/NUMBER-NAME/
    parts = file_path.parts
    for part in parts:
        match = re.match(r'(\d+)-(.+)', part)
        if match:
            feature_number = int(match.group(1))
            feature_name = match.group(2)
            return (feature_number, feature_name)

    return None


def extract_metadata_from_plan(content: str) -> Dict[str, Any]:
    """
    Extract metadata from a plan.md file.

    Args:
        content: The plan content

    Returns:
        Dictionary with metadata
    """
    metadata = {}

    # Extract project type
    project_match = re.search(r'(?:Project\s+Type|Type)[:\s]+([^\n]+)', content, re.IGNORECASE)
    if project_match:
        metadata['project_type'] = project_match.group(1).strip()

    # Extract technical context items
    context_items = ['language', 'framework', 'database', 'testing', 'deployment']
    for item in context_items:
        pattern = rf'(?:{item})[:\s]+([^\n]+)'
        match = re.search(pattern, content, re.IGNORECASE)
        if match:
            value = match.group(1).strip()
            value = re.sub(r'\*\*|\*|`', '', value)  # Clean formatting
            metadata[item] = value

    return metadata
