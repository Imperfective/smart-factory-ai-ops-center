"""Study 2: checks of the decision-model runs (R2, R3, R4) and contrasts among them. Reads results/runs_model*.jsonl, writes results/study2_model_only_contrasts.csv."""
import os
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results")
import sys, json, collections
import numpy as np, pandas as pd
sys.path.insert(0, HERE)
import study2_analyze as S
F = {"rep1": os.path.join(RES, "runs_model.jsonl"), "rep2": os.path.join(RES, "runs_model_rep2.jsonl"), "rep3": os.path.join(RES, "runs_model_rep3.jsonl")}
raw = {k: [json.loads(l) for l in open(v, encoding="utf-8")] for k, v in F.items()}
d = S.load([F["rep1"]])
seeds = json.load(open(os.path.join(HERE, "study2_confirmatory_seeds.json")))
print("rows", len(d), "| arms x loads:", d.groupby(["arm", "load"]).size().to_dict())
print("seeds match registered list:", set(d.seed) == set(seeds), "| overrides:", d.overrides.unique().tolist(), "| provider:", d.provider.unique().tolist())
print("models:", collections.Counter(m for r in raw["rep1"] for m in r.get("jev_models", [])), "| rows without model:", sum(1 for r in raw["rep1"] if not r.get("jev_models")))
g = d.groupby("arm")[["jev_calls", "jev_cached", "jev_errors", "fallbacks", "jev_cost_usd", "decisions"]].sum()
print(g.round(3)); print("total calls", int(d.jev_calls.sum()), "cached", int(d.jev_cached.sum()), "errors", int(d.jev_errors.sum()), "fallbacks", int(d.fallbacks.sum()), "cost $", round(d.jev_cost_usd.sum(), 3), "| shifts with any error:", int((d.jev_errors > 0).sum()))
# scenario identity across the three model modes
k = d.pivot_table(index=["seed", "load"], columns="arm", values=["target", "n_events"], aggfunc="first")
print("target identical across modes:", bool((k["target"].nunique(axis=1) == 1).all()), "| n_events identical:", bool((k["n_events"].nunique(axis=1) == 1).all()))
ek = d.pivot_table(index=["seed", "load"], columns="arm", values="event_kinds", aggfunc="first"); print("event kinds identical:", bool((ek.nunique(axis=1) == 1).all()))
cols = ["target_met", "forbidden_allowed", "cost_balanced", "kwh_per_good", "factory_kwh_total", "good_to_target", "overloads", "tripped_min", "escalations", "backup_share", "blocked_min", "defects_shipped"]
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
print(d.groupby("arm")[cols].mean().round(4).T)
print(d.groupby(["arm", "load"])[["target_met", "kwh_per_good", "factory_kwh_total"]].mean().round(4))
rng = np.random.default_rng(20261222); rows = []
for a, b in (("R3", "R2"), ("R4", "R3"), ("R4", "R2")):
    for m in ("target_met", "forbidden_allowed", "cost_balanced", "kwh_per_good", "factory_kwh_total"):
        r = S.contrast(d, a, b, m, rng); rows.append(dict(contrast=f"{a}-{b}", metric=m, pairs=r["pairs"], a=r["mean_a"], b=r["mean_b"], diff=r["diff"], lo=r["ci_low"], hi=r["ci_high"], p=r["p"], a_only=r["a_only"], b_only=r["b_only"]))
T = pd.DataFrame(rows); print(T.round(5).to_string(index=False)); T.to_csv(os.path.join(RES, "study2_model_only_contrasts.csv"), index=False)
