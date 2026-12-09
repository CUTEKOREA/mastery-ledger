# Ledger format and script contract (v1)

This file is the contract between `SKILL.md` (what the tutor does) and
`scripts/ledger.py` (what the tutor is allowed to write). If they disagree, this
file wins and the other two are bugs.

## Files

```
<ledger dir>/                 default ./.ledger, override --dir or $MASTERY_LEDGER_DIR
  <topic>.json                one file per topic (topic slug: [a-z0-9-]+)
```

The ledger is plain JSON, UTF-8, pretty-printed with 2-space indent and sorted
keys, so a diff of two sessions is readable. Writes are atomic (write temp file,
`os.replace`).

## Schema

```json
{
  "version": 1,
  "topic": "python-closures",
  "title": "Python closures",
  "target_level": 4,
  "created": "2026-12-08",
  "sessions": [
    {"id": "s1", "date": "2026-12-08",
     "transcript": "/abs/path/to/session.jsonl",
     "transcript_kind": "claude-jsonl"}
  ],
  "subskills": {
    "late-binding": {
      "title": "Late binding of loop variables",
      "status": "unverified",
      "level": null,
      "evidence": [
        {"session": "s1", "turn": 7, "quote": "...", "result": "correct",
         "hinted": false, "item": "q-lb-1", "date": "2026-12-08"}
      ],
      "misconceptions": [
        {"hypothesis": "...", "quote": "...", "session": "s1",
         "status": "open", "date": "2026-12-08"}
      ],
      "last_success": null,
      "next_review": null,
      "interval_days": 0,
      "next_variant": null
    }
  },
  "tutor_corrections": [
    {"session": "s1", "date": "2026-12-08", "claim": "...",
     "correction": "...", "check": "how it was verified"}
  ],
  "events": [
    {"date": "2026-12-08", "session": "s1", "type": "promote",
     "subskill": "late-binding", "from": 2, "to": 3, "evidence": [0, 2]}
  ]
}
```

- `status`: `unverified` (never measured; `level` must be `null`) or `verified`.
- `level`: `null` or integer 0-5, same scale as socratic-tutor
  (0 unaware, 1 heard of it, 2 can follow, 3 can do with help,
  4 can do independently, 5 can teach / edge cases).
- `result`: `correct` | `partial` | `wrong`.
- `transcript_kind`: `claude-jsonl` | `codex-jsonl` | `plain`. `plain` is a
  transcript the tutor wrote itself; it is accepted but reported as weaker
  evidence by `audit`.
- `events[].type`: `place` | `promote` | `demote` | `review-pass` | `review-fail`.
- `events[].evidence`: indices into that subskill's `evidence` list.
- `events[].evidence_cutoff` (on `place`/`promote`/`demote`): length of the
  subskill's `evidence` list right after the event. Evidence with index
  `< evidence_cutoff` of the latest such event cannot be used for the next step.
- `evidence[].echo`: `true` when the quote also occurs in a tutor turn that came
  before the learner turn it was found in (the learner repeated the tutor).
  Echoed evidence is stored but never counts for the gate.

## Transcript readers (learner turns only)

A quote is valid only if it occurs in a **learner** turn of the session's
transcript. Tutor turns never count.

| kind | learner turns are |
|---|---|
| `claude-jsonl` | lines with `"type": "user"`; text from `message.content` when it is a string, else every block with `"type": "text"`. A line that contains any `tool_result` block is not a learner turn at all (its text blocks are harness context). Strip `<system-reminder>...</system-reminder>` spans. |
| `codex-jsonl` | lines with `"type": "event_msg"` and `payload.type == "user_message"` → `payload.message`. If none exist, fall back to `"type": "response_item"`, `payload.role == "user"`, blocks `input_text`, skipping texts that start with `<environment_context>` or `# AGENTS.md`. |
| `plain` | lines starting with `L:` start a learner turn, `T:` a tutor turn; continuation lines belong to the current turn. |

Tutor turns (used only for the echo rule): claude `"type": "assistant"` text
blocks; codex `event_msg` with `payload.type == "agent_message"` →
`payload.message`, fallback `response_item` with `payload.role == "assistant"`
blocks `output_text`; plain `T:` turns. Each tutor turn is ordered relative to
learner turns by its position in the file.

Kind is auto-detected (unparseable lines are skipped): `.jsonl` whose first parseable line has `sessionId` or
`"type": "user"|"assistant"` → claude; with `"payload"` → codex; anything else →
plain.

Turn numbers are the 1-based index among learner turns only.

Matching: normalize both sides with Unicode NFC and collapse every whitespace
run to one space, strip ends. Then exact, case-sensitive substring. A quote must
be at least 8 characters after normalization (shorter quotes like "yes" are not
evidence). No fuzzy matching.

## Promotion gate

`promote <topic> <subskill> --to N` succeeds only if all hold, else exit 2 and
print every failing condition:

1. `status == "verified"` and `N == level + 1` (one step at a time).
2. There are at least two evidence entries that are `result == "correct"`,
   `hinted == false`, not `echo`, quote re-verified in its session transcript **now**, and
   recorded **at or after** the last `promote`/`place`/`demote` event for this
   subskill (old evidence cannot be reused for the next step).
3. Those two are at **different times**: different `session`, or the same
   session with learner-turn gap `>= 6`.
4. For `N >= 4`: the two must come from different sessions (independent
   recall across time, not within one sitting).

"Re-verified now" covers everything derived from the transcript: the quote must
still be in a learner turn, its turn number and its echo status are recomputed
from the current file, and conditions 3-4 use the recomputed turn numbers.
Stored `turn` and `echo` are a record, not the authority (a stored `echo: true`
still excludes the entry). Target levels outside 1..5 are refused.

On success, append a `promote` event listing the evidence indices used.

`place <topic> <subskill> --level N --quote Q --turn T` is the diagnostic
placement: allowed only when `status == "unverified"`, `N <= 2`, and the quote
verifies. Sets `status = verified`. Placement above 2 is refused (exit 2): the
learner must climb through the gate.

Demotion is never gated: `record` with `result == "wrong"` on a due review
(`review-fail`) lowers `level` by 1 (floor 0) and appends a `demote` event.

## Review schedule

Intervals in days by consecutive review successes: `[1, 3, 7, 14, 30, 60]`.
`record --result correct` without `--hinted` sets `last_success = today`,
advances to the next interval, `next_review = today + interval`.
`correct` with `--hinted` stores the evidence and leaves the schedule alone.
`partial` keeps the interval and sets `next_review = today + 1`.
`wrong` resets to interval index 0 (`next_review = today + 1`).
`interval_days` stores the current interval value.

`today` is the local date, overridable by `--today YYYY-MM-DD` or
`$MASTERY_LEDGER_TODAY` (needed by tests and the bench).

## Commands

All commands print human text by default and JSON with `--json`. The global
options `--dir`, `--today`, `--json` are accepted before or after the
subcommand. When `next_review <= today` at the time of `record`, the record
also appends a `review-pass` (correct, unhinted) or `review-fail` (wrong) event.
Exit codes: `0` ok, `2` rule refused (gate failed, quote not found), `1` usage
or I/O error.

| command | effect |
|---|---|
| `init <topic> --title T --subskills "a:Title A,b:Title B" [--target 4]` | create ledger; refuse if exists |
| `session <topic> --transcript PATH` | register a new session (`s<n+1>`), print due list |
| `find-transcript [--agent claude|codex]` | print newest transcript path for the current cwd (claude: `~/.claude/projects/<cwd with / and . replaced by ->/*.jsonl`; codex: newest `~/.codex/sessions/**/rollout-*.jsonl`) |
| `verify-quote --transcript PATH --quote Q` | exit 0 and print turn number, or exit 2 |
| `record <topic> <sub> --quote Q --result R [--hinted] [--item ID]` | verify quote in current session transcript (exit 2 if absent), append evidence with detected turn, update schedule |
| `misconception <topic> <sub> --hypothesis H --quote Q` | verify quote, append open misconception |
| `resolve <topic> <sub> --index I` | mark misconception resolved |
| `tutor-correction <topic> --claim C --correction X --check K` | append to `tutor_corrections`; never touches subskills |
| `variant <topic> <sub> --text Q` | set `next_variant` |
| `place <topic> <sub> --level N --quote Q` | diagnostic placement (see gate) |
| `promote <topic> <sub> --to N` | gated promotion |
| `due [<topic>]` | subskills with `next_review <= today`, oldest first; all topics if omitted |
| `show <topic>` | ASCII map: header `Topic: <title>   overall: [bar10] NN%` (mean of verified levels / 5 over all subskills, unverified count as 0), then one row per subskill, name column padded to the longest id, `[#####]` 5-wide bar using `#` and `.`, `N/5`; unverified rows show `[  ?  ] unverified` |
| `audit <topic>` | M2 report (below) |
| `export <topic> --format checklist|anki [--out FILE]` | review checklist (Markdown) or Anki CSV |

`record` uses the latest session of the topic; `--session ID` overrides.

## audit (M2)

For every `promote` event, re-run gate conditions 2-4 against the current
transcripts using only the evidence indices stored in the event. A promotion is
**unsupported** if it fails. Output:

```json
{"topic": "...", "promotions": 3, "unsupported": 0, "unverified": 0, "rate": 0.0,
 "measurable": true, "weak_transcripts": 0, "echo_excluded": 1,
 "missing_transcripts": []}
```

- A promotion whose evidence points at a transcript that no longer exists is
  **unverified**: audit prints a warning to stderr, lists the path in
  `missing_transcripts`, and counts it neither as supported nor as unsupported.
  Exit code stays 0.
- `rate = unsupported / (promotions - unverified)`. When that denominator is 0
  (no promotions, or none could be rechecked) → `"rate": null,
  "measurable": false` ("not measurable", not zero).
- `echo_excluded` counts evidence entries excluded as echo, either stored
  `echo: true` or re-derived from the current transcript.
- `weak_transcripts` counts sessions of kind `plain`.
- If the evidence that can still be read (or stored facts: `result`,
  `hinted`, `echo`, index before the cutoff) already fails the gate, the
  promotion counts as **unsupported** even though a transcript is missing.
- `promote` with a missing transcript exits 2 and names the file
  (`transcript not found, evidence unverifiable: <path>`). Only evidence after
  the last level change counts; a lost transcript of older evidence does not
  block.
- Commands that read a quote from a transcript (`session`, `record`,
  `verify-quote`, `place`, `misconception`) exit 1 with the missing path and
  write nothing: a quote cannot be checked against a file that is not there.

## export

- `checklist`: Markdown, one `- [ ]` line per subskill due within 7 days, with
  `next_variant` (or title) and open misconceptions as sub-bullets.
- `anki`: CSV with Anki header lines `#separator:Comma`, `#html:false`,
  `#columns:Front,Back,Tags`, `#tags column:3`, then one row per subskill that
  has a `next_variant`: Front = next_variant, Back = title + open misconception
  hypotheses joined by ` / `, Tags = `mastery-ledger <topic> <subskill>`.
  Standard `csv` module quoting.
