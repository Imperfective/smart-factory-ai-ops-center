"""Study-2 analysis (frozen with the pre-registration).

    python study2_analyze.py runs.jsonl [more.jsonl ...] --out prefix

Unit of pairing: scenario seed x load, identical event sequence and random streams in every mode. Scenario = cluster.
* paired mean difference a - b
* 95 % CI: percentile bootstrap over scenarios (10,000 resamples; a scenario carries both of its loads)
* p: two-sided sign-flip permutation test at the scenario level (100,000 Monte Carlo flips)
* Holm: over the three primary hypotheses on the primary outcome; over the two energy tests of H4; within each metric over the secondary contrasts
* equivalence (H2, H3 only, primary outcome): 90 % bootstrap CI inside +/- SESOI
"""
import argparse, json, sys
import numpy as np, pandas as pd

PRIMARY_METRIC = "target_met"
PRIMARY = [("R4r", "R1s", "H1 architecture (same rules)"), ("R4", "R4r", "H2 model inside architecture"), ("R2", "R1", "H3 model alone")]
SECONDARY = [("R3r", "R1s", "validation + full gate + validated transport"), ("R4r", "R3r", "live headroom + network context"), ("R5", "R4r", "planner reference"),
             ("R4", "R1s", "full system vs baseline"), ("R1s", "R1", "stabilisation wait"), ("R3", "R3r", "model inside R3"), ("R3", "R2", "architecture (same model)"),
             ("R1", "R0", "statistical + forecast detection")]
ENERGY = [("R4r", "R1s", "kwh_per_good", "H4 energy per good part"), ("R4r", "R1s", "factory_kwh_total", "H4 energy per shift")]
SECONDARY_METRICS = ["forbidden_allowed", "cost_balanced", "overloads", "overload_s", "tripped_min", "kwh_per_good", "factory_kwh_total", "defects_shipped", "good_to_target",
                     "escalations", "main_downtime_min", "line_kwh_per_good", "fixed_kwh_per_good", "line_kwh_per_part", "parts_per_good", "backup_share", "blocked_min"]
SESOI = 0.03
N_BOOT, N_PERM = 10000, 100000


def load(paths):
    rows = [json.loads(l) for p in paths for l in open(p)]
    d = pd.DataFrame(rows)
    d["seed"] = d["course_seed"].astype(int)
    d["good_to_target"] = d["good_end"] / d["target"]
    d["line_kwh_per_good"] = d["line_kwh"] / d["good_end"]                               # energy split: lines / everything else (auxiliary load, AMR charging)
    d["fixed_kwh_per_good"] = (d["factory_kwh_total"] - d["line_kwh"]) / d["good_end"]
    d["line_kwh_per_part"] = d["line_kwh"] / d["processed"]; d["parts_per_good"] = d["processed"] / d["good_end"]
    d["backup_share"] = d["sub_good"] / d["good_end"]
    return d.drop_duplicates(["seed", "load", "arm", "overrides"], keep="last")


def contrast(d, a, b, metric, rng):
    x = d[d.arm == a].set_index(["seed", "load"])[metric].astype(float)
    y = d[d.arm == b].set_index(["seed", "load"])[metric].astype(float)
    j = pd.concat([x.rename("a"), y.rename("b")], axis=1, join="inner").dropna().reset_index()
    if len(j) < 2:
        return None
    j["d"] = j.a - j.b
    g = j.groupby("seed").d.agg(["sum", "count"])
    s, c = g["sum"].to_numpy(float), g["count"].to_numpy(float)
    idx = rng.integers(0, len(s), size=(N_BOOT, len(s)))
    boot = s[idx].sum(1) / c[idx].sum(1)
    obs = abs(s.sum())
    hits = 0
    for _ in range(N_PERM // 10000):
        hits += int(np.count_nonzero(np.abs(rng.choice([-1.0, 1.0], size=(10000, len(s))) @ s) >= obs - 1e-9))
    return dict(a=a, b=b, metric=metric, pairs=len(j), scenarios=len(s), mean_a=j.a.mean(), mean_b=j.b.mean(), diff=j.d.mean(),
                ci_low=float(np.quantile(boot, 0.025)), ci_high=float(np.quantile(boot, 0.975)), ci90_low=float(np.quantile(boot, 0.05)), ci90_high=float(np.quantile(boot, 0.95)),
                p=(hits + 1) / (N_PERM + 1), a_only=int(((j.a > j.b)).sum()), b_only=int((j.a < j.b).sum()))


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i]); adj = [0.0] * len(ps); run = 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - r) * ps[i])); adj[i] = run
    return adj


def family(d, pairs, metric, rng):
    out = [dict(label=lab, **c) for a, b, lab in pairs if {a, b} <= set(d.arm) for c in [contrast(d, a, b, metric, rng)] if c]
    for x, h in zip(out, holm([x["p"] for x in out])):
        x["p_holm"] = h
    return out


def run(d, overrides="{}"):
    d = d[d.overrides == overrides]
    rng = np.random.default_rng(20261222)
    prim = family(d, PRIMARY, PRIMARY_METRIC, rng)
    for x in prim:
        x["equivalent_within_sesoi"] = bool(x["ci90_low"] > -SESOI and x["ci90_high"] < SESOI) if x["label"][:2] in ("H2", "H3") else None
    en = [dict(label=lab, **c) for x, y, m, lab in ENERGY if {x, y} <= set(d.arm) for c in [contrast(d, x, y, m, rng)] if c]
    for x, h in zip(en, holm([x["p"] for x in en])):
        x["p_holm"] = h; x["equivalent_within_sesoi"] = None
    prim += en
    sec = family(d, SECONDARY, PRIMARY_METRIC, rng)
    for m in SECONDARY_METRICS:
        if m in d:
            sec += family(d, PRIMARY + SECONDARY, m, rng)
    means = d.groupby(["arm", "load"])[[PRIMARY_METRIC] + [m for m in SECONDARY_METRICS if m in d]].mean().reset_index()
    both = d.groupby("arm")[[PRIMARY_METRIC] + [m for m in SECONDARY_METRICS if m in d]].mean().reset_index().assign(load="both")
    n = d.groupby("arm").size().rename("shifts").reset_index()
    return pd.DataFrame(prim), pd.DataFrame(sec), pd.concat([both, means]).merge(n, on="arm")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--out", required=True); ap.add_argument("--overrides", default="{}")
    a = ap.parse_args()
    prim, sec, means = run(load(a.runs), a.overrides)
    prim.to_csv(a.out + "_primary.csv", index=False); sec.to_csv(a.out + "_secondary.csv", index=False); means.to_csv(a.out + "_means.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    print(prim.round(4).to_string(index=False)); print(means[means.load == "both"].round(3).to_string(index=False))
