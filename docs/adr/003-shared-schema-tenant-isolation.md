# ADR 003: Shared Schema with Tenant Isolation

## Status
Accepted

## Context
CUTORA serves many small shops. Per-shop schemas are costly to migrate and manage. Data must never leak between shops.

## Decision
One shared database schema. Every tenant table has `shop_id NOT NULL`. Composite foreign keys prevent cross-shop references. A `ShopScopedViewSet` base class filters by the shop in the URL and checks membership. Objects outside the user's shops return 404.

## Consequences
- Simple to operate; one migration covers all shops.
- Isolation is enforced in code, constraints, and an automated cross-shop test suite.
- Postgres row-level security can be added later as a second layer.
