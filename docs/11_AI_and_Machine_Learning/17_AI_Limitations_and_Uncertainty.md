# AI Limitations and Uncertainty

| Field | Value |
|---|---|
| Document ID | PLAN-AI-17 |
| Title | AI Limitations and Uncertainty |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-07, SEC-AI (DEC-014) |

## AI limitations and uncertainty rules

1. AI results are screening aids only. Never label an output a confirmed agronomic diagnosis.
2. Every result shows confidence. Below the recorded threshold, the result is abstain with a reason.
3. Unsupported crop image, unsupported task input or bad image quality gives abstain, not a guess.
4. Pest detection: no detection is never shown as "no pest"; use unable to assess or low confidence.
5. Fertilizer advice needs crop, growth stage and required soil test fields; crop name alone is rejected.
6. Advisory text comes only from stored, verified sources with citation and status. If no verified entry exists, say guidance is not available.
7. No pesticide dose or product prescription from image input. Chemical content needs label compliance, local regulation warning and human verification.
8. No accuracy, precision, recall or dataset size figures are reported here or anywhere before real training and evaluation. Only measured results from real runs are recorded.
9. Data source labels are preserved; AI output cannot change measured or simulated status.
10. Human review is required for agronomic decisions.

Source rules: FT-DOC-07 M19–M22; `15_Security_and_Privacy/11_AI_AND_ML_SECURITY.md`; FT-DOC-43 (Batch 6).

## Sources and status

- Source: FT-DOC-07, SEC-AI. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
