# Pre-registration — Study 2: architecture versus model in gated supervisory control

Confirmatory closed-loop simulation study for the manuscript "Architecture versus Model in Gated Supervisory Control: A Paired Closed-Loop Simulation Study of a Decision AI in Smart Factory Operations".

Frozen: 2026-12-22 (document text, code and seed list below). Code base: repository `Imperfective/smart-factory-ai-ops-center`, commit `70e8392e` ("Research release 2026-11-11"), plus `study2_plant.patch`.

## 1. What had been seen when this was frozen

- Study 1 (reported in the manuscript): 310 scenario seeds (all below 100,000), nine modes, with interim extension from 280 to 420 pairs.
- Development of the study-2 settings: 60 of the study-1 seeds x 2 loads, rule-based modes only (R0, R1, R1s, R3r, R4r, R5). Results are in section 10. One setting (the 1 % count allowance of the plan-secured stop) was added after a first development run on the same 60 seeds.
- Model modes (R2, R3, R4) had not been run under the study-2 settings with the real decision model. A mock decision provider was run on 10 study-1 seeds to check that the code path works.
- No confirmatory seed (section 5) had been run in any mode.
- The energy hypothesis H4 and the energy split (sections 2, 6) were added on 2026-12-22 after the development energy results of section 10 had been seen, and before any confirmatory run.

## 2. Questions and hypotheses

The study separates the contribution of the architecture (validated evidence, full safety gate, validated transport, live feeder headroom and network context) from the contribution of the decision model placed inside it. Primary outcome: plan completion (section 6).

- **H1 — architecture, same decision rules.** R4r completes the plan more often than R1s.
- **H2 — model inside the architecture.** R4 versus R4r. Two-sided; no direction predicted.
- **H3 — model alone.** R2 versus R1. Two-sided; no direction predicted.

- **H4 — energy (key secondary).** R4r uses less energy than R1s (a) per good part and (b) per shift. Two tests, Holm-corrected over the two.

Holm correction over H1–H3 (family-wise alpha 0.05, two-sided). For H2 and H3 an equivalence statement is made only if the 90 % CI of the paired difference lies inside +/- 0.03 (smallest effect of interest; it is the size of the R4 - R4r difference that did not replicate in study 1).

Interpretation fixed in advance:
- "The gain comes from the architecture, not from the model" is claimed only if H1 is significant after Holm **and** H2 and H3 are both equivalent within +/- 0.03.
- If H2 or H3 is significant after Holm, the model's contribution is reported with its sign, whatever the sign.
- If H2 or H3 is neither significant nor equivalent, it is reported as inconclusive.
- If H1 is not significant, the study-1 architecture result is reported as not confirmed under the revised plant.
- An energy saving of the architecture is claimed only for the part of H4 that is significant after Holm; with the plan-secured stop, energy per shift is compared at nearly equal output.

## 3. Modes

| Mode | Detection | Decision maker | Evidence validation, full gate, validated transport | Live feeder headroom, network context | Stabilisation wait |
|---|---|---|---|---|---|
| R0 | fixed thresholds | fixed rules | no | no | no |
| R1 | statistical (EWMA) + forecast | fixed rules | no | no | no |
| R1s | as R1 | fixed rules | no | no | yes |
| R2 | as R1 | decision model | no | no | no |
| R3 | as R1 | decision model | yes | no | yes |
| R3r | as R1 | fixed rules | yes | no | yes |
| R4 | as R1 | decision model | yes | yes | yes |
| R4r | as R1 | fixed rules | yes | yes | yes |
| R5 | as R1 | deterministic planner | yes | yes | yes |

Mode definitions are those of `sfaic2/v3/control.py` (`ARMS`) at the commit above, unchanged.

## 4. Plant and scenario settings (changes from study 1, identical in every mode)

| Setting | Study 1 | Study 2 | Reason |
|---|---|---|---|
| After the plan is met | lines keep producing (output 14–37 % above target) | plan-secured stop: when the mode's own good count exceeds the target by 1 % (rounded up), the program shuts both lines down for the rest of the shift | overproduction distorted energy and loss measures |
| Feeder protection | instant trip at the first 5-s check above the limit | inverse-time trip, IEC 60255-151 very-inverse curve, t = TMS x 13.5 / (M - 1), TMS 0.4, evaluated every 5 s | a short excursion should not act like a sustained overload |
| Reduced feeder limit | uniform 38–50 kW (integer) | uniform 33–56 kW (integer) | in study 1 every reduced limit forbade parallel operation and allowed every single-line configuration, so the live-headroom check had one possible answer |
| Share of defective incoming parts | 10 % in every shift (overrode the line yields) | 1 - nominal yield of each line (3 % main, 5 % backup) | the plan target and the loads are defined from the nominal yields |
| Simulated operator after an escalation | planner | fixed rules (primary) | an operator who decides like R5 lends planner quality to modes that escalate more |
| Probability that a fault repeats after an unstabilised restart | 0.6 | 0.3 (primary) | 0.6 was the strongest assumption in favour of the stabilisation wait |

Everything else (lines, loads, event generator, detection thresholds, rules, planner, gate, transport, cost weights) is the code at the commit above.

## 5. Sample

- 210 scenario seeds: `random.Random(20261222).sample(range(100000, 1000000), 210)` (file `study2_confirmatory_seeds.json`; disjoint from all study-1 seeds).
- x 2 loads (medium, high) = 420 scenario–load pairs, each run in every mode with identical event sequence and random streams.
- Fixed size. No interim look, no extension, no exclusion of pairs. A crashed run is restarted with the same seed; a shift in which the decision model returned errors is kept, with the program's own fallback, and the number of such calls is reported.
- Expected precision for H1, from the development set (scenario-level SD of the paired difference 0.162): power about 0.99 if the true difference is the development estimate (+0.058), about 0.6 if it is half of it.

## 6. Outcomes

- **Primary:** plan completion — 1 if the accepted good count at the end of the shift is at least the plan target, else 0 (`target_met`).
- **Energy split (descriptive, with CIs):** line energy per good part and all other energy (auxiliary load, AMR charging) per good part; line energy per processed part and parts processed per good part; share of good parts made on the backup line; minutes the lines stand blocked.
- **Secondary:** unsafe commands authorised per shift (`forbidden_allowed`); operating loss (`cost_balanced`); feeder trips (`overloads`), seconds above the limit (`overload_s`), tripped minutes; kWh per good part and factory kWh per shift; defective parts shipped; good count / target; escalations; main-line downtime.

## 7. Analysis (`study2_analyze.py`)

- Paired mean difference per contrast on identical scenario x load.
- 95 % CI: percentile bootstrap over scenarios, 10,000 resamples (a scenario carries both loads).
- p: two-sided sign-flip permutation test at scenario level, 100,000 Monte Carlo flips.
- Holm: over H1–H3 on the primary outcome; over the two tests of H4; within each metric over the listed contrasts for everything else.
- Secondary contrasts: R3r - R1s, R4r - R3r, R5 - R4r, R4 - R1s, R1s - R1, R3 - R3r, R3 - R2, R1 - R0. Results by load are reported descriptively.

## 8. Decision-model runs

- Provider and model as in study 1 (model identifier `jev-1.13.0`). If that version is no longer served, the version served is used and named.
- Requests are built by the code at the commit above. The runner keeps, for every decision, the time, the proposed and final action, the gate verdict, the request hash and the model version that answered. Primary runs: R2, R3 and R4 once on each of the 420 pairs.
- Repeatability: on the first 60 seeds of the list x 2 loads, R2 and R4 are run two more times with an empty response cache. Reported: plan completion per repeat, share of pairs whose completion differs between repeats, and agreement of the chosen action at matched decision points. These repeats do not enter the tests of H1–H3.
- Any other decision model (for example an open-weight model in the place of the decision model) is exploratory and is labelled so.

## 9. Sensitivity analyses (first 60 seeds of the list x 2 loads; R1s, R3r, R4r, R5)

One setting changed at a time: repeat-fault probability 0.0 and 0.6; simulated operator = planner; instant trip; TMS 0.2 and 0.8; no plan-secured stop; defective share 10 % as in study 1. Reported as paired differences with CIs; no hypothesis tests.

## 10. Development results (study-1 seeds, 60 scenarios x 2 loads, study-2 settings; not confirmatory)

| Mode | Plan completion | Unsafe commands / shift | Operating loss | kWh / good part | Good / target | Seconds above limit |
|---|---|---|---|---|---|---|
| R0 | 0.492 | 1.24 | 913 | 0.3000 | 0.933 | 0.2 |
| R1 | 0.900 | 1.42 | 398 | 0.2933 | 1.006 | 6.7 |
| R1s | 0.908 | 0.07 | 399 | 0.2925 | 1.006 | 6.9 |
| R3r | 0.958 | 0.04 | 282 | 0.2859 | 1.010 | 6.6 |
| R4r | 0.967 | 0.00 | 271 | 0.2856 | 1.011 | 6.0 |
| R5 | 0.967 | 0.00 | 291 | 0.2853 | 1.012 | 6.2 |

Paired differences, 120 pairs (95 % CI): R4r - R1s plan completion +0.058 [0.025, 0.100], p = 0.016; R3r - R1s +0.050 [0.017, 0.092]; R4r - R3r +0.008 [0.000, 0.025]; R5 - R4r +0.000 [-0.025, 0.025]; R1s - R1 +0.008 [0.000, 0.025]. Operating loss R4r - R1s -128 [-185, -81]; R5 - R4r +20 [7, 32]. Unsafe commands R1s - R1 -1.34 [-1.57, -1.12]; R4r - R1s -0.07 [-0.18, -0.01].

Energy, R4r - R1s: -0.0068 kWh per good part [-0.0095, -0.0045] (-2.3 %); -4.3 kWh per shift [-6.4, -2.4] (-1.7 %); share of good parts from the backup line 0.105 against 0.175; blocked time 0.7 against 38.1 min per shift.

Checks of the changed code: with default settings the patched code reproduces 40 of 40 sampled study-1 shifts exactly (five rule-based modes); at 51 kW against a 50-kW limit the inverse-time trip fires 270 s after the overload starts (formula: 270 s), against a 38-kW limit after 15 s (formula 15.8 s, 5-s steps); on an uneventful medium-load shift the stop ends production at 801 good parts for a target of 792 (904 without the stop).

## 11. Deviations

Any deviation from this document is listed in the paper with its reason.

## 12. Files (SHA-256)

| File | SHA-256 |
|---|---|
| study2_plant.patch | 32bb2f7cb25150ec81d4d7a454d79d61a5ecef1daf0b9c808d29beb2d63babd8 |
| study2_run.py | d3babe947554124d3d5d6b007d12c311b8a727948ce4438b58ed38459ce29aa5 |
| study2_analyze.py | fc5679a77d496d340b4628fc4c1a3e907c1fcb037fc95569c58aa5ac867fc254 |
| study2_confirmatory_seeds.json | 8912521171356bebca954a1be66aefaf231ec83afebd6fdfcf8932b4ba621f57 |
