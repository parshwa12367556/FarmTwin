# FT-DOC-02 – Problem Statement

| Field | Value |
|---|---|
| Document ID | FT-DOC-02 |
| Title | Problem Statement |
| Version | 0.1.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial draft (Batch 1) |

## 1. Purpose

This document states the problem FarmTwin addresses. It is written without external statistics. Any figure added later must cite a real, dated source and be marked `To be verified`.

## 2. Problem context

Small and medium farmers manage crops with limited tools. Field conditions change through the day: soil dries, temperature rises, pests appear and leaves change colour. Many of these changes are noticed late. The response is often a full-field action (water the whole plot, apply a standard fertilizer, spray a pesticide) rather than a targeted action.

Three things make the problem harder:

1. **No continuous data.** A farmer sees the field at walking speed, not as a live record.
2. **Advice is generic.** Fertilizer and pesticide advice often depends on crop name only and ignores soil test data, growth stage and local conditions.
3. **Labor and cost.** Walking the field for observation and operating irrigation take time. Motorized tools and reliable advice cost money.

## 3. Problem themes

| ID | Problem | Effect on the farmer | FarmTwin response | Module |
|---|---|---|---|---|
| PR-01 | Soil and weather conditions are measured rarely or not at all. | Irrigation and field work are based on habit, not data. | Continuous sensor telemetry with history and thresholds. | M04, M05, M14 |
| PR-02 | Water is applied to a whole plot, often more than needed. | Waste of water and power; uneven moisture. | Threshold irrigation with tank, flow and time limits. | M08, M09 |
| PR-03 | Crop disease and pests are found late. | More damage, more chemical use. | Photo-based AI screening with confidence and abstain. | M19, M20 |
| PR-04 | Nutrient deficiency is confused with disease or with poor water supply. | Wrong treatment; wasted money. | Separate deficiency classifier and soil-based fertilizer advice. | M21 |
| PR-05 | Pest and disease advice is informal and not traceable. | Unsafe or wrong treatment. | Advisory from verified documented sources only. | M22 |
| PR-06 | Fertilizer advice ignores soil tests and growth stage. | Over- or under-application. | Recommendation requires soil data, crop and growth stage. | M21 |
| PR-07 | The rover has no safe remote control or stop. | Risk of injury or damage. | E-stop, obstacle stop, timeout stop, interlocks and ACK. | M06, M17 |
| PR-08 | No live view of the machine and field state. | Hard to explain or trust the system. | Web dashboard and live 3D Digital Twin. | M03, M11 |
| PR-09 | Battery and solar state are unknown. | Sudden stop in the field. | Battery and solar monitoring with low-battery protection. | M10 |
| PR-10 | Records for a report are hard to collect. | No evidence for decisions. | Historical data, analytics and export. | M14, M15 |

## 4. Who has the problem

| Stakeholder | Problem they feel |
|---|---|
| Farmer / farm operator | Time, water, input costs, late detection of crop problems. |
| Student / developer | Needs one integrated, demonstrable system across IoT, AI and web. |
| Agronomy advisor or teacher | Needs traceable advice and honest limits of AI. |
| Academic evaluator | Needs evidence, traceability and safe behaviour. |
| Demo audience | Needs a clear live view of what the system measures and decides. |

## 5. Problem boundaries

FarmTwin does **not** claim to solve:

- Full agronomic diagnosis. A person must confirm disease and treatment.
- Automatic chemical spraying. The system never sprays chemicals.
- Fully autonomous navigation in open fields. Obstacle stop and remote control are in scope; path planning is not.
- Large-scale multi-farm management. One rover, one dashboard, seven crops.
- Market price prediction, yield prediction or finance.

## 6. Key constraints from the problem

1. The solution must work in steps: simulated data first, then real hardware.
2. It must be low-cost and made from generally available parts.
3. It must be safe by default: stop is the safe state.
4. It must be honest about AI limits and show confidence.
5. It must run on an 8 GB laptop and be manageable by one developer.

## 7. Problem statement (condensed)

Farmers act on incomplete and late information about soil, weather, pests and crop health. This leads to wasted water, wrong or unnecessary inputs and avoidable crop loss. A low-cost rover that measures field conditions, applies threshold irrigation safely, supports photo-based AI screening with clear confidence, and gives soil-based, source-backed advice would help. FarmTwin proposes this integrated system for seven crops, built first on simulated data and later on real hardware.

## 8. Open items

| Ref | Item |
|---|---|
| OQ-004 | Source of verified advisory content. |
| OQ-002 | Growth stage definitions per crop. |
| ASM-008 | Availability of licensed datasets. |

Any field statistics added to this document must be cited and marked `To be verified`.
