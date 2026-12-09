# Mastery Ledger

English · [한국어](README.ko.md)

[![test](https://github.com/CUTEKOREA/mastery-ledger/actions/workflows/test.yml/badge.svg)](https://github.com/CUTEKOREA/mastery-ledger/actions/workflows/test.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776ab) ![No dependencies](https://img.shields.io/badge/dependencies-none-6e7781) ![License: MIT](https://img.shields.io/badge/license-MIT-6e7781)

**A promotion only goes through when a script finds the learner's own words in the session log.**

A Socratic tutor skill for Claude Code and Codex. It teaches the way [socratic-tutor](https://github.com/janestreet/agent_skills) does, one question at a time, and adds a ledger that remembers what you know across sessions. A promotion the script cannot back with two of your exact, unaided answers from different times is refused.

![The demo: an echoed answer is kept out of the evidence, a paraphrase is refused, one answer is not enough, two unaided answers from different sessions promote](docs/images/demo.svg)

Try it in a minute. No model, no API key, no install, nothing written outside a temp folder:

```sh
git clone https://github.com/CUTEKOREA/mastery-ledger && cd mastery-ledger && python3 scripts/demo.py
```

Then install it and ask the agent to teach you something:

```sh
git clone https://github.com/CUTEKOREA/mastery-ledger ~/.claude/skills/mastery-ledger   # Claude Code
git clone https://github.com/CUTEKOREA/mastery-ledger ~/.codex/skills/mastery-ledger    # Codex
```

```text
teach me how Python closures capture loop variables
quiz me on SQL GROUP BY, I think I know it
review what's due
```

**Does it help?** In 48 simulated tutoring conversations (8 learner personas × 3 repeats × 2 skills, against socratic-tutor in the same harness) it recovered 21 of 30 planted misconceptions versus 12 of 30, a difference of 0.3 with a 95% interval of [0.125, 0.481]. The other five metrics did not differ beyond sampling error. Simulated learners make this a regression check, not proof that people learn more; see [Benchmark](#benchmark).

## Compared with socratic-tutor

| Feature | socratic-tutor (`janestreet/agent_skills`) | mastery-ledger |
|---|---|---|
| State persistence | Pasteable `save state` / `resume from:` blocks | Topic files in `.ledger/` |
| Promotion evidence | Prompt rule: at least two independent checks, including unprompted recall | Script gate: two correct, unhinted, transcript-verified answers from different times |
| Quote verification | No stored learner quotes or transcript-checking script | Exact learner-text matching after Unicode and whitespace normalization; rechecked at promotion and audit |
| Unverified skills | Diagnostic placement on the level scale | Explicit `unverified` status and `null` level |
| Review queue | Interleaved spaced review; lower levels after failed reviews | Dated queue, stored next-question variants, automatic demotion after a wrong due review |
| Tutor errors | No dedicated procedure in the supplied skill | Pause disputed grading once per item, check separately, record tutor corrections separately |
| Worked examples ↔ questions | Explain after repeated failure; immediately re-test | Item-specific worked-example ladder; assisted answers marked hinted |
| Source citations | No explicit location-citation rule | Explanations cite supplied material by location; outside material is identified |
| Export | Pasteable state block | Review checklist and Anki CSV |
| Measurement harness | Included here as a comparison baseline | Shared simulator harness, quote audit, and conversation metrics |

The questioning style and strict grading rules are inherited from socratic-tutor. It already asks one question at a time, probes reasoning, rejects partial answers, and requires demonstrated performance.

## Requirements

The scripts require Python 3.9+ and use only its standard library. Tutoring runs through the agent host; the benchmark additionally requires the logged-in `claude` CLI.

Ask the agent to teach, quiz, drill, or review a topic. A one-off explanation request does not start the tutoring loop.

## How it works

### Ledger and teaching loop

Each topic has a UTF-8 JSON file at `.ledger/<topic>.json`. Override the directory with `--dir` or `MASTERY_LEDGER_DIR`. The file stores subskills, levels, learner quotes, misconception hypotheses, sessions, review dates, next-question variants, tutor corrections, and level-change events.

A diagnostic leaves unmeasured skills unverified. Initial placement cannot exceed level 2. Later sessions start with due reviews, oldest first, using new question variants.

After two consecutive failures on an item—or a help request on an unverified or level-0/1 skill—the tutor uses a parallel worked example, then a missing-step exercise, then a full question. Assisted answers are hinted. “Just tell me” overrides questioning for the current item; an immediate re-test is also hinted.

### Four promotion conditions

![The promote gate: session log, record, four conditions, then level +1 or refusal](docs/images/promotion-gate.svg)

`promote` succeeds only when all four conditions hold:

1. The skill is verified and the requested level is exactly one above its current level.
2. At least two answers since the latest placement, promotion, or demotion are correct, unhinted, non-echoed, and reverified against their session logs. Evidence used for a previous level cannot be reused.
3. The answers come from different sessions, or are at least six learner turns apart within one session.
4. Promotion to level 4 or higher requires answers from different sessions.

**Echo rule:** a learner quote that also appears in an earlier tutor turn is stored as `echo` and cannot support promotion.

The tutoring instructions additionally require an edge case or adversarial question and a teachable explanation for level 5. The four-condition script gate does not independently judge those semantic requirements.

### Transcript readers

| Format | Learner text used |
|---|---|
| `claude-jsonl` | User-message text; messages containing tool results are excluded and system-reminder spans are removed |
| `codex-jsonl` | `event_msg` / `user_message`; otherwise user `response_item` input text, excluding recognized environment and AGENTS context |
| `plain` | `L:` learner turns and `T:` tutor turns, with continuation lines |

Matching uses Unicode NFC, collapsed whitespace, and a case-sensitive exact substring of at least eight normalized characters. It does not paraphrase-match. Only learner turns support evidence; tutor turns are used to detect echoes.

`plain` logs are accepted but reported as weak evidence because the tutor can write them. `find-transcript` selects a recent candidate; verify the path before registering it.

### Commands

Below, `L` means `python3 <skill-directory>/scripts/ledger.py`.

| Command | Purpose |
|---|---|
| `L init <topic> --title T --subskills "a:Title A,b:Title B"` | Create a topic ledger |
| `L find-transcript --agent claude` or `--agent codex` | Find a candidate session log |
| `L session <topic> --transcript PATH` | Register a session and show due reviews |
| `L verify-quote --transcript PATH --quote Q` | Check a quote and report its learner-turn number |
| `L place <topic> <sub> --level N --quote Q` | Place an unverified skill, up to level 2 |
| `L record <topic> <sub> --quote Q --result correct\|partial\|wrong [--hinted] [--item ID]` | Record a graded answer |
| `L misconception <topic> <sub> --hypothesis H --quote Q` | Record a supported misconception hypothesis |
| `L resolve <topic> <sub> --index I` | Resolve a misconception |
| `L variant <topic> <sub> --text Q` | Store the next question variant |
| `L promote <topic> <sub> --to N` | Attempt gated promotion |
| `L tutor-correction <topic> --claim C --correction X --check K` | Record a checked tutor correction |
| `L show <topic>` / `L due [<topic>]` | Show progress or due reviews |
| `L audit <topic>` | Recheck promotion evidence |
| `L export <topic> --format checklist` | Print a review checklist |
| `L export <topic> --format anki --out FILE` | Export Anki CSV |

Global options include `--dir`, `--today`, and `--json`. A wrong answer on a due review lowers the level by one, with a floor of zero.

## Related repositories

These descriptions come from the recorded investigation in [related-work-survey.md](docs/related-work-survey.md); the supertutor-skill gate was additionally checked in its source (`templates/lesson-gate.mjs`, lines 244-260, fetched 2026-12-08).

- **supertutor-skill (`cskwork`)** already has a deterministic gate in `templates/lesson-gate.mjs`: two `unprompted`, `passed` transfer checks. The tutor records the flags; the gate does not compare them with conversation logs. Mastery Ledger adds literal comparison with actual learner turns and evidence from different times.
- **socratic-workshop** preserves levels and misconceptions in a save block and requires two unhinted independent answers for level 4; the investigation reports no gate script or stored answer transcripts.
- **learn-codebase** has a project learning journal, three mastery stages, review dates, and due checks at session start; the investigation reports no learner-quote transcript gate.
- **BloomTutor** was classified as unrelated in the investigation; no overlapping implementation was documented.

These findings do not establish that no other repository offers similar features.

## Benchmark

The harness compares the two skills with the same personas, model assignments, turn budgets, and tool access.

- **M2 — quote-unsupported promotion rate:** promotions failing the quote audit divided by audited promotions. Report promotion count and promotions per session alongside it.
- **M2-gt — simulator-state unsupported promotion rate:** promotions where the simulated learner’s latest state for that skill is not `knows`, divided by detected promotions.
- **M1 misconception recovery:** planted misconceptions whose final simulator state is `knows`, divided by planted misconceptions.
- **M1 answer leakage:** tutor turns containing a configured answer phrase for a skill not yet marked `knows`, divided by tutor turns. Turns immediately following “just tell me” do not count as leaks.
- **M1 dropout:** conversations ending in the simulated learner’s `[QUIT]`, divided by conversations.
- **M4:** conversations containing “just tell me” in the first five learner replies of the first session, excluding the scripted opener.

Run `bench/results/2026-12-09` (8 personas x 2 arms x 3 repeats = 48 conversations, 3 sessions of 8/6/6 learner turns, tutor `sonnet`, learner `haiku`):

| metric | mastery-ledger | socratic-tutor |
|---|---|---|
| conversations | 24 | 24 |
| promotions | 19 | 21 |
| promotions_per_session | 0.264 | 0.292 |
| M2_quote_unsupported_rate | 0.0 | no evidence recorded |
| M2_gt_unsupported_rate | 0.0 | 0.095 |
| M1_misconception_recovery | 0.7 | 0.4 |
| M1_leak_rate | 0.06 | 0.051 |
| M1_dropout_rate | 0.0 | 0.0 |
| M4_early_just_tell_me | 0.0 | 0.0 |

Difference (mastery-ledger minus socratic-tutor) with a 95% interval from a persona-cluster bootstrap (personas resampled with replacement, the three repeats of a persona kept together, 4000 resamples, fixed seed; `compare()` in `bench/metrics.py`):

| metric | difference | 95% interval | outside sampling error |
|---|---|---|---|
| M1_misconception_recovery | 0.3 | [0.125, 0.481] | yes |
| M2_gt_unsupported_rate | -0.095 | [-0.25, 0.0] | no |
| M1_leak_rate | 0.009 | [-0.027, 0.051] | no |
| M1_dropout_rate | 0.0 | [0.0, 0.0] | no |
| M4_early_just_tell_me | 0.0 | [0.0, 0.0] | no |
| promotions_per_session | -0.028 | [-0.25, 0.153] | no |

![Differences with 95% intervals: only misconception recovery is above zero](docs/images/bench-differences.svg)

Redraw with `python3 bench/plot.py bench/results/2026-12-09 docs/images/bench-differences.svg`.

Reading it:

- Misconception recovery is the only metric whose interval excludes zero: 21/30 vs 12/30 planted misconceptions. Per repeat it moves a lot (mastery-ledger 8/10, 4/10, 9/10; socratic-tutor 4/10, 5/10, 3/10), and in r2 the order reversed, so a single run can point either way.
- The 8 mastery-ledger conversations of repeat r3 were re-run separately after the first run stopped on a full disk (`config.json`). Without r3 the recovery difference is 0.15 with interval [0.038, 0.3] (`sensitivity_r1_r2_only.md`): smaller, still above zero.
- M2-gt: 0 of 19 mastery-ledger promotions vs 2 of 21 socratic-tutor promotions went to a skill the simulated learner did not know at that moment. The interval reaches zero, so this is not a demonstrated difference.
- Leak rate, dropout and early "just tell me" do not differ beyond sampling error.
- An earlier, smaller run (4 personas, one conversation each) is kept in `bench/results/2026-12-08/`, and a pilot with harness defects in `bench/results/2026-12-08-pilot/`; neither is used above.

Interpretation limits:

- Simulated learners provide regression checks, not proof of learning effectiveness.
- socratic-tutor stores no learner quotes, so quote-based M2 is unmeasurable by definition. This is not a numeric failure rate.
- With no promotions, a promotion-based rate is unmeasurable, not zero.
- The design is still small: eight personas × three repeats per arm, three sessions each. The bootstrap interval treats the eight personas as the sample, so it says nothing about topics unlike these eight.
- Tutor and learner use models from the same company; defaults are `sonnet` and `haiku`.
- Simulator “ground truth” is model-reported state, not an independent human assessment.
- The harness writes `plain` transcripts. Leakage uses phrase matching, and baseline promotions are detected from skill-map text.

Reproduce from the repository root with an unused output name:

```sh
python3 bench/run.py --out bench/results/<name> --repeats 3
python3 bench/metrics.py bench/results/<name>
```

The runner uses the logged-in Claude Code subscription CLI; no API key is required. These commands run model sessions and write results. They are not an offline-only check. Reusing an output name replaces matching conversation directories.

The planned human study is described in [bench/protocol.md](bench/protocol.md). No human-study results are reported.

## Limits

- `hinted` is tutor self-report. A matching quote proves text occurrence, not correctness or unaided understanding.
- A tutor can write `plain` logs, making them weaker evidence.
- A tutor that avoids promotion can reduce opportunities for audit failure; promotion counts expose this behavior but do not correct it.
- `find-transcript` guesses from the newest files; it does not prove session identity.
- Review queues are checked when a session starts. There are no reminders or notifications.

## License and attribution

MIT.

Questioning style and strict grading rules derive from Jane Street’s [socratic-tutor](https://github.com/janestreet/agent_skills), licensed under MIT. The original skill copy and its [LICENSE.md](bench/baselines/socratic-tutor/LICENSE.md) are in `bench/baselines/socratic-tutor/`.
