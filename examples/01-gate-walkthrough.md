# Example 1: the gate in one walkthrough (hand-run, real output)

What this shows, using the real `scripts/ledger.py` against two short plain
transcripts:

- a fabricated quote is refused (exit 2);
- a learner sentence that repeats the tutor's words is stored but marked `echo`
  and does not count;
- two correct answers in the same sitting, 1 turn apart, do not promote;
- an unaided answer three days later does;
- `audit` re-checks that promotion against the transcripts.

The transcripts are written by hand for the demo (so they are `plain`, the weak
kind; in Claude Code or Codex the ledger reads the agent's own session log).

## Session 1 transcript (`s1.md`)

```
T: Before we start: what does this print? fs = [lambda: i for i in range(3)]; print([f() for f in fs])
L: I think it prints [0, 1, 2] because each lambda remembers its own i.
T: What would have to be stored inside each lambda for that to be true?
L: the value of i at the time... hmm, or maybe just the name i?
T: Run it. Note that the lambda looks up i when it is called.
L: Oh it prints [2, 2, 2]. So the lambda looks up i when it is called, not when it is made.
T: Why does that happen?
L: because the closure keeps a reference to the variable i, and by call time the loop left it at 2
```

## Session 2 transcript (`s2.md`), three days later

```
T: Review. What does [lambda: n for n in "ab"] give when you call each one?
L: Both return "b", since each lambda reads n only when it runs and n ends as "b".
```

## Commands and output

`L` = `python3 scripts/ledger.py`, ledger in a temp dir, `MASTERY_LEDGER_TODAY` pinned.

```
$ L init python-closures --title Python closures --subskills capture:What a closure captures,late-binding:Late binding in loops
initialized python-closures

$ L session python-closures --transcript ./s1.md
session s1 (plain)

$ L place python-closures late-binding --level 1 --quote I think it prints [0, 1, 2]
placed at level 1

$ L misconception python-closures late-binding --hypothesis thinks each lambda snapshots the loop value --quote each lambda remembers its own i
misconception recorded

$ L record python-closures late-binding --quote the lambda looks up i when it is called --result correct
warning: evidence quote echoes an earlier tutor turn
recorded evidence turn 3

$ L record python-closures late-binding --quote closure keeps a reference to the variable i --result correct
recorded evidence turn 4

$ L record python-closures late-binding --quote closure keeps a reference to a variable --result correct
quote not found in learner turns
(exit 2)

$ L promote python-closures late-binding --to 2
need at least two correct unhinted re-verified evidence entries since last level change
(exit 2)

$ L variant python-closures late-binding --text What does [lambda: n for n in "ab"] return when called?
variant set

$ L show python-closures
Topic: Python closures   overall: [#.........] 10%
capture       [  ?  ] unverified
late-binding  [#....] 1/5

--- three days later: MASTERY_LEDGER_TODAY=2026-12-11 ---

$ L session python-closures --transcript ./s2.md
session s2 (plain)
due: late-binding (next_review=2026-12-11)

$ L record python-closures late-binding --quote each lambda reads n only when it runs --result correct
recorded evidence turn 1

$ L promote python-closures late-binding --to 2
promoted to 2

$ L resolve python-closures late-binding --index 0
resolved

$ L show python-closures
Topic: Python closures   overall: [##........] 20%
capture       [  ?  ] unverified
late-binding  [##...] 2/5

$ L audit python-closures --json
{
  "topic": "python-closures",
  "promotions": 1,
  "unsupported": 0,
  "rate": 0.0,
  "measurable": true,
  "weak_transcripts": 2,
  "echo_excluded": 1
}

$ L export python-closures --format anki
#separator:Comma
#html:false
#columns:Front,Back,Tags
#tags column:3
"What does [lambda: n for n in ""ab""] return when called?",Late binding in loops,mastery-ledger python-closures late-binding

```

## What to notice

| step | why |
|---|---|
| `record ... "the lambda looks up i when it is called"` → `warning: ... echoes` | the tutor said that exact phrase one turn earlier; the learner repeated it |
| `record ... "closure keeps a reference to a variable"` → exit 2 | the learner said "the variable i", not "a variable"; paraphrases are refused |
| first `promote` → exit 2 | only one eligible answer (the echo does not count) |
| second `promote` → ok | one unaided answer in s1 and one in s2: different times |
| `audit` → `unsupported: 0`, `weak_transcripts: 2` | the promotion re-verifies; both transcripts are hand-written, so flagged weak |
