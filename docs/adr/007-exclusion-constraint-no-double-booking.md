# ADR 007: Postgres Exclusion Constraint for No Double Booking

## Status
Accepted

## Context
Concurrent booking requests for the same barber and time slot must never produce a double booking. Application-level checks are vulnerable to race conditions.

## Decision
Use a Postgres exclusion constraint with btree_gist on `(barber_id, time range)` for active reservations. The database itself refuses an overlap.

## Consequences
- Zero double bookings, guaranteed at the database level.
- The API catches `IntegrityError` and returns 409 with fresh available slots.
- Requires the btree_gist extension, confirmed available on Neon.
