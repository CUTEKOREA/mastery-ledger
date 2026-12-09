"""Sixty-second demo of the promotion gate. No model, no network, no files left behind.

    python3 scripts/demo.py

Runs the real ledger.py commands against two short hand-written transcripts in a
temporary directory and prints each command with its real output.
"""
import contextlib
import io
import sys
import tempfile
from pathlib import Path
from typing import List, Optional

sys.dont_write_bytecode = True  # the README promises nothing is written outside the temp folder
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ledger  # noqa: E402

S1 = """T: Before we start: what does this print? fs = [lambda: i for i in range(3)]; print([f() for f in fs])
L: I think it prints [0, 1, 2] because each lambda remembers its own i.
T: What would have to be stored inside each lambda for that to be true?
L: the value of i at the time... hmm, or maybe just the name i?
T: Run it. Note that the lambda looks up i when it is called.
L: Oh it prints [2, 2, 2]. So the lambda looks up i when it is called, not when it is made.
T: Why does that happen?
L: because the closure keeps a reference to the variable i, and by call time the loop left it at 2
"""
S2 = """T: Review. What does [lambda: n for n in "ab"] give when you call each one?
L: Both return "b", since each lambda reads n only when it runs and n ends as "b".
"""

STEPS = [
    # (day, note, argv)
    ("2026-12-08", None, ["init", "closures", "--title", "Python closures", "--subskills", "late-binding:Late binding in loops"]),
    ("2026-12-08", None, ["session", "closures", "--transcript", "{s1}"]),
    ("2026-12-08", None, ["place", "closures", "late-binding", "--level", "1", "--quote", "I think it prints [0, 1, 2]"]),
    ("2026-12-08", "the tutor said these words one turn earlier: stored as echo, never counts",
     ["record", "closures", "late-binding", "--quote", "the lambda looks up i when it is called", "--result", "correct"]),
    ("2026-12-08", "the learner's own words: counts",
     ["record", "closures", "late-binding", "--quote", "closure keeps a reference to the variable i", "--result", "correct"]),
    ("2026-12-08", "a paraphrase the learner never wrote: refused",
     ["record", "closures", "late-binding", "--quote", "closure keeps a reference to a variable", "--result", "correct"]),
    ("2026-12-08", "one eligible answer is not enough",
     ["promote", "closures", "late-binding", "--to", "2"]),
    ("2026-12-11", "three days later, a new session", ["session", "closures", "--transcript", "{s2}"]),
    ("2026-12-11", None,
     ["record", "closures", "late-binding", "--quote", "each lambda reads n only when it runs", "--result", "correct"]),
    ("2026-12-11", "two unaided answers from different sessions, both re-read from the logs",
     ["promote", "closures", "late-binding", "--to", "2"]),
    ("2026-12-11", None, ["show", "closures"]),
    ("2026-12-11", "re-checks every past promotion against the logs", ["audit", "closures"]),
]


def run(argv: List[str]) -> "tuple[int, str]":
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = ledger.main(argv)
    return code, (out.getvalue() + err.getvalue()).rstrip()


def main(argv: Optional[List[str]] = None) -> int:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "s1.md").write_text(S1, encoding="utf-8")
        (root / "s2.md").write_text(S2, encoding="utf-8")
        print("mastery-ledger demo: the real ledger.py on two short transcripts\n")
        day_shown = None
        for day, note, args in STEPS:
            if day != day_shown:
                print(f"--- {day} ---\n")
                day_shown = day
            args = [a.format(s1=root / "s1.md", s2=root / "s2.md") for a in args]
            code, text = run(["--dir", str(root / ".ledger"), "--today", day] + args)
            shown = " ".join(a if " " not in a else repr(a) for a in args).replace(str(root) + "/", "./")
            if note:
                print(f"# {note}")
            print(f"$ ledger {shown}")
            if text:
                print(text.replace(str(root) + "/", "./"))
            if code:
                print(f"(exit {code})")
            print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
