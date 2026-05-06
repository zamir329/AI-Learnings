# Knowledge Base — Table of Contents

Use this file first to decide which file to read based on the review task.

## Files Available

| File | When to read |
|------|-------------|
| `python_standards.md` | Checking Python code: naming, type hints, imports, error handling |
| `typescript_nestjs_standards.md` | Checking TypeScript/NestJS code: DTOs, guards, services, Prisma |
| `security_checklist.md` | Checking for injection, secrets, auth issues — applies to all languages |
| `review_guidelines.md` | Understanding severity levels and review format |
| `common_antipatterns.md` | Identifying bad patterns: god classes, magic numbers, N+1 queries, etc. |

## Decision Guide

- Python code quality → read `python_standards.md` first
- TypeScript/NestJS code quality → read `typescript_nestjs_standards.md` first
- Security concerns → read `security_checklist.md` (language-agnostic)
- Not sure how to rate severity → read `review_guidelines.md`
- Smells something wrong but can't name it → read `common_antipatterns.md`
- Always read `review_guidelines.md` before writing your final review output
