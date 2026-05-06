# Security Checklist

## Injection Risks (CRITICAL)
- No raw string formatting in SQL queries — always use parameterized queries or an ORM
- No `eval()` or `exec()` on user-supplied input
- No `subprocess` calls with shell=True and user input
- Validate and sanitize all inputs at system boundaries

## Secrets & Credentials (CRITICAL)
- No hardcoded API keys, passwords, tokens, or secrets in source code
- All secrets must come from environment variables or a secrets manager
- `.env` files must never be committed — ensure `.gitignore` covers them
- No secrets in log output

## Authentication & Authorization (MAJOR)
- All endpoints must verify authentication before processing
- Authorization checks must be explicit — never assume caller is authorized
- Passwords must be hashed with bcrypt or argon2 — never plain text or MD5/SHA1
- JWTs must have expiry (`exp` claim) and be validated on every request
- Session tokens must be invalidated on logout

## Data Exposure (MAJOR)
- API responses must never return full user objects — return only required fields
- Paginate large result sets — never return unbounded lists
- Sensitive fields (password, token) must be excluded from serialization

## Dependencies (MAJOR)
- No known-vulnerable package versions
- No packages that haven't been updated in 2+ years without justification

## Logging (MINOR)
- Never log passwords, tokens, or PII
- Log all authentication failures with IP and user identifier
- Log all authorization failures

## File Operations (MAJOR)
- Never use user input directly as a file path — validate and restrict to allowed directories
- No path traversal: check that resolved path starts with the expected base directory

## Common Vulnerabilities (Reference)
- XSS: escape all user content before rendering in HTML
- CSRF: use CSRF tokens on state-changing endpoints
- SSRF: never fetch URLs from user input without allowlist
- Open redirect: validate redirect URLs against allowlist
