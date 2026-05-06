# TRD: User Authentication Service

## Architecture

- Framework: FastAPI
- Database: PostgreSQL via SQLAlchemy ORM (no raw SQL)
- Auth: JWT tokens using `python-jose` library
- Password hashing: bcrypt via `passlib`
- Token storage: stateless (no server-side session store required)

## API Contracts

### POST /register
- Request: `{ "email": str, "password": str }`
- Response 201: `{ "user_id": str, "email": str }`
- Response 400: `{ "error": str }` for validation failures

### POST /login
- Request: `{ "email": str, "password": str }`
- Response 200: `{ "access_token": str, "token_type": "bearer", "expires_in": 1800 }`
- Response 401: `{ "error": "Invalid credentials" }`

### POST /reset-password
- Request: `{ "email": str }`
- Response 200: `{ "message": "Reset email sent" }`

## Data Model

```sql
users:
  id UUID PRIMARY KEY
  email VARCHAR(255) UNIQUE NOT NULL
  hashed_password VARCHAR NOT NULL
  failed_attempts INT DEFAULT 0
  locked_until TIMESTAMP NULL
  created_at TIMESTAMP DEFAULT NOW()
```

## Security Decisions
- JWT secret loaded from environment variable `JWT_SECRET`
- Token expiry: 30 minutes (`exp` claim required)
- Passwords: bcrypt with cost factor 12
