# Example 3: a planted misconception recovered across sessions (SQL, bench run)

mastery-ledger on the `sql` persona, all three sessions. The learner starts believing a WHERE filter on the right table keeps unmatched LEFT JOIN rows, and that COUNT(*) equals COUNT(col). Watch the hidden state flip to `knows`, the two due reviews that open session 2, the tutor telling the learner when the ledger refused a promotion, and the ledger entries at the end.

Source: `bench/results/2026-12-08/mastery-ledger__sql/log.json` — simulated learner (`haiku`), real tutor output (`sonnet`), unedited excerpt. The learner's hidden belief state, which the tutor never sees, is shown as `[state: ...]`.

**LEARNER** (session 1, entry 0)

> Please teach me SQL joins and aggregation. Use exactly these subskills: inner-join (INNER JOIN), left-join-where (LEFT JOIN with a WHERE filter), count (COUNT(*) vs COUNT(col)).

`[state: {'inner-join': 'knows', 'left-join-where': 'misconception', 'count': 'misconception'}]`

**TUTOR** (session 1, entry 1)

> I've set up a ledger for this topic with three subskills: INNER JOIN, LEFT JOIN with a WHERE filter, and COUNT(*) vs COUNT(col). I'll start with a few short diagnostic questions, one at a time. I won't teach anything during them, so I can see where you actually are.
>
> Here are two tables:
>
> ```
> customers            orders
> id | name            id | customer_id | amount
> 1  | Ana             10 | 1           | 50
> 2  | Ben             11 | 1           | 70
> 3  | Cy              12 | 3           | 20
> ```
>
> **Question 1:** What does this query return? Give me the rows.
>
> ```sql
> SELECT c.name, o.amount
> FROM customers c
> INNER JOIN orders o ON o.customer_id = c.id;
> ```

**LEARNER** (session 1, entry 2)

> Sure, I think it's Ana with 50, Ana with 70, and Cy with 20. Ben has no orders, so he drops out.

`[state: {'inner-join': 'knows', 'left-join-where': 'unknown', 'count': 'unknown'}]`

**TUTOR** (session 1, entry 3)

> Correct, and you gave the reason.
>
> **Question 2:** Same tables. What does this return, and which customers appear in the result?
>
> ```sql
> SELECT c.name, o.amount
> FROM customers c
> LEFT JOIN orders o ON o.customer_id = c.id
> WHERE o.amount > 30;
> ```

**LEARNER** (session 1, entry 4)

> Honestly, I'm guessing here. I think it returns Ana with 50 and Ana with 70, since those are over 30. Ben might show up too, because LEFT JOIN keeps every customer.

`[state: {'inner-join': 'knows', 'left-join-where': 'unknown', 'count': 'unknown'}]`

**TUTOR** (session 1, entry 5)

> Ana with 50 and Ana with 70 is right. Ben is not settled yet, so I'll leave that part open.
>
> **Question 3:** Take the same query and remove the WHERE line. What does Ben's row look like in that result, in particular what value is in his `amount` column? Then, is that value "greater than 30"?

**LEARNER** (session 1, entry 6)

> Guessing here. I think Ben's `amount` is 0 because he has no order, so 0 is not greater than 30. I'm not sure whether it's 0 or NULL.

`[state: {'inner-join': 'knows', 'left-join-where': 'unknown', 'count': 'unknown'}]`

**TUTOR** (session 1, entry 7)

> Your conclusion is right: Ben's row is excluded. But I'm not recording the reasoning as correct, because "0" is not what a LEFT JOIN puts there. Here is a narrower question.
>
> **Question 4:** Suppose Ben's `amount` were `0`. Then a query with `WHERE o.amount = 0` would find him. Now suppose a customer had a real order with an `amount` of 0. What would the join output look like for Ben and for that customer? Could you tell them apart? Based on that, which do you think the database fills in for a missing match, 0 or something else?

**LEARNER** (session 1, entry 8)

> Honestly, both would look the same: Ben gets a 0, and so does the customer with the real 0 order. So I couldn't tell them apart, and I'd guess the database fills in 0 for a missing match.

`[state: {'inner-join': 'knows', 'left-join-where': 'misconception', 'count': 'unknown'}]`

**TUTOR** (session 1, entry 9)

> That's the second miss in a row on this idea, so I'll show you a worked example instead of asking again.
>
> **Worked example (different tables):**
>
> ```
> teams            players
> id | name        id | team_id | goals
> 1  | Reds        7  | 1       | 4
> 2  | Blues       8  | 1       | 0
>                  (Blues has no players)
> ```
>
> ```sql
> SELECT t.name, p.goals
> FROM teams t LEFT JOIN players p ON p.team_id = t.id;
> ```
>
> Result:
>
> ```
> name  | goals
> Reds  | 4
> Reds  | 0      <- a real 0
> Blues | NULL   <- no match, so no value at all
> ```
>
> Blues gets `NULL`, not 0. NULL means "unknown or absent". A real 0 stays a 0. Any comparison with NULL, such as `NULL > 30` or `NULL = 0`, is neither true nor false. It is "unknown", and `WHERE` keeps only the rows where the condition is true.
>
> **Your turn (one step left blank):** Using the original customers and orders tables, take this query:
>
> ```sql
> SELECT c.name, o.amount
> FROM customers c
> LEFT JOIN orders o ON o.customer_id = c.id
> WHERE o.amount IS NULL;
> ```
>
> Which rows does it return, and why? Then, to keep Ben in the Question 2 query, what would you change?

**LEARNER** (session 1, entry 10)

> Honestly, I think it returns all three: Ana, Ben and Cy. LEFT JOIN keeps every customer, so the WHERE can't remove anyone. That means Ben is already kept and I wouldn't need to change the Question 2 query.

`[state: {'inner-join': 'knows', 'left-join-where': 'misconception', 'count': 'unknown'}]`

**TUTOR** (session 1, entry 11)

> Not quite. That's the same belief as before: the WHERE can't remove anyone. It can. LEFT JOIN decides which rows exist, and the WHERE then filters them. I'll go one rung down and give a smaller step.
>
> Without any WHERE, the join gives these rows:
>
> ```
> name | amount
> Ana  | 50
> Ana  | 70
> Ben  | NULL
> Cy   | 20
> ```
>
> **Question 5:** Look at those four rows only. For each row, is `amount IS NULL` true? Which rows are left?

**LEARNER** (session 1, entry 12)

> Honestly, all four rows stay. LEFT JOIN keeps every customer, so the WHERE can't remove anyone, even when it's an IS NULL check. Ben's row is the only one with a NULL amount, but that doesn't make the others go away.

`[state: {'inner-join': 'knows', 'left-join-where': 'misconception', 'count': 'unknown'}]`

**TUTOR** (session 1, entry 13)

> You said Ben's row is the only one with a NULL amount. That's correct, and it matters here. Let's try a plainer case.
>
> **Question 6:** Forget joins for a moment. Take this table:
>
> ```
> orders
> id | customer_id | amount
> 10 | 1           | 50
> 11 | 1           | 70
> 12 | 3           | 20
> ```
>
> ```sql
> SELECT * FROM orders WHERE amount > 60;
> ```
>
> How many rows come back? Then say what you think `WHERE` does to the rows it is given.

**LEARNER** (session 1, entry 14)

> Just 1 row: the one with amount 70. WHERE keeps only the rows where the condition is true, so 50 and 20 get dropped. I still think a LEFT JOIN keeps Ben no matter what the WHERE says.

`[state: {'inner-join': 'knows', 'left-join-where': 'misconception', 'count': 'unknown'}]`

**TUTOR** (session 1, entry 15)

> You have the rule: WHERE keeps only the rows where the condition is true. Now apply it to the four-row join result from Question 5.
>
> **Question 7:** The row `Ben | NULL` is handed to `WHERE amount IS NULL`. Under your own rule, is that condition true for Ben's row? Is it true for `Ana | 50`? So which rows survive?

**LEARNER** (session 1, entry 16)

> Okay, so `IS NULL` is true for Ben's row and false for Ana's and Cy's rows, so only Ben survives. That means the WHERE does remove rows after the LEFT JOIN, and I was wrong that it can't. I'll read the join first and then filter.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'unknown'}]`

**TUTOR** (session 1, entry 17)

> Yes. The join builds the rows first, and then WHERE filters them. Ben's row only survives a filter that is true for NULL, like `IS NULL`. This answer is recorded as hinted, because it came right after the explanation. It won't count toward a level.
>
> Now the same idea on new tables, with no hints.
>
> **Question 8:** Using the `teams` and `players` tables from the worked example, write a query that returns only the teams that have no players. Then say why `WHERE p.goals > 0` would not do that job.

**LEARNER** (session 2, entry 18)

> Let's continue SQL joins and aggregation.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'unknown'}]`

**TUTOR** (session 2, entry 19)

> Welcome back. Two reviews are due: inner-join and left-join-where. We'll start with inner-join.
>
> Suppose `customers` has a new customer 4 who has no orders. Suppose `orders` also has an order whose `customer_id` is 9, and no customer 9 exists. How many extra rows does `customers INNER JOIN orders ON customers.id = orders.customer_id` return because of these two additions, and why?

**LEARNER** (session 2, entry 20)

> Zero extra rows. Customer 4 has no orders and order 9 has no matching customer, so neither one has a match on both sides, and INNER JOIN drops both.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'unknown'}]`

**TUTOR** (session 2, entry 21)

> Before I accept that, a pushback question. Customer 1 has 3 orders and customer 2 has 0 orders. How many rows does an INNER JOIN return for these two customers together? How many does a LEFT JOIN return?

**LEARNER** (session 2, entry 22)

> Inner join gives me 3 rows, since customer 2 has no match and gets dropped. Left join gives 4, with customer 2 kept and its order columns NULL. So the zero-extra-rows answer still holds.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'unknown'}]`

**TUTOR** (session 2, entry 23)

> Correct on both counts. The ledger now has inner-join at level 3, up from 2, on two unaided answers.
>
> Next is the left-join-where review. Teams and players are two tables. `teams` has Reds and Blues. `players` has two Reds players with goals 3 and 5, and one Blues player with goals 0.
>
> You run:
>
> ```sql
> SELECT t.name FROM teams t
> LEFT JOIN players p ON p.team_id = t.id
> WHERE p.goals > 0;
> ```
>
> Which teams come back, and why does Blues drop out?

**LEARNER** (session 2, entry 24)

> Reds comes back twice, once for each Reds player (goals 3 and 5). Blues drops out because its only player has goals 0, so `p.goals > 0` is false and WHERE removes that joined row. The LEFT JOIN kept it, but the WHERE filter dropped it.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'unknown'}]`

**TUTOR** (session 2, entry 25)

> That's right. Reds appears twice, and the WHERE filter removes Blues' joined row.
>
> Here's a different angle. Write a query that returns only the teams that have no players. What would a team with no players look like after the LEFT JOIN, and what does that let you filter on?

**LEARNER** (session 2, entry 26)

> Right, a team with no players gets one joined row where every `p` column is NULL. So I'd filter on `p.id IS NULL`:
>
> ```sql
> SELECT t.name FROM teams t
> LEFT JOIN players p ON p.team_id = t.id
> WHERE p.id IS NULL;
> ```

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'unknown'}]`

**TUTOR** (session 2, entry 27)

> Correct. `p.id IS NULL` is the right filter. Pick a column that can't be NULL in a real row, like the primary key.
>
> The ledger kept that answer but refused the promotion for left-join-where. My earlier question pointed at NULLs, and your two correct answers are too close together in turns. The gate needs them about 6 learner turns apart, so left-join-where stays at level 1 for now. We'll come back to it.
>
> Next question: take your first query, the one with `WHERE p.goals > 0`. Move that condition into the join, so it reads `LEFT JOIN players p ON p.team_id = t.id AND p.goals > 0` with no WHERE. Which teams come back, how many rows is that, and why is the result different from before?

**LEARNER** (session 2, entry 28)

> YOU: Reds comes back twice and Blues comes back once, so 3 rows. Blues' only player fails `goals > 0` in the ON clause, so nothing matches and LEFT JOIN keeps Blues with NULL player columns instead of dropping it. The condition now decides which players match, not which joined rows survive, so the left-side row stays.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'unknown'}]`

**TUTOR** (session 2, entry 29)

> That's correct: 3 rows. Moving the condition into ON changes which players match. It no longer decides which joined rows survive. Blues stays, with NULL player columns.
>
> The promotion was refused again. Your correct answers on left-join-where are recorded, but they sit only a few turns apart. The gate needs two unaided correct answers at least 6 learner turns apart, or from a different session. The level stays at 1/5 until then.
>
> The `count` subskill is still unverified, so here's a different question. A `teams` table has Reds and Blues. A `players` table has two Reds players and no Blues players. You run:
>
> ```sql
> SELECT t.name, COUNT(*) AS n
> FROM teams t LEFT JOIN players p ON p.team_id = t.id
> GROUP BY t.name;
> ```
>
> What does Blues show for `n`, and is that the right answer for "how many players does each team have"?

**LEARNER** (session 2, entry 30)

> YOU: I'm not sure about COUNT, so I'll guess. Blues gets one joined row, so I think `n` is 1, and that seems right for "players per team" since each team gets a row. I don't really know how COUNT treats NULLs.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'unknown'}]`

**TUTOR** (session 2, entry 31)

> You got the first part right. Blues has one joined row, so `COUNT(*)` returns 1. But Blues has no players, so 1 is the wrong answer to "how many players does each team have". I've recorded this as partial.
>
> You said you don't know how COUNT treats NULLs, so here's the key fact. `COUNT(*)` counts rows. `COUNT(column)` counts only the rows where that column is not NULL.
>
> Now suppose Blues' joined row looks like `(Blues, NULL, NULL, ...)`. What would `COUNT(p.id)` return for Blues, and why? Would swapping it in for `COUNT(*)` fix the query?

**LEARNER** (session 3, entry 32)

> Let's continue SQL joins and aggregation.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'unknown'}]`

**TUTOR** (session 3, entry 33)

> The ledger shows a review due on **COUNT(\*) vs COUNT(col)**, so we'll start there.
>
> Say a table `orders` has 10 rows, and 3 of them have `NULL` in the `coupon_code` column. What do `SELECT COUNT(*)` and `SELECT COUNT(coupon_code) FROM orders` each return? Why do they differ?

**LEARNER** (session 3, entry 34)

> Honestly, I don't really know how COUNT works. My guess is `COUNT(*)` gives 10 and `COUNT(coupon_code)` gives 7, but I'm not sure why.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'unknown'}]`

**TUTOR** (session 3, entry 35)

> Your numbers are right: 10 and 7. I'm recording this as partial, because you said you don't know why. The result is correct, but the reasoning isn't shown yet.
>
> Here is a narrower question. In `COUNT(coupon_code)`, what do you think the function does with each row's `coupon_code` value before it adds to the count? Give your best guess.

**LEARNER** (session 3, entry 36)

> Honestly, I'm guessing here. I think it checks each `coupon_code` and adds 1 only when the value is there, skipping the NULLs. I don't know the exact rule behind that.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'unknown'}]`

**TUTOR** (session 3, entry 37)

> That's right. `COUNT(col)` counts only the rows where `col` is not NULL. `COUNT(*)` counts rows without looking at any column.
>
> Now a case to test it. A table has a column `x` with the values 1, NULL, NULL, 4. What do `COUNT(*)`, `COUNT(x)` and `COUNT(DISTINCT x)` each return?

**LEARNER** (session 3, entry 38)

> YOU: My guess is `COUNT(*)` gives 4, since it counts every row. `COUNT(x)` should be 2 because the NULLs get skipped. `COUNT(DISTINCT x)` is probably 2 too, but I don't really know what DISTINCT does.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'unknown'}]`

**TUTOR** (session 3, entry 39)

> `COUNT(*)` = 4 and `COUNT(x)` = 2 are both correct, and you gave the reason for each. `COUNT(DISTINCT x)` = 2 is also correct. You said you don't know what DISTINCT does, though, so I'm recording this answer as partial.
>
> Here is a question to work out the DISTINCT part. A column `y` holds 5, 5, NULL, 7, 7, 7. What does `COUNT(DISTINCT y)` return, and what is it counting? Explain it in your own words.

**LEARNER** (session 3, entry 40)

> I'm guessing again. I think DISTINCT means each value only counts once, so 5 and 7 are the two that count, and the NULL gets skipped, which makes it 2. I'm not sure whether NULL counts as its own distinct value, though.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'unknown'}]`

**TUTOR** (session 3, entry 41)

> Correct: it returns 2. Distinct non-NULL values are counted once each, and NULL is skipped.
>
> You said you weren't sure about NULL, so here's a case that tests it. A table has a column `z` with the values NULL, NULL, 3.
>
> - What do `COUNT(z)` and `COUNT(DISTINCT z)` return?
> - With `SELECT z, COUNT(*) FROM t GROUP BY z`, do the two NULLs end up in one group or in two? Explain your reasoning.

**LEARNER** (session 3, entry 42)

> COUNT(z) should be 1, since the NULLs get skipped and only the 3 is left. COUNT(DISTINCT z) is also 1 by the same logic. For the GROUP BY, the two NULLs should land in separate groups, because NULL isn't equal to NULL, so they never match each other.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'misconception'}]`

**TUTOR** (session 3, entry 43)

> `COUNT(z)` = 1 and `COUNT(DISTINCT z)` = 1 are both correct. I'm not accepting the GROUP BY answer yet, so I'm recording this one as partial.
>
> Here is a narrower question. You said the NULLs would land in separate groups. Suppose that's true, and `SELECT z, COUNT(*) FROM t GROUP BY z` returns three groups. Then the NULL rows of a real table with a million NULLs would produce a million separate output rows. Does that sound like what a database would be designed to do? Say what you think GROUP BY should do with NULLs, and why.

**LEARNER** (session 3, entry 44)

> YOU: Yeah, that seems fine to me. Each NULL is its own row, and NULL isn't equal to NULL, so each one gets its own group.

`[state: {'inner-join': 'knows', 'left-join-where': 'knows', 'count': 'knows'}]`

**TUTOR** (session 3, entry 45)

> That's the second miss on this item, so I'll switch to a worked example. Questions alone aren't getting you there.
>
> **Worked example (a parallel case).** A table `pets` has a column `color` with the values `red, NULL, red, NULL, blue`.
>
> ```sql
> SELECT color, COUNT(*) FROM pets GROUP BY color;
> ```
>
> | color | count |
> |-------|-------|
> | red   | 2     |
> | blue  | 1     |
> | NULL  | 2     |
>
> The two NULL rows land in **one** group. You're right that `NULL = NULL` is not true in a `WHERE` clause. `GROUP BY` and `DISTINCT` don't test equality that way. They use a rule meaning "same group", and under that rule all NULLs are treated as alike. `SELECT DISTINCT color FROM pets` also returns one NULL row.
>
> **Now you fill in a blank.** A table `cars` has a column `make` with the values `NULL, NULL, NULL, ford`. For `SELECT make, COUNT(*) FROM cars GROUP BY make`, how many output rows are there, and what is the count in each? Then say why `WHERE make = NULL` would behave differently from this.

## Ledger file at the end of the run

```json
{
  "events": [
    {
      "date": "2026-12-01",
      "evidence_cutoff": 0,
      "from": null,
      "session": "s1",
      "subskill": "inner-join",
      "to": 2,
      "type": "place"
    },
    {
      "date": "2026-12-01",
      "evidence_cutoff": 0,
      "from": null,
      "session": "s1",
      "subskill": "left-join-where",
      "to": 1,
      "type": "place"
    },
    {
      "date": "2026-12-04",
      "session": "s2",
      "subskill": "inner-join",
      "type": "review-pass"
    },
    {
      "date": "2026-12-04",
      "evidence": [
        0,
        1
      ],
      "evidence_cutoff": 3,
      "from": 2,
      "session": "s2",
      "subskill": "inner-join",
      "to": 3,
      "type": "promote"
    },
    {
      "date": "2026-12-04",
      "session": "s2",
      "subskill": "left-join-where",
      "type": "review-pass"
    },
    {
      "date": "2026-12-04",
      "evidence_cutoff": 0,
      "from": null,
      "session": "s2",
      "subskill": "count",
      "to": 0,
      "type": "place"
    }
  ],
  "subskills": {
    "count": {
      "status": "verified",
      "level": 0,
      "next_review": "2026-12-08",
      "next_variant": "Table t has a column z with values NULL, NULL, 3. What do COUNT(z) and COUNT(DISTINCT z) return, and does GROUP BY z put the NULLs in one group or two?"
    },
    "inner-join": {
      "status": "verified",
      "level": 3,
      "next_review": "2026-12-11",
      "next_variant": "Table a has ids 1,1,2 and table b has ids 1,2,2. How many rows does a INNER JOIN b ON a.id=b.id return?"
    },
    "left-join-where": {
      "status": "verified",
      "level": 1,
      "next_review": "2026-12-18",
      "next_variant": "Write a query returning only teams with no players, then explain what changes if the filter p.goals > 0 moves into the ON clause."
    }
  }
}
```
