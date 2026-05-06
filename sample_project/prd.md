# PRD: User Authentication Service

## Overview
Build a user authentication service that allows users to register, log in, and reset their passwords.

## Functional Requirements

1. **Registration**: Users can register with email and password
2. **Login**: Users can log in with email and password; receive a JWT token on success
3. **Password Reset**: Users can request a password reset via email
4. **Session Expiry**: JWT tokens must expire after 30 minutes
5. **Error Messages**: Invalid login attempts must show a descriptive error message to the caller
6. **Rate Limiting**: After 5 failed login attempts, the account must be locked for 15 minutes

## Non-Functional Requirements

- Passwords must never be stored in plain text
- All endpoints must return JSON responses
- API must handle up to 1000 requests/second
