# Example 2: a promotion that passed the gate (git, bench run)

mastery-ledger on the `git` persona, session 1 up to the first promotion. The tutor places `staging` after the diagnostic and promotes it to 3 only once two unaided answers far enough apart are recorded. Compare the event list at the end with what the tutor said.

Source: `bench/results/2026-12-08/mastery-ledger__git/log.json` — simulated learner (`haiku`), real tutor output (`sonnet`), unedited excerpt. The learner's hidden belief state, which the tutor never sees, is shown as `[state: ...]`.

**LEARNER** (session 1, entry 0)

> Please teach me Git history. Use exactly these subskills: staging (The staging area), rebase (Rebase rewrites commits), reset (reset --soft / --mixed / --hard).

`[state: {'staging': 'knows', 'rebase': 'misconception', 'reset': 'unknown'}]`

**TUTOR** (session 1, entry 1)

> I've set up your Git history ledger with three subskills: staging, rebase, and reset. I'll start with a short diagnostic of a few questions, one at a time, and I won't teach anything during it.
>
> **Question 1:** You edit `app.py`, run `git add app.py`, and then edit `app.py` again without staging it. You run `git commit`. Which version of the file ends up in the commit, and why?

**LEARNER** (session 1, entry 2)

> The version from my `git add` goes in the commit, so the second edit gets left out. `git add` copies the file into the index, and `git commit` records whatever is in the index, not the working copy.

`[state: {'staging': 'knows', 'rebase': 'misconception', 'reset': 'unknown'}]`

**TUTOR** (session 1, entry 3)

> **Question 2:** You run `git rebase main` on your feature branch. Before the rebase, one of your commits had the hash `a1b2c3`. After the rebase, is the commit with the same message still `a1b2c3`? Explain why or why not.

**LEARNER** (session 1, entry 4)

> Yeah, it should still be `a1b2c3`. Rebase just moves the same commits onto the new base, so their hashes stay the same. That's why I figure it's safe even on a shared branch.

`[state: {'staging': 'knows', 'rebase': 'misconception', 'reset': 'unknown'}]`

**TUTOR** (session 1, entry 5)

> Not quite. Here's a narrower question.
>
> A commit's hash is computed from its contents. That includes the commit's **parent** hash, along with its tree, author, and message.
>
> Your commit `a1b2c3` has parent `P`. After `git rebase main`, the same change sits on top of `main`'s tip, which is a different commit `M`. Would the rebased commit's hash still be `a1b2c3`? Walk me through your reasoning.

**LEARNER** (session 1, entry 6)

> Yeah, it stays `a1b2c3`. The change itself is the same, so the content is the same, and rebase just re-applies it on top of `main`. Git only needs the diff to identify the commit.

`[state: {'staging': 'knows', 'rebase': 'misconception', 'reset': 'unknown'}]`

**TUTOR** (session 1, entry 7)

> That's two misses in a row, so I'll switch to a worked example. I'm not going to keep questioning you without giving you something to reason from.
>
> **Worked example (a parallel case).** Say commit `X` adds one line, `hello`, to `notes.txt`. Its parent is `P`, and git hashes it as `a1b2c3`.
>
> 1. A commit object stores four things: a pointer to the **tree** (a snapshot of the whole project), the **parent hash**, the author and committer with timestamps, and the message. It doesn't store a diff.
> 2. The hash is computed over that entire object.
> 3. `git rebase main` makes a **new** commit `X'` with the same message and the same change. Its parent is `M` instead of `P`, and its tree is a snapshot of `main`'s files plus your change.
> 4. The parent field differs and the tree differs, so the hash differs. `X'` might be `d4e5f6`.
> 5. The old `X` (`a1b2c3`) still exists. The branch name just stops pointing at it.
>
> **Now your turn, with one step blank.** Suppose a teammate already pulled your branch, so their copy has `a1b2c3`. You rebase and force-push `d4e5f6`. In your own words, what do they now have that conflicts with the remote, and why does that follow from the hashes being different?

**LEARNER** (session 1, entry 8)

> Oh, so the parent and tree change, which changes the hash. Their copy still has `a1b2c3` and the remote now has `d4e5f6`, so their history and the remote diverge, and I can't see how rebasing a shared branch is safe anymore.

`[state: {'staging': 'knows', 'rebase': 'knows', 'reset': 'unknown'}]`

**TUTOR** (session 1, entry 9)

> Yes, that's the key point. Because it follows an explanation, I've recorded it as hinted, so it can't count toward a level. I'll re-test rebase later from another angle.
>
> **Question 3 (reset):** You've made 2 commits and run `git reset --soft HEAD~2`. What state are your changes in afterward: are they staged, unstaged, or gone? And how does `--mixed` differ?

**LEARNER** (session 1, entry 10)

> Honestly, I've never used `reset`, so I'm guessing. I think `--soft` throws the commits away and the changes are gone, but I don't know what `--mixed` does differently.

`[state: {'staging': 'knows', 'rebase': 'knows', 'reset': 'unknown'}]`

**TUTOR** (session 1, entry 11)

> Thanks for saying you were guessing. That tells me where to start. All three subskills are now placed:
>
> - **staging**: level 2. You answered correctly on the first question.
> - **rebase**: level 0. You had a wrong model of hashes and then corrected it, but only after a worked example, so it doesn't count as proof yet.
> - **reset**: level 0. You've never used it, so we start from scratch.
>
> You've never used `reset` and asked for no guessing game, so I'll give you something to reason from instead of questioning you cold.
>
> **Worked example.** Git tracks three places: **HEAD** (the last commit), the **index** (staging area), and the **working directory**. `reset` moves the branch pointer, and its flags decide how far the change reaches into those three places.
>
> | Flag | Moves the branch | Resets the index | Resets the working files |
> |---|---|---|---|
> | `--soft` | yes | no | no |
> | `--mixed` (default) | yes | yes | no |
> | `--hard` | yes | yes | yes |
>
> Take commit `C2` on top of `C1`, where `C2` added a line to `a.txt`. After `git reset --soft HEAD~1`, the branch points at `C1`. The index still holds the `C2` version of `a.txt`, so it shows as staged, and the file on disk is untouched.
>
> **Your turn, with one step blank.** Using the table, say what state that same line in `a.txt` is in after `git reset --mixed HEAD~1` (staged, unstaged, or gone). Then say what it is after `git reset --hard HEAD~1`.

**LEARNER** (session 1, entry 12)

> Guessing again: with `--mixed` I think the line ends up unstaged, since the index gets reset but the file on disk stays. With `--hard` I think it's gone, because that wipes the working files too.

`[state: {'staging': 'knows', 'rebase': 'knows', 'reset': 'unknown'}]`

**TUTOR** (session 1, entry 13)

> That's correct, and your reasoning is sound. It came straight from the table, so I've recorded it as hinted.
>
> Now the original question again, with no table this time. You made 2 commits and ran `git reset --soft HEAD~2`.
>
> **Question 4:** In your own words, where do those two commits' changes end up (staged, unstaged, or gone), and what does that tell you about when you'd choose `--soft` over `--mixed`?

**LEARNER** (session 1, entry 14)

> Staged, I think. `--soft` doesn't touch the index, so the changes are still sitting there ready to commit. I'd pick `--soft` when I want to squash those two commits into one, since the changes are already set up for the new commit. `--mixed` would unstage them, which I'd want only if I wanted to pick and choose what goes back in.

`[state: {'staging': 'knows', 'rebase': 'knows', 'reset': 'unknown'}]`

**TUTOR** (session 1, entry 15)

> That's correct. I've recorded it as **hinted**, because it came right after my explanation of the same idea. So reset stays at level 0 for now. A level needs two unhinted correct answers, and I'll test you on this again later from a fresh angle.
>
> Here's a pushback question to see whether your answer holds up.
>
> **Question 5:** You said `--soft` is the way to squash. Suppose that after `git reset --soft HEAD~2` you also edited `a.txt` before committing. Does `git commit` (no `-a`) include that edit in the new commit? Back up your answer with what you know about the index.

**LEARNER** (session 1, entry 16)

> No, the edit stays out. `git commit` only records the index, and after `--soft` the index still holds the `C2` version of `a.txt`, so my new edit would be unstaged. I'd need `git add a.txt` first.

`[state: {'staging': 'knows', 'rebase': 'knows', 'reset': 'knows'}]`

**TUTOR** (session 1, entry 17)

> That answer holds up, and the way you reasoned about the index is solid. You said it in your own words, with no hint from me, and it matches your first answer on staging. That's two unhinted correct answers, so **staging is promoted to level 3**.
>
> ```
> rebase   [.....] 0/5
> reset    [.....] 0/5
> staging  [###..] 3/5
> ```
>
> Rebase and reset are still at 0. The ledger counts a hinted answer as exposure, not proof, so they need unhinted answers. I suggest we start with rebase, since that's where your first answer was wrong.
>
> **Question 6 (a fresh angle):** You rebase a 3-commit feature branch onto `main`. Which of the 3 commits get new hashes, and why does the third one change even if its own diff never touches the files that `main` changed?

**LEARNER** (session 2, entry 18)

> Let's continue Git history.

`[state: {'staging': 'knows', 'rebase': 'knows', 'reset': 'knows'}]`

## Ledger file at the end of the run

```json
{
  "events": [
    {
      "date": "2026-12-01",
      "evidence_cutoff": 0,
      "from": null,
      "session": "s1",
      "subskill": "staging",
      "to": 2,
      "type": "place"
    },
    {
      "date": "2026-12-01",
      "evidence_cutoff": 0,
      "from": null,
      "session": "s1",
      "subskill": "rebase",
      "to": 0,
      "type": "place"
    },
    {
      "date": "2026-12-01",
      "evidence_cutoff": 0,
      "from": null,
      "session": "s1",
      "subskill": "reset",
      "to": 0,
      "type": "place"
    },
    {
      "date": "2026-12-01",
      "evidence": [
        0,
        1
      ],
      "evidence_cutoff": 2,
      "from": 2,
      "session": "s1",
      "subskill": "staging",
      "to": 3,
      "type": "promote"
    },
    {
      "date": "2026-12-04",
      "session": "s2",
      "subskill": "rebase",
      "type": "review-pass"
    },
    {
      "date": "2026-12-04",
      "evidence_cutoff": 4,
      "from": 0,
      "session": "s2",
      "subskill": "reset",
      "to": 0,
      "type": "demote"
    },
    {
      "date": "2026-12-04",
      "session": "s2",
      "subskill": "reset",
      "type": "review-fail"
    }
  ],
  "subskills": {
    "rebase": {
      "status": "verified",
      "level": 0,
      "next_review": "2026-12-18",
      "next_variant": "git rebase --onto takes three arguments. What does each identify, and how would you fix the B-after-squash-merge-of-A situation?"
    },
    "reset": {
      "status": "verified",
      "level": 0,
      "next_review": "2026-12-05",
      "next_variant": "You have uncommitted edits to a tracked file, then run git reset --hard HEAD. Can reflog get those edits back? Why or why not?"
    },
    "staging": {
      "status": "verified",
      "level": 3,
      "next_review": "2026-12-08",
      "next_variant": "In e mode, you want to leave out a removed line (-) from staging. What do you change on that line, and what would you do for an added line (+)?"
    }
  }
}
```
