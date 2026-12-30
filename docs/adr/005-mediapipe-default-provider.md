# ADR 005: MediaPipe as Default Face Analysis Provider

## Status
Accepted

## Context
CUTORA needs face geometry measurements. Options include MediaPipe (open-source, self-hosted) and paid APIs like YouCam.

## Decision
Use MediaPipe Face Landmarker as the default provider. It runs on our servers, so photos never leave our infrastructure.

## Consequences
- No per-call fees for face analysis.
- Customer face photos stay on our infrastructure.
- A paid provider (YouCam) can be added behind the same interface later.
- Requires enough compute on the AI service instance for the model.
