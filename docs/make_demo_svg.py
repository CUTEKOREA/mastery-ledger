"""Render the README hero animation from the real output of scripts/demo.py.

    python3 docs/make_demo_svg.py docs/images/demo.svg
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEEP = ("# the tutor said", "# the learner's own", "# a paraphrase", "# one eligible", "# two unaided")
BG, FG, DIM, NOTE, BAD, GOOD = "#0d1117", "#e6edf3", "#8b949e", "#d29922", "#ff7b72", "#7ee787"
W, LH, TOP, LEFT = 900, 20, 48, 20


def blocks(text: str):
    """Steps whose note starts with one of KEEP: (note, command, output lines)."""
    for chunk in text.split("\n\n"):
        lines = chunk.splitlines()
        if lines and lines[0].startswith(KEEP):
            yield lines


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def render(text: str) -> str:
    rows = []
    for b in blocks(text):
        for line in b:
            rows.append(line)
        rows.append("")
    rows = rows[:-1]
    h = TOP + LH * len(rows) + 20
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" '
         'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="13">',
         "<style>.l{opacity:0;animation:in .25s ease forwards}@keyframes in{to{opacity:1}}"
         "@media (prefers-reduced-motion:reduce){.l{animation:none;opacity:1}}</style>",
         f'<rect width="{W}" height="{h}" rx="10" fill="{BG}"/>',
         f'<circle cx="22" cy="20" r="6" fill="#ff5f57"/><circle cx="42" cy="20" r="6" fill="#febc2e"/><circle cx="62" cy="20" r="6" fill="#28c840"/>',
         f'<text x="{W // 2}" y="24" fill="{DIM}" text-anchor="middle" font-size="12">python3 scripts/demo.py (real output, trimmed)</text>']
    t = 0.3
    for i, line in enumerate(rows):
        if not line:
            t += 0.5
            continue
        color = FG
        if line.startswith("#"):
            color = NOTE
        elif line.startswith("(exit") or "not found" in line or "need at least" in line or line.startswith("warning"):
            color = BAD
        elif line.startswith("promoted"):
            color = GOOD
        elif not line.startswith("$"):
            color = DIM
        t += 0.9 if line.startswith("$") else 0.25
        o.append(f'<text class="l" style="animation-delay:{t:.2f}s" x="{LEFT}" y="{TOP + LH * i + 14}" '
                 f'fill="{color}" xml:space="preserve">{esc(line)}</text>')
    o.append("</svg>")
    return "\n".join(o) + "\n"


def demo_output() -> str:
    return subprocess.run([sys.executable, str(ROOT / "scripts/demo.py")], capture_output=True,
                          text=True, check=True).stdout


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(render(demo_output()))
