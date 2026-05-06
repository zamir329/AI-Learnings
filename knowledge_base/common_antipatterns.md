# Common Anti-Patterns

## God Class
- A class that does too many unrelated things
- Sign: class has 10+ methods spanning multiple domains
- Fix: split into focused single-responsibility classes

## Magic Numbers & Strings
- Unexplained numeric or string literals in logic
- Bad: `if attempts > 3:` / Good: `MAX_LOGIN_ATTEMPTS = 3`
- Bad: `status == "active"` / Good: `status == UserStatus.ACTIVE`

## Mutable Default Arguments
- Python gotcha: default mutable args are shared across calls
- Bad: `def fn(items=[]):`
- Good: `def fn(items: list | None = None): items = items or []`

## Ignoring Return Values
- Calling a function that returns an error/status and not checking it
- Especially dangerous with file ops, DB writes, API calls

## Catch-All Exception Handling
- `except Exception: pass` hides bugs silently
- Always catch specific exceptions; always log or re-raise

## N+1 Query Problem
- Running a DB query inside a loop
- Bad: for each user, query their orders separately
- Good: fetch all orders in one query, group in Python

## Deeply Nested Code (Arrow Anti-pattern)
- More than 3 levels of nesting makes logic hard to follow
- Fix: early returns, extract helper functions, use guard clauses

## Premature Optimization
- Complex caching, micro-optimization before profiling shows a bottleneck
- Write clear code first; optimize only after measurement

## Boolean Trap
- Functions that take a boolean flag to switch behavior
- Bad: `process_user(user, True)` — what does True mean?
- Good: two separate functions or an enum parameter

## Dead Code
- Commented-out code, unreachable branches, unused imports/variables
- Remove; git history preserves it if needed

## Hardcoded Configuration
- Environment-specific values (URLs, ports, timeouts) in source code
- Fix: move to environment variables or config files

## Missing Input Validation
- Trusting caller-supplied data without validation at system boundaries
- Always validate: type, range, length, format at API entry points
