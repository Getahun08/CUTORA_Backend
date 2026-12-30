# ADR 010: API-First with Generated TypeScript Types

## Status
Accepted

## Context
The frontend and backend are separate apps. Hand-written TypeScript types drift from the API and cause runtime errors.

## Decision
drf-spectacular generates an OpenAPI schema from the Django code. openapi-typescript generates the frontend's TypeScript types from that schema. CI fails if the frontend's generated types don't match the deployed API.

## Consequences
- The API contract is the single source of truth.
- Type mismatches are caught at build time, not in production.
- Adding or changing an endpoint requires regenerating the client types.
