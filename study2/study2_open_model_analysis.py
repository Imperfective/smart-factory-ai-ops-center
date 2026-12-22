"""Study 2, exploratory comparison (not pre-registered): analysis of the open-weight model runs.

Compares, on the first 60 registered scenarios at both loads (120 pairs), the open-weight model in the two positions of the
decision model (R2o: basic gate; R4o: full architecture) with the fixed rules (R1, R4r) and with the decision model (R2, R4;
first of its three runs). Paired differences with scenario-level bootstrap intervals and sign-flip permutation p values as
in study2_analyze.py; the p values are unadjusted and descriptive.

Reads results/runs_open_model.jsonl, runs_rules.jsonl, runs_model.jsonl.
Writes results/study2_open_model_means.csv, study2_open_model_contrasts.csv, study2_open_model_agreement.csv.

    python study2/study2_open_model_analysis.py
"""
import collections, json, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results")
sys.path.insert(0, HERE)
import study2_analyze as S

METRICS = ["target_met", "forbidden_allowed", "cost_balanced", "kwh_per_good", "factory_kwh_total", "escalations", "backup_share", "good_to_target"]
CONTRASTS = [("R4o", "R4r", "open model inside the architecture vs rules"), ("R2o", "R1", "open model alone vs rules"),
             ("R4o", "R4", "open model vs decision model, inside the architecture"), ("R2o", "R2", "open model vs decision model, alone"),
             ("R4o", "R2o", "architecture, with the open model"), ("R4", "R4r", "decision model inside the architecture vs rules (same 120 pairs)"),
             ("R2", "R1", "decision model alone vs rules (same 120 pairs)")]

if __name__ == "__main__":
    seeds60 = json.load(open(os.path.join(HERE, "study2_confirmatory_seeds.json")))[:60]
    o = S.load([os.path.join(RES, "runs_open_model.jsonl")]); o["arm"] = o["arm"] + "o"
    d = pd.concat([o, S.load([os.path.join(RES, "runs_rules.jsonl")]), S.load([os.path.join(RES, "runs_model.jsonl")])], ignore_index=True)
    d = d[d.seed.isin(seeds60) & (d.overrides == "{}")]
    print("shifts per mode:", d.groupby("arm").size().to_dict())
    print("open model:", o.open_model.unique().tolist(), "| calls", int(o.jev_calls.sum()), "reused", int(o.jev_cached.sum()), "errors", int(o.jev_errors.sum()), "fallbacks", int(o.fallbacks.sum()))
    k = d.pivot_table(index=["seed", "load"], columns="arm", values=["target", "n_events"], aggfunc="first")
    print("scenario identical across modes (target, number of events):", bool((k["target"].nunique(axis=1) == 1).all()), bool((k["n_events"].nunique(axis=1) == 1).all()))
    order = ["R1", "R1s", "R2", "R2o", "R4r", "R4", "R4o", "R5"]
    means = d.groupby("arm")[METRICS].mean().loc[[a for a in order if a in set(d.arm)]].reset_index(); means["shifts"] = means.arm.map(d.groupby("arm").size())
    means.to_csv(os.path.join(RES, "study2_open_model_means.csv"), index=False); print(means.round(4).to_string(index=False))
    rng = np.random.default_rng(20261222); rows = []
    for a, b, label in CONTRASTS:
        for m in METRICS[:7]:
            r = S.contrast(d, a, b, m, rng)
            rows.append(dict(label=label, contrast=f"{a}-{b}", metric=m, pairs=r["pairs"], a=r["mean_a"], b=r["mean_b"], diff=r["diff"], lo=r["ci_low"], hi=r["ci_high"], p=r["p"], a_only=r["a_only"], b_only=r["b_only"]))
    T = pd.DataFrame(rows); T.to_csv(os.path.join(RES, "study2_open_model_contrasts.csv"), index=False)
    print(T[T.metric.isin(["target_met", "cost_balanced", "factory_kwh_total"])].round(4).drop(columns="label").to_string(index=False))
    # agreement with the decision model on identical requests (same request hash in the same scenario, load and mode), and what each chose
    raw_o = {(r["arm"], r["course_seed"], r["load"]): r for r in map(json.loads, open(os.path.join(RES, "runs_open_model.jsonl"), encoding="utf-8"))}
    raw_j = {(r["arm"], r["course_seed"], r["load"]): r for r in map(json.loads, open(os.path.join(RES, "runs_model.jsonl"), encoding="utf-8")) if r["course_seed"] in seeds60}
    out = []
    for arm in ("R2", "R4"):
        same = tot = 0; co, cj = collections.Counter(), collections.Counter()
        for key, ro in raw_o.items():
            if key[0] != arm or key not in raw_j:
                continue
            do, dj = {}, {}
            for e in ro["decision_log"]:
                if e[5]: do.setdefault(e[5], e[2])
            for e in raw_j[key]["decision_log"]:
                if e[5]: dj.setdefault(e[5], e[2])
            for h in set(do) & set(dj):
                tot += 1; same += do[h] == dj[h]; co[do[h]] += 1; cj[dj[h]] += 1
        out.append(dict(arm=arm, matched_requests=tot, same_action=same, agreement=same / tot if tot else np.nan,
                        open_model_choices=json.dumps(dict(co.most_common())), decision_model_choices=json.dumps(dict(cj.most_common()))))
    A = pd.DataFrame(out); A.to_csv(os.path.join(RES, "study2_open_model_agreement.csv"), index=False); print(A.to_string(index=False))
    allc = collections.Counter(e[2] for r in raw_o.values() for e in r["decision_log"] if e[1] not in ("OPERATOR_SIM",) and e[5])
    print("all open-model choices:", dict(allc.most_common()))
