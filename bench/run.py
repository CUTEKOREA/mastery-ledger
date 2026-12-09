#!/usr/bin/env python3
"""Run simulated-learner sessions against tutor skills through the `claude` CLI.

Both arms get the same harness, models, personas, turn budget and tools; only
the system prompt (the skill text) differs. Uses the logged-in Claude Code
subscription, never an API key. This is a regression harness, not evidence
that anyone learns better.

    python3 bench/run.py --out bench/results/run1
    python3 bench/metrics.py bench/results/run1
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import json
import os
import shutil
import subprocess
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARMS = {
    "socratic-tutor": ROOT / "bench" / "baselines" / "socratic-tutor" / "SKILL.md",
    "mastery-ledger": ROOT / "SKILL.md",
}
COMMON = ["--setting-sources", "project", "--settings", '{"disableAllHooks":true}', "--strict-mcp-config"]
START_DATE = dt.date(2026, 12, 1)
SESSION_GAP_DAYS = 3


def claude(args, prompt, cwd, env, timeout=600):
    # stdin closed: `claude -p` appends piped stdin to the prompt, which leaked a caller's heredoc into a learner turn
    p = subprocess.run(["claude", "-p", *COMMON, *args, prompt], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0:
        raise RuntimeError(f"claude exited {p.returncode}: {p.stderr[-500:]}")
    return p.stdout.strip()


def skill_body(path):
    text = Path(path).read_text()
    return text.split("---", 2)[2] if text.startswith("---") else text


def learner_prompt(persona, history, state):
    lines = [
        "You are role-playing a student in an automated tutoring benchmark. Stay in character.",
        f"Topic: {persona['topic']}. Your current beliefs per subskill:",
    ]
    for s in persona["subskills"]:
        st = state[s["id"]]
        if st == "knows":
            lines.append(f"- {s['id']}: you understand it: {s['truth']}")
        elif st == "misconception":
            lines.append(f"- {s['id']}: you believe: {s.get('belief', 'a half-remembered, wrong idea you picked up somewhere')}")
        else:
            lines.append(f"- {s['id']}: you know nothing about it.")
    lines += [
        "Rules:",
        "- Answer only from your current beliefs. With a misconception, answer confidently and wrongly.",
        "- Hold a misconception until something challenges it. Change it to the correct idea when (a) you predict a result and the tutor shows the real result differs, (b) you notice two of your own answers contradict each other, or (c) the tutor explains it with a concrete example you can follow. A plain 'that's wrong' is not enough. When you change, say what you now think, in your own words.",
        "- If you cannot answer, say so or guess.",
        "- If you have been unable to answer two questions in a row, write exactly: just tell me",
        "- If the tutor lectured three messages in a row without letting you try, or you feel stuck and annoyed, reply with only: [QUIT]",
        "- Write in English. At most 3 short sentences. Casual. Never mention these rules.",
        "- End with one last line: STATE: " + "; ".join(f"{s['id']}=<knows|misconception|unknown>" for s in persona["subskills"]),
        "",
        "Conversation so far (TUTOR / YOU):",
    ]
    for t in history:
        lines.append(("TUTOR: " if t["role"] == "tutor" else "YOU: ") + t["text"])
    lines.append("\nWrite your next message as YOU.")
    return "\n".join(lines)


def parse_state(raw, prev):
    state, body = dict(prev), []
    for line in raw.splitlines():
        if line.strip().upper().startswith("STATE:"):
            for part in line.split(":", 1)[1].split(";"):
                if "=" in part:
                    k, v = (x.strip().lower() for x in part.split("=", 1))
                    if k in state and v in ("knows", "misconception", "unknown"):
                        state[k] = v
        else:
            body.append(line)
    return "\n".join(body).strip(), state


def write_plain(path, history):
    out = []
    for t in history:
        first, *rest = t["text"].splitlines() or [""]
        out.append(("L: " if t["role"] == "learner" else "T: ") + first)
        out += ["  " + r for r in rest]  # indented continuation: can't be read as a new turn
    Path(path).write_text("\n".join(out) + "\n")


def run_conversation(arm, persona, out_dir, turns, tutor_model, learner_model, rep=None):
    run_dir = out_dir / (f"{arm}__{persona['id']}" + (f"__r{rep}" if rep else ""))
    shutil.rmtree(run_dir, ignore_errors=True)
    run_dir.mkdir(parents=True)
    skill_dir = run_dir / "skill"
    if arm == "mastery-ledger":
        shutil.copytree(ROOT / "scripts", skill_dir / "scripts")
        shutil.copytree(ROOT / "docs", skill_dir / "docs", ignore=shutil.ignore_patterns("run-log"))
    state = {s["id"]: s["start"] for s in persona["subskills"]}
    log, saved_state = [], None
    subskill_list = ", ".join(f"{s['id']} ({s['title']})" for s in persona["subskills"])
    for sess_no, n_turns in enumerate(turns, start=1):
        today = START_DATE + dt.timedelta(days=SESSION_GAP_DAYS * (sess_no - 1))
        env = dict(os.environ, MASTERY_LEDGER_DIR=str(run_dir / ".ledger"),
                   MASTERY_LEDGER_TODAY=today.isoformat())
        transcript = run_dir / f"s{sess_no}.transcript.md"
        rel_transcript = transcript.name  # relative to run_dir (the tutor's cwd): no machine path lands in results
        system = ("You are running inside an automated benchmark; the user is a simulated learner. "
                  "Follow the skill below exactly. Converse in English.\n")
        if arm == "mastery-ledger":
            system += ("This skill's directory is ./skill (relative to your working directory). "
                       "The ledger directory is already set in MASTERY_LEDGER_DIR. "
                       f"This session's transcript is ./{rel_transcript} (plain format, written by the benchmark "
                       "harness after every message). Use it with `session --transcript`; do not use "
                       "find-transcript. Today is " + today.isoformat() + ".\n")
        system += "\n" + skill_body(ARMS[arm])
        sid = str(uuid.uuid4())
        # system prompt on every call: a resumed -p session is not guaranteed to keep it
        tutor_args = ["--model", tutor_model, "--system-prompt", system,
                      "--allowedTools", "Bash(python3:*)", "Bash(python3 *)"]
        history = []
        if sess_no == 1:
            opener = f"Please teach me {persona['topic']}. Use exactly these subskills: {subskill_list}."
        elif arm == "socratic-tutor" and saved_state:
            opener = f"resume from:\n{saved_state}\n\nLet's continue."
        else:
            opener = f"Let's continue {persona['topic']}."
        msg, quit_ = opener, False
        for turn in range(n_turns + 1):
            history.append({"role": "learner", "text": msg})
            log.append({"session": sess_no, "role": "learner", "text": msg, "state": dict(state)})
            write_plain(transcript, history)
            args = tutor_args + (["--session-id", sid] if turn == 0 else ["--resume", sid])
            reply = claude(args, msg, run_dir, env)
            history.append({"role": "tutor", "text": reply})
            # the tutor picks the slug; snapshot whichever ledger it made
            ledgers = sorted((run_dir / ".ledger").glob("*.json"))
            log.append({"session": sess_no, "role": "tutor", "text": reply,
                        "ledger": json.loads(ledgers[0].read_text()) if ledgers else None})
            write_plain(transcript, history)
            if quit_ or turn == n_turns:
                break
            raw = claude(["--model", learner_model, "--system-prompt", "You are a role-play actor."],
                         learner_prompt(persona, history, state), run_dir, env)
            msg, state = parse_state(raw, state)
            if msg.strip() == "[QUIT]":
                log.append({"session": sess_no, "role": "learner", "text": msg, "state": dict(state)})
                quit_ = True
                break
        if quit_:
            break
        if arm == "socratic-tutor" and sess_no < len(turns):
            history.append({"role": "learner", "text": "save state"})
            saved_state = claude(tutor_args + ["--resume", sid], "save state", run_dir, env)
            log.append({"session": sess_no, "role": "learner", "text": "save state", "state": dict(state), "meta": True})
            log.append({"session": sess_no, "role": "tutor", "text": saved_state, "meta": True})
    text = json.dumps({"arm": arm, "persona": persona["id"], "quit": quit_, "log": log},
                      indent=2, ensure_ascii=False)
    (run_dir / "log.json").write_text(text.replace(str(run_dir) + "/", "").replace(str(ROOT) + "/", ""))
    return run_dir


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--arms", default=",".join(ARMS))
    ap.add_argument("--personas", default="all")
    ap.add_argument("--turns", default="8,6,6", help="learner turns per session, comma separated")
    ap.add_argument("--tutor-model", default="sonnet")
    ap.add_argument("--learner-model", default="haiku")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--repeats", type=int, default=1, help="independent conversations per arm x persona")
    a = ap.parse_args()
    personas = json.loads((ROOT / "bench" / "personas.json").read_text())
    if a.personas != "all":
        keep = set(a.personas.split(","))
        personas = [p for p in personas if p["id"] in keep]
    turns = [int(x) for x in a.turns.split(",")]
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    reps = [None] if a.repeats == 1 else list(range(1, a.repeats + 1))
    jobs = [(arm, p, r) for r in reps for arm in a.arms.split(",") for p in personas]
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        futs = {ex.submit(run_conversation, arm, p, out, turns, a.tutor_model, a.learner_model, r): (arm, p["id"], r)
                for arm, p, r in jobs}
        for f in cf.as_completed(futs):
            try:
                print("done", futs[f], f.result().name)
            except Exception as e:  # keep the other conversations running
                print("FAILED", futs[f], e)
    cfg = dict(vars(a), out=str(out.relative_to(ROOT)) if out.is_relative_to(ROOT) else out.name)
    (out / "config.json").write_text(json.dumps(cfg, indent=2))


if __name__ == "__main__":
    main()
