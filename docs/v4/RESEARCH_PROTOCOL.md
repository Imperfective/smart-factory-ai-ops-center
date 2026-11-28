# V4 — Adaptive Decision Authority

Status: proposed protocol, not experimental results. Preserve V3 and its stored evidence unchanged.

## Research question
Can context-dependent routing between rules, optimization, learned decision models and human escalation reduce expected operational loss under a common independent safety gate?

## Design
- Common observation-only snapshot and feasible action list; no evaluation truth exposed.
- Freeze model versions, prompts, seeds, scenario splits and budget before confirmatory runs.
- Compare fixed rules, deterministic planner, always-model, static confidence threshold and adaptive routing.
- Estimate conditional incremental utility relative to the strongest deterministic baseline. Route to a model only when conservative estimated gain exceeds invocation and delay costs. Abstain on missing evidence or distribution shift.
- Safety gate remains independent and immutable. Virtual controllers only.
- Evaluate production completion, unsafe proposals and authorized commands separately, feeder trips, energy per good part, total energy, operating loss, latency, API cost, escalation and calibration.
- Use scenario-grouped development/calibration/test splits, paired seeds, cluster bootstrap and prespecified primary outcome. Keep mock results separate from real API results.
- Candidate registry must record provider, exact model ID, official documentation, verification date, availability, license, confidence semantics and price. Do not treat LLM self-reported confidence as calibrated probability.
- No claim of novelty until literature review of selective prediction, learning to defer, algorithm selection and runtime assurance.

## UI
Add a separate V4 research view with model registry, policy comparison, risk/uncertainty inputs, experiment configuration and provenance. Label simulations and mock outputs explicitly. Never expose credentials in browser code. No automatic paid API calls from demo.
