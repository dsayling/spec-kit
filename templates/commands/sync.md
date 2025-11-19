---
description: Sync markdown documents to the memory database
handoffs: []
scripts:
  bash: |
    #!/bin/bash
    # This command syncs markdown documents to the memory database
    # Run: specify sync
    echo "To sync all documents, run: specify sync"
    echo "To sync a specific file, run: specify sync <file-path>"
    echo "To force re-sync, run: specify sync --force"
  powershell: |
    # This command syncs markdown documents to the memory database
    # Run: specify sync
    Write-Output "To sync all documents, run: specify sync"
    Write-Output "To sync a specific file, run: specify sync <file-path>"
    Write-Output "To force re-sync, run: specify sync --force"
---

# Sync Documents to Memory Database

You are helping to sync markdown documents to the SQLite memory database.

## Context

The spec-kit project maintains a SQLite database (`memory/spec-kit.db`) that serves as the source of truth for:
- **Artifacts**: spec.md, plan.md, tasks.md, research.md, etc.
- **Decisions**: Architectural and design decisions extracted from plans
- **Reflections**: Lessons learned, challenges, and recommendations
- **Patterns**: Implementation patterns identified in code examples
- **Constitution**: Project principles and governance rules
- **Technology Stack**: Technologies used across features

## Your Task

1. **Identify Files to Sync**:
   - If the user specifies a file, sync that file only
   - Otherwise, scan the `specs/` directory for all feature directories
   - Always sync `memory/constitution.md` if it exists

2. **Parse and Extract Information**:
   - Read the markdown content
   - Extract structured information based on file type:
     - **spec.md**: User stories, requirements, success criteria
     - **plan.md**: Decisions, technologies, architecture, research findings
     - **tasks.md**: Task breakdown and phases
     - **constitution.md**: Principles, governance, constraints
   - Extract code patterns from any markdown files containing code blocks

3. **Store in Database**:
   - Use the `specify sync` command to sync files
   - The sync process will:
     - Store full artifact content
     - Extract and store decisions from plan.md
     - Extract and store reflections/lessons
     - Extract and store code patterns
     - Update the full-text search index

4. **Report Results**:
   - Show counts of synced items
   - Optionally display a database report with `--report` flag

## Commands

```bash
# Sync all documents
specify sync

# Sync with force (re-sync even if unchanged)
specify sync --force

# Sync and show report
specify sync --report

# Sync a specific file
specify sync specs/1-feature-name/plan.md

# Show database report
specify report

# Search the database
specify search "authentication"
```

## Database Schema

The database includes the following tables:
- `artifacts` - Full markdown content with change detection
- `decisions` - Architectural/design decisions with rationale
- `reflections` - Lessons learned, challenges, recommendations
- `patterns` - Implementation patterns with examples
- `constitution` - Project principles and rules
- `technology_stack` - Technologies used per feature
- `content_search` - FTS5 full-text search index

## Best Practices

1. **Sync After Changes**: Run `specify sync` after creating or updating any markdown documents
2. **Verify with Report**: Use `specify report` to verify what's in the database
3. **Search Before Creating**: Use `specify search` to find existing patterns/decisions before creating new ones
4. **Export for Review**: Use `specify export` to generate markdown summaries from the database

## Next Steps

After syncing, you can:
- Use `/speckit.reflect` to capture lessons learned
- Use `specify search` to find relevant information
- Query the database directly in your code using the `MemoryDB` class
- Export database contents to markdown for review

## Important Notes

- The database is the source of truth - agents read from it by default
- Markdown files remain human-editable
- Changes to markdown files must be synced to the database
- The sync process detects changes using content hashing
- Full-text search enables semantic queries across all content
