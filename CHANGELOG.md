# Changelog

## 1.0.0 (unreleased)

- Promotion gate: two correct, unhinted answers re-verified against session logs, from different sessions or six learner turns apart; level 4+ needs different sessions. Echoes of tutor wording never count.
- Readers for Claude Code JSONL, Codex JSONL and plain `T:`/`L:` logs.
- `audit` re-checks past promotions; a missing log is reported as unverified, or as unsupported when the readable evidence already fails.
- Dated review queue with automatic demotion, misconception tracking, tutor corrections, Anki and checklist export.
- `scripts/demo.py`: the gate in one minute, no model needed.
- Benchmark harness against socratic-tutor: 8 personas × 3 repeats, persona-cluster bootstrap intervals (`bench/results/2026-12-09`).
