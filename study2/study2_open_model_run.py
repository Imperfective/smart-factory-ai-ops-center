"""Study 2, exploratory comparison (not pre-registered): an open-weight language model in place of the decision model.

Runs R2 and R4 on the first 60 registered scenarios at both loads (240 shifts) with the settings of Study 2, the same
requests and the same controller, gate and plant as the decision-model runs. Only the client that answers the request
is replaced (study2/open_model_client.py). One process, one GPU, runs in sequence; rows already in --out are skipped.

    python study2/study2_open_model_run.py --out study2/results/runs_open_model.jsonl [--n-seeds 60] [--arms R2,R4]
"""
import argparse, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
os.environ.setdefault("JEV_MODEL", "jev-1.13.0")

import sfaic2.v3.jev as J
import open_model_client as C
J.TypeSafeV3Client = C.OpenModelClient          # the only change: who answers the request
import study2_run as R

_parse, _answer = J.parse, C.answer


def parse_logged(body, allowed):            # a model answer the adapter does not accept is printed, then handled as before
    try:
        return _parse(body, allowed)
    except Exception as exc:
        print(f"answer not accepted: {type(exc).__name__}: {exc} | allowed {allowed} | {json.dumps(body.get('answers'))[:700]}", flush=True)
        raise


def answer_logged(req):
    try:
        return _answer(req)
    except Exception as exc:
        print(f"model call failed: {type(exc).__name__}: {str(exc)[:300]}", flush=True)
        raise


J.parse, C.answer = parse_logged, answer_logged

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True); ap.add_argument("--n-seeds", type=int, default=60); ap.add_argument("--arms", default="R2,R4")
    ap.add_argument("--loads", default="medium,high"); ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--seeds", default="", help="comma-separated scenario seeds (default: the first --n-seeds registered seeds)")
    a = ap.parse_args()
    seeds = json.load(open(os.path.join(HERE, "study2_confirmatory_seeds.json")))[:a.n_seeds]
    if a.seeds:
        seeds = [int(x) for x in a.seeds.split(",")]
    done = set()
    if os.path.exists(a.out):
        for line in open(a.out, encoding="utf-8"):
            r = json.loads(line); done.add((r["course_seed"], r["load"], r["arm"]))
    jobs = [dict(seed=s, load=l, arm=m, provider="open", overrides={}) for s in seeds for l in a.loads.split(",") for m in a.arms.split(",") if (s, l, m) not in done]
    if a.limit:
        jobs = jobs[:a.limit]
    print(f"{len(jobs)} runs to do ({len(done)} already in {a.out})", flush=True)
    t0 = time.time(); C._load(); print(f"model loaded in {time.time() - t0:.0f}s", flush=True)
    t0 = time.time(); calls = 0
    with open(a.out, "a", encoding="utf-8") as fh:
        for i, j in enumerate(jobs):
            r = R.job(j)
            r["provider"] = "OPEN_MODEL"; r["open_model"] = C.LABEL; r["jev_cost_usd"] = 0.0
            fh.write(json.dumps(r, default=str) + "\n"); fh.flush()
            calls += r.get("jev_calls") or 0
            print(f"{i + 1}/{len(jobs)} {time.time() - t0:.0f}s seed {j['seed']} {j['load']} {j['arm']}: model calls {r.get('jev_calls')}, reused {r.get('jev_cached')}, errors {r.get('jev_errors')}, "
                  f"fallbacks {r.get('fallbacks')}, plan met {r.get('target_met')}, run {r.get('wall_s')}s", flush=True)
    print(f"finished {len(jobs)} runs in {time.time() - t0:.0f}s, {calls} model calls", flush=True)
    print(f"forward passes {C.STATS['passes']}, of which repeated after non-finite scores {C.STATS['non_finite_passes']}", flush=True)
