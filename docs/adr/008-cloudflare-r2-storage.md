# ADR 008: Cloudflare R2 for All Files

## Status
Accepted

## Context
Render persistent disks are tied to one instance and lost on Free instances. CUTORA needs reliable image storage for catalog photos and private face photos.

## Decision
Use Cloudflare R2 through django-storages (S3 API). `cutora-public` for catalog images, logos and QR files (served through a CDN domain). `cutora-private` for face photos.

## Consequences
- No egress fees, which matters for image-heavy pages.
- Supports signed URLs for private face photo access.
- Uses the standard S3 API, so the storage backend is swappable.
- Render disks are never used for user content.
