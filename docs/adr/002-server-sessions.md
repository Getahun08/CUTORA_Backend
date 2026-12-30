# ADR 002: Server-Side Django Sessions

## Status
Accepted

## Context
The app needs authentication that can be instantly revoked on logout, password change, or a security event. JWT refresh-token rotation is complex and error-prone.

## Decision
Use Django server-side sessions stored in Secure, HttpOnly, SameSite=Lax cookies, with Django CSRF protection. No tokens in localStorage or sessionStorage.

## Consequences
- Sessions can be killed instantly on the server.
- No refresh-rotation code to get wrong.
- Requires the web app and API to share a registered domain (same-site cookies).
- Slightly more server-side state than stateless JWTs.
