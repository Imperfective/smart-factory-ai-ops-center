"""Study 2: builds the supplement of the article (Online Resource 2, Tables S20 onwards) from the stored result tables.

Reads the CSV tables and run files in results/ and writes results/Online_Resource_2.docx. Needs python-docx.
Tables S28 and S29 (open-weight model, exploratory) and Table S30 (its option-order control) are added when their tables are present.

    python study2/study2_supplement.py
"""
import json, os, sys
import numpy as np, pandas as pd
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results")
sys.path.insert(0, HERE)
import study2_analyze as S

R = lambda name: os.path.join(RES, name)
MODES = ["R0", "R1", "R1s", "R2", "R3r", "R3", "R4r", "R4", "R5"]
DEC = dict(target_met=3, forbidden_allowed=3, cost_balanced=0, overloads=3, tripped_min=2, kwh_per_good=4, factory_kwh_total=1, good_to_target=3, escalations=2, backup_share=3, blocked_min=1,
           line_kwh_per_good=4, fixed_kwh_per_good=4, parts_per_good=3)
ORDER = ["H1 architecture (same rules)", "H2 model inside architecture", "H3 model alone", "validation + full gate + validated transport", "live headroom + network context", "architecture (same model)", "model inside R3",
         "full system vs baseline", "planner reference", "stabilisation wait", "statistical + forecast detection"]
SETTINGS = {"{}": "Registered settings", '{"recurrence_p_unstable": 0.0}': "Repeat-fault probability 0.0", '{"recurrence_p_unstable": 0.6}': "Repeat-fault probability 0.6", '{"operator_policy": "planner"}': "Operator decides like the planner",
            '{"power.trip_curve": "instant"}': "Immediate trip", '{"power.idmt_tms": 0.2}': "Time multiplier 0.2", '{"power.idmt_tms": 0.8}': "Time multiplier 0.8", '{"plan_stop": false}': "No stop after the plan is secured",
            '{"defect_image_ratio": 0.1}': "Defect share 10%"}


def f(v, metric):
    if pd.isna(v):
        return "–"
    s = f"{v:.{DEC.get(metric, 3)}f}"
    if float(s) == 0:
        s = s.lstrip("-")
    return s.replace("-", "−")


def dci(r, metric, lo="ci_low", hi="ci_high"):
    return f"{f(r['diff'], metric)} [{f(r[lo], metric)}, {f(r[hi], metric)}]"


def pf(p):
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


def para(doc, text, bold=False, size=11, after=6):
    p = doc.add_paragraph(); r = p.add_run(text); r.bold = bold; r.font.size = Pt(size); p.paragraph_format.space_after = Pt(after)
    return p


def table(doc, label, caption, header, rows, note=None, first_w=4.2):
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(10); p.paragraph_format.space_after = Pt(3); p.paragraph_format.keep_with_next = True
    r = p.add_run(label + " "); r.bold = True; p.add_run(caption)
    t = doc.add_table(rows=1, cols=len(header)); t.style = "Table Grid"; t.autofit = False
    wrest = (25.7 - first_w) / (len(header) - 1)

    def fill(cells, vals, bold=False):
        for i, (c, v) in enumerate(zip(cells, vals)):
            c.width = Cm(first_w if i == 0 else wrest); c.text = ""; pp = c.paragraphs[0]; rr = pp.add_run(str(v)); rr.font.size = Pt(8.5); rr.bold = bold
            pp.paragraph_format.space_after = Pt(0); pp.alignment = WD_ALIGN_PARAGRAPH.LEFT if i == 0 else WD_ALIGN_PARAGRAPH.CENTER
    fill(t.rows[0].cells, header, bold=True)
    for row in rows:
        fill(t.add_row().cells, row)
    if note:
        para(doc, note, size=9, after=8)


def build():
    P = pd.read_csv(R("study2_confirmatory_all_primary.csv")); M = pd.read_csv(R("study2_confirmatory_all_means.csv")); Sx = pd.read_csv(R("study2_confirmatory_all_secondary.csv"))
    Sx = pd.concat([Sx, P[P.metric == "target_met"][Sx.columns]], ignore_index=True)
    SE = pd.read_csv(R("study2_confirmatory_sensitivity.csv")); AD = pd.read_csv(R("study2_added_repeat_fault_R1.csv")); RP = pd.read_csv(R("study2_model_repeatability.csv"))
    seeds60 = json.load(open(os.path.join(HERE, "study2_confirmatory_seeds.json")))[:60]
    raw = S.load([R("runs_rules.jsonl"), R("runs_model.jsonl")]); raw = raw[raw.overrides == "{}"]
    per_load = raw.groupby(["arm", "load"]).size(); assert per_load.nunique() == 1; n_load = int(per_load.iloc[0])
    sec = Sx[(Sx.metric == "target_met") & ~Sx.label.str.startswith("H")]; o = np.argsort(sec.p.values); k = len(sec)
    holm_ok = bool(np.allclose(np.maximum.accumulate(np.minimum(1, sec.p.values[o] * (k - np.arange(k)))), sec.p_holm.values[o], atol=2e-4))
    have_open = os.path.exists(R("study2_open_model_means.csv")); have_order = have_open and os.path.exists(R("study2_open_model_order_means.csv"))
    last = "S30" if have_order else "S29" if have_open else "S27"

    doc = Document(); s0 = doc.sections[0]; s0.orientation = WD_ORIENT.LANDSCAPE; s0.page_width, s0.page_height = Cm(29.7), Cm(21.0)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(s0, side, Cm(2))
    st = doc.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(11); st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    para(doc, "Online Resource 2", bold=True, size=14, after=4)
    para(doc, f"Study 2: pre-registered confirmatory study. Tables S20–{last}", bold=True, size=12, after=8)
    para(doc, "All tables refer to the 210 new scenarios at two loads (420 pairs) unless stated otherwise. Differences are paired (same scenario and load). Intervals are 95% confidence intervals from 10,000 bootstrap resamples of scenarios, with both loads of a scenario kept together. p values are from a sign-flip permutation test on scenario-level differences (100,000 permutations). The plant settings, hypotheses, sample size and analysis were fixed in the pre-registration document before the confirmatory seeds were run. Modes: R0, fixed-threshold detection with rules; R1, statistical and forecast detection with rules; R1s, R1 with a stabilization wait; R2, R1 with the decision model; R3r and R3, validation, full gate and validated transport with rules or the model; R4r and R4, R3r and R3 with live power headroom and network context; R5, planner on the information of R4.", size=10, after=8)
    rows = []
    for _, r in P.iterrows():
        m = r.metric; out = "confirmed" if r.p_holm < 0.05 else ("equivalent" if r.equivalent_within_sesoi is True else "inconclusive")
        rows.append([r.label, f"{r.a} − {r.b}", f(r.mean_a, m), f(r.mean_b, m), dci(r, m), f"[{f(r.ci90_low, m)}, {f(r.ci90_high, m)}]", pf(r.p), pf(r.p_holm), f"{int(r.a_only)} / {int(r.b_only)}", out])
    table(doc, "Table S20.", "Registered hypotheses. H1–H3: share of shifts that met the plan; H4: energy in kWh per good part and per shift.",
          ["Hypothesis", "Contrast", "Mean, first", "Mean, second", "Difference [95% CI]", "90% CI", "p", "Holm p", "Pairs higher in first / second", "Outcome"], rows,
          "Holm adjustment within H1–H3 and within the two forms of H4. Registered rule for H2 and H3: equivalence is claimed if the 90% CI lies within ±0.03; a difference that is neither significant nor equivalent is inconclusive.", first_w=4.6)
    cols = ["target_met", "forbidden_allowed", "cost_balanced", "overloads", "tripped_min", "kwh_per_good", "factory_kwh_total", "good_to_target", "escalations", "backup_share", "blocked_min"]
    head = ["Mode", "Plan completion", "Unsafe commands", "Operating loss", "Overloads", "Trip downtime (min)", "kWh per good part", "kWh per shift", "Good parts / target", "Escalations", "Backup-line share", "Blocked (min)"]
    Mb = M[M.load == "both"].set_index("arm")
    table(doc, "Table S21.", "Means per mode over 420 shifts (both loads). Counts and minutes are per shift.", head, [[a] + [f(Mb.loc[a, c], c) for c in cols] for a in MODES],
          "Backup-line share: share of good parts made on the backup line. Blocked: minutes per shift in which a line stood blocked for lack of transport.", first_w=1.6)
    cols2 = ["target_met", "forbidden_allowed", "cost_balanced", "kwh_per_good", "factory_kwh_total", "good_to_target", "backup_share"]
    rows = []
    for ld in ("medium", "high"):
        Ml = M[M.load == ld].set_index("arm")
        rows += [[f"{a}, {ld} load"] + [f(Ml.loc[a, c], c) for c in cols2] for a in MODES]
    table(doc, "Table S22.", f"Means per mode by load ({n_load} shifts per mode and load).", ["Mode and load", "Plan completion", "Unsafe commands", "Operating loss", "kWh per good part", "kWh per shift", "Good parts / target", "Backup-line share"], rows, first_w=3.4)
    mets = ["target_met", "forbidden_allowed", "cost_balanced", "kwh_per_good", "factory_kwh_total"]; rows = []
    for lab in ORDER:
        g = Sx[Sx.label == lab].set_index("metric"); r0 = g.loc["target_met"]
        rows.append([f"{r0.a} − {r0.b}: {lab.replace('stabilisation', 'stabilization')}"] + [dci(g.loc[m], m) for m in mets] + [pf(r0.p_holm) if not lab.startswith("H") else "see S20"])
    table(doc, "Table S23.", "Paired comparisons on five outcomes. Values are mean differences [95% CI].", ["Contrast", "Plan completion", "Unsafe commands per shift", "Operating loss", "kWh per good part", "kWh per shift", "Holm p, plan completion"], rows,
          ("Holm adjustment across the eight secondary comparisons. " if holm_ok else "Holm-adjusted p as produced by the registered analysis script. ") + "The secondary comparisons are descriptive and were registered as such.", first_w=6.4)
    mets = ["line_kwh_per_good", "fixed_kwh_per_good", "parts_per_good", "backup_share", "blocked_min", "tripped_min", "escalations"]; rows = []
    for lab in ORDER[:5]:
        g = Sx[Sx.label == lab].set_index("metric"); r0 = g.loc["target_met"]
        rows.append([f"{r0.a} − {r0.b}"] + [dci(g.loc[m], m) for m in mets])
    table(doc, "Table S24.", "Sources of the energy and cost differences. Values are mean differences [95% CI].",
          ["Contrast", "Line kWh per good part", "Other kWh per good part", "Parts processed per good part", "Backup-line share", "Blocked (min per shift)", "Trip downtime (min per shift)", "Escalations per shift"], rows, first_w=2.4)
    rows = []
    for stg in SE.setting.drop_duplicates():
        g = SE[SE.setting == stg].set_index("metric"); n = int(g.pairs.iloc[0])
        cell = lambda m, mm: f"{f(g.loc[m, 'diff'], mm)} [{f(g.loc[m, 'lo'], mm)}, {f(g.loc[m, 'hi'], mm)}]"
        rows.append([SETTINGS[stg.strip()], f(g.loc["target_met", "R4r"], "target_met"), f(g.loc["target_met", "R1s"], "target_met"), cell("target_met", "target_met"), cell("kwh_per_good", "kwh_per_good"),
                     cell("factory_kwh_total", "factory_kwh_total"), cell("forbidden_allowed", "forbidden_allowed"), cell("target_met R5-R4r", "target_met")])
    table(doc, "Table S25.", f"Registered sensitivity runs on the first 60 scenarios ({n} pairs), one setting changed at a time. Differences are R4r − R1s [95% CI] unless stated; no tests were registered for these runs.",
          ["Setting", "Plan completion, R4r", "Plan completion, R1s", "Plan completion", "kWh per good part", "kWh per shift", "Unsafe commands per shift", "Plan completion, R5 − R4r"], rows,
          "R4r and R1s both wait for stabilization, so the repeat-fault probability does not change their runs (see Table S26).", first_w=5.2)
    rows = []
    for stg in AD.setting.drop_duplicates():
        g = AD[AD.setting == stg]; lab = {"{}": "0.3 (registered)", '{"recurrence_p_unstable": 0.0}': "0.0", '{"recurrence_p_unstable": 0.6}': "0.6"}[stg.strip()]

        def cell(contrast, m):
            r = g[(g.contrast == contrast) & (g.metric == m)].iloc[0]
            return f"{f(r['diff'], m)} [{f(r.lo, m)}, {f(r.hi, m)}]"
        r1 = g[(g.contrast == "R1s-R1") & (g.metric == "target_met")].iloc[0]
        rows.append([lab, f(r1.b, "target_met"), cell("R1s-R1", "target_met"), cell("R4r-R1", "target_met"), cell("R1s-R1", "forbidden_allowed"), cell("R1s-R1", "cost_balanced")])
    rows.sort(key=lambda r: float(r[0].split()[0]))
    table(doc, "Table S26.", f"Added runs, not registered: R1 at three repeat-fault probabilities on the same {int(AD.pairs.iloc[0])} pairs. Values are mean differences [95% CI].",
          ["Repeat-fault probability", "Plan completion, R1", "Plan completion, R1s − R1", "Plan completion, R4r − R1", "Unsafe commands per shift, R1s − R1", "Operating loss, R1s − R1"], rows,
          "These runs were added after the registered sensitivity run on the repeat-fault probability proved uninformative, because none of the registered modes restarts before stabilization.", first_w=4.2)
    reps = [S.load([R(n)]) for n in ("runs_model.jsonl", "runs_model_rep2.jsonl", "runs_model_rep3.jsonl")]; reps = [d[d.seed.isin(seeds60) & (d.overrides == "{}")] for d in reps]
    rows = []
    for arm in ("R2", "R4"):
        tm = [d[d.arm == arm].set_index(["seed", "load"]).target_met for d in reps]; j = pd.concat(tm, axis=1, join="inner"); assert len(j) == 120
        g = RP[RP.arm == arm]
        rows.append([arm, ", ".join(f"{x.mean():.3f}" for x in tm), int((j.nunique(axis=1) > 1).sum()), "; ".join(f"{int(r.same_action)} of {int(r.matched_requests)} ({100 * r.agreement:.1f}%)" for _, r in g.iterrows()),
                     ", ".join(str(int(x)) for x in g.identical_decision_sequences)])
    table(doc, "Table S27.", "Repeatability of the decision model: the first 60 scenarios (120 shifts per mode) run three times without reuse of earlier responses.",
          ["Mode", "Plan completion in runs 1, 2, 3", "Pairs whose completion changed", "Same action on identical requests: runs 1–2; 1–3; 2–3", "Shifts with an identical decision sequence (of 120): runs 1–2; 1–3; 2–3"], rows,
          "Identical requests are requests with the same content in two runs. A shift whose earlier decisions differ sends different later requests, so the number of matched requests varies between run pairs.", first_w=1.6)
    if have_open:
        OM = pd.read_csv(R("study2_open_model_means.csv")).set_index("arm"); OC = pd.read_csv(R("study2_open_model_contrasts.csv")); OA = pd.read_csv(R("study2_open_model_agreement.csv")).set_index("arm")
        prov = json.load(open(R("open_model_provenance.json"), encoding="utf-8"))
        names = {"R1": "R1 (rules)", "R1s": "R1s (rules)", "R2": "R2 (decision model)", "R2o": "R2o (open-weight model)", "R4r": "R4r (rules)", "R4": "R4 (decision model)", "R4o": "R4o (open-weight model)", "R5": "R5 (planner)"}
        c8 = ["target_met", "forbidden_allowed", "cost_balanced", "kwh_per_good", "factory_kwh_total", "good_to_target", "escalations", "backup_share"]
        table(doc, "Table S28.", f"Open-weight model, exploratory (not registered): means on the first 60 scenarios at both loads ({int(OM.shifts.iloc[0])} shifts per mode). R2o and R4o are R2 and R4 with {prov['model']} in place of the decision model.",
              ["Mode", "Plan completion", "Unsafe commands", "Operating loss", "kWh per good part", "kWh per shift", "Good parts / target", "Escalations", "Backup-line share"], [[names[a]] + [f(OM.loc[a, c], c) for c in c8] for a in OM.index],
              f"The open-weight model received the same requests as the decision model and answered from the scores of the option letters, without sampling ({prov['quantisation']}; model revision {prov['model_revision'][:12]}; "
              f"torch {prov['torch']}, transformers {prov['transformers']}). The decision-model rows are the first of its three runs.", first_w=4.4)
        mets = ["target_met", "forbidden_allowed", "cost_balanced", "kwh_per_good", "factory_kwh_total", "escalations", "backup_share"]; rows = []
        for con in OC.contrast.drop_duplicates():
            g = OC[OC.contrast == con].set_index("metric"); a, b = con.split("-")
            rows.append([f"{a} − {b}"] + [f"{f(g.loc[m, 'diff'], m)} [{f(g.loc[m, 'lo'], m)}, {f(g.loc[m, 'hi'], m)}]" for m in mets] + [pf(g.loc["target_met", "p"])])
        table(doc, "Table S29.", "Open-weight model, exploratory: paired differences [95% CI] on the same 120 pairs.",
              ["Contrast", "Plan completion", "Unsafe commands per shift", "Operating loss", "kWh per good part", "kWh per shift", "Escalations per shift", "Backup-line share", "p, plan completion"], rows,
              f"p values are unadjusted. On identical requests the open-weight model and the decision model chose the same action in {int(OA.loc['R4', 'same_action'])} of {int(OA.loc['R4', 'matched_requests'])} cases in R4 "
              f"and in {int(OA.loc['R2', 'same_action'])} of {int(OA.loc['R2', 'matched_requests'])} in R2, where the only identical request of a shift is the first: there the open-weight model always chose to run both lines and the decision model to continue on the main line.", first_w=2.4)
    if have_order:
        QM = pd.read_csv(R("study2_open_model_order_means.csv")).set_index("arm"); QC = pd.read_csv(R("study2_open_model_order_contrasts.csv")); QA = pd.read_csv(R("study2_open_model_order_agreement.csv")).set_index("arm")
        qlab = {"R1": "R1 (rules)", "R2o": "R2o, options in the original order", "R2v": "R2o, options in reverse order", "R4r": "R4r (rules)", "R4o": "R4o, options in the original order", "R4v": "R4o, options in reverse order"}
        rows = [[qlab[a]] + [f(QM.loc[a, m], m) for m in mets] for a in QM.index]
        for con, lab in (("R2v-R2o", "R2o: reverse − original order"), ("R4v-R4o", "R4o: reverse − original order"), ("R2v-R1", "R2o (reverse order) − R1"), ("R4v-R4r", "R4o (reverse order) − R4r")):
            g = QC[QC.contrast == con].set_index("metric")
            rows.append([lab] + [f"{f(g.loc[m, 'diff'], m)} [{f(g.loc[m, 'lo'], m)}, {f(g.loc[m, 'hi'], m)}]" for m in mets])
        table(doc, "Table S30.", f"Open-weight model, control for the order of the options (exploratory): the first 20 scenarios at both loads ({int(QM.shifts.iloc[0])} shifts per mode) run again with the options of every question lettered in reverse order. "
              "Means, and paired differences [95% CI] on the same 40 pairs.",
              ["Mode or contrast", "Plan completion", "Unsafe commands per shift", "Operating loss", "kWh per good part", "kWh per shift", "Escalations per shift", "Backup-line share"], rows,
              f"On identical requests the model chose the same action under both orders in {int(QA.loc['R2', 'same_action'])} of {int(QA.loc['R2', 'matched_requests'])} cases in R2 and in {int(QA.loc['R4', 'same_action'])} of {int(QA.loc['R4', 'matched_requests'])} in R4. "
              f"The first decision of a shift was the same in {int(QA.loc['R2', 'first_same']) + int(QA.loc['R4', 'first_same'])} of {int(QA.loc['R2', 'first_decisions']) + int(QA.loc['R4', 'first_decisions'])} shifts (run both lines).", first_w=4.6)
    para(doc, "Deviations from and additions to the pre-registration", bold=True, size=11, after=4)
    txt = ("The sample size, seeds, plant settings, hypotheses, tests and equivalence margin were applied as registered. The following points go beyond the registered plan. (1) The registered sensitivity run on the repeat-fault probability did not change any of the "
           "registered modes, so R1 was run at probabilities 0.0 and 0.6 (Table S26); these runs are labelled as unregistered in the article. (2) The rule-based modes were run twice, on two computers with different software versions; all runs agreed in every recorded "
           "value except the run time. The decision-model modes were run on a third computer; one scenario run there in a rule-based mode gave the same result.")
    if have_open:
        txt += (" (3) The comparison with an open-weight model (Tables S28 and S29) was added after the confirmatory analysis. A first complete run of it with float16 arithmetic returned non-finite scores in 5 answers and was set aside; "
                "the reported run uses bfloat16 arithmetic, in which no such score occurred.")
    if have_order:
        txt += " (4) The control for the order of the options (Table S30) was added after the open-weight comparison had been analyzed."
    para(doc, txt, size=10)
    doc.save(R("Online_Resource_2.docx"))
    d2 = Document(R("Online_Resource_2.docx")); print(len(d2.tables), "tables;", [len(t.rows) for t in d2.tables])
    return d2


if __name__ == "__main__":
    d2 = build()
    for t in d2.tables[7:]:
        for row in t.rows:
            print(" | ".join(c.text for c in row.cells))
        print()
