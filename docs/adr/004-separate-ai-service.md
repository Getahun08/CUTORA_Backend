# ADR 004: Separate Private AI Service

## Status
Accepted

## Context
Face analysis uses heavy imaging libraries (MediaPipe, OpenCV). Bundling them into the Django API image increases its size and couples scaling.

## Decision
Run face analysis in a separate FastAPI service on Render's private network, behind a `FaceAnalysisProvider` interface. The service has no public address.

## Consequences
- Heavy imaging libraries stay out of the API container.
- The AI service scales independently.
- The provider interface allows swapping MediaPipe for a paid API without touching business logic.
- Adds one more service to deploy and monitor.
