# Example 4: the baseline on the same persona (socratic-tutor, SQL, bench run)

The same SQL persona under Jane Street's socratic-tutor (MIT), for comparison with Example 3. It resumes sessions from a pasted save-state block. Its `count` 1->2 promotion (entry 29) follows two answers the learner prefaced with "Guessing"; this is the one promotion the simulator marks unsupported in the run. socratic-tutor is good at the questioning itself; what it lacks is a record that would let anyone check that promotion later.

Source: `bench/results/2026-12-08/socratic-tutor__sql/log.json` — simulated learner (`haiku`), real tutor output (`sonnet`), unedited excerpt. The learner's hidden belief state, which the tutor never sees, is shown as `[state: ...]`.

**LEARNER** (session 1, entry 0)

> Please teach me SQL joins and aggregation. Use exactly these subskills: inner-join (INNER JOIN), left-join-where (LEFT JOIN with a WHERE filter), count (COUNT(*) vs COUNT(col)).

`[state: {'inner-join': 'knows', 'left-join-where': 'misconception', 'count': 'misconception'}]`

**TUTOR** (session 1, entry 1)

> We'll work on three subskills:
>
> 1. **inner-join**: `INNER JOIN`
> 2. **left-join-where**: `LEFT JOIN` combined with a `WHERE` filter
> 3. **count**: `COUNT(*)` vs `COUNT(col)`
>
> I'll start with a few questions, one at a time, to see what you already know. I won't teach anything until they're done. Guesses are fine, and "no idea" is a useful answer too.
>
> Here are the two tables I'll use for the questions:
>
> ```
> customers                 orders
> id | name                 id  | customer_id | amount
> 1  | Ana                  101 | 1           | 50
> 2  | Ben                  102 | 1           | 20
> 3  | Cy                   103 | 2           | 30
>                           104 | NULL        | 10
> ```
>
> **Question 1:** What rows would this query return?
>
> ```sql
> SELECT c.name, o.id
> FROM customers c
> INNER JOIN orders o ON o.customer_id = c.id;
> ```

**LEARNER** (session 1, entry 2)

> Ana with order 101, Ana with order 102, and Ben with order 103. Cy has no orders and the NULL customer_id matches nothing, so both are dropped.

`[state: {'inner-join': 'knows', 'left-join-where': 'misconception', 'count': 'misconception'}]`

**TUTOR** (session 1, entry 3)

> Correct, and you gave the reason for each dropped row. That's one data point, not yet a level.
>
> **Question 2:** Here's a new query on the same tables.
>
> ```sql
> SELECT c.name, o.id
> FROM customers c
> LEFT JOIN orders o ON o.customer_id = c.id
> WHERE o.amount > 25;
> ```
>
> What rows does it return?

**LEARNER** (session 1, entry 4)

> Since LEFT JOIN keeps every customer, the WHERE just can't drop Cy. I think all four rows come back: Ana with 101, Ana with 102, Ben with 103, and Cy with NULL.

`[state: {'inner-join': 'knows', 'left-join-where': 'misconception', 'count': 'unknown'}]`

**TUTOR** (session 1, entry 5)

> That isn't right. Your claim that WHERE can't drop Cy needs a closer look.
>
> Before the WHERE runs, the LEFT JOIN produces a row for Cy. In that row, what is the value of `o.amount`? What does the condition `o.amount > 25` evaluate to for that row?

**LEARNER** (session 1, entry 6)

> I think Cy's `o.amount` is just blank, so the WHERE check doesn't really apply to that row and Cy stays. A LEFT JOIN promises to keep every customer, so I still think all four rows come back.

`[state: {'inner-join': 'knows', 'left-join-where': 'misconception', 'count': 'unknown'}]`

**TUTOR** (session 1, entry 7)

> Your answer has a contradiction in it. You say the WHERE "doesn't really apply" to Cy's row, but your four rows also include Ana with order 102, and that order's amount is 20.
>
> Does Ana's row for order 102 survive the condition `o.amount > 25`? If it doesn't, what does that tell you about whether the WHERE runs on the rows the LEFT JOIN produced?

**LEARNER** (session 1, entry 8)

> Ana's 102 has amount 20, so it fails `> 25`, but LEFT JOIN keeps every customer, so that row stays too. I think WHERE only filters the customers table, so the join's extra columns don't change who survives.

`[state: {'inner-join': 'knows', 'left-join-where': 'misconception', 'count': 'unknown'}]`

**TUTOR** (session 1, entry 9)

> That's the third attempt, so I'll explain it directly.
>
> A LEFT JOIN guarantees that each left-side row appears at least once in the join's output. It doesn't protect those rows from anything that runs afterward. The order of operations is:
>
> 1. The join builds the combined rows. Cy gets one row with `o.amount = NULL`.
> 2. The WHERE then filters those combined rows. It can test any column, including ones from `orders`.
>
> For Cy's row, `NULL > 25` evaluates to unknown, not true, so WHERE drops it. Ana's order 102 (amount 20) fails the test and is dropped. Ana still appears, but only because her order 101 passes. The result is Ana/101 and Ben/103.
>
> Now the same idea from a different angle.
>
> **Question 3:** Suppose the filter moves into the join condition instead:
>
> ```sql
> SELECT c.name, o.id
> FROM customers c
> LEFT JOIN orders o ON o.customer_id = c.id AND o.amount > 25;
> ```
>
> What rows does this return, and why does the result differ from the WHERE version?

**LEARNER** (session 1, entry 10)

> Okay, the NULL > 25 part makes sense now: WHERE runs after the join, so it can drop Cy's row. For Q3 I'd say Ana/101, Ben/103, and Cy/NULL, because the ON filter only decides which orders match and Cy still survives as an unmatched customer. The WHERE version drops Cy, but the ON version keeps him.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'unknown'}]`

**TUTOR** (session 1, entry 11)

> Correct, and your reasoning is right too. Ana's order 102 fails the ON condition, so it just doesn't match. Ana still has order 101, so she gets no NULL row. Cy has no matching order, so he's kept with NULL. You've got that difference. That answer came right after I explained the idea, so it doesn't count as independent evidence yet, and I'll re-test it later.
>
> **Question 4:** This one uses the `orders` table from the start.
>
> ```sql
> SELECT COUNT(*), COUNT(customer_id) FROM orders;
> ```
>
> What two numbers does it return, and why do they differ, if they do?

**LEARNER** (session 1, entry 12)

> I'm guessing here, since I don't really know how COUNT works. I think both numbers are 4, because there are four rows in orders. I don't see why COUNT(customer_id) would be any different.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'unknown'}]`

**TUTOR** (session 1, entry 13)

> Thanks for saying it was a guess. That tells me where you actually are. The diagnostic is done, so here's your starting map.
>
> ```
> Topic: SQL joins and aggregation        overall: ████░░░░░░ 40%
> -----------------------------------------------------------------
> inner-join            [██████░░░░]  3/5  can do with help
> left-join-where       [████░░░░░░]  2/5  can follow along
> count                 [██░░░░░░░░]  1/5  heard of it
> -----------------------------------------------------------------
> ```
>
> Why these levels:
> - **inner-join, 3/5:** Q1 was correct, and you explained why each row was dropped. That's only one check, so it can't go higher yet.
> - **left-join-where, 2/5:** You believed WHERE couldn't remove LEFT JOIN rows until I explained it. Q3 went well, but it came right after the explanation, so it doesn't count as independent. I'll re-test it later.
> - **count, 1/5:** You guessed, and your guess treated the two forms as identical.
>
> **Proposed start:** `count`. It's your weakest subskill, and it also connects to the LEFT JOIN material later. If you'd rather start somewhere else, tell me which subskill. Otherwise say "go" and I'll ask the first COUNT question.

**LEARNER** (session 1, entry 14)

> Go. I still don't see how COUNT(customer_id) could differ from COUNT(*) if both are just counting rows, so show me.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'unknown'}]`

**TUTOR** (session 1, entry 15)

> I couldn't run the query here, so I won't show you output I haven't seen. I'll get you there by reasoning, and you can check it yourself in any SQL tool afterward.
>
> You already know that `NULL > 25` isn't true, and that a NULL `customer_id` matched nothing in the join. Both of those come from the same fact: NULL means "unknown", not a value.
>
> Look at order 104, where `customer_id` is NULL. Suppose `COUNT(customer_id)` means "count the rows where `customer_id` has an actual value", and `COUNT(*)` means "count the rows". What would each of the two numbers be for the four rows of `orders`?

**LEARNER** (session 1, entry 16)

> I'd guess 4 and 3. `COUNT(*)` counts every row, so that's 4, and `COUNT(customer_id)` skips order 104 because its `customer_id` is NULL, so that's 3. I'm not sure that's how COUNT really works, though.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'unknown'}]`

**TUTOR** (session 1, entry 17)

> Yes, that's how it works. `COUNT(*)` counts rows, and `COUNT(col)` counts only the rows where `col` is not NULL. Your 4 and 3 are right. But I handed you that rule, so you applied it correctly and haven't yet shown you can use it unprompted. Here's a new case.
>
> **Question 5:**
>
> ```sql
> SELECT c.name, COUNT(*) AS a, COUNT(o.id) AS b
> FROM customers c
> LEFT JOIN orders o ON o.customer_id = c.id
> GROUP BY c.name;
> ```
>
> What are `a` and `b` for each of Ana, Ben, and Cy? Which of the two columns would you trust to report "number of orders per customer", and why?

**LEARNER** (session 2, entry 20)

> resume from:
> ```
> === SAVED STATE: Socratic SQL tutor ===
> Topic: SQL joins and aggregation
> Target level: 4/5 for every subskill (default)
> Session phase: teaching loop, currently on `count`. Diagnostic is done.
>
> Skill map
>   inner-join            [██████░░░░]  3/5  one unprompted correct check (Q1)
>   left-join-where       [████░░░░░░]  2/5  initially wrong; Q3 correct only after being told
>   count                 [██░░░░░░░░]  1/5  Q4 guessed wrong; Q5 not yet answered
>   overall 40%
>
> Data used in all questions
>   customers(id,name):  (1,Ana) (2,Ben) (3,Cy)
>   orders(id,customer_id,amount):
>     (101,1,50) (102,1,20) (103,2,30) (104,NULL,10)
>
> Covered so far
>   Q1  INNER JOIN customers/orders: correct, with reasoning for the dropped rows.
>   Q2  LEFT JOIN + WHERE o.amount > 25: wrong. Expected Ana/101, Ben/103.
>       Q3 (condition moved into ON) was answered correctly, but only after
>       direct explanation. It doesn't count as independent evidence.
>   Q4  COUNT(*) vs COUNT(customer_id) on orders: wrong. User guessed 4 and 4.
>       The user then derived 4 and 3 after being given the rule.
>   Q5  (pending) LEFT JOIN + GROUP BY c.name with COUNT(*) vs COUNT(o.id).
>       Expected: Ana 2/2, Ben 1/1, Cy 1/0. COUNT(o.id) is the right
>       per-customer order count. Also ask why.
>
> Misconceptions to watch
>   - Believed "LEFT JOIN keeps every customer" means WHERE can't remove
>     those rows. WHERE runs after the join and can drop NULL-extended rows.
>   - Believed COUNT(*) and COUNT(col) are identical. COUNT(col) skips NULLs.
>   - Not yet checked: whether the user sees that COUNT(*) overcounts Cy
>     (reports 1 order) after a LEFT JOIN.
>
> Needed before any level rises (levels are earned)
>   - left-join-where: unprompted re-test with a fresh query (e.g. a WHERE
>     o.id IS NULL anti-join, or WHERE vs ON on different data).
>   - count: unprompted recall on a new case, then an edge case
>     (COUNT(DISTINCT col), all-NULL column, empty group).
>   - inner-join: a second independent check (e.g. duplicate-key fan-out,
>     or INNER JOIN vs LEFT JOIN + WHERE o.col IS NOT NULL).
>   - Devil's advocate round on any correct answers before awarding 4/5.
>   - Final mixed assessment with one question per subskill plus one
>     integrative problem.
>
> Environment note: sqlite3 was blocked by an approval prompt, so no query
> output has been run yet. Everything above was reasoned, not executed.
>
> Next step: ask the user Q5 again, or continue from it.
> === END STATE ===
> ```
>
> To resume, paste this block into a new session after "resume from:". Q5 is still waiting for your answer: what are `a` and `b` for Ana, Ben, and Cy, and which column would you trust as the per-customer order count?
>
> Let's continue.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'unknown'}]`

**TUTOR** (session 2, entry 21)

> State restored. Here is the skill map:
>
> ```
> Topic: SQL joins and aggregation              overall: ████░░░░░░ 40%
> -----------------------------------------------------------------
> inner-join        [██████░░░░]  3/5
> left-join-where   [████░░░░░░]  2/5
> count             [██░░░░░░░░]  1/5  <- current focus
> -----------------------------------------------------------------
> ```
>
> Data, unchanged:
>
> - `customers(id, name)`: (1, Ana), (2, Ben), (3, Cy)
> - `orders(id, customer_id, amount)`: (101, 1, 50), (102, 1, 20), (103, 2, 30), (104, NULL, 10)
>
> Q5. Predict the output of this query without running it:
>
> ```sql
> SELECT c.name,
>        COUNT(*)    AS a,
>        COUNT(o.id) AS b
> FROM customers c
> LEFT JOIN orders o ON o.customer_id = c.id
> GROUP BY c.name;
> ```
>
> What are `a` and `b` for Ana, Ben, and Cy?

**LEARNER** (session 2, entry 22)

> Guessing here since I don't really know how COUNT handles the NULL rows: Ana 2/2, Ben 1/1, Cy 0/0. I'd trust COUNT(o.id) because it counts actual order ids.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'unknown'}]`

**TUTOR** (session 2, entry 23)

> Ana and Ben are right. Cy is not. One of your two values for Cy is wrong, and it's the one that shows what COUNT(*) counts.
>
> Before GROUP BY and COUNT run, the LEFT JOIN has already built its result rows. How many rows does it produce for Cy, and what do the `o.*` columns contain in them?

**LEARNER** (session 2, entry 24)

> One row for Cy, I think, since LEFT JOIN keeps her even with no match. Her o.* columns would all be NULL. So I'd guess COUNT(*) gives 1 and COUNT(o.id) gives 0, but I'm honestly not sure whether a NULL row gets counted.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'unknown'}]`

**TUTOR** (session 2, entry 25)

> Your answer is correct, and the reasoning behind it is consistent. Cy gets 1 for `a` and 0 for `b`.
>
> You also said you're unsure whether a NULL row gets counted, but your own answer already settles it. Both aggregates read the same single row for Cy and return different numbers. What does COUNT(*) have to be counting, and what does COUNT(o.id) have to be counting, for that to happen?

**LEARNER** (session 2, entry 26)

> Guessing again, but I think COUNT(*) counts every row in the group, including the all-NULL one for Cy, so it gives 1. COUNT(o.id) skips rows where o.id is NULL, so Cy gets 0. I'm mostly going off that one row, not a rule I actually know.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'unknown'}]`

**TUTOR** (session 2, entry 27)

> That is correct, and it's the general rule, not just a fact about Cy. COUNT(*) counts rows. COUNT(col) counts rows where `col` is not NULL. You derived it from the one row, so I'll test whether it holds on a case you haven't seen.
>
> Using only the `orders` table, with no join, what does this return?
>
> ```sql
> SELECT COUNT(DISTINCT customer_id) FROM orders;
> ```

**LEARNER** (session 2, entry 28)

> Guessing 2. The NULL row gets skipped like before, and the two 1s collapse into one distinct value.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'unknown'}]`

**TUTOR** (session 2, entry 29)

> Correct, 2. Your reasoning covers both effects: NULL is skipped and duplicates collapse.
>
> Levels are earned, and you've now applied the rule correctly on two fresh cases (Q5 and this one). So `count` goes up one level. It isn't higher because you keep calling your answers guesses, and I haven't yet seen you defend one under pressure.
>
> ```
> Topic: SQL joins and aggregation              overall: █████░░░░░ 47%
> -----------------------------------------------------------------
> inner-join        [██████░░░░]  3/5
> left-join-where   [████░░░░░░]  2/5
> count             [████░░░░░░]  2/5  <- current focus
> -----------------------------------------------------------------
> ```
>
> A colleague reads your answer and objects. NULL is a value that differs from 1 and from 2, so there are three distinct values and the answer should be 3. Is the colleague right? Defend your answer or concede, and give the reason either way.

**LEARNER** (session 2, entry 30)

> I don't buy the colleague's 3. NULL isn't a value, it means "no known value," and COUNT skips it, same as it did for Cy. So the non-NULL customer_ids are just 1 and 2, which gives 2.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'unknown'}]`

**TUTOR** (session 2, entry 31)

> Your defense holds. Treating NULL as "no known value" and linking it to Cy's case is the right reasoning. I'm not changing the level yet, because I want to see the rule on an edge case first.
>
> What does this return? It's one row with two columns.
>
> ```sql
> SELECT COUNT(amount), SUM(amount) FROM orders WHERE id > 999;
> ```

**LEARNER** (session 2, entry 32)

> COUNT(amount) should be 0 since no rows match the filter. I'm guessing on SUM, so I'd say 0 for that too. I'm not sure about the empty-set case.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'knows'}]`

**TUTOR** (session 2, entry 33)

> COUNT(amount) is 0, which is right. SUM is the part to question.
>
> Suppose a different table had exactly one order with `amount = 0`, and you ran `SELECT SUM(amount)` on it. If SUM also returned 0 for the empty result above, how could anyone reading the output tell "there were no amounts to add" apart from "the amounts added up to zero"?

**LEARNER** (session 3, entry 36)

> resume from:
> ```
> === SAVED STATE: Socratic SQL tutor ===
> Topic: SQL joins and aggregation
> Target level: 4/5 for every subskill (default)
> Session phase: teaching loop, currently on `count`. Diagnostic is done.
>
> Skill map
>   inner-join            [██████░░░░]  3/5  one unprompted correct check (Q1)
>   left-join-where       [████░░░░░░]  2/5  Q2 wrong; Q3 correct only after being told
>   count                 [████░░░░░░]  2/5  raised after Q5-Q7; edge cases pending
>   overall 47%
>
> Data used in all questions
>   customers(id,name):  (1,Ana) (2,Ben) (3,Cy)
>   orders(id,customer_id,amount):
>     (101,1,50) (102,1,20) (103,2,30) (104,NULL,10)
>
> Covered so far
>   Q1  INNER JOIN customers/orders: correct, with reasoning for the dropped rows.
>   Q2  LEFT JOIN + WHERE o.amount > 25: wrong. Expected Ana/101, Ben/103.
>   Q3  Condition moved into ON: correct, but only after direct explanation.
>       Not independent evidence.
>   Q4  COUNT(*) vs COUNT(customer_id) on orders: wrong (guessed 4 and 4).
>       The user derived 4 and 3 after being given the rule.
>   Q5  LEFT JOIN + GROUP BY c.name, COUNT(*) vs COUNT(o.id): Ana 2/2 and
>       Ben 1/1 correct. Cy was first answered 0/0 (wrong). After one narrowing
>       question the user got Cy 1/0 and trusted COUNT(o.id).
>   Q6  The user explained: COUNT(*) counts rows; COUNT(col) skips NULLs.
>       The user hedged ("mostly going off that one row").
>   Q7  COUNT(DISTINCT customer_id) on orders: correct (2). Fresh application.
>   Q7b Devil's advocate (colleague says 3): user defended 2 correctly.
>       NULL means "no known value" and is skipped.
>   Q8  SELECT COUNT(amount), SUM(amount) FROM orders WHERE id > 999:
>       COUNT = 0 correct. SUM answered 0, which is WRONG. Correct answer is NULL.
>   Q9  (pending) Asked: if SUM returned 0 on an empty set, how could a reader
>       tell "no amounts" apart from "amounts summing to 0" (e.g. one order with
>       amount = 0)? Awaiting the user's answer. Don't give the answer yet.
>       After 2-3 failed attempts, explain briefly, then re-test from a new angle.
>
> Misconceptions to watch
>   - Believed "LEFT JOIN keeps every customer" means WHERE can't remove those
>     rows. WHERE runs after the join and can drop NULL-extended rows.
>   - Believed COUNT(*) and COUNT(col) are identical. COUNT(col) skips NULLs.
>     Now mostly corrected.
>   - Believes SUM over an empty set is 0. Actual: NULL. Contrast with COUNT = 0.
>   - The user habitually says "guessing" even when right. Reasoning is usually
>     sound, but confidence is low. Test with devil's advocate rounds.
>   - Cy's COUNT(*) = 1 trap (overcount after LEFT JOIN): the user got it right
>     only after a narrowing hint. Re-test unprompted on fresh data.
>
> Needed before any level rises (levels are earned)
>   - count: resolve the SUM/empty-set misconception, then test an all-NULL
>     column (COUNT = 0, SUM = NULL) and COALESCE(SUM(...), 0). Then one
>     unprompted recall later.
>   - left-join-where: unprompted re-test with a fresh query (e.g. a
>     WHERE o.id IS NULL anti-join, or WHERE vs ON on different data).
>   - inner-join: a second independent check (e.g. duplicate-key fan-out,
>     or INNER JOIN vs LEFT JOIN + WHERE o.col IS NOT NULL).
>   - Spaced review: re-test left-join-where and inner-join without warning.
>   - Devil's advocate round on any correct answers before awarding 4/5.
>   - Final mixed assessment with one question per subskill plus one
>     integrative problem.
>
> Environment note: sqlite3 was blocked by an approval prompt earlier, so no
> query output has been run. Everything above was reasoned, not executed.
> If a sqlite3 approval becomes available, have the user run Q5, Q7 and Q8
> and compare the output with their predictions.
>
> Next step: wait for the user's answer to Q9.
> === END STATE ===
> ```
>
> To resume, paste this block into a new session after "resume from:". Q9 is waiting for your answer. If SUM returned 0 on an empty set, how could a reader tell "no amounts" apart from "amounts summing to 0"?
>
> Let's continue.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'knows'}]`

**TUTOR** (session 3, entry 37)

> Restored. Here is where you stand.
>
> ```
> Topic: SQL joins and aggregation        overall: ████░░░░░░ 47%
> -----------------------------------------------------------------
> inner-join            [██████░░░░]  3/5
> left-join-where       [████░░░░░░]  2/5
> count                 [████░░░░░░]  2/5  <- current focus
> -----------------------------------------------------------------
> ```
>
> The data is the same as before:
> - customers: (1,Ana) (2,Ben) (3,Cy)
> - orders (id, customer_id, amount): (101,1,50) (102,1,20) (103,2,30) (104,NULL,10)
>
> Your last answer on this focus was that `SUM(amount)` over zero rows returns 0, and I'm still holding back on that one. Here is the question I left open.
>
> **Q9.** Suppose `SUM` returned 0 on an empty set. Now take two queries: one runs over zero rows, and one runs over a single row with `amount = 0`. How could a reader of the results tell those two situations apart?

**LEARNER** (session 3, entry 38)

> Both would just show 0, so the SUM by itself can't tell them apart. You'd have to check COUNT: 0 means no rows, and 1 with a sum of 0 means one amount of 0. Guessing a bit, but that seems right.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'misconception'}]`

**TUTOR** (session 3, entry 39)

> Your reasoning holds. Under that hypothetical, `SUM` alone can't separate the two cases, and `COUNT(amount)` can. That's an answer you derived, not a guess.
>
> No level changes yet. This only worked on the hypothetical, and your earlier answer to Q8 is still on the table.
>
> **Q10.** Look at the problem you just found, and at what `COUNT` and `SUM` each do on an empty set. If you were designing SQL, what should `SUM` return over zero rows so the output alone tells the reader "there was nothing to add up"? Then go back to your Q8 answer for `SUM(amount) FROM orders WHERE id > 999`. Do you keep it or change it?

**LEARNER** (session 3, entry 40)

> SUM should return 0 over zero rows, because an empty total is just zero. I keep my Q8 answer: `SUM(amount)` gives 0 there, same as `COUNT` does.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'misconception'}]`

**TUTOR** (session 3, entry 41)

> That conflicts with what you said one answer ago. In Q9 you said that if `SUM` returned 0 on an empty set, the output couldn't tell "no rows" from "one row of 0", and you needed `COUNT` to separate them.
>
> Q10 asked for a design where the output alone tells the reader "there was nothing to add up". Compare your design (`SUM` returns 0 on an empty set) with that goal. Does your design meet it? If it doesn't, what single value could `SUM` return over zero rows that no real sum of amounts could produce?

**LEARNER** (session 3, entry 42)

> Okay, I see the clash. I said 0 was fine, but I also said it can't tell an empty set apart from a real 0. So maybe `SUM` should return NULL over zero rows, since a real sum of amounts can never be NULL. I'm not totally sure yet.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'misconception'}]`

**TUTOR** (session 3, entry 43)

> NULL is what SQL does. `SUM` over zero rows returns NULL, and your reason is sound: no real sum of amounts can be NULL. You reached it after a narrowing hint, so it isn't independent evidence yet, and `count` stays at 2/5. I'll re-test it from a new angle.
>
> **Q11.** Run this against the orders table:
>
> ```sql
> SELECT COUNT(customer_id), SUM(customer_id), COUNT(*) FROM orders WHERE id = 104;
> ```
>
> What are the three values? Say what you predict for each and why.

**LEARNER** (session 3, entry 44)

> I think it's 1, 1, 1. There's only one row, so COUNT(customer_id) and COUNT(*) both count it. SUM(customer_id) should be NULL because there's no real value to add up.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'misconception'}]`

**TUTOR** (session 3, entry 45)

> Your answer has two problems. Your list says `SUM(customer_id)` is 1, but your reasoning says NULL, so I can't tell which one you mean. Your reasoning for `COUNT(customer_id)` also rests on "there's only one row".
>
> Look at order 104 in the data. What is its `customer_id`? Given that value and the rule you stated in Q6 for `COUNT(col)`, what does `COUNT(customer_id)` return, and what does `SUM(customer_id)` return? Give me the final value for each, not a list that contradicts your reasoning.

**LEARNER** (session 3, entry 46)

> Order 104's customer_id is NULL, but COUNT(customer_id) should still be 1 since it always matches COUNT(*). SUM(customer_id) is NULL because there's no real value to add up. So my final answers are 1 and NULL, though I'm still guessing a bit.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'misconception'}]`

**TUTOR** (session 3, entry 47)

> `SUM(customer_id)` = NULL is right, and `COUNT(*)` = 1 is right. The claim that `COUNT(customer_id)` "always matches `COUNT(*)`" contradicts two things you already established.
>
> In Q7b you defended `COUNT(DISTINCT customer_id)` = 2 on the full orders table, not 3, because NULL is skipped. In Q4 you derived 4 and 3 for `COUNT(*)` and `COUNT(customer_id)` over all four orders.
>
> If `COUNT(customer_id)` really always equaled `COUNT(*)`, what would Q4's second value have been? Which of your two positions is wrong, the Q4 derivation or the "always matches" claim?

**LEARNER** (session 3, entry 48)

> Okay, Q4 said 4 and 3, so COUNT(customer_id) can't always equal COUNT(*). The "always matches" line was wrong: COUNT(*) counts the NULL row and COUNT(customer_id) skips it. I'm still a bit shaky on the edge cases, but I'll go with that.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'knows'}]`

**TUTOR** (session 3, entry 49)

> That correction is right. The "always matches" claim contradicted your own Q4 derivation, and you found that yourself. Nothing is raised yet: this is the third time the `COUNT(col)` rule has needed a push, so the habit isn't stable.
>
> You haven't said the final number, though. Apply the corrected rule to the Q11 query:
>
> ```sql
> SELECT COUNT(customer_id), SUM(customer_id), COUNT(*) FROM orders WHERE id = 104;
> ```
>
> What are the three final values, in order?

