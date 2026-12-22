"""Study 2: tables of the sensitivity runs (first 60 registered scenarios, 120 pairs per setting).

Reads results/runs_rules.jsonl (registered settings), results/runs_rules_sensitivity.jsonl (one setting changed at a time;
registered) and results/runs_rules_added_R1.jsonl (R1 at two repeat-fault probabilities; added, not registered).
Writes results/study2_confirmatory_sensitivity_recomputed.csv and results/study2_added_repeat_fault_R1_recomputed.csv and
compares them with the stored tables of the first tabulation (the tables the article and its supplement quote).

Values are paired differences (same scenario and load) with 95% intervals from 10,000 bootstrap resamples of scenarios.
No tests are made on these runs. The resampling seed of the first tabulation was not kept, so interval bounds of the two
tabulations differ by resampling error; means and differences do not depend on the seed.

    python study2/study2_sensitivity_tables.py
"""
import json, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results")
sys.path.insert(0, HERE)
import study2_analyze as S

N_BOOT = 10000
SETTINGS = ["{}", '{"recurrence_p_unstable": 0.0}', '{"recurrence_p_unstable": 0.6}', '{"operator_policy": "planner"}', '{"power.trip_curve": "instant"}',
            '{"power.idmt_tms": 0.2}', '{"power.idmt_tms": 0.8}', '{"plan_stop": false}', '{"defect_image_ratio": 0.1}']


def paired(d, a, b, metric, rng):
    x = d[d.arm == a].set_index(["seed", "load"])[metric].astype(float)
    y = d[d.arm == b].set_index(["seed", "load"])[metric].astype(float)
    j = pd.concat([x.rename("a"), y.rename("b")], axis=1, join="inner").dropna().reset_index()
    j["d"] = j.a - j.b
    g = j.groupby("seed").d.agg(["sum", "count"]); s, c = g["sum"].to_numpy(float), g["count"].to_numpy(float)
    idx = rng.integers(0, len(s), size=(N_BOOT, len(s))); boot = s[idx].sum(1) / c[idx].sum(1)
    return dict(pairs=len(j), a=j.a.mean(), b=j.b.mean(), diff=j.d.mean(), lo=float(np.quantile(boot, 0.025)), hi=float(np.quantile(boot, 0.975)))


def compare(new, old, keys, name):
    m = new.merge(old, on=keys, suffixes=("", "_stored"))
    assert len(m) == len(new) == len(old), (len(m), len(new), len(old))
    centre = max(float((m[c] - m[c + "_stored"]).abs().max()) for c in ("diff",))
    rel = ((m[["lo", "hi"]].to_numpy() - m[["lo_stored", "hi_stored"]].to_numpy()) / (m["hi_stored"] - m["lo_stored"]).to_numpy()[:, None])
    print(f"{name}: {len(m)} rows; largest change of a difference {centre:.2e}; largest change of an interval bound {np.abs(rel).max():.1%} of the interval's width")


if __name__ == "__main__":
    seeds60 = json.load(open(os.path.join(HERE, "study2_confirmatory_seeds.json")))[:60]
    d = S.load([os.path.join(RES, f) for f in ("runs_rules.jsonl", "runs_rules_sensitivity.jsonl", "runs_rules_added_R1.jsonl")])
    d = d[d.seed.isin(seeds60)]
    rng = np.random.default_rng(20261222)
    rows = []
    for st in SETTINGS:
        g = d[d.overrides == st]
        for a, b, metric, label in (("R4r", "R1s", "target_met", "target_met"), ("R4r", "R1s", "kwh_per_good", "kwh_per_good"), ("R4r", "R1s", "factory_kwh_total", "factory_kwh_total"),
                                    ("R4r", "R1s", "forbidden_allowed", "forbidden_allowed"), ("R5", "R4r", "target_met", "target_met R5-R4r")):
            r = paired(g, a, b, metric, rng)
            rows.append(dict(setting=st, metric=label, pairs=r["pairs"], R4r=r["a"] if a == "R4r" else r["b"], R1s=r["b"] if b == "R1s" else np.nan, diff=r["diff"], lo=r["lo"], hi=r["hi"]))
    T1 = pd.DataFrame(rows); T1.to_csv(os.path.join(RES, "study2_confirmatory_sensitivity_recomputed.csv"), index=False)
    rows = []
    for st in SETTINGS[:3]:
        g = d[d.overrides == st]
        for a, b, metric in (("R1s", "R1", "target_met"), ("R4r", "R1", "target_met"), ("R1s", "R1", "forbidden_allowed"), ("R1s", "R1", "cost_balanced")):
            r = paired(g, a, b, metric, rng)
            rows.append(dict(setting=st, contrast=f"{a}-{b}", metric=metric, pairs=r["pairs"], a=r["a"], b=r["b"], diff=r["diff"], lo=r["lo"], hi=r["hi"]))
    T2 = pd.DataFrame(rows); T2.to_csv(os.path.join(RES, "study2_added_repeat_fault_R1_recomputed.csv"), index=False)
    compare(T1, pd.read_csv(os.path.join(RES, "study2_confirmatory_sensitivity.csv")), ["setting", "metric"], "sensitivity table")
    compare(T2, pd.read_csv(os.path.join(RES, "study2_added_repeat_fault_R1.csv")), ["setting", "contrast", "metric"], "added repeat-fault table")
