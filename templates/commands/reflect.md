---
description: Capture reflections and lessons learned
handoffs:
  - sync
scripts:
  bash: |
    #!/bin/bash
    # This command helps capture reflections and lessons learned
    echo "Use this command to capture reflections after implementing a feature"
  powershell: |
    # This command helps capture reflections and lessons learned
    Write-Output "Use this command to capture reflections after implementing a feature"
---

# Reflect: Capture Lessons Learned

You are helping capture reflections, lessons learned, and insights from the development process.

## Context

Reflection is a critical part of continuous improvement. After implementing features, we capture:
- **Lessons Learned**: What worked well and what didn't
- **Challenges**: Problems encountered and how they were solved
- **Recommendations**: Actionable advice for future work
- **Patterns**: Successful approaches that can be reused
- **Decisions**: Why certain choices were made

All reflections are stored in the memory database for future reference and learning.

## Your Task

Guide the user through a reflection process to capture valuable insights:

### 1. Feature Context

Ask the user:
- Which feature number are you reflecting on? (e.g., 1, 2, 3)
- What was the feature name/goal?
- What was the overall outcome? (successful, partially successful, needs improvement)

### 2. Lessons Learned

Ask the user to identify:
- **What went well**: Approaches, tools, or techniques that were effective
- **What could be improved**: Areas where challenges arose
- **Surprises**: Unexpected findings or results
- **Would do differently**: Things to change for next time

For each lesson, capture:
- **Title**: Brief summary (1 line)
- **Description**: Detailed explanation
- **Context**: What was happening when this occurred
- **Outcome**: What resulted from this
- **Action Items**: Specific takeaways for future work

### 3. Challenges and Solutions

For each challenge encountered:
- **Title**: Brief description of the challenge
- **Description**: Full details of what made it challenging
- **Context**: When/where the challenge occurred
- **Solution**: How it was resolved (if resolved)
- **Outcome**: Result of the solution
- **Tags**: Categorize (e.g., "technical-debt", "performance", "tooling")

### 4. Implementation Patterns

Identify any successful patterns used:
- **Pattern Name**: Descriptive name
- **Category**: Type (code, architecture, process, etc.)
- **Problem**: What problem does it solve?
- **Solution**: How to apply the pattern
- **Example Code**: Code snippet if applicable
- **When to Use**: Situations where this pattern applies
- **When NOT to Use**: Anti-patterns or situations to avoid

### 5. Store Reflections

Once you've gathered the reflection information, create a reflection document:

```markdown
# Reflection: [Feature Name]

**Feature Number**: [number]
**Date**: [current date]
**Status**: [successful/partial/needs-improvement]

## Lessons Learned

### [Lesson Title]
**Type**: lesson_learned

**Description**: [full description]

**Context**: [what was happening]

**Outcome**: [what resulted]

**Action Items**:
- [actionable takeaway 1]
- [actionable takeaway 2]

## Challenges

### [Challenge Title]
**Type**: challenge

**Description**: [full description]

**Solution**: [how it was resolved]

**Tags**: [tag1, tag2]

## Patterns Identified

### [Pattern Name]
**Category**: [code/architecture/process]

**Problem**: [what it solves]

**Solution**: [how to apply]

**Example**:
```[language]
[code example]
```

**Use Cases**:
- [when to use 1]
- [when to use 2]

## Recommendations

- [Recommendation 1]
- [Recommendation 2]
```

Save this as `specs/[NUMBER]-[FEATURE]/reflection.md`

### 6. Sync to Database

After creating the reflection document, instruct the user to sync it:

```bash
specify sync specs/[NUMBER]-[FEATURE]/reflection.md
```

Or sync all documents:

```bash
specify sync
```

### 7. Update Pattern Database

If any patterns were identified, record their application:
- Pattern ID (from database)
- Feature number
- Success (true/false)
- Notes about the application

## Prompts for Reflection

Use these questions to guide the reflection:

**Understanding**:
- "What did you learn about the problem domain?"
- "Were there any gaps in the initial specification?"
- "What would you add to the spec next time?"

**Technical**:
- "What technical decisions worked well?"
- "What would you change about the architecture?"
- "Were there any performance/security concerns?"

**Process**:
- "Did the tasks breakdown match reality?"
- "Were there any unexpected dependencies?"
- "How accurate were the time estimates?"

**Collaboration**:
- "Were there any communication challenges?"
- "What documentation would have helped?"
- "What should future developers know?"

**Tools & Technology**:
- "Did the chosen technologies work well?"
- "Were there any tooling issues?"
- "What libraries/frameworks would you recommend?"

## Example Reflection Session

```
You: "Let's capture reflections for this feature. Which feature number?"
User: "Feature 5 - user authentication"

You: "Great! How would you rate the outcome - successful, partially successful, or needs improvement?"
User: "Successful"

You: "Excellent! Let's start with lessons learned. What went really well?"
User: "Using JWT tokens was straightforward, and the middleware pattern made it easy to protect routes."

You: "That's a great pattern! Let me capture that..."
[Create reflection entry]

You: "What challenges did you face?"
User: "Token expiration handling was tricky - had to implement refresh tokens."

You: "Good insight. How did you solve it?"
User: "Added a refresh token endpoint and client-side logic to retry failed requests."

[Continue gathering reflections...]

You: "I've created a reflection document at specs/5-user-authentication/reflection.md.
Let's sync it to the database: specify sync"
```

## Database Integration

The reflections will be stored in the database with:
- Full-text search indexing for easy retrieval
- Links to feature numbers for traceability
- Tags for categorization
- Action items for follow-up

Use these commands to access reflections later:

```bash
# Search reflections
specify search "authentication challenges"

# View database report
specify report

# Export reflections to markdown
specify export memory/export
```

## Best Practices

1. **Reflect Soon After**: Capture reflections while details are fresh
2. **Be Specific**: Include concrete examples and details
3. **Action-Oriented**: Always include actionable takeaways
4. **Tag Appropriately**: Use consistent tags for easy searching
5. **Update Patterns**: Record successful patterns for reuse
6. **Link to Features**: Always tie reflections to specific feature numbers
7. **Share Learnings**: Export and share reflection summaries with the team

## Next Steps

After reflection:
1. Sync the reflection document to the database
2. Review similar past reflections: `specify search "similar topic"`
3. Update constitution if new principles emerged
4. Share key learnings with the team
5. Plan improvements for the next iteration

Remember: **Reflection is how we turn experience into expertise!**
