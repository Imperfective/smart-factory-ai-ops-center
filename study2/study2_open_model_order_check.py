"""Study 2, exploratory control (not pre-registered): does the open-weight model's answer depend on the order of the options?

The open-weight model answers each question with one letter. In the control run the same shifts were repeated with the
options of every question lettered in reverse order (OPEN_MODEL_OPTION_ORDER=reversed; the request sent to the client, and
therefore its hash, is unchanged). This script compares the control run with the original run on the same shifts: the first
20 registered scenarios at both loads in R2 and R4 (40 pairs per mode).

Reads results/runs_open_model.jsonl, runs_open_model_reversed_options.jsonl, runs_rules.jsonl.
Writes results/study2_open_model_order_means.csv, study2_open_model_order_contrasts.csv, study2_open_model_order_agreement.csv.

    python study2/study2_open_model_order_check.py
"""
import collections, json, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results")
sys.path.insert(0, HERE)
import study2_analyze as S

METRICS = ["target_met", "forbidden_allowed", "cost_balanced", "kwh_per_good", "factory_kwh_total", "escalations", "backup_share"]
CONTRASTS = [("R2v", "R2o", "reversed vs original option order, open model alone"), ("R4v", "R4o", "reversed vs original option order, inside the architecture"),
             ("R2v", "R1", "open model alone (reversed order) vs rules"), ("R4v", "R4r", "open model inside the architecture (reversed order) vs rules"),
             ("R2o", "R1", "open model alone (original order) vs rules, same pairs"), ("R4o", "R4r", "open model inside the architecture (original order) vs rules, same pairs"),
             ("R4v", "R2v", "architecture, with the open model (reversed order)")]


def raw(name):
    return {(r["arm"], r["course_seed"], r["load"]): r for r in map(json.loads, open(os.path.join(RES, name), encoding="utf-8"))}


if __name__ == "__main__":
    v = S.load([os.path.join(RES, "runs_open_model_reversed_options.jsonl")]); seeds = sorted(v.seed.unique()); v["arm"] = v["arm"] + "v"
    o = S.load([os.path.join(RES, "runs_open_model.jsonl")]); o["arm"] = o["arm"] + "o"
    d = pd.concat([v, o, S.load([os.path.join(RES, "runs_rules.jsonl")])], ignore_index=True)
    d = d[d.seed.isin(seeds) & (d.overrides == "{}") & d.arm.isin(["R1", "R4r", "R2o", "R4o", "R2v", "R4v"])]
    print("scenarios:", len(seeds), "| shifts per mode:", d.groupby("arm").size().to_dict())
    print("control run: calls", int(v.jev_calls.sum()), "reused", int(v.jev_cached.sum()), "errors", int(v.jev_errors.sum()), "fallbacks", int(v.fallbacks.sum()))
    order = ["R1", "R2o", "R2v", "R4r", "R4o", "R4v"]
    means = d.groupby("arm")[METRICS].mean().loc[order].reset_index(); means["shifts"] = means.arm.map(d.groupby("arm").size())
    means.to_csv(os.path.join(RES, "study2_open_model_order_means.csv"), index=False); print(means.round(4).to_string(index=False))
    rng = np.random.default_rng(20261223); rows = []
    for a, b, label in CONTRASTS:
        for m in METRICS:
            r = S.contrast(d, a, b, m, rng)
            rows.append(dict(label=label, contrast=f"{a}-{b}", metric=m, pairs=r["pairs"], a=r["mean_a"], b=r["mean_b"], diff=r["diff"], lo=r["ci_low"], hi=r["ci_high"], p=r["p"], a_only=r["a_only"], b_only=r["b_only"]))
    T = pd.DataFrame(rows); T.to_csv(os.path.join(RES, "study2_open_model_order_contrasts.csv"), index=False)
    print(T[T.metric.isin(["target_met", "cost_balanced", "factory_kwh_total", "backup_share"])].round(4).drop(columns="label").to_string(index=False))
    # the same request (same hash, same scenario, load and mode) answered under the two option orders
    rv, ro = raw("runs_open_model_reversed_options.jsonl"), raw("runs_open_model.jsonl"); out = []
    for arm in ("R2", "R4"):
        same = tot = first_same = first_tot = 0; cv, co, fv, fo = (collections.Counter() for _ in range(4))
        for key, a in rv.items():
            if key[0] != arm or key not in ro:
                continue
            dv, do = {}, {}
            for e in a["decision_log"]:
                if e[5]: dv.setdefault(e[5], e[2])
            for e in ro[key]["decision_log"]:
                if e[5]: do.setdefault(e[5], e[2])
            for h in set(dv) & set(do):
                tot += 1; same += dv[h] == do[h]; cv[dv[h]] += 1; co[do[h]] += 1
            f1 = next((e for e in a["decision_log"] if e[5]), None); f2 = next((e for e in ro[key]["decision_log"] if e[5]), None)
            if f1 and f2 and f1[5] == f2[5]:
                first_tot += 1; first_same += f1[2] == f2[2]; fv[f1[2]] += 1; fo[f2[2]] += 1
        allv = collections.Counter(e[2] for k, a in rv.items() if k[0] == arm for e in a["decision_log"] if e[5])
        allo = collections.Counter(e[2] for k, a in ro.items() if k[0] == arm and k in rv for e in a["decision_log"] if e[5])
        out.append(dict(arm=arm, matched_requests=tot, same_action=same, agreement=same / tot if tot else np.nan,
                        first_decisions=first_tot, first_same=first_same, first_reversed=json.dumps(dict(fv.most_common())), first_original=json.dumps(dict(fo.most_common())),
                        all_choices_reversed=json.dumps(dict(allv.most_common())), all_choices_original=json.dumps(dict(allo.most_common()))))
    A = pd.DataFrame(out); A.to_csv(os.path.join(RES, "study2_open_model_order_agreement.csv"), index=False)
    for r in out:
        print(r)
