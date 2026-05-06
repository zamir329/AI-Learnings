# Code Review Guidelines

## Severity Levels

| Severity | Definition | Must block merge? |
|----------|-----------|------------------|
| `critical` | Security vulnerability, data loss risk, broken functionality | Yes |
| `major` | Significant quality issue, likely to cause bugs in production | Yes |
| `minor` | Code quality issue, deviation from standards, but not a bug risk | No |
| `suggestion` | Improvement idea, style preference, optimization opportunity | No |

## Requirements Compliance Status

| Status | Definition |
|--------|-----------|
| `met` | Code clearly implements the requirement |
| `partial` | Requirement is partly implemented — core path works but edge cases missing |
| `missing` | No implementation found for this requirement |
| `unclear` | Requirement is ambiguous; cannot determine if implemented |

## How to Write Good Review Comments

### Do
- Reference the exact file and line number
- Quote the specific code that is problematic
- Explain WHY it is an issue, not just WHAT is wrong
- Provide a concrete suggested fix
- Reference the relevant rule (e.g., `security_checklist.md#secrets`)

### Don't
- Flag style issues as critical
- Leave vague comments like "this is bad" without explanation
- Suggest refactors unrelated to the ticket scope
- Comment on things that are correct just to seem thorough

## Overall Score Guidelines

| Score | Meaning |
|-------|---------|
| 90–100 | Excellent — minor suggestions only |
| 75–89 | Good — some minor issues, approvable |
| 60–74 | Acceptable — needs minor fixes before merge |
| 40–59 | Needs work — major issues present |
| 0–39 | Block — critical issues or significant missing requirements |

## Requirements Coverage

Before rating code quality, always check requirements first:
1. Extract all acceptance criteria from the Jira ticket
2. Map each requirement to the relevant file/function
3. Flag missing requirements as `missing` — these are always at least `major` severity
4. PRD functional requirements carry the same weight as Jira ACs
5. TRD architecture decisions — deviations are `major` unless justified in comments
