"""Study 2: repeatability of the decision model. The first 60 registered scenarios were run three times (R2, R4) without reuse of earlier responses. Reads results/runs_model*.jsonl, writes results/study2_model_repeatability.csv."""
import os
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results")
import sys, json, itertools, collections
import numpy as np, pandas as pd
F = {"rep1": os.path.join(RES, "runs_model.jsonl"), "rep2": os.path.join(RES, "runs_model_rep2.jsonl"), "rep3": os.path.join(RES, "runs_model_rep3.jsonl")}
seeds = json.load(open(os.path.join(HERE, "study2_confirmatory_seeds.json")))[:60]
R = {}
for k, v in F.items():
    for l in open(v, encoding="utf-8"):
        r = json.loads(l)
        if r["course_seed"] in seeds and r["arm"] in ("R2", "R4"):
            R[(k, r["arm"], r["course_seed"], r["load"])] = r
keys = sorted({(a, s, l) for (_, a, s, l) in R})
print("pairs per arm:", collections.Counter(a for a, _, _ in keys), "| complete in all three:", all((k,) + x in R for k in F for x in keys))
for k in ("rep2", "rep3"):
    rr = [r for (kk, *_), r in R.items() if kk == k]
    print(k, "calls", sum(r["jev_calls"] for r in rr), "cached", sum(r["jev_cached"] for r in rr), "errors", sum(r["jev_errors"] for r in rr), "fallbacks", sum(r["fallbacks"] for r in rr), "models", collections.Counter(m for r in rr for m in r["jev_models"]), "cost", round(sum(r["jev_cost_usd"] for r in rr), 3))
out = []
for arm in ("R2", "R4"):
    ks = [x for x in keys if x[0] == arm]
    tm = {k: np.array([R[(k,) + x]["target_met"] for x in ks]) for k in F}
    ge = {k: np.array([R[(k,) + x]["good_end"] for x in ks]) for k in F}
    cb = {k: np.array([R[(k,) + x]["cost_balanced"] for x in ks]) for k in F}
    print(f"\n{arm}: plan completion per repeat", {k: round(float(v.mean()), 4) for k, v in tm.items()}, "| pairs", len(ks))
    alls = np.vstack([tm[k] for k in F]); print("  pairs whose completion differs between any two repeats:", int((alls.min(0) != alls.max(0)).sum()), "of", len(ks))
    allg = np.vstack([ge[k] for k in F]); print("  pairs with identical good count in all three:", int((allg.min(0) == allg.max(0)).sum()), "| max spread of good count:", int((allg.max(0) - allg.min(0)).max()), "| mean spread:", round(float((allg.max(0) - allg.min(0)).mean()), 2))
    allc = np.vstack([cb[k] for k in F]); print("  operating loss per repeat:", {k: round(float(v.mean()), 1) for k, v in cb.items()}, "| SD of per-pair loss across repeats (mean):", round(float(allc.std(0, ddof=1).mean()), 2))
    # agreement at matched decision points: identical request (hash) answered in two different runs of the same shift
    for ka, kb in itertools.combinations(F, 2):
        same = tot = ident_seq = 0; firstdiv = 0
        for x in ks:
            la = [e for e in R[(ka,) + x]["decision_log"] if e[5]]; lb = [e for e in R[(kb,) + x]["decision_log"] if e[5]]
            da, db = {}, {}
            for e in la: da.setdefault(e[5], e[2])
            for e in lb: db.setdefault(e[5], e[2])
            common = set(da) & set(db); tot += len(common); same += sum(da[h] == db[h] for h in common)
            ident_seq += [(e[0], e[2], e[3]) for e in R[(ka,) + x]["decision_log"]] == [(e[0], e[2], e[3]) for e in R[(kb,) + x]["decision_log"]]
        out.append(dict(arm=arm, runs=f"{ka}-{kb}", matched_requests=tot, same_action=same, agreement=same / tot, identical_decision_sequences=ident_seq, shifts=len(ks)))
T = pd.DataFrame(out); print(); print(T.round(4).to_string(index=False)); T.to_csv(os.path.join(RES, "study2_model_repeatability.csv"), index=False)
tp = [e[8] for (k, a, s, l), r in R.items() if k == "rep1" for e in r["decision_log"] if e[8] is not None]
print("top action probability in rep1 (model decisions): n", len(tp), "median", round(float(np.median(tp)), 3), "share below 0.6:", round(float((np.array(tp) < 0.6).mean()), 3))
