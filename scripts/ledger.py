#!/usr/bin/env python3
"""Mastery ledger CLI — contract in docs/ledger-format.md."""

from __future__ import annotations

import argparse
import csv
import functools
import glob
import io
import json
import os
import re
import sys
import tempfile
import unicodedata
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Sequence, Tuple

VERSION = 1
INTERVALS = [1, 3, 7, 14, 30, 60]
TOPIC_RE = re.compile(r"^[a-z0-9-]+$")
SYSTEM_REMINDER_RE = re.compile(r"<system-reminder>.*?</system-reminder>", re.DOTALL)


def ledger_dir_from_env(cli_dir: Optional[str]) -> str:
    if cli_dir:
        return os.path.abspath(cli_dir)
    return os.path.abspath(os.environ.get("MASTERY_LEDGER_DIR", ".ledger"))


def today_str(override: Optional[str]) -> str:
    if override:
        return override
    env = os.environ.get("MASTERY_LEDGER_TODAY")
    if env:
        return env
    return date.today().isoformat()


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def quote_valid_length(quote: str) -> bool:
    return len(normalize_text(quote)) >= 8


def ledger_path(ledger_dir: str, topic: str) -> str:
    if not TOPIC_RE.match(topic):
        raise ValueError(f"invalid topic slug: {topic}")
    return os.path.join(ledger_dir, f"{topic}.json")


def load_ledger(ledger_dir: str, topic: str) -> Dict[str, Any]:
    path = ledger_path(ledger_dir, topic)
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def save_ledger(ledger_dir: str, topic: str, data: Dict[str, Any]) -> None:
    os.makedirs(ledger_dir, exist_ok=True)
    path = ledger_path(ledger_dir, topic)
    fd, tmp = tempfile.mkstemp(dir=ledger_dir, prefix=".ledger-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2, sort_keys=True)
            fh.write("\n")
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def detect_transcript_kind(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict):
                if obj.get("sessionId") is not None or obj.get("type") in ("user", "assistant"):
                    return "claude-jsonl"
                if "payload" in obj:
                    return "codex-jsonl"
            return "plain"
    return "plain"


def _claude_learner_text(obj: dict) -> Optional[str]:
    msg = obj.get("message") or {}
    content = msg.get("content")
    parts: List[str] = []
    had_tool_result = False
    if isinstance(content, str):
        parts.append(content)
    elif isinstance(content, list):
        for block in content:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_result":
                had_tool_result = True
                continue
            if block.get("type") == "text":
                parts.append(str(block.get("text", "")))
    if had_tool_result:
        return None
    text = "\n".join(parts)
    text = SYSTEM_REMINDER_RE.sub("", text)
    return text


def _codex_learner_text(obj: dict) -> Optional[str]:
    payload = obj.get("payload") or {}
    if obj.get("type") == "event_msg" and payload.get("type") == "user_message":
        return str(payload.get("message", ""))
    if obj.get("type") == "response_item" and payload.get("role") == "user":
        texts: List[str] = []
        for block in payload.get("content") or []:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "input_text":
                t = str(block.get("text", ""))
                if t.startswith("<environment_context>") or t.startswith("# AGENTS.md"):
                    continue
                texts.append(t)
        if texts:
            return "\n".join(texts)
    return None


def _claude_tutor_text(obj: dict) -> Optional[str]:
    if obj.get("type") != "assistant":
        return None
    msg = obj.get("message") or {}
    content = msg.get("content")
    parts: List[str] = []
    if isinstance(content, str):
        parts.append(content)
    elif isinstance(content, list):
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                parts.append(str(block.get("text", "")))
    if not parts:
        return None
    return "\n".join(parts)


def _codex_jsonl_has_primary_user(path: str) -> bool:
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(obj, dict):
                continue
            if obj.get("type") == "event_msg" and (obj.get("payload") or {}).get("type") == "user_message":
                return True
    return False


def _codex_tutor_text(obj: dict) -> Optional[str]:
    payload = obj.get("payload") or {}
    if obj.get("type") == "event_msg" and payload.get("type") == "agent_message":
        return str(payload.get("message", ""))
    if obj.get("type") == "response_item" and payload.get("role") == "assistant":
        texts: List[str] = []
        for block in payload.get("content") or []:
            if isinstance(block, dict) and block.get("type") == "output_text":
                texts.append(str(block.get("text", "")))
        if texts:
            return "\n".join(texts)
    return None


def _parse_turn_sequence(path: str, kind: str) -> List[Tuple[str, str]]:
    sequence: List[Tuple[str, str]] = []
    if kind == "plain":
        current_role: Optional[str] = None
        buf: List[str] = []
        with open(path, encoding="utf-8") as fh:
            for raw in fh:
                line = raw.rstrip("\n")
                if line.startswith("L:"):
                    if current_role == "L" and buf:
                        sequence.append(("learner", "\n".join(buf)))
                    elif current_role == "T" and buf:
                        sequence.append(("tutor", "\n".join(buf)))
                    current_role = "L"
                    buf = [line[2:].lstrip()]
                elif line.startswith("T:"):
                    if current_role == "L" and buf:
                        sequence.append(("learner", "\n".join(buf)))
                    elif current_role == "T" and buf:
                        sequence.append(("tutor", "\n".join(buf)))
                    current_role = "T"
                    buf = [line[2:].lstrip()]
                elif current_role == "L":
                    buf.append(line)
                elif current_role == "T":
                    buf.append(line)
        if current_role == "L" and buf:
            sequence.append(("learner", "\n".join(buf)))
        elif current_role == "T" and buf:
            sequence.append(("tutor", "\n".join(buf)))
        return sequence

    codex_use_primary = _codex_jsonl_has_primary_user(path) if kind == "codex-jsonl" else False
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(obj, dict):
                continue
            if kind == "claude-jsonl":
                if obj.get("type") == "user":
                    text = _claude_learner_text(obj)
                    if text is not None:
                        sequence.append(("learner", text))
                elif obj.get("type") == "assistant":
                    text = _claude_tutor_text(obj)
                    if text is not None:
                        sequence.append(("tutor", text))
            elif kind == "codex-jsonl":
                if obj.get("type") == "event_msg":
                    payload = obj.get("payload") or {}
                    ptype = payload.get("type")
                    if ptype == "user_message":
                        sequence.append(("learner", str(payload.get("message", ""))))
                    elif ptype == "agent_message":
                        sequence.append(("tutor", str(payload.get("message", ""))))
                elif obj.get("type") == "response_item":
                    learner = _codex_learner_text(obj)
                    if learner is not None and not codex_use_primary:
                        sequence.append(("learner", learner))
                    tutor = _codex_tutor_text(obj)
                    if tutor is not None and obj.get("payload", {}).get("role") == "assistant":
                        sequence.append(("tutor", tutor))
    return sequence


@functools.lru_cache(maxsize=32)
def _cached_turns(path: str, kind: Optional[str], _mtime_ns: int, _size: int) -> Tuple[Tuple[str, str, str], ...]:
    # Keyed on mtime and size so an edited transcript is re-read; one gate run reads each file once.
    kind = kind or detect_transcript_kind(path)
    return tuple((role, text, normalize_text(text)) for role, text in _parse_turn_sequence(path, kind))


def _turns(path: str, kind: Optional[str] = None) -> Tuple[Tuple[str, str, str], ...]:
    st = os.stat(path)
    return _cached_turns(path, kind, st.st_mtime_ns, st.st_size)


def read_turn_sequence(path: str, kind: Optional[str] = None) -> List[Tuple[str, str]]:
    """Ordered (role, text) pairs: role is 'learner' or 'tutor'."""
    return [(role, text) for role, text, _ in _turns(path, kind)]


def tutor_texts_before_learner_turn(path: str, learner_turn: int, kind: Optional[str] = None) -> List[str]:
    if learner_turn < 1:
        return []
    kind = kind or detect_transcript_kind(path)
    tutors: List[str] = []
    learner_count = 0
    for role, text in read_turn_sequence(path, kind):
        if role == "learner":
            learner_count += 1
            if learner_count == learner_turn:
                return tutors
        elif role == "tutor":
            tutors.append(text)
    return tutors


def quote_is_echo(path: str, quote: str, learner_turn: int, kind: Optional[str] = None) -> bool:
    if learner_turn < 1:
        return False
    norm_q = normalize_text(quote)
    learner_count = 0
    for role, _, norm in _turns(path, kind):
        if role == "learner":
            learner_count += 1
            if learner_count == learner_turn:
                return False
        elif norm_q in norm:
            return True
    return False


def count_echo_excluded(data: Dict[str, Any]) -> int:
    """Evidence excluded as echo: stored flag, or re-derived from the current transcript."""
    path_by_session = {s["id"]: s["transcript"] for s in data.get("sessions", [])}
    kind_by_session = {s["id"]: s.get("transcript_kind") for s in data.get("sessions", [])}
    return sum(
        1
        for sub in data.get("subskills", {}).values()
        for ev in sub.get("evidence") or []
        if evidence_echo_excluded(ev, data, path_by_session, kind_by_session)
    )


def read_learner_turns(path: str, kind: Optional[str] = None) -> List[str]:
    return [text for role, text in read_turn_sequence(path, kind) if role == "learner"]


def find_quote_turn(path: str, quote: str, kind: Optional[str] = None) -> Optional[int]:
    if not quote_valid_length(quote):
        return None
    norm_q = normalize_text(quote)
    learner_norms = [norm for role, _, norm in _turns(path, kind) if role == "learner"]
    for idx, norm_turn in enumerate(learner_norms, start=1):
        if norm_q in norm_turn:
            return idx
    return None


def session_by_id(data: Dict[str, Any], session_id: str) -> Optional[Dict[str, Any]]:
    for s in data.get("sessions", []):
        if s.get("id") == session_id:
            return s
    return None


def latest_session(data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    sessions = data.get("sessions") or []
    if not sessions:
        return None
    return sessions[-1]


def resolve_session(data: Dict[str, Any], session_id: Optional[str]) -> Optional[Dict[str, Any]]:
    if session_id:
        return session_by_id(data, session_id)
    return latest_session(data)


def subskill_events(data: Dict[str, Any], sub: str) -> List[Dict[str, Any]]:
    return [
        e
        for e in data.get("events", [])
        if e.get("subskill") == sub and e.get("type") in ("promote", "place", "demote")
    ]


def last_evidence_cutoff(data: Dict[str, Any], sub: str, before: Optional[int] = None) -> int:
    """evidence_cutoff of the latest level change for sub, among events[:before]."""
    cutoff = 0
    for e in data.get("events", [])[:before]:
        if e.get("subskill") == sub and e.get("type") in ("promote", "place", "demote"):
            if "evidence_cutoff" in e:
                cutoff = int(e["evidence_cutoff"])
    return cutoff


def evidence_transcript_path(
    ev: Dict[str, Any],
    data: Dict[str, Any],
    path_by_session: Dict[str, str],
    kind_by_session: Dict[str, str],
) -> Tuple[Optional[str], Optional[str]]:
    sess = ev.get("session")
    session = session_by_id(data, sess) if sess else None
    if not session:
        return None, None
    tpath = path_by_session.get(sess) or session.get("transcript")
    kind = kind_by_session.get(sess) or session.get("transcript_kind")
    return tpath, kind


def transcript_missing(tpath: Optional[str]) -> bool:
    return not tpath or not os.path.isfile(tpath)


def missing_transcripts(data: Dict[str, Any], sub: str, indices: Sequence[int]) -> List[str]:
    """Transcript paths referenced by the given evidence indices that cannot be read now."""
    evidence = data["subskills"][sub].get("evidence") or []
    path_by_session = {s["id"]: s["transcript"] for s in data.get("sessions", [])}
    kind_by_session = {s["id"]: s.get("transcript_kind") for s in data.get("sessions", [])}
    missing: List[str] = []
    for i in indices:
        if 0 <= i < len(evidence):
            tpath, _ = evidence_transcript_path(evidence[i], data, path_by_session, kind_by_session)
            # No session at all is a broken reference, not a lost file: the gate counts it as failing.
            if tpath and transcript_missing(tpath) and tpath not in missing:
                missing.append(tpath)
    return missing


def promotion_fails_without_missing(data: Dict[str, Any], sub: str, indices: Sequence[int], cutoff: int) -> bool:
    """True if the stored promotion evidence fails no matter what the missing transcripts say."""
    evidence = data["subskills"][sub].get("evidence") or []
    idxs = [i for i in indices if 0 <= i < len(evidence)]
    if len(idxs) < 2:
        return True
    path_by_session = {s["id"]: s["transcript"] for s in data.get("sessions", [])}
    kind_by_session = {s["id"]: s.get("transcript_kind") for s in data.get("sessions", [])}
    for i in idxs:
        ev = evidence[i]
        # stored facts that need no transcript
        if ev.get("result") != "correct" or ev.get("hinted") or ev.get("echo") or i < cutoff:
            return True
        tpath, _ = evidence_transcript_path(ev, data, path_by_session, kind_by_session)
        if not transcript_missing(tpath) and not evidence_eligible(data, sub, ev, path_by_session, kind_by_session, i, cutoff):
            return True
    return False


def evidence_current_turn(
    ev: Dict[str, Any],
    data: Dict[str, Any],
    path_by_session: Dict[str, str],
    kind_by_session: Dict[str, str],
) -> Optional[int]:
    tpath, kind = evidence_transcript_path(ev, data, path_by_session, kind_by_session)
    if transcript_missing(tpath):
        return None
    return find_quote_turn(tpath, ev.get("quote", ""), kind)


def evidence_echo_excluded(
    ev: Dict[str, Any],
    data: Dict[str, Any],
    path_by_session: Dict[str, str],
    kind_by_session: Dict[str, str],
) -> bool:
    if ev.get("echo"):
        return True
    tpath, kind = evidence_transcript_path(ev, data, path_by_session, kind_by_session)
    if transcript_missing(tpath):
        return False
    turn = find_quote_turn(tpath, ev.get("quote", ""), kind)
    if turn is None:
        return False
    return quote_is_echo(tpath, ev.get("quote", ""), turn, kind)


def evidence_eligible(
    data: Dict[str, Any],
    sub: str,
    ev: Dict[str, Any],
    path_by_session: Dict[str, str],
    kind_by_session: Dict[str, str],
    ev_index: int,
    cutoff: Optional[int] = None,
) -> bool:
    if ev.get("result") != "correct" or ev.get("hinted"):
        return False
    if evidence_echo_excluded(ev, data, path_by_session, kind_by_session):
        return False
    if ev_index < (last_evidence_cutoff(data, sub) if cutoff is None else cutoff):
        return False
    if evidence_current_turn(ev, data, path_by_session, kind_by_session) is None:
        return False
    return True


def _promote_evidence_failures(
    data: Dict[str, Any],
    sub: str,
    target: int,
    indices: Sequence[int],
    *,
    require_count: bool,
    cutoff: Optional[int] = None,
) -> List[str]:
    """Gate conditions 2–4 for the given evidence indices.

    cutoff: evidence_cutoff in force when the promotion was made (audit passes the
    one from before the promote event; default is the current one).
    """
    failures: List[str] = []
    subdata = data["subskills"][sub]
    path_by_session = {s["id"]: s["transcript"] for s in data.get("sessions", [])}
    kind_by_session = {s["id"]: s.get("transcript_kind") for s in data.get("sessions", [])}
    evidence: List[Dict[str, Any]] = subdata.get("evidence") or []
    idxs = [i for i in indices if 0 <= i < len(evidence)]

    eligible_idx: List[int] = []
    for i in idxs:
        if evidence_eligible(data, sub, evidence[i], path_by_session, kind_by_session, i, cutoff):
            eligible_idx.append(i)

    current_cutoff = last_evidence_cutoff(data, sub) if cutoff is None else cutoff
    # Evidence from before the last level change cannot count anyway, so its lost transcript must not block.
    for path in missing_transcripts(data, sub, [i for i in idxs if i >= current_cutoff]):
        failures.append(f"transcript not found, evidence unverifiable: {path}")
    if require_count and len(eligible_idx) < 2:
        failures.append("need at least two correct unhinted re-verified evidence entries since last level change")
        return failures
    if len(eligible_idx) < 2:
        failures.append("stored evidence indices do not satisfy eligibility")
        return failures

    def pair_ok(i: int, j: int) -> bool:
        e1, e2 = evidence[i], evidence[j]
        if e1.get("session") != e2.get("session"):
            return True
        t1 = evidence_current_turn(e1, data, path_by_session, kind_by_session)
        t2 = evidence_current_turn(e2, data, path_by_session, kind_by_session)
        if t1 is None or t2 is None:
            return False
        return abs(t1 - t2) >= 6

    found_pair = False
    found_cross_session = False
    for ai, i in enumerate(eligible_idx):
        for j in eligible_idx[ai + 1 :]:
            if pair_ok(i, j):
                found_pair = True
                if evidence[i].get("session") != evidence[j].get("session"):
                    found_cross_session = True

    if not found_pair:
        failures.append("eligible evidence must be from different times (different session or turn gap >= 6)")
    if target >= 4 and found_pair and not found_cross_session:
        failures.append("for level >= 4, two eligible evidence entries must be from different sessions")

    return failures


def promote_gate_failures(
    data: Dict[str, Any],
    sub: str,
    target: int,
    *,
    restrict_indices: Optional[Sequence[int]] = None,
) -> List[str]:
    failures: List[str] = []
    subdata = data["subskills"][sub]
    level = subdata.get("level")
    status = subdata.get("status")
    if status != "verified":
        failures.append("status must be verified")
    if level is None:
        failures.append("level must be set")
    elif target != level + 1:
        failures.append(f"promotion must be one step (current {level}, requested {target})")
    if not (1 <= target <= 5):
        failures.append(f"target level must be 1..5 (requested {target})")

    evidence: List[Dict[str, Any]] = subdata.get("evidence") or []
    indices = (
        list(restrict_indices)
        if restrict_indices is not None
        else list(range(len(evidence)))
    )
    failures.extend(
        _promote_evidence_failures(data, sub, target, indices, require_count=restrict_indices is None)
    )
    return failures


def pick_promote_indices(data: Dict[str, Any], sub: str, target: int) -> Optional[List[int]]:
    if promote_gate_failures(data, sub, target):
        return None
    subdata = data["subskills"][sub]
    evidence = subdata.get("evidence") or []
    path_by_session = {s["id"]: s["transcript"] for s in data.get("sessions", [])}
    kind_by_session = {s["id"]: s.get("transcript_kind") for s in data.get("sessions", [])}
    eligible_idx: List[int] = []
    for i, ev in enumerate(evidence):
        if evidence_eligible(data, sub, ev, path_by_session, kind_by_session, i):
            eligible_idx.append(i)

    for ai, i in enumerate(eligible_idx):
        for j in eligible_idx[ai + 1 :]:
            e1, e2 = evidence[i], evidence[j]
            if e1.get("session") != e2.get("session"):
                return [i, j]
            if target < 4:
                t1 = evidence_current_turn(e1, data, path_by_session, kind_by_session)
                t2 = evidence_current_turn(e2, data, path_by_session, kind_by_session)
                if t1 is not None and t2 is not None and abs(t1 - t2) >= 6:
                    return [i, j]
    return None


def advance_interval_value(current: int) -> int:
    if current not in INTERVALS:
        return INTERVALS[0]
    idx = INTERVALS.index(current)
    return INTERVALS[min(idx + 1, len(INTERVALS) - 1)]


def apply_review_schedule(
    subdata: Dict[str, Any],
    today: str,
    result: str,
    hinted: bool,
) -> Tuple[bool, Optional[str]]:
    """Returns (was_due, event_type for review)."""
    due = False
    nr = subdata.get("next_review")
    if nr is not None and nr <= today:
        due = True

    if result == "correct" and not hinted:
        subdata["last_success"] = today
        cur = subdata.get("interval_days") or 0
        if cur == 0:
            nxt = INTERVALS[0]
        else:
            nxt = advance_interval_value(cur)
        subdata["interval_days"] = nxt
        subdata["next_review"] = (datetime.strptime(today, "%Y-%m-%d").date() + timedelta(days=nxt)).isoformat()
        return due, "review-pass" if due else None
    if result == "partial":
        cur = subdata.get("interval_days") or 0
        subdata["next_review"] = (datetime.strptime(today, "%Y-%m-%d").date() + timedelta(days=1)).isoformat()
        if cur == 0:
            subdata["interval_days"] = 0
        return due, None
    if result == "wrong":
        subdata["interval_days"] = INTERVALS[0]
        subdata["next_review"] = (datetime.strptime(today, "%Y-%m-%d").date() + timedelta(days=1)).isoformat()
        return due, "review-fail" if due else None
    return due, None


def encode_claude_project_key(cwd: str) -> str:
    # Claude Code turns every character outside [A-Za-z0-9-] into "-" (incl. "@", spaces, non-ASCII)
    # macOS may hand back a decomposed (NFD) path; Claude Code keys on the composed (NFC) form
    return re.sub(r"[^A-Za-z0-9-]", "-", unicodedata.normalize("NFC", os.path.abspath(cwd)))


def cmd_find_transcript(args: argparse.Namespace) -> int:
    agent = args.agent
    home = os.environ.get("HOME", os.path.expanduser("~"))
    if agent == "claude":
        key = encode_claude_project_key(os.getcwd())
        config = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(home, ".claude")
        pattern = os.path.join(glob.escape(config), "projects", glob.escape(key), "*.jsonl")
        files = glob.glob(pattern)
    elif agent == "codex":
        codex_home = os.environ.get("CODEX_HOME") or os.path.join(home, ".codex")
        pattern = os.path.join(glob.escape(codex_home), "sessions", "**", "rollout-*.jsonl")
        files = glob.glob(pattern, recursive=True)
    else:
        print(f"unknown agent: {agent}", file=sys.stderr)
        return 1
    if not files:
        print("no transcript found", file=sys.stderr)
        return 1
    files.sort(key=lambda p: os.path.getmtime(p), reverse=True)
    print(files[0])
    return 0


def parse_subskills(spec: str) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        sid, title = part.split(":", 1)
        sid = sid.strip()
        title = title.strip()
        out[sid] = {
            "title": title,
            "status": "unverified",
            "level": None,
            "evidence": [],
            "misconceptions": [],
            "last_success": None,
            "next_review": None,
            "interval_days": 0,
            "next_variant": None,
        }
    return out


def cmd_init(args: argparse.Namespace) -> int:
    ledger_dir = ledger_dir_from_env(args.dir)
    path = ledger_path(ledger_dir, args.topic)
    if os.path.exists(path):
        print("ledger already exists", file=sys.stderr)
        return 2
    today = today_str(args.today)
    data = {
        "version": VERSION,
        "topic": args.topic,
        "title": args.title,
        "target_level": args.target,
        "created": today,
        "sessions": [],
        "subskills": parse_subskills(args.subskills),
        "tutor_corrections": [],
        "events": [],
    }
    save_ledger(ledger_dir, args.topic, data)
    if args.json:
        print(json.dumps({"topic": args.topic, "created": today}, ensure_ascii=False))
    else:
        print(f"initialized {args.topic}")
    return 0


def due_subskills(data: Dict[str, Any], today: str) -> List[Tuple[str, Dict[str, Any]]]:
    items: List[Tuple[str, Dict[str, Any], Optional[str]]] = []
    for sid, sub in data.get("subskills", {}).items():
        nr = sub.get("next_review")
        if nr is not None and nr <= today:
            items.append((sid, sub, nr))
    items.sort(key=lambda x: (x[2] or "", x[0]))
    return [(a, b) for a, b, _ in items]


def cmd_session(args: argparse.Namespace) -> int:
    ledger_dir = ledger_dir_from_env(args.dir)
    data = load_ledger(ledger_dir, args.topic)
    today = today_str(args.today)
    transcript = os.path.abspath(args.transcript)
    if not os.path.isfile(transcript):
        print("transcript not found", file=sys.stderr)
        return 1
    kind = detect_transcript_kind(transcript)
    n = len(data.get("sessions", [])) + 1
    sid = f"s{n}"
    data.setdefault("sessions", []).append(
        {
            "id": sid,
            "date": today,
            "transcript": transcript,
            "transcript_kind": kind,
        }
    )
    save_ledger(ledger_dir, args.topic, data)
    due = due_subskills(data, today)
    if args.json:
        print(
            json.dumps(
                {
                    "session": sid,
                    "transcript_kind": kind,
                    "due": [{"subskill": s, "next_review": d.get("next_review")} for s, d in due],
                },
                ensure_ascii=False,
            )
        )
    else:
        print(f"session {sid} ({kind})")
        for s, d in due:
            print(f"due: {s} (next_review={d.get('next_review')})")
    return 0


def cmd_verify_quote(args: argparse.Namespace) -> int:
    kind = detect_transcript_kind(args.transcript)
    if not quote_valid_length(args.quote):
        print("quote too short after normalization (min 8)", file=sys.stderr)
        return 2
    turn = find_quote_turn(args.transcript, args.quote, kind)
    if turn is None:
        print("quote not found in learner turns", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"turn": turn, "transcript_kind": kind}, ensure_ascii=False))
    else:
        print(turn)
    return 0


def cmd_record(args: argparse.Namespace) -> int:
    ledger_dir = ledger_dir_from_env(args.dir)
    data = load_ledger(ledger_dir, args.topic)
    today = today_str(args.today)
    sub = args.subskill
    if sub not in data.get("subskills", {}):
        print("unknown subskill", file=sys.stderr)
        return 1
    session = resolve_session(data, args.session)
    if not session:
        print("no session", file=sys.stderr)
        return 1
    kind = session.get("transcript_kind") or detect_transcript_kind(session["transcript"])
    turn = find_quote_turn(session["transcript"], args.quote, kind)
    if turn is None:
        print("quote not found in learner turns", file=sys.stderr)
        return 2
    subdata = data["subskills"][sub]
    ev = {
        "session": session["id"],
        "turn": turn,
        "quote": args.quote,
        "result": args.result,
        "hinted": bool(args.hinted),
        "item": args.item,
        "date": today,
    }
    if quote_is_echo(session["transcript"], args.quote, turn, kind):
        ev["echo"] = True
        print("warning: evidence quote echoes an earlier tutor turn", file=sys.stderr)
    subdata.setdefault("evidence", []).append(ev)
    due, rev_type = apply_review_schedule(subdata, today, args.result, bool(args.hinted))
    if args.result == "wrong" and due and subdata.get("status") == "verified":
        lvl = subdata.get("level") or 0
        new_lvl = max(0, int(lvl) - 1)
        subdata["level"] = new_lvl
        data.setdefault("events", []).append(
            {
                "date": today,
                "session": session["id"],
                "type": "demote",
                "subskill": sub,
                "from": lvl,
                "to": new_lvl,
                "evidence_cutoff": len(subdata.get("evidence") or []),
            }
        )
        rev_type = "review-fail"
    if rev_type in ("review-pass", "review-fail"):
        data.setdefault("events", []).append(
            {
                "date": today,
                "session": session["id"],
                "type": rev_type,
                "subskill": sub,
            }
        )
    save_ledger(ledger_dir, args.topic, data)
    if args.json:
        print(json.dumps({"evidence_index": len(subdata["evidence"]) - 1, "turn": turn}, ensure_ascii=False))
    else:
        print(f"recorded evidence turn {turn}")
    return 0


def cmd_misconception(args: argparse.Namespace) -> int:
    ledger_dir = ledger_dir_from_env(args.dir)
    data = load_ledger(ledger_dir, args.topic)
    today = today_str(args.today)
    sub = args.subskill
    session = resolve_session(data, args.session)
    if not session:
        print("no session", file=sys.stderr)
        return 1
    kind = session.get("transcript_kind") or detect_transcript_kind(session["transcript"])
    if find_quote_turn(session["transcript"], args.quote, kind) is None:
        print("quote not found", file=sys.stderr)
        return 2
    subdata = data["subskills"][sub]
    subdata.setdefault("misconceptions", []).append(
        {
            "hypothesis": args.hypothesis,
            "quote": args.quote,
            "session": session["id"],
            "status": "open",
            "date": today,
        }
    )
    save_ledger(ledger_dir, args.topic, data)
    if args.json:
        print(json.dumps({"status": "open"}, ensure_ascii=False))
    else:
        print("misconception recorded")
    return 0


def cmd_resolve(args: argparse.Namespace) -> int:
    ledger_dir = ledger_dir_from_env(args.dir)
    data = load_ledger(ledger_dir, args.topic)
    subdata = data["subskills"][args.subskill]
    mlist = subdata.get("misconceptions") or []
    if args.index < 0 or args.index >= len(mlist):
        print("index out of range", file=sys.stderr)
        return 1
    mlist[args.index]["status"] = "resolved"
    save_ledger(ledger_dir, args.topic, data)
    if args.json:
        print(json.dumps({"status": "resolved"}, ensure_ascii=False))
    else:
        print("resolved")
    return 0


def cmd_tutor_correction(args: argparse.Namespace) -> int:
    ledger_dir = ledger_dir_from_env(args.dir)
    data = load_ledger(ledger_dir, args.topic)
    today = today_str(args.today)
    session = resolve_session(data, args.session)
    sid = session["id"] if session else None
    data.setdefault("tutor_corrections", []).append(
        {
            "session": sid,
            "date": today,
            "claim": args.claim,
            "correction": args.correction,
            "check": args.check,
        }
    )
    save_ledger(ledger_dir, args.topic, data)
    if args.json:
        print(json.dumps({"recorded": True}, ensure_ascii=False))
    else:
        print("tutor correction recorded")
    return 0


def cmd_variant(args: argparse.Namespace) -> int:
    ledger_dir = ledger_dir_from_env(args.dir)
    data = load_ledger(ledger_dir, args.topic)
    data["subskills"][args.subskill]["next_variant"] = args.text
    save_ledger(ledger_dir, args.topic, data)
    if args.json:
        print(json.dumps({"next_variant": args.text}, ensure_ascii=False))
    else:
        print("variant set")
    return 0


def cmd_place(args: argparse.Namespace) -> int:
    ledger_dir = ledger_dir_from_env(args.dir)
    data = load_ledger(ledger_dir, args.topic)
    today = today_str(args.today)
    sub = args.subskill
    subdata = data["subskills"][sub]
    if subdata.get("status") != "unverified":
        print("place only for unverified subskills", file=sys.stderr)
        return 2
    if args.level < 0 or args.level > 2:
        print("placement level must be 0..2", file=sys.stderr)
        return 2
    session = resolve_session(data, args.session)
    if not session:
        print("no session", file=sys.stderr)
        return 1
    kind = session.get("transcript_kind") or detect_transcript_kind(session["transcript"])
    turn = find_quote_turn(session["transcript"], args.quote, kind)
    if turn is None:
        print("quote not found", file=sys.stderr)
        return 2
    if quote_is_echo(session["transcript"], args.quote, turn, kind):
        print("warning: placement quote echoes an earlier tutor turn", file=sys.stderr)
    subdata["status"] = "verified"
    subdata["level"] = args.level
    data.setdefault("events", []).append(
        {
            "date": today,
            "session": session["id"],
            "type": "place",
            "subskill": sub,
            "from": None,
            "to": args.level,
            "evidence_cutoff": len(subdata.get("evidence") or []),
        }
    )
    save_ledger(ledger_dir, args.topic, data)
    if args.json:
        print(json.dumps({"level": args.level, "status": "verified"}, ensure_ascii=False))
    else:
        print(f"placed at level {args.level}")
    return 0


def cmd_promote(args: argparse.Namespace) -> int:
    ledger_dir = ledger_dir_from_env(args.dir)
    data = load_ledger(ledger_dir, args.topic)
    today = today_str(args.today)
    sub = args.subskill
    failures = promote_gate_failures(data, sub, args.to)
    if failures:
        for f in failures:
            print(f, file=sys.stderr)
        return 2
    indices = pick_promote_indices(data, sub, args.to)
    if not indices:
        print("could not select evidence indices", file=sys.stderr)
        return 2
    subdata = data["subskills"][sub]
    old = subdata.get("level")
    subdata["level"] = args.to
    data.setdefault("events", []).append(
        {
            "date": today,
            "session": resolve_session(data, args.session)["id"] if resolve_session(data, args.session) else None,
            "type": "promote",
            "subskill": sub,
            "from": old,
            "to": args.to,
            "evidence": indices,
            "evidence_cutoff": len(subdata.get("evidence") or []),
        }
    )
    save_ledger(ledger_dir, args.topic, data)
    if args.json:
        print(json.dumps({"level": args.to, "evidence": indices}, ensure_ascii=False))
    else:
        print(f"promoted to {args.to}")
    return 0


def iter_topic_files(ledger_dir: str) -> List[str]:
    if not os.path.isdir(ledger_dir):
        return []
    return sorted(glob.glob(os.path.join(ledger_dir, "*.json")))


def cmd_due(args: argparse.Namespace) -> int:
    ledger_dir = ledger_dir_from_env(args.dir)
    today = today_str(args.today)
    topics: List[Tuple[str, Dict[str, Any]]] = []
    if args.topic:
        topics.append((args.topic, load_ledger(ledger_dir, args.topic)))
    else:
        for path in iter_topic_files(ledger_dir):
            topic = os.path.splitext(os.path.basename(path))[0]
            topics.append((topic, load_ledger(ledger_dir, topic)))
    out: List[Dict[str, Any]] = []
    for topic, data in topics:
        for sid, sub in due_subskills(data, today):
            out.append(
                {
                    "topic": topic,
                    "subskill": sid,
                    "next_review": sub.get("next_review"),
                    "title": sub.get("title"),
                }
            )
    out.sort(key=lambda x: (x.get("next_review") or "", x.get("topic") or "", x.get("subskill") or ""))
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        for row in out:
            print(f"{row['topic']}\t{row['subskill']}\t{row['next_review']}")
    return 0


def render_show(data: Dict[str, Any]) -> str:
    subskills = data.get("subskills") or {}
    ids = sorted(subskills.keys())
    width = max((len(sid) for sid in ids), default=0)
    levels: List[int] = []
    for sid in ids:
        sub = subskills[sid]
        if sub.get("status") == "unverified" or sub.get("level") is None:
            levels.append(0)
        else:
            levels.append(int(sub["level"]))
    mean_level = sum(levels) / len(levels) if levels else 0.0
    pct = int(round(mean_level / 5 * 100))
    filled = int(round(mean_level / 5 * 10))
    filled = min(10, max(0, filled))
    overall_bar = "#" * filled + "." * (10 - filled)
    title = data.get("title") or data.get("topic", "")
    lines = [f"Topic: {title}   overall: [{overall_bar}] {pct}%"]
    for sid in ids:
        sub = subskills[sid]
        if sub.get("status") == "unverified":
            lines.append(f"{sid:<{width}}  [  ?  ] unverified")
        else:
            lvl = int(sub.get("level") or 0)
            bar = "#" * lvl + "." * (5 - lvl)
            lines.append(f"{sid:<{width}}  [{bar}] {lvl}/5")
    return "\n".join(lines)


def cmd_show(args: argparse.Namespace) -> int:
    ledger_dir = ledger_dir_from_env(args.dir)
    data = load_ledger(ledger_dir, args.topic)
    text = render_show(data)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(text)
    return 0


def cmd_audit(args: argparse.Namespace) -> int:
    ledger_dir = ledger_dir_from_env(args.dir)
    data = load_ledger(ledger_dir, args.topic)
    events = data.get("events", [])
    promotions = [(k, e) for k, e in enumerate(events) if e.get("type") == "promote"]
    unsupported = 0
    unverified = 0
    missing_all: List[str] = []
    for k, ev in promotions:
        sub = ev.get("subskill")
        target = ev.get("to")
        indices = ev.get("evidence") or []
        if sub not in data.get("subskills", {}) or not isinstance(target, int):
            unsupported += 1
            continue
        cut = last_evidence_cutoff(data, sub, before=k)
        missing = missing_transcripts(data, sub, indices)
        if missing:
            for path in missing:
                if path not in missing_all:
                    missing_all.append(path)
            if promotion_fails_without_missing(data, sub, indices, cut):
                # The evidence that can still be read already fails the gate.
                unsupported += 1
                verdict = "unsupported (remaining evidence fails)"
            else:
                # Cannot recheck: report as unverified, not as unsupported or supported.
                unverified += 1
                verdict = "unverified"
            for path in missing:
                print(f"warning: transcript not found, promotion {sub}->{target} {verdict}: {path}", file=sys.stderr)
            continue
        fails = _promote_evidence_failures(
            data, sub, target, indices, require_count=False, cutoff=cut,
        )
        if fails:
            unsupported += 1
    count = len(promotions)
    audited = count - unverified
    weak = sum(1 for s in data.get("sessions", []) if s.get("transcript_kind") == "plain")
    report = {
        "topic": args.topic,
        "promotions": count,
        "unsupported": unsupported,
        "unverified": unverified,
        "rate": unsupported / audited if audited else None,
        "measurable": audited > 0,
        "weak_transcripts": weak,
        "echo_excluded": count_echo_excluded(data),
        "missing_transcripts": missing_all,
    }
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def export_checklist(data: Dict[str, Any], today: str) -> str:
    end = (datetime.strptime(today, "%Y-%m-%d").date() + timedelta(days=7)).isoformat()
    lines: List[str] = [f"# Review checklist — {data.get('title', data.get('topic'))}", ""]
    items: List[Tuple[str, Dict[str, Any]]] = []
    for sid, sub in data.get("subskills", {}).items():
        nr = sub.get("next_review")
        if nr is not None and nr <= end:
            items.append((sid, sub))
    items.sort(key=lambda x: (x[1].get("next_review") or "", x[0]))
    for sid, sub in items:
        label = sub.get("next_variant") or sub.get("title") or sid
        lines.append(f"- [ ] {sid}: {label} (due {sub.get('next_review')})")
        for m in sub.get("misconceptions") or []:
            if m.get("status") == "open":
                lines.append(f"  - misconception: {m.get('hypothesis')}")
    return "\n".join(lines) + "\n"


def export_anki(data: Dict[str, Any]) -> str:
    buf = io.StringIO()
    buf.write("#separator:Comma\n")
    buf.write("#html:false\n")
    buf.write("#columns:Front,Back,Tags\n")
    buf.write("#tags column:3\n")
    topic = data.get("topic", "")
    writer = csv.writer(buf, quoting=csv.QUOTE_MINIMAL)
    for sid, sub in sorted(data.get("subskills", {}).items()):
        nv = sub.get("next_variant")
        if not nv:
            continue
        open_h = [
            m.get("hypothesis", "")
            for m in sub.get("misconceptions") or []
            if m.get("status") == "open"
        ]
        back = sub.get("title", sid)
        if open_h:
            back = back + " / " + " / ".join(open_h)
        tags = f"mastery-ledger {topic} {sid}"
        writer.writerow([nv, back, tags])
    return buf.getvalue()


def cmd_export(args: argparse.Namespace) -> int:
    ledger_dir = ledger_dir_from_env(args.dir)
    data = load_ledger(ledger_dir, args.topic)
    today = today_str(args.today)
    if args.format == "checklist":
        content = export_checklist(data, today)
    else:
        content = export_anki(data)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(content)
    else:
        sys.stdout.write(content)
    return 0


def extract_global_options(argv: Sequence[str]) -> Tuple[List[str], Optional[str], Optional[str], bool]:
    """Pull --dir, --today, --json from anywhere in argv (before or after subcommand)."""
    rest: List[str] = []
    cli_dir: Optional[str] = None
    cli_today: Optional[str] = None
    cli_json = False
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--dir":
            if i + 1 >= len(argv):
                raise ValueError("--dir requires a value")
            cli_dir = argv[i + 1]
            i += 2
            continue
        if arg == "--today":
            if i + 1 >= len(argv):
                raise ValueError("--today requires a value")
            cli_today = argv[i + 1]
            i += 2
            continue
        if arg == "--json":
            cli_json = True
            i += 1
            continue
        rest.append(arg)
        i += 1
    return rest, cli_dir, cli_today, cli_json


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="ledger")
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("init")
    s.add_argument("topic")
    s.add_argument("--title", required=True)
    s.add_argument("--subskills", required=True)
    s.add_argument("--target", type=int, default=4, dest="target")

    s = sub.add_parser("session")
    s.add_argument("topic")
    s.add_argument("--transcript", required=True)

    s = sub.add_parser("find-transcript")
    s.add_argument("--agent", choices=["claude", "codex"], required=True)

    s = sub.add_parser("verify-quote")
    s.add_argument("--transcript", required=True)
    s.add_argument("--quote", required=True)

    s = sub.add_parser("record")
    s.add_argument("topic")
    s.add_argument("subskill")
    s.add_argument("--quote", required=True)
    s.add_argument("--result", choices=["correct", "partial", "wrong"], required=True)
    s.add_argument("--hinted", action="store_true")
    s.add_argument("--item")
    s.add_argument("--session")

    s = sub.add_parser("misconception")
    s.add_argument("topic")
    s.add_argument("subskill")
    s.add_argument("--hypothesis", required=True)
    s.add_argument("--quote", required=True)
    s.add_argument("--session")

    s = sub.add_parser("resolve")
    s.add_argument("topic")
    s.add_argument("subskill")
    s.add_argument("--index", type=int, required=True)

    s = sub.add_parser("tutor-correction")
    s.add_argument("topic")
    s.add_argument("--claim", required=True)
    s.add_argument("--correction", required=True)
    s.add_argument("--check", required=True)
    s.add_argument("--session")

    s = sub.add_parser("variant")
    s.add_argument("topic")
    s.add_argument("subskill")
    s.add_argument("--text", required=True)

    s = sub.add_parser("place")
    s.add_argument("topic")
    s.add_argument("subskill")
    s.add_argument("--level", type=int, required=True)
    s.add_argument("--quote", required=True)
    s.add_argument("--session")

    s = sub.add_parser("promote")
    s.add_argument("topic")
    s.add_argument("subskill")
    s.add_argument("--to", type=int, required=True)
    s.add_argument("--session")

    s = sub.add_parser("due")
    s.add_argument("topic", nargs="?")

    s = sub.add_parser("show")
    s.add_argument("topic")

    s = sub.add_parser("audit")
    s.add_argument("topic")

    s = sub.add_parser("export")
    s.add_argument("topic")
    s.add_argument("--format", choices=["checklist", "anki"], required=True)
    s.add_argument("--out")

    return p


def main(argv: Optional[Sequence[str]] = None) -> int:
    raw = list(argv) if argv is not None else sys.argv[1:]
    try:
        rest, cli_dir, cli_today, cli_json = extract_global_options(raw)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    parser = build_parser()
    try:
        args = parser.parse_args(rest)
    except SystemExit as exc:
        code = exc.code if isinstance(exc.code, int) else 1
        return code if code is not None else 1
    args.dir = cli_dir
    args.today = cli_today
    args.json = cli_json
    handlers = {
        "init": cmd_init,
        "session": cmd_session,
        "find-transcript": cmd_find_transcript,
        "verify-quote": cmd_verify_quote,
        "record": cmd_record,
        "misconception": cmd_misconception,
        "resolve": cmd_resolve,
        "tutor-correction": cmd_tutor_correction,
        "variant": cmd_variant,
        "place": cmd_place,
        "promote": cmd_promote,
        "due": cmd_due,
        "show": cmd_show,
        "audit": cmd_audit,
        "export": cmd_export,
    }
    try:
        return handlers[args.command](args)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except KeyError as exc:
        print(f"missing key: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())