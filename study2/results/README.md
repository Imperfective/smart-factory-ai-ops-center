# Study 2: stored results

Everything the article and its supplement (Online Resource 2) report for Study 2 is computed from the files in this folder.
The plant code, the runner and the analysis script are those of the pre-registration commit `e1d93a4`
(`study2/PREREGISTRATION_study2.md`); they were not changed afterwards.

## Run data (one JSON object per line and run)

| File | Runs | Content |
|---|---|---|
| `runs_rules.jsonl` | 2,520 | Confirmatory runs of the rule-based modes R0, R1, R1s, R3r, R4r and of the planner R5: 210 registered seeds x 2 loads |
| `runs_model.jsonl` | 1,260 | Confirmatory runs of the decision-model modes R2, R3, R4 (TypeSafe Jev `jev-1.13.0`) on the same seeds and loads |
| `runs_model_rep2.jsonl`, `runs_model_rep3.jsonl` | 240 each | R2 and R4 run again on the first 60 seeds, without reuse of earlier responses (repeatability) |
| `runs_rules_sensitivity.jsonl` | 3,840 | Registered sensitivity runs: R1s, R3r, R4r, R5 on the first 60 seeds, one setting changed at a time (8 settings) |
| `runs_rules_added_R1.jsonl` | 240 | Added runs, not registered: R1 on the first 60 seeds at repeat-fault probabilities 0.0 and 0.6 |
| `runs_open_model.jsonl` | 240 | Exploratory, not registered: R2 and R4 on the first 60 seeds with an open-weight language model (Qwen3-4B-Instruct-2507, 4-bit) in place of the decision model; in the article R2o and R4o |
| `runs_open_model_reversed_options.jsonl` | 80 | Control of the open-weight model: the first 20 seeds run again with the options of every question lettered in reverse order |
| `runs_open_model_float16_set_aside.jsonl` | 240 | A first run of the open-weight model with float16 arithmetic; 5 answers had non-finite scores, so it was set aside and is not used in any table |

Each row holds the outcome measures of one shift, the scenario seed (`course_seed`), the load, the mode (`arm`), the changed
settings (`overrides`, `{}` for the registered settings) and a compact decision log (time, decision maker, proposed and final
action, gate verdict, request hash, cache flag, model answer ok, top action probability).

## Result tables and figure

| File | Made by | Content |
|---|---|---|
| `study2_confirmatory_all_primary.csv` | `study2_analyze.py` | H1-H4: paired differences, 95% and 90% intervals, permutation p, Holm p |
| `study2_confirmatory_all_secondary.csv` | `study2_analyze.py` | All registered secondary comparisons and outcomes |
| `study2_confirmatory_all_means.csv` | `study2_analyze.py` | Means per mode, for both loads together and by load |
| `study2_model_only_contrasts.csv` | `study2_model_checks.py` | Checks of the decision-model runs and contrasts among R2, R3, R4 |
| `study2_model_repeatability.csv` | `study2_repeatability.py` | Agreement between the three decision-model runs |
| `study2_confirmatory_sensitivity.csv`, `study2_added_repeat_fault_R1.csv` | first tabulation | Sensitivity tables as quoted in the article and its supplement |
| `study2_confirmatory_sensitivity_recomputed.csv`, `study2_added_repeat_fault_R1_recomputed.csv` | `study2_sensitivity_tables.py` | The same tables recomputed with a fixed resampling seed |
| `figure4_values.csv`, `Figure4_study2.png` | `study2_figure4.py` | Figure 4 of the article and the values it shows |
| `study2_open_model_means.csv`, `study2_open_model_contrasts.csv`, `study2_open_model_agreement.csv` | `study2_open_model_analysis.py` | Open-weight model on 120 pairs: means, paired differences, agreement with the decision model on identical requests |
| `study2_open_model_order_means.csv`, `study2_open_model_order_contrasts.csv`, `study2_open_model_order_agreement.csv` | `study2_open_model_order_check.py` | Option-order control on 40 pairs: means, paired differences, agreement between the two orders |
| `open_model_provenance.json` | run script | Model revision, quantization, library versions, hardware and code checksums of the open-weight run |
| `Online_Resource_2.docx` | `study2_supplement.py` | The supplement of the article (Tables S20-S30), built from the tables in this folder |

## How to reproduce

From the repository root, with Python 3.10 or later and `simpy`, `ortools`, `pydantic`, `httpx`, `numpy`, `pandas` (and `matplotlib` for the figure):

```
# rule-based runs (no decision-model calls; about 2 to 3 CPU seconds per run)
python study2/study2_run.py --seeds study2/study2_confirmatory_seeds.json --arms R1s,R4r,R1,R3r,R5,R0 --out runs_rules.jsonl --provider mock
# sensitivity: the first 60 seeds of the list, one --set per run, e.g.
python study2/study2_run.py --seeds first60.json --arms R1s,R3r,R4r,R5 --out runs_rules_sensitivity.jsonl --provider mock --set plan_stop=false
# settings used: recurrence_p_unstable=0.0, recurrence_p_unstable=0.6, operator_policy=planner, power.trip_curve=instant,
#                power.idmt_tms=0.2, power.idmt_tms=0.8, plan_stop=false, defect_image_ratio=0.1
# tables and figure
python study2/study2_analyze.py study2/results/runs_rules.jsonl study2/results/runs_model.jsonl --out study2/results/study2_confirmatory_all
python study2/study2_model_checks.py
python study2/study2_repeatability.py
python study2/study2_sensitivity_tables.py
python study2/study2_figure4.py
# open-weight model (exploratory): tables from the stored runs, and the supplement (needs python-docx)
python study2/study2_open_model_analysis.py
python study2/study2_open_model_order_check.py
python study2/study2_supplement.py
# the open-weight runs themselves need a CUDA graphics processor with 6 GB and torch, transformers, bitsandbytes, accelerate
python study2/study2_open_model_run.py --out runs_open_model.jsonl --n-seeds 60
OPEN_MODEL_OPTION_ORDER=reversed python study2/study2_open_model_run.py --out runs_open_model_reversed_options.jsonl --n-seeds 20
```

Set `PYTHONPATH` to the repository root. The decision-model runs need access to the TypeSafe API (`.env`, see `.env.example`)
and cannot be reproduced exactly, because the model's answers vary between runs (see `study2_model_repeatability.csv`).

## What was checked

- **Rule-based runs are deterministic.** They were executed twice on 22 December 2026, on two computers with different
  software (Python 3.10.12, OR-Tools 9.10, NumPy 2.2.6, pydantic 2.14.4; and Python 3.13.18, OR-Tools 9.15, NumPy 2.5.3,
  pydantic 2.13.5; SimPy 4.1.2 on both). All 6,600 runs agree in every field except the wall time. The files here are those
  of the second execution.
- **Decision-model runs.** `runs_model.jsonl` holds 22,738 model calls and 1,402 reused responses, with no error and no
  fallback to rules; all answers came from `jev-1.13.0`. They were run on a third computer (Windows); one scenario run there
  in a rule-based mode gave the same result as on the first computer.
- **Tables.** Running the commands above on these files reproduces the `study2_confirmatory_all_*`, `study2_model_*` and
  `figure4_values.csv` files byte for byte.
- **Sensitivity tables.** The resampling seed of the first tabulation was not kept. In the recomputed tables every mean and
  difference is the same; interval bounds differ by resampling error, at most 7.1% of the width of an interval
  (`study2_sensitivity_tables.py` prints the comparison). The article quotes the first tabulation.

- **Open-weight model runs.** They were run on 22 and 23 December 2026 on a laptop (Windows 11, RTX 3060 Laptop, 6 GB) with the
  versions listed in `open_model_provenance.json`. `runs_open_model.jsonl` holds 3,610 model calls and 392 reused responses,
  `runs_open_model_reversed_options.jsonl` 1,393 and 132; neither has an error or a fallback to rules. The control run used
  `open_model_client.py` of commit `1765ec3`, which differs from the client of the main run only by the option-order
  setting (default unchanged). Arithmetic on a graphics processor is not reproducible to the last bit, so a new run can
  differ in single answers. The three run files are stored as the runs wrote them (Windows line endings).
- **Open-weight tables.** The six `study2_open_model_*` tables were first written on the laptop and then regenerated from the
  stored runs on a second computer (Linux); all values are identical, and the files here are the regenerated ones.

`SHA256SUMS` lists the checksums of all files in this folder.
