"""Study-2 batch runner (paired design): every (seed, load) is run in every listed mode with identical random streams.

    python study2_run.py --seeds seeds.json --arms R1,R1s,R3r,R4r,R5 --out runs.jsonl [--provider mock] [--workers 4] [--set key=value ...]

Settings of study 2 (STUDY2 below) are fixed here; --set overrides one for a pre-specified sensitivity run (e.g.
recurrence_p_unstable=0.0, or defect_image_ratio=0.1 for the study-1 defect share). Rule-based modes make no decision-model calls. Rows already in --out are skipped, so an
interrupted run can be resumed. Each row also keeps a compact decision log
(time, decision maker, proposed and final action, gate verdict, request hash, cache flag, model answer ok, top action probability)."""
import argparse, json, os, sys, time
from multiprocessing import Pool

STUDY2 = {"power.trip_curve": "idmt", "power.idmt_tms": 0.4, "power.limit_min_kw": 33.0, "power.limit_max_kw": 56.0,
          "plan_stop": True, "operator_policy": "rules", "recurrence_p_unstable": 0.3}
DEFECT_IMAGE_RATIO = None      # defect share = 1 - nominal yield of each line (Table 1), not a separate lot-quality setting
DROP = ("cause_pairs",)


def factory(overrides):
    from sfaic2.v3.config import default_factory
    f = default_factory()
    for k, v in {**STUDY2, **{k: v for k, v in overrides.items() if k != "defect_image_ratio"}}.items():
        obj, name = (f.power, k[6:]) if k.startswith("power.") else (f, k)
        setattr(obj, name, v)
    return f


def job(a):
    from sfaic2.v3.live import LiveSession
    t0 = time.time()
    ls = LiveSession("RND", a["load"], a["seed"], a["arm"], a["provider"], camera_mode="replay", unit_judge="mock", defect_image_ratio=a["overrides"].get("defect_image_ratio", DEFECT_IMAGE_RATIO),
                     headless=True, source="batch", autosave=False, factory=factory(a["overrides"]))
    ls.control("run_to_end")
    r = {k: v for k, v in ls.result.items() if not k.startswith("_") and k not in DROP}
    try:        # compact decision log (for the repeatability analysis) and the model versions that answered; never allowed to stop a run
        D = ls.E["ctrl"].decisions
        r["decision_log"] = [[d.get("t"), d.get("decided_by"), d.get("proposed"), d.get("final"), d.get("gate"), (d.get("jev") or {}).get("request_hash"), (d.get("jev") or {}).get("cached"),
                              (d.get("jev") or {}).get("ok"), max(((d.get("jev") or {}).get("action_probs") or {"": None}).values())] for d in D]
        r["jev_models"] = sorted({str((d.get("jev") or {}).get("resolved_model")) for d in D if (d.get("jev") or {}).get("resolved_model")})
    except Exception as exc:  # noqa: BLE001
        print("decision log not kept:", type(exc).__name__, exc, flush=True)
    r.update(course_seed=a["seed"], overrides=json.dumps(a["overrides"], sort_keys=True), wall_s=round(time.time() - t0, 2),
             event_kinds=",".join(sorted({x.kind for x in ls.E["faults"]})), n_events=len(ls.E["faults"]),
             limit_kw=min([x.params["available_kw"] for x in ls.E["faults"] if x.kind == "POWER_LIMIT"] or [None], key=lambda v: (v is None, v)))
    return r


def parse(v):
    try:
        return json.loads(v)
    except Exception:
        return v


if __name__ == "__main__":
    try:        # real-model runs on the researcher's machine: settings and key come from its own .env, as in study 1
        from dotenv import load_dotenv
        load_dotenv(".env", override=False)
    except Exception:  # noqa: BLE001
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", required=True); ap.add_argument("--arms", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--loads", default="medium,high"); ap.add_argument("--provider", default="mock"); ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--set", action="append", default=[])
    a = ap.parse_args()
    ov = {kv.split("=", 1)[0]: parse(kv.split("=", 1)[1]) for kv in a.set}
    seeds = json.load(open(a.seeds))
    okey = json.dumps(ov, sort_keys=True)
    done = set()
    if os.path.exists(a.out):
        for line in open(a.out):
            r = json.loads(line); done.add((r["course_seed"], r["load"], r["arm"], r["overrides"]))
    jobs = [dict(seed=s, load=l, arm=m, provider=a.provider, overrides=ov) for s in seeds for l in a.loads.split(",") for m in a.arms.split(",")
            if (s, l, m, okey) not in done]
    print(f"{len(jobs)} runs to do ({len(done)} already in {a.out})", flush=True)
    t0 = time.time()
    with Pool(a.workers) as pool, open(a.out, "a") as fh:
        for i, r in enumerate(pool.imap_unordered(job, jobs, chunksize=2)):
            fh.write(json.dumps(r, default=str) + "\n"); fh.flush()
            if i % 50 == 49:
                print(f"{i + 1}/{len(jobs)} {time.time() - t0:.0f}s", flush=True)
    print(f"finished {len(jobs)} runs in {time.time() - t0:.0f}s", flush=True)
