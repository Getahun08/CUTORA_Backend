# ADR 001: One Monorepo

## Status
Accepted

## Context
CUTORA has a Next.js web app, a Django API, a FastAPI AI service, and a shared TypeScript client package. Changes to the API contract often require matching changes in the frontend.

## Decision
Use a single repository with the layout `apps/web`, `apps/api`, `services/face-analysis`, and `packages/api-client`.

## Consequences
- One pull request can change the API contract and its client together.
- One CI pipeline validates everything.
- Developers need both Python and Node toolchains locally.
