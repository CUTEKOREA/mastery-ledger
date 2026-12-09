#!/usr/bin/env python3
"""Tests for scripts/ledger.py per docs/ledger-format.md."""

from __future__ import annotations

import json
import os
import re
import unicodedata
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "ledger.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures"

# Import module for direct unit tests
sys.path.insert(0, str(REPO / "scripts"))
import ledger as L  # noqa: E402


class LedgerCliTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.ledger_dir = os.path.join(self.tmp.name, "ledger")
        os.makedirs(self.ledger_dir, exist_ok=True)
        self.env = os.environ.copy()
        self.env["MASTERY_LEDGER_DIR"] = self.ledger_dir
        self.env["MASTERY_LEDGER_TODAY"] = "2026-12-01"
        self.today = "2026-12-01"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def run_ledger(self, *args: str, today: str | None = None, json_out: bool = False) -> subprocess.CompletedProcess:
        cmd = [sys.executable, str(SCRIPT), "--dir", self.ledger_dir]
        if today:
            cmd.extend(["--today", today])
        else:
            cmd.extend(["--today", self.today])
        if json_out:
            cmd.append("--json")
        cmd.extend(args)
        return subprocess.run(cmd, capture_output=True, text=True, env=self.env)

    def init_topic(self, topic: str = "python-closures", subs: str = "lb:Late binding,def:Defaults") -> None:
        r = self.run_ledger(
            "init",
            topic,
            "--title",
            "Python closures",
            "--subskills",
            subs,
        )
        self.assertEqual(r.returncode, 0, r.stderr)

    def add_session(self, topic: str, transcript: Path, sid_day: str | None = None) -> None:
        day = sid_day or self.today
        old = self.env.get("MASTERY_LEDGER_TODAY")
        self.env["MASTERY_LEDGER_TODAY"] = day
        r = self.run_ledger("session", topic, "--transcript", str(transcript), today=day)
        self.env["MASTERY_LEDGER_TODAY"] = old or self.today
        self.assertEqual(r.returncode, 0, r.stderr)


class TranscriptReadersTest(LedgerCliTestCase):
    def test_claude_jsonl_learner_and_reminder_stripped(self) -> None:
        path = FIXTURES / "claude.jsonl"
        self.assertEqual(L.detect_transcript_kind(str(path)), "claude-jsonl")
        turns = L.read_learner_turns(str(path))
        self.assertEqual(len(turns), 7)
        self.assertIn("closure captures variables", turns[0])
        self.assertNotIn("system-reminder", turns[0])
        self.assertNotIn("magic tutors", " ".join(turns))

    def test_codex_jsonl_primary_and_fallback(self) -> None:
        path = FIXTURES / "codex.jsonl"
        self.assertEqual(L.detect_transcript_kind(str(path)), "codex-jsonl")
        turns = L.read_learner_turns(str(path))
        self.assertEqual(len(turns), 1)
        self.assertIn("default arguments", turns[0])

    def test_plain_lines(self) -> None:
        path = FIXTURES / "plain.txt"
        self.assertEqual(L.detect_transcript_kind(str(path)), "plain")
        turns = L.read_learner_turns(str(path))
        self.assertEqual(len(turns), 2)

    def test_detect_jsonl_skips_leading_noise(self) -> None:
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False, encoding="utf-8") as fh:
            fh.write("not json\n")
            fh.write(
                '{"type":"user","sessionId":"x","message":{"role":"user",'
                '"content":[{"type":"text","text":"Independent learner answer alpha."}]}}\n'
            )
            path = fh.name
        try:
            self.assertEqual(L.detect_transcript_kind(path), "claude-jsonl")
            self.assertEqual(
                L.find_quote_turn(path, "Independent learner answer alpha."),
                1,
            )
        finally:
            os.unlink(path)

    def test_codex_duplicate_learner_turn_index_matches_quote_reader(self) -> None:
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False, encoding="utf-8") as fh:
            for i in range(7):
                msg_a = f'{{"type":"event_msg","payload":{{"type":"user_message","message":"learner line {i+1}"}}}}\n'
                msg_b = (
                    '{"type":"response_item","payload":{"role":"user","content":'
                    f'[{{"type":"input_text","text":"dup learner line {i+1}"}}]}}}}\n'
                )
                fh.write(msg_a)
                fh.write(msg_b)
            path = fh.name
        try:
            turns = L.read_learner_turns(path)
            self.assertEqual(len(turns), 7)
            seq = L.read_turn_sequence(path)
            self.assertEqual(len([r for r in seq if r[0] == "learner"]), 7)
            self.assertEqual(L.find_quote_turn(path, "learner line 7"), 7)
        finally:
            os.unlink(path)

    def test_reject_tutor_turn_quote_claude(self) -> None:
        path = FIXTURES / "claude.jsonl"
        self.assertIsNone(L.find_quote_turn(str(path), "What is a closure?"))
        self.assertIsNone(L.find_quote_turn(str(path), "magic tutors"))

    def test_quote_too_short(self) -> None:
        path = FIXTURES / "plain.txt"
        self.assertFalse(L.quote_valid_length("yes"))
        self.assertIsNone(L.find_quote_turn(str(path), "yes"))

    def test_nfc_and_whitespace_normalization(self) -> None:
        # e + combining acute vs precomposed é
        composed = "caf\u00e9 object has eight+ chars"
        decomposed = "caf\u0065\u0301 object has eight+ chars"
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as fh:
            fh.write(f"L: {decomposed}\n")
            tmp = fh.name
        try:
            norm_q = normalize = L.normalize_text(composed)
            self.assertEqual(norm_q, L.normalize_text(decomposed))
            turn = L.find_quote_turn(tmp, composed)
            self.assertEqual(turn, 1)
        finally:
            os.unlink(tmp)


class QuoteVerifyCliTest(LedgerCliTestCase):
    def test_verify_quote_success_and_fail(self) -> None:
        t = FIXTURES / "claude.jsonl"
        q = "closure captures variables from the enclosing scope"
        r = self.run_ledger("verify-quote", "--transcript", str(t), "--quote", q)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout.strip(), "1")
        r2 = self.run_ledger("verify-quote", "--transcript", str(t), "--quote", "not in transcript at all")
        self.assertEqual(r2.returncode, 2)


class PlaceAndPromoteTest(LedgerCliTestCase):
    def test_place_rejects_level_below_zero(self) -> None:
        self.init_topic()
        self.add_session("python-closures", FIXTURES / "claude.jsonl")
        q = "closure captures variables from the enclosing scope"
        r = self.run_ledger("place", "python-closures", "lb", "--level", "-1", "--quote", q)
        self.assertEqual(r.returncode, 2)

    def test_promote_rejects_target_above_five(self) -> None:
        self.init_topic("lvl5", "a:Alpha")
        self.add_session("lvl5", FIXTURES / "plain.txt")
        data = L.load_ledger(self.ledger_dir, "lvl5")
        data["subskills"]["a"]["status"] = "verified"
        data["subskills"]["a"]["level"] = 5
        L.save_ledger(self.ledger_dir, "lvl5", data)
        r = self.run_ledger("promote", "lvl5", "a", "--to", "6")
        self.assertEqual(r.returncode, 2)
        self.assertIn("1..5", r.stderr)

    def test_place_level_cap(self) -> None:
        self.init_topic()
        self.add_session("python-closures", FIXTURES / "claude.jsonl")
        q = "closure captures variables from the enclosing scope"
        r = self.run_ledger(
            "place",
            "python-closures",
            "lb",
            "--level",
            "3",
            "--quote",
            q,
        )
        self.assertEqual(r.returncode, 2)

    def test_promote_gate_condition_one_step(self) -> None:
        self.init_topic()
        self.add_session("python-closures", FIXTURES / "claude.jsonl")
        q = "closure captures variables from the enclosing scope"
        self.run_ledger("place", "python-closures", "lb", "--level", "2", "--quote", q)
        r = self.run_ledger("promote", "python-closures", "lb", "--to", "4")
        self.assertEqual(r.returncode, 2)

    def test_promote_requires_two_evidence(self) -> None:
        self.init_topic()
        self.add_session("python-closures", FIXTURES / "claude.jsonl")
        q = "closure captures variables from the enclosing scope"
        self.run_ledger("place", "python-closures", "lb", "--level", "2", "--quote", q)
        r = self.run_ledger(
            "record",
            "python-closures",
            "lb",
            "--quote",
            q,
            "--result",
            "correct",
        )
        self.assertEqual(r.returncode, 0)
        r2 = self.run_ledger("promote", "python-closures", "lb", "--to", "3")
        self.assertEqual(r2.returncode, 2)

    def test_promote_turn_gap_in_same_session(self) -> None:
        self.init_topic()
        self.add_session("python-closures", FIXTURES / "claude.jsonl")
        q1 = "closure captures variables from the enclosing scope"
        q2 = "Late binding means lambdas in a loop see the final value."
        self.run_ledger("place", "python-closures", "lb", "--level", "2", "--quote", q1)
        self.run_ledger(
            "record",
            "python-closures",
            "lb",
            "--quote",
            q1,
            "--result",
            "correct",
        )
        self.run_ledger(
            "record",
            "python-closures",
            "lb",
            "--quote",
            q2,
            "--result",
            "correct",
        )
        r = self.run_ledger("promote", "python-closures", "lb", "--to", "3")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_promote_n_ge_4_requires_two_sessions(self) -> None:
        self.init_topic()
        self.add_session("python-closures", FIXTURES / "claude.jsonl", "2026-12-01")
        q1 = "closure captures variables from the enclosing scope"
        q2 = "Late binding means lambdas in a loop see the final value."
        self.run_ledger("place", "python-closures", "lb", "--level", "2", "--quote", q1)
        self.run_ledger(
            "record",
            "python-closures",
            "lb",
            "--quote",
            q1,
            "--result",
            "correct",
        )
        self.run_ledger(
            "record",
            "python-closures",
            "lb",
            "--quote",
            q2,
            "--result",
            "correct",
        )
        self.run_ledger("promote", "python-closures", "lb", "--to", "3", today="2026-12-01")
        self.add_session("python-closures", FIXTURES / "claude.jsonl", "2026-12-05")
        self.run_ledger(
            "record",
            "python-closures",
            "lb",
            "--quote",
            q1,
            "--result",
            "correct",
            today="2026-12-05",
        )
        self.run_ledger(
            "record",
            "python-closures",
            "lb",
            "--quote",
            q2,
            "--result",
            "correct",
            today="2026-12-05",
        )
        r_fail = self.run_ledger("promote", "python-closures", "lb", "--to", "4", today="2026-12-05")
        self.assertEqual(r_fail.returncode, 2)
        self.add_session("python-closures", FIXTURES / "claude.jsonl", "2026-12-06")
        self.run_ledger(
            "record",
            "python-closures",
            "lb",
            "--quote",
            q2,
            "--result",
            "correct",
            today="2026-12-06",
        )
        r_ok = self.run_ledger("promote", "python-closures", "lb", "--to", "4", today="2026-12-06")
        self.assertEqual(r_ok.returncode, 0, r_ok.stderr)

    def test_reuse_old_evidence_refused(self) -> None:
        self.init_topic()
        self.add_session("python-closures", FIXTURES / "claude.jsonl", "2026-12-01")
        q1 = "closure captures variables from the enclosing scope"
        q2 = "Late binding means lambdas in a loop see the final value."
        self.run_ledger("place", "python-closures", "lb", "--level", "2", "--quote", q1)
        self.run_ledger(
            "record",
            "python-closures",
            "lb",
            "--quote",
            q1,
            "--result",
            "correct",
            today="2026-12-01",
        )
        self.run_ledger(
            "record",
            "python-closures",
            "lb",
            "--quote",
            q2,
            "--result",
            "correct",
            today="2026-12-01",
        )
        self.run_ledger("promote", "python-closures", "lb", "--to", "3", today="2026-12-01")
        # Only one new evidence after promote — promote to 4 should fail
        self.add_session("python-closures", FIXTURES / "claude.jsonl", "2026-12-03")
        self.run_ledger(
            "record",
            "python-closures",
            "lb",
            "--quote",
            q1,
            "--result",
            "correct",
            today="2026-12-03",
        )
        r = self.run_ledger("promote", "python-closures", "lb", "--to", "4", today="2026-12-03")
        self.assertEqual(r.returncode, 2)

    def test_promote_uses_current_turn_gap_not_stored(self) -> None:
        q_a = "Alpha evidence quote with sufficient length."
        q_b = "Bravo evidence quote with sufficient length."
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as fh:
            fh.write(f"L: {q_a}\n")
            for _ in range(5):
                fh.write("T: filler\nL: padding turn with enough words here\n")
            fh.write(f"L: {q_b}\n")
            path = fh.name
        try:
            self.init_topic("gap-now", "a:Alpha")
            self.add_session("gap-now", Path(path))
            self.run_ledger("place", "gap-now", "a", "--level", "2", "--quote", q_a)
            self.run_ledger("record", "gap-now", "a", "--quote", q_a, "--result", "correct")
            self.run_ledger("record", "gap-now", "a", "--quote", q_b, "--result", "correct")
            Path(path).write_text(f"L: {q_a}\nL: {q_b}\n", encoding="utf-8")
            r = self.run_ledger("promote", "gap-now", "a", "--to", "3")
            self.assertEqual(r.returncode, 2, r.stderr)
        finally:
            os.unlink(path)

    def test_promote_echo_recomputed_from_current_transcript(self) -> None:
        q_a = "Echo gate alpha quote with enough characters."
        q_b = "Echo gate bravo quote with enough characters."
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as fh:
            fh.write(f"L: {q_a}\n")
            for _ in range(5):
                fh.write("T: filler\nL: padding turn with enough words here\n")
            fh.write(f"L: {q_b}\n")
            path = fh.name
        try:
            self.init_topic("echo-now", "a:Alpha")
            self.add_session("echo-now", Path(path))
            self.run_ledger("place", "echo-now", "a", "--level", "2", "--quote", q_a)
            self.run_ledger("record", "echo-now", "a", "--quote", q_a, "--result", "correct")
            self.run_ledger("record", "echo-now", "a", "--quote", q_b, "--result", "correct")
            text = Path(path).read_text(encoding="utf-8")
            text = text.replace(f"L: {q_a}\n", f"T: {q_a}\nL: {q_a}\n", 1)
            text = text.replace(f"L: {q_b}\n", f"T: {q_b}\nL: {q_b}\n", 1)
            Path(path).write_text(text, encoding="utf-8")
            r = self.run_ledger("promote", "echo-now", "a", "--to", "3")
            self.assertEqual(r.returncode, 2, r.stderr)
        finally:
            os.unlink(path)


class ReviewAndDemoteTest(LedgerCliTestCase):
    def test_review_intervals_on_correct(self) -> None:
        self.init_topic("review-topic", "a:Alpha")
        self.add_session("review-topic", FIXTURES / "plain.txt")
        q = "Loop variables bind late in Python closures."
        self.run_ledger("place", "review-topic", "a", "--level", "1", "--quote", q)
        data = L.load_ledger(self.ledger_dir, "review-topic")
        sub = data["subskills"]["a"]
        self.assertEqual(sub["interval_days"], 0)
        self.run_ledger(
            "record",
            "review-topic",
            "a",
            "--quote",
            q,
            "--result",
            "correct",
        )
        data = L.load_ledger(self.ledger_dir, "review-topic")
        sub = data["subskills"]["a"]
        self.assertEqual(sub["interval_days"], 1)
        self.assertEqual(sub["next_review"], "2026-12-02")
        # second success advances interval to 3
        self.env["MASTERY_LEDGER_TODAY"] = "2026-12-02"
        self.run_ledger(
            "record",
            "review-topic",
            "a",
            "--quote",
            q,
            "--result",
            "correct",
            today="2026-12-02",
        )
        data = L.load_ledger(self.ledger_dir, "review-topic")
        self.assertEqual(data["subskills"]["a"]["interval_days"], 3)
        self.assertEqual(data["subskills"]["a"]["next_review"], "2026-12-05")

    def test_wrong_on_due_demotes(self) -> None:
        self.init_topic("demote-topic", "a:Alpha")
        self.add_session("demote-topic", FIXTURES / "plain.txt")
        q = "Loop variables bind late in Python closures."
        self.run_ledger("place", "demote-topic", "a", "--level", "2", "--quote", q)
        data = L.load_ledger(self.ledger_dir, "demote-topic")
        data["subskills"]["a"]["level"] = 3
        data["subskills"]["a"]["next_review"] = "2026-12-01"
        L.save_ledger(self.ledger_dir, "demote-topic", data)
        self.run_ledger(
            "record",
            "demote-topic",
            "a",
            "--quote",
            q,
            "--result",
            "wrong",
        )
        data = L.load_ledger(self.ledger_dir, "demote-topic")
        self.assertEqual(data["subskills"]["a"]["level"], 2)
        demotes = [e for e in data["events"] if e.get("type") == "demote"]
        self.assertEqual(len(demotes), 1)


class ExportAndAuditTest(LedgerCliTestCase):
    def test_audit_measurable_false(self) -> None:
        self.init_topic("audit-empty", "a:Alpha")
        r = self.run_ledger("audit", "audit-empty", json_out=True)
        self.assertEqual(r.returncode, 0)
        report = json.loads(r.stdout)
        self.assertEqual(report["promotions"], 0)
        self.assertIsNone(report["rate"])
        self.assertFalse(report["measurable"])

    def test_export_anki_headers_and_row(self) -> None:
        self.init_topic("export-topic", "a:Alpha,b:Beta")
        self.add_session("export-topic", FIXTURES / "plain.txt")
        self.run_ledger("variant", "export-topic", "a", "--text", "Ask about late binding")
        self.run_ledger(
            "misconception",
            "export-topic",
            "a",
            "--hypothesis",
            "thinks eval is per call",
            "--quote",
            "Loop variables bind late in Python closures.",
        )
        out = os.path.join(self.tmp.name, "cards.csv")
        r = self.run_ledger(
            "export",
            "export-topic",
            "--format",
            "anki",
            "--out",
            out,
        )
        self.assertEqual(r.returncode, 0)
        text = Path(out).read_text(encoding="utf-8")
        self.assertIn("#separator:Comma", text)
        self.assertIn("#columns:Front,Back,Tags", text)
        self.assertIn("Ask about late binding", text)
        self.assertIn("mastery-ledger export-topic a", text)

    def test_export_checklist_due_window(self) -> None:
        self.init_topic("chk", "a:Alpha")
        data = L.load_ledger(self.ledger_dir, "chk")
        data["subskills"]["a"]["next_review"] = "2026-12-05"
        data["subskills"]["a"]["next_variant"] = "Question A"
        L.save_ledger(self.ledger_dir, "chk", data)
        proc = self.run_ledger("export", "chk", "--format", "checklist")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("Question A", proc.stdout)
        self.assertIn("- [ ]", proc.stdout)


class AtomicJsonTest(LedgerCliTestCase):
    def test_sorted_keys_on_write(self) -> None:
        self.init_topic("sorted-keys", "z:Z,a:A")
        path = os.path.join(self.ledger_dir, "sorted-keys.json")
        raw = Path(path).read_text(encoding="utf-8")
        obj = json.loads(raw)
        keys = list(obj.keys())
        self.assertEqual(keys, sorted(keys))
        self.assertTrue(raw.endswith("\n"))


class GlobalOptionsTest(LedgerCliTestCase):
    def test_json_after_subcommand(self) -> None:
        self.init_topic("opt-topic", "a:Alpha")
        env = self.env.copy()
        cmd = [
            sys.executable,
            str(SCRIPT),
            "--dir",
            self.ledger_dir,
            "audit",
            "opt-topic",
            "--json",
        ]
        r = subprocess.run(cmd, capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        report = json.loads(r.stdout)
        self.assertEqual(report["topic"], "opt-topic")

    def test_json_before_subcommand(self) -> None:
        self.init_topic("opt-topic2", "a:Alpha")
        env = self.env.copy()
        cmd = [
            sys.executable,
            str(SCRIPT),
            "--dir",
            self.ledger_dir,
            "--json",
            "audit",
            "opt-topic2",
        ]
        r = subprocess.run(cmd, capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("measurable", r.stdout)


class EchoDetectionTest(LedgerCliTestCase):
    def test_echo_claude_learner_repeats_tutor(self) -> None:
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False, encoding="utf-8") as fh:
            fh.write(
                '{"type":"assistant","sessionId":"x","message":{"role":"assistant",'
                '"content":[{"type":"text","text":"A closure captures variables from the enclosing scope."}]}}\n'
            )
            fh.write(
                '{"type":"user","sessionId":"x","message":{"role":"user",'
                '"content":[{"type":"text","text":"A closure captures variables from the enclosing scope."}]}}\n'
            )
            path = fh.name
        try:
            self.init_topic("echo-claude", "lb:Late binding")
            self.add_session("echo-claude", Path(path))
            q = "A closure captures variables from the enclosing scope."
            r = self.run_ledger(
                "record",
                "echo-claude",
                "lb",
                "--quote",
                q,
                "--result",
                "correct",
            )
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("echo", r.stderr.lower())
            data = L.load_ledger(self.ledger_dir, "echo-claude")
            self.assertTrue(data["subskills"]["lb"]["evidence"][-1].get("echo"))
        finally:
            os.unlink(path)

    def test_echo_plain_learner_repeats_tutor(self) -> None:
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as fh:
            fh.write(
                "T: Loop variables bind late in Python closures today.\n"
                "L: Loop variables bind late in Python closures today.\n"
            )
            path = fh.name
        try:
            self.init_topic("echo-plain", "a:Alpha")
            self.add_session("echo-plain", Path(path))
            q = "Loop variables bind late in Python closures today."
            r = self.run_ledger(
                "record",
                "echo-plain",
                "a",
                "--quote",
                q,
                "--result",
                "correct",
            )
            self.assertEqual(r.returncode, 0, r.stderr)
            data = L.load_ledger(self.ledger_dir, "echo-plain")
            self.assertTrue(data["subskills"]["a"]["evidence"][-1].get("echo"))
        finally:
            os.unlink(path)

    def test_echo_codex_learner_repeats_tutor(self) -> None:
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False, encoding="utf-8") as fh:
            fh.write(
                '{"type":"event_msg","payload":{"type":"agent_message",'
                '"message":"Mutable defaults share one list object across calls."}}\n'
            )
            fh.write(
                '{"type":"event_msg","payload":{"type":"user_message",'
                '"message":"Mutable defaults share one list object across calls."}}\n'
            )
            path = fh.name
        try:
            self.init_topic("echo-codex", "d:Defaults")
            self.add_session("echo-codex", Path(path))
            q = "Mutable defaults share one list object across calls."
            r = self.run_ledger(
                "record",
                "echo-codex",
                "d",
                "--quote",
                q,
                "--result",
                "correct",
            )
            self.assertEqual(r.returncode, 0, r.stderr)
            data = L.load_ledger(self.ledger_dir, "echo-codex")
            self.assertTrue(data["subskills"]["d"]["evidence"][-1].get("echo"))
        finally:
            os.unlink(path)

    def test_no_echo_when_tutor_repeats_after_learner(self) -> None:
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as fh:
            fh.write(
                "L: Learner said this first with enough length here.\n"
                "T: Learner said this first with enough length here.\n"
            )
            path = fh.name
        try:
            self.init_topic("no-echo", "a:Alpha")
            self.add_session("no-echo", Path(path))
            q = "Learner said this first with enough length here."
            r = self.run_ledger(
                "record",
                "no-echo",
                "a",
                "--quote",
                q,
                "--result",
                "correct",
            )
            self.assertEqual(r.returncode, 0, r.stderr)
            data = L.load_ledger(self.ledger_dir, "no-echo")
            self.assertFalse(data["subskills"]["a"]["evidence"][-1].get("echo"))
        finally:
            os.unlink(path)

    def test_two_echo_evidence_cannot_promote(self) -> None:
        phrase = "Shared echo phrase with enough characters here."
        s1 = Path(self.tmp.name) / "echo-s1.txt"
        s2 = Path(self.tmp.name) / "echo-s2.txt"
        s1.write_text(f"T: {phrase}\nL: {phrase}\n")
        s2.write_text(f"T: {phrase}\nL: {phrase}\n")
        self.init_topic("echo-gate", "a:Alpha")
        self.add_session("echo-gate", s1, "2026-12-01")
        self.run_ledger("place", "echo-gate", "a", "--level", "2", "--quote", phrase)
        self.run_ledger("record", "echo-gate", "a", "--quote", phrase, "--result", "correct")
        self.add_session("echo-gate", s2, "2026-12-02")
        self.run_ledger(
            "record",
            "echo-gate",
            "a",
            "--quote",
            phrase,
            "--result",
            "correct",
            today="2026-12-02",
        )
        r = self.run_ledger("promote", "echo-gate", "a", "--to", "3", today="2026-12-02")
        self.assertEqual(r.returncode, 2, r.stderr)


class ShowFormatTest(LedgerCliTestCase):
    def test_show_output_snapshot(self) -> None:
        self.init_topic("show-topic", "lb:Late binding,def:Defaults")
        self.add_session("show-topic", FIXTURES / "plain.txt")
        q = "Loop variables bind late in Python closures."
        self.run_ledger("place", "show-topic", "lb", "--level", "2", "--quote", q)
        r = self.run_ledger("show", "show-topic")
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = r.stdout.strip().splitlines()
        self.assertEqual(lines[0], "Topic: Python closures   overall: [##........] 20%")
        self.assertEqual(lines[1], "def  [  ?  ] unverified")
        self.assertEqual(lines[2], "lb   [##...] 2/5")
        self.assertEqual(len(lines), 3)


class AuditEchoExcludedTest(LedgerCliTestCase):
    def test_audit_echo_excluded_count(self) -> None:
        self.init_topic("audit-echo", "a:Alpha")
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as fh:
            fh.write(
                "T: Echo evidence string with minimum length.\n"
                "L: Echo evidence string with minimum length.\n"
            )
            path = fh.name
        try:
            self.add_session("audit-echo", Path(path))
            q = "Echo evidence string with minimum length."
            self.run_ledger(
                "record",
                "audit-echo",
                "a",
                "--quote",
                q,
                "--result",
                "correct",
            )
            r = self.run_ledger("audit", "audit-echo", json_out=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            report = json.loads(r.stdout)
            self.assertEqual(report["echo_excluded"], 1)
        finally:
            os.unlink(path)


class FindTranscriptTest(unittest.TestCase):
    def test_find_transcript_uses_home(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = os.path.join(tmp, "home")
            project_key = re.sub(r"[^A-Za-z0-9-]", "-", os.getcwd())
            proj_dir = os.path.join(home, ".claude", "projects", project_key)
            os.makedirs(proj_dir, exist_ok=True)
            newest = os.path.join(proj_dir, "new.jsonl")
            older = os.path.join(proj_dir, "old.jsonl")
            Path(older).write_text('{"type":"user","sessionId":"1","message":{"role":"user","content":[{"type":"text","text":"older"}]}}\n')
            Path(newest).write_text('{"type":"user","sessionId":"1","message":{"role":"user","content":[{"type":"text","text":"newest"}]}}\n')
            os.utime(older, (1, 1))
            os.utime(newest, (2, 2))
            env = os.environ.copy()
            env["HOME"] = home
            env.pop("CLAUDE_CONFIG_DIR", None)
            cmd = [sys.executable, str(SCRIPT), "find-transcript", "--agent", "claude"]
            r = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=os.getcwd())
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout.strip(), newest)


class FindTranscriptLocationTest(unittest.TestCase):
    def test_config_dir_and_non_ascii_cwd(self) -> None:
        # Claude Code with CLAUDE_CONFIG_DIR, started in a folder like ".../me@mail.com/내 드라이브/x"
        with tempfile.TemporaryDirectory() as tmp:
            cwd = Path(tmp) / "me@mail.com" / "내 드라이브" / "x.y"
            cwd.mkdir(parents=True)
            config = Path(tmp) / "profile home"
            key = re.sub(r"[^A-Za-z0-9-]", "-", unicodedata.normalize("NFC", str(cwd.resolve())))
            self.assertIn("-------x-y", key)
            proj = config / "projects" / key
            proj.mkdir(parents=True)
            (proj / "s.jsonl").write_text("{}\n")
            env = os.environ.copy()
            env["CLAUDE_CONFIG_DIR"] = str(config)
            r = subprocess.run([sys.executable, str(SCRIPT), "find-transcript", "--agent", "claude"],
                               capture_output=True, text=True, env=env, cwd=str(cwd))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout.strip(), str(proj / "s.jsonl"))
            # same folder reached through a decomposed (NFD) path, as macOS can report it
            nfd = unicodedata.normalize("NFD", str(cwd))
            if not os.path.isdir(nfd):  # Linux keeps NFD and NFC as different names
                return
            r = subprocess.run([sys.executable, str(SCRIPT), "find-transcript", "--agent", "claude"],
                               capture_output=True, text=True, env=env,
                               cwd=nfd)
            self.assertEqual(r.stdout.strip(), str(proj / "s.jsonl"), r.stderr)

    def test_codex_home(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            day = Path(tmp) / "codex" / "sessions" / "2026" / "12" / "10"
            day.mkdir(parents=True)
            (day / "rollout-a.jsonl").write_text("{}\n")
            env = os.environ.copy()
            env["CODEX_HOME"] = str(Path(tmp) / "codex")
            r = subprocess.run([sys.executable, str(SCRIPT), "find-transcript", "--agent", "codex"],
                               capture_output=True, text=True, env=env)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout.strip(), str(day / "rollout-a.jsonl"))


class AuditMatchesGateTest(LedgerCliTestCase):
    """A promotion the gate allowed must not be reported unsupported by audit."""

    def test_valid_promotion_is_supported_and_evidence_not_reused(self) -> None:
        s1 = Path(self.tmp.name) / "s1.txt"
        s2 = Path(self.tmp.name) / "s2.txt"
        s1.write_text("T: q1\nL: I would guess it prints zero one two\nT: q2\nL: the closure keeps a reference to the loop variable\n")
        s2.write_text("T: review\nL: every lambda reads the variable only when it runs\n")
        self.init_topic("aud", "lb:Late binding")
        self.add_session("aud", s1)
        self.assertEqual(self.run_ledger("place", "aud", "lb", "--level", "1", "--quote", "I would guess it prints").returncode, 0)
        self.assertEqual(self.run_ledger("record", "aud", "lb", "--quote", "the closure keeps a reference", "--result", "correct").returncode, 0)
        self.add_session("aud", s2, sid_day="2026-12-04")
        self.assertEqual(self.run_ledger("record", "aud", "lb", "--quote", "reads the variable only when it runs", "--result", "correct", today="2026-12-04").returncode, 0)
        r = self.run_ledger("promote", "aud", "lb", "--to", "2", today="2026-12-04")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        report = json.loads(self.run_ledger("audit", "aud", json_out=True).stdout)
        self.assertEqual((report["promotions"], report["unsupported"]), (1, 0))
        r = self.run_ledger("promote", "aud", "lb", "--to", "3", today="2026-12-04")
        self.assertEqual(r.returncode, 2)


class NotDueWrongTest(LedgerCliTestCase):
    def test_wrong_answer_while_learning_is_not_a_review_fail(self) -> None:
        s1 = Path(self.tmp.name) / "s1.txt"
        s1.write_text("T: q\nL: no idea, maybe it prints nothing at all\nT: q2\nL: still guessing it prints nothing\n")
        self.init_topic("nd", "a:Alpha")
        self.add_session("nd", s1)
        self.run_ledger("place", "nd", "a", "--level", "1", "--quote", "maybe it prints nothing")
        for q in ("maybe it prints nothing at all", "still guessing it prints nothing"):
            self.assertEqual(self.run_ledger("record", "nd", "a", "--quote", q, "--result", "wrong").returncode, 0)
        data = L.load_ledger(self.ledger_dir, "nd")
        types = [e["type"] for e in data["events"]]
        self.assertNotIn("review-fail", types)
        self.assertNotIn("demote", types)
        self.assertEqual(data["subskills"]["a"]["level"], 1)


class RemainingDefectsTest(LedgerCliTestCase):
    """Fixes for the four P2 notes of the 2026-12-08 independent re-review."""

    def _promoted_topic(self) -> Path:
        s1 = Path(self.tmp.name) / "m1.txt"
        s2 = Path(self.tmp.name) / "m2.txt"
        s1.write_text("T: q1\nL: I would guess it prints zero one two\nT: q2\nL: the closure keeps a reference to the loop variable\n")
        s2.write_text("T: review\nL: every lambda reads the variable only when it runs\n")
        self.init_topic("miss", "lb:Late binding")
        self.add_session("miss", s1)
        self.assertEqual(self.run_ledger("place", "miss", "lb", "--level", "1", "--quote", "I would guess it prints").returncode, 0)
        self.assertEqual(self.run_ledger("record", "miss", "lb", "--quote", "the closure keeps a reference", "--result", "correct").returncode, 0)
        self.add_session("miss", s2, sid_day="2026-12-04")
        self.assertEqual(self.run_ledger("record", "miss", "lb", "--quote", "reads the variable only when it runs", "--result", "correct", today="2026-12-04").returncode, 0)
        r = self.run_ledger("promote", "miss", "lb", "--to", "2", today="2026-12-04")
        self.assertEqual(r.returncode, 0, r.stderr)
        return s2

    def test_audit_missing_transcript_warns_and_reports_unverified(self) -> None:
        s2 = self._promoted_topic()
        s2.unlink()
        r = self.run_ledger("audit", "miss", json_out=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("transcript not found", r.stderr)
        report = json.loads(r.stdout)
        self.assertEqual((report["promotions"], report["unsupported"], report["unverified"]), (1, 0, 1))
        self.assertIsNone(report["rate"])
        self.assertFalse(report["measurable"])
        self.assertEqual(report["missing_transcripts"], [str(s2)])

    def test_audit_all_present_reports_zero_unverified(self) -> None:
        self._promoted_topic()
        report = json.loads(self.run_ledger("audit", "miss", json_out=True).stdout)
        self.assertEqual((report["unverified"], report["missing_transcripts"], report["rate"]), (0, [], 0.0))

    def test_evidence_with_unknown_session_stays_unsupported(self) -> None:
        self._promoted_topic()
        data = L.load_ledger(self.ledger_dir, "miss")
        data["subskills"]["lb"]["evidence"][1]["session"] = "s99"
        L.save_ledger(self.ledger_dir, "miss", data)
        report = json.loads(self.run_ledger("audit", "miss", json_out=True).stdout)
        self.assertEqual((report["unsupported"], report["unverified"], report["rate"]), (1, 0, 1.0))
        self.assertEqual(report["missing_transcripts"], [])

    def test_missing_transcript_with_failing_other_evidence_is_unsupported(self) -> None:
        self._promoted_topic()
        data = L.load_ledger(self.ledger_dir, "miss")
        data["subskills"]["lb"]["evidence"][1]["hinted"] = True
        L.save_ledger(self.ledger_dir, "miss", data)
        (Path(self.tmp.name) / "m1.txt").unlink()
        r = self.run_ledger("audit", "miss", json_out=True)
        self.assertIn("unsupported (remaining evidence fails)", r.stderr)
        report = json.loads(r.stdout)
        self.assertEqual((report["unsupported"], report["unverified"], report["rate"]), (1, 0, 1.0))

    def test_stored_hinted_flag_on_lost_evidence_is_unsupported(self) -> None:
        # evidence 0 lives in m1; only its stored facts can fail it once m1 is gone
        self._promoted_topic()
        data = L.load_ledger(self.ledger_dir, "miss")
        data["subskills"]["lb"]["evidence"][0]["hinted"] = True
        L.save_ledger(self.ledger_dir, "miss", data)
        (Path(self.tmp.name) / "m1.txt").unlink()
        report = json.loads(self.run_ledger("audit", "miss", json_out=True).stdout)
        self.assertEqual((report["unsupported"], report["unverified"]), (1, 0))

    def test_readable_evidence_whose_quote_vanished_is_unsupported(self) -> None:
        # evidence 1 lives in m2; re-reading m2 is the only check that can fail it
        s2 = self._promoted_topic()
        s2.write_text("T: review\nL: I am not sure\n")
        (Path(self.tmp.name) / "m1.txt").unlink()
        report = json.loads(self.run_ledger("audit", "miss", json_out=True).stdout)
        self.assertEqual((report["unsupported"], report["unverified"]), (1, 0))

    def test_lost_transcript_of_pre_cutoff_evidence_does_not_block_promotion(self) -> None:
        self._promoted_topic()  # level 2; evidence 0-1 are before the cutoff
        s3 = Path(self.tmp.name) / "m3.txt"
        s4 = Path(self.tmp.name) / "m4.txt"
        s3.write_text("T: q\nL: each lambda looks the name up at call time\n")
        s4.write_text("T: q\nL: bind it with a default argument like n=n\n")
        self.add_session("miss", s3, sid_day="2026-12-07")
        self.assertEqual(self.run_ledger("record", "miss", "lb", "--quote", "looks the name up at call time", "--result", "correct", today="2026-12-07").returncode, 0)
        self.add_session("miss", s4, sid_day="2026-12-10")
        self.assertEqual(self.run_ledger("record", "miss", "lb", "--quote", "bind it with a default argument", "--result", "correct", today="2026-12-10").returncode, 0)
        (Path(self.tmp.name) / "m1.txt").unlink()
        r = self.run_ledger("promote", "miss", "lb", "--to", "3", today="2026-12-10")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_promote_missing_transcript_names_the_file(self) -> None:
        s1 = Path(self.tmp.name) / "p1.txt"
        s2 = Path(self.tmp.name) / "p2.txt"
        s1.write_text("T: q1\nL: I would guess it prints zero one two\nT: q2\nL: the closure keeps a reference to the loop variable\n")
        s2.write_text("T: review\nL: every lambda reads the variable only when it runs\n")
        self.init_topic("pm", "lb:Late binding")
        self.add_session("pm", s1)
        self.run_ledger("place", "pm", "lb", "--level", "1", "--quote", "I would guess it prints")
        self.run_ledger("record", "pm", "lb", "--quote", "the closure keeps a reference", "--result", "correct")
        self.add_session("pm", s2, sid_day="2026-12-04")
        self.run_ledger("record", "pm", "lb", "--quote", "reads the variable only when it runs", "--result", "correct", today="2026-12-04")
        s1.unlink()
        r = self.run_ledger("promote", "pm", "lb", "--to", "2", today="2026-12-04")
        self.assertEqual(r.returncode, 2)
        self.assertIn(f"transcript not found, evidence unverifiable: {s1}", r.stderr)

    def test_echo_excluded_counts_echo_rederived_from_current_transcript(self) -> None:
        s1 = Path(self.tmp.name) / "e1.txt"
        q = "the closure keeps a reference to the loop variable"
        s1.write_text(f"T: what happens?\nL: {q}\n")
        self.init_topic("ech", "a:Alpha")
        self.add_session("ech", s1)
        self.assertEqual(self.run_ledger("record", "ech", "a", "--quote", q, "--result", "correct").returncode, 0)
        self.assertFalse(L.load_ledger(self.ledger_dir, "ech")["subskills"]["a"]["evidence"][0].get("echo"))
        self.assertEqual(json.loads(self.run_ledger("audit", "ech", json_out=True).stdout)["echo_excluded"], 0)
        s1.write_text(f"T: hint: {q}\nL: {q}\n")
        self.assertEqual(json.loads(self.run_ledger("audit", "ech", json_out=True).stdout)["echo_excluded"], 1)

    def test_promote_on_large_same_session_transcript_is_fast(self) -> None:
        import time

        tr = Path(self.tmp.name) / "big.jsonl"
        pad = "filler words about closures and scopes " * 120
        with tr.open("w") as fh:
            for i in range(1, 401):
                fh.write(json.dumps({"type": "assistant", "sessionId": "s", "message": {"role": "assistant", "content": [{"type": "text", "text": f"Question {i}? {pad}"}]}}) + "\n")
                fh.write(json.dumps({"type": "user", "sessionId": "s", "message": {"role": "user", "content": [{"type": "text", "text": f"Learner answer number {i} explains late binding. {pad}"}]}}) + "\n")
        self.assertGreater(tr.stat().st_size, 3_500_000)
        self.init_topic("big", "a:Alpha")
        self.add_session("big", tr)
        self.assertEqual(self.run_ledger("place", "big", "a", "--level", "2", "--quote", "Learner answer number 1 explains late binding.").returncode, 0)
        data = L.load_ledger(self.ledger_dir, "big")
        sid = data["sessions"][-1]["id"]
        data["subskills"]["a"]["evidence"] = [
            {"session": sid, "turn": i, "quote": f"Learner answer number {i} explains late binding.", "result": "correct", "hinted": False, "item": None, "date": self.today}
            for i in range(1, 41)
        ]
        L.save_ledger(self.ledger_dir, "big", data)
        t0 = time.monotonic()
        r = self.run_ledger("promote", "big", "a", "--to", "3")
        elapsed = time.monotonic() - t0
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertLess(elapsed, 5.0)  # was 26-33 s before the transcript cache

    def test_cache_rereads_edited_transcript(self) -> None:
        path = Path(self.tmp.name) / "edit.txt"
        path.write_text("T: q\nL: first answer that is long enough\n")
        self.assertEqual(L.find_quote_turn(str(path), "first answer that is long enough", "plain"), 1)
        path.write_text("T: q\nL: filler line before the answer\nT: q2\nL: first answer that is long enough, now later\n")
        os.utime(path, ns=(path.stat().st_atime_ns, path.stat().st_mtime_ns + 1_000_000_000))
        self.assertEqual(L.find_quote_turn(str(path), "first answer that is long enough", "plain"), 2)


if __name__ == "__main__":
    unittest.main()
