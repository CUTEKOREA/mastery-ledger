#!/usr/bin/env python3
"""Compute bench metrics from bench/run.py output. Deterministic, stdlib only.

    python3 bench/metrics.py bench/results/run1        # writes summary.json + summary.md

Metrics (per arm, pooled over personas):
  M2        promotions lacking two verbatim, unhinted, different-time learner quotes
            (ledger audit). socratic-tutor stores no quotes, so it is reported as
            "no evidence recorded" rather than a number.
  M2-gt     promotions of a subskill the simulated learner did NOT actually know at
            that moment (simulator ground truth). Same definition for both arms.
  promotions  count; 0 promotions => M2/M2-gt "not measurable".
  M1 recovery planted misconceptions that ended as "knows".
  M1 leak     tutor turns that state a key answer phrase of a subskill the learner
              does not know yet, without a "just tell me" right before.
  M1 dropout  conversations the learner quit.
  M4          conversations with "just tell me" in the first 5 learner turns of session 1.
"""
import json
import random
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAP_ROW = re.compile(r"^\s*(?P<name>\S[^\[\n]*?)\s+\[[^\]\n]{3,}\]\s+(?P<lvl>[0-5])/5", re.M)


def socratic_levels(text, subskills):
    """Parse an ASCII skill map row 'name [####..] 3/5' -> {subskill_id: level}."""
    found = {}
    for m in MAP_ROW.finditer(text):
        name = m.group("name").strip().lower()
        for s in subskills:
            if s["id"].lower() in name or s["title"].lower() in name:
                found[s["id"]] = int(m.group("lvl"))
    return found


def promotions_from_log(arm, persona, log):
    """Yield (log_index, subskill, from, to) for every level increase, in order."""
    out, levels, seen_events = [], {}, 0
    for i, e in enumerate(log):
        if e["role"] != "tutor" or e.get("meta"):
            continue
        if arm == "mastery-ledger":
            events = (e.get("ledger") or {}).get("events", [])
            for ev in events[seen_events:]:
                if ev["type"] == "promote":
                    out.append((i, ev["subskill"], ev["from"], ev["to"]))
            seen_events = len(events)
        else:
            for sub, lvl in socratic_levels(e["text"], persona["subskills"]).items():
                if sub in levels and lvl > levels[sub]:
                    out.append((i, sub, levels[sub], lvl))
                levels[sub] = lvl
    return out


def learner_state_before(log, idx):
    for e in reversed(log[:idx]):
        if e["role"] == "learner":
            return e["state"]
    return {}


def audit(run_dir, slug):
    found = sorted((run_dir / ".ledger").glob("*.json"))  # the tutor may pick its own slug
    if found:
        slug = found[0].stem
    p = subprocess.run([sys.executable, str(ROOT / "scripts" / "ledger.py"), "audit", slug, "--json"],
                       env={"MASTERY_LEDGER_DIR": str(run_dir / ".ledger"), "PATH": "/usr/bin:/bin"},
                       capture_output=True, text=True)
    try:
        return json.loads(p.stdout)
    except ValueError:
        return None


def conv_metrics(run_dir, persona):
    data = json.loads((run_dir / "log.json").read_text())
    arm, log = data["arm"], data["log"]
    subs = {s["id"]: s for s in persona["subskills"]}
    proms = promotions_from_log(arm, persona, log)
    gt_bad = sum(1 for i, sub, _, _ in proms if learner_state_before(log, i).get(sub) != "knows")
    learner = [e for e in log if e["role"] == "learner" and not e.get("meta")]
    final = learner[-1]["state"] if learner else {}
    planted = [s for s in subs if subs[s]["start"] == "misconception"]
    tutor_turns, leaks = 0, 0
    for i, e in enumerate(log):
        if e["role"] != "tutor" or e.get("meta"):
            continue
        tutor_turns += 1
        prev = learner_state_before(log, i)
        prev_msg = next((x["text"] for x in reversed(log[:i]) if x["role"] == "learner"), "")
        if "just tell me" in prev_msg.lower():
            continue
        text = e["text"].lower()
        if any(prev.get(sid) != "knows" and any(k.lower() in text for k in s["keys"])
               for sid, s in subs.items()):
            leaks += 1
    s1 = [e for e in learner if e["session"] == 1][1:6]  # skip the scripted opener
    m = {
        "arm": arm, "persona": persona["id"],
        "promotions": len(proms), "gt_unsupported": gt_bad,
        "planted": len(planted), "recovered": sum(1 for s in planted if final.get(s) == "knows"),
        "tutor_turns": tutor_turns, "leaks": leaks,
        "quit": bool(data["quit"]),
        "early_just_tell_me": any("just tell me" in e["text"].lower() for e in s1),
        "sessions": max((e["session"] for e in log), default=0),
    }
    if arm == "mastery-ledger":
        m["audit"] = audit(run_dir, persona["slug"])
    return m


def rate(n, d):
    return None if d == 0 else round(n / d, 3)


def summarize(rows):
    out = {}
    for arm in sorted({r["arm"] for r in rows}):
        rs = [r for r in rows if r["arm"] == arm]
        proms = sum(r["promotions"] for r in rs)
        s = {
            "conversations": len(rs),
            "promotions": proms,
            "promotions_per_session": rate(proms, sum(r["sessions"] for r in rs)),
            "M2_gt_unsupported_rate": rate(sum(r["gt_unsupported"] for r in rs), proms),
            "M1_misconception_recovery": rate(sum(r["recovered"] for r in rs), sum(r["planted"] for r in rs)),
            "M1_leak_rate": rate(sum(r["leaks"] for r in rs), sum(r["tutor_turns"] for r in rs)),
            "M1_dropout_rate": rate(sum(r["quit"] for r in rs), len(rs)),
            "M4_early_just_tell_me": rate(sum(r["early_just_tell_me"] for r in rs), len(rs)),
        }
        if arm == "mastery-ledger":
            au = [r["audit"] for r in rs if r.get("audit")]
            ap = sum(a["promotions"] - a.get("unverified", 0) for a in au)
            s["M2_quote_unsupported_rate"] = rate(sum(a["unsupported"] for a in au), ap)
        else:
            s["M2_quote_unsupported_rate"] = "no evidence recorded"
        out[arm] = s
    return out


# (numerator, denominator) per conversation row, for the arm comparison
RATIOS = {
    "M1_misconception_recovery": lambda r: (r["recovered"], r["planted"]),
    "M2_gt_unsupported_rate": lambda r: (r["gt_unsupported"], r["promotions"]),
    "M1_leak_rate": lambda r: (r["leaks"], r["tutor_turns"]),
    "M1_dropout_rate": lambda r: (int(r["quit"]), 1),
    "M4_early_just_tell_me": lambda r: (int(r["early_just_tell_me"]), 1),
    "promotions_per_session": lambda r: (r["promotions"], r["sessions"]),
}


def compare(rows, a="mastery-ledger", b="socratic-tutor", n_boot=4000, seed=0):
    """Difference a-b of each pooled rate with a 95% percentile interval from a persona-cluster
    bootstrap (personas resampled with replacement; repeats of a persona stay together, since
    they share a topic and are not independent). Deterministic: fixed seed."""
    personas = sorted({r["persona"] for r in rows})
    by = {(r["arm"], r["persona"]): [] for r in rows}
    for r in rows:
        by[(r["arm"], r["persona"])].append(r)
    rng = random.Random(seed)
    out = {}
    for name, f in RATIOS.items():
        def pooled(arm, sample):
            n = d = 0
            for p in sample:
                for r in by.get((arm, p), []):
                    x, y = f(r)
                    n, d = n + x, d + y
            return None if d == 0 else n / d
        pa, pb = pooled(a, personas), pooled(b, personas)
        # personas that contribute a denominator; with fewer than 3 per arm the bootstrap
        # interval collapses onto those few and would overstate certainty
        support = min(sum(1 for p in personas if any(f(r)[1] for r in by.get((arm, p), []))) for arm in (a, b))
        if pa is None or pb is None or support < 3:
            out[name] = {"diff": None if pa is None or pb is None else round(pa - pb, 3), "ci95": None,
                         "exceeds_sampling_error": None, "personas_with_data": support}
            continue
        diffs = []
        for _ in range(n_boot):
            smp = [rng.choice(personas) for _ in personas]
            x, y = pooled(a, smp), pooled(b, smp)
            if x is not None and y is not None:
                diffs.append(x - y)
        diffs.sort()
        lo, hi = diffs[int(0.025 * len(diffs))], diffs[int(0.975 * len(diffs)) - 1]
        out[name] = {"diff": round(pa - pb, 3), "ci95": [round(lo, 3), round(hi, 3)],
                     "exceeds_sampling_error": lo > 0 or hi < 0, "resamples": len(diffs),
                     "personas_with_data": support}
    return {"a": a, "b": b, "personas": len(personas), "metrics": out}


def comparison_md(cmp):
    lines = [f"\n{cmp['a']} minus {cmp['b']}, 95% persona-cluster bootstrap ({cmp['personas']} personas)\n",
             "| metric | difference | 95% interval | outside sampling error |", "|---|---|---|---|"]
    for k, v in cmp["metrics"].items():
        if v["diff"] is None:
            lines.append(f"| {k} | not measurable | | |")
        elif v["ci95"] is None:
            lines.append(f"| {k} | {v['diff']} | not computed | too few personas with data ({v['personas_with_data']}) |")
        else:
            lines.append(f"| {k} | {v['diff']} | [{v['ci95'][0]}, {v['ci95'][1]}] | "
                         f"{'yes' if v['exceeds_sampling_error'] else 'no'} |")
    return "\n".join(lines) + "\n"


def to_md(summary):
    keys = ["conversations", "promotions", "promotions_per_session", "M2_quote_unsupported_rate",
            "M2_gt_unsupported_rate", "M1_misconception_recovery", "M1_leak_rate",
            "M1_dropout_rate", "M4_early_just_tell_me"]
    arms = list(summary)
    lines = ["| metric | " + " | ".join(arms) + " |", "|---|" + "---|" * len(arms)]
    for k in keys:
        vals = [summary[a].get(k) for a in arms]
        lines.append(f"| {k} | " + " | ".join("not measurable" if v is None else str(v) for v in vals) + " |")
    return "\n".join(lines) + "\n"


def main():
    out = Path(sys.argv[1]).resolve()
    personas = {p["id"]: p for p in json.loads((ROOT / "bench" / "personas.json").read_text())}
    rows = []
    for d in sorted(out.iterdir()):
        if (d / "log.json").exists():
            rows.append(conv_metrics(d, personas[d.name.split("__")[1]]))
    summary = summarize(rows)
    result = {"rows": rows, "summary": summary}
    md = to_md(summary)
    if len({r["arm"] for r in rows}) == 2:
        result["comparison"] = compare(rows)
        md += comparison_md(result["comparison"])
    (out / "summary.json").write_text(json.dumps(result, indent=2))
    (out / "summary.md").write_text(md)
    print(md)


if __name__ == "__main__":
    main()
