"""Draw the README difference chart from a bench summary.json (standard library only).

    python3 bench/plot.py bench/results/2026-12-09 docs/images/bench-differences.svg
"""
import json
import sys
from pathlib import Path

LABELS = {
    "M1_misconception_recovery": "Misconception recovered",
    "M2_gt_unsupported_rate": "Promotion of a skill not known",
    "M1_leak_rate": "Answer leaked before attempt",
    "promotions_per_session": "Promotions per session",
    "M1_dropout_rate": "Learner dropped out",
    "M4_early_just_tell_me": "Early “just tell me”",
}
INK, MUTED, GRID, ACCENT = "#1f2328", "#59636e", "#d1d9e0", "#b5651d"
W, ROW, TOP, LEFT, RIGHT = 820, 40, 92, 250, 190
LO, HI = -0.4, 0.6


def x(v: float) -> float:
    return LEFT + (v - LO) / (HI - LO) * (W - LEFT - RIGHT)


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def render(summary: dict) -> str:
    cmp = summary["comparison"]
    rows = [(k, cmp["metrics"][k]) for k in LABELS if k in cmp["metrics"]]
    h = TOP + ROW * len(rows) + 64
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" '
         'font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif">',
         f'<rect width="{W}" height="{h}" rx="12" fill="#ffffff"/>',
         f'<text x="24" y="36" font-size="18" font-weight="600" fill="{INK}">Only misconception recovery differs beyond sampling error</text>',
         f'<text x="24" y="60" font-size="13" fill="{MUTED}">{esc(cmp["a"])} minus {esc(cmp["b"])} · 95% persona-cluster bootstrap '
         f'· {cmp["personas"]} personas × 3 repeats · simulated learners</text>']
    for t in (-0.4, -0.2, 0.0, 0.2, 0.4, 0.6):
        o.append(f'<line x1="{x(t):.1f}" y1="{TOP - 8}" x2="{x(t):.1f}" y2="{TOP + ROW * len(rows) - 8}" '
                 f'stroke="{INK if t == 0 else GRID}" stroke-width="{1.5 if t == 0 else 1}"/>')
        o.append(f'<text x="{x(t):.1f}" y="{TOP + ROW * len(rows) + 10}" font-size="12" fill="{MUTED}" '
                 f'text-anchor="middle">{t:+.1f}</text>'.replace("+0.0", "0"))
    o.append(f'<text x="{x(0):.1f}" y="{TOP + ROW * len(rows) + 30}" font-size="12" fill="{MUTED}" text-anchor="middle">'
             f'← {esc(cmp["b"])} higher · {esc(cmp["a"])} higher →</text>')
    for i, (k, m) in enumerate(rows):
        y = TOP + ROW * i + 12
        c = ACCENT if m["exceeds_sampling_error"] else MUTED
        lo, hi = m["ci95"]
        o.append(f'<text x="24" y="{y + 4}" font-size="14" fill="{INK}">{esc(LABELS[k])}</text>')
        if hi > lo:
            o.append(f'<line x1="{x(lo):.1f}" y1="{y}" x2="{x(hi):.1f}" y2="{y}" stroke="{c}" stroke-width="2.5" stroke-linecap="round"/>')
        o.append(f'<circle cx="{x(m["diff"]):.1f}" cy="{y}" r="5.5" fill="{c}" stroke="#ffffff" stroke-width="2"/>')
        o.append(f'<text x="{W - 24}" y="{y + 4}" font-size="13" fill="{INK if m["exceeds_sampling_error"] else MUTED}" '
                 f'text-anchor="end" font-variant-numeric="tabular-nums">{m["diff"]:+.3f}  [{lo:.3f}, {hi:.3f}]</text>')
    o.append("</svg>")
    return "\n".join(o) + "\n"


if __name__ == "__main__":
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    Path(out).write_text(render(json.loads((src / "summary.json").read_text())))
