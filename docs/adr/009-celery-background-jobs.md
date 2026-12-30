# ADR 009: Celery with Render Key Value as Broker

## Status
Accepted

## Context
CUTORA needs background processing for email, reminders, AI job orchestration, thumbnail generation, and retention purges.

## Decision
Use Celery with Render Key Value (Redis-compatible) as broker. Celery beat handles scheduled tasks like reminders and retention purges.

## Consequences
- Mature retry and scheduling support.
- The same Redis later carries WebSocket messages via Django Channels.
- One more Render service (the worker) to deploy.
