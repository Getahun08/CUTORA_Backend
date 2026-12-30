# ADR 006: Rule-Based Recommendations

## Status
Accepted

## Context
No training data exists yet. Recommendations must be explainable and auditable, and barbers should stay in control of what "suits" means.

## Decision
Recommendations come from rules plus face-fit tags that barbers set on each style, computed in Django. No machine learning model.

## Consequences
- Results are explainable ("adds height on top, which balances a wider face").
- Barbers control the tagging and can adjust recommendations.
- A trained model can replace or augment the rules later when enough data exists.
