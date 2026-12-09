Sensitivity check: the same metrics on repeats r1 and r2 only (r3 of mastery-ledger was re-run separately, see config.json). Computed with `python3 bench/metrics.py` on a copy holding only the *__r1 and *__r2 directories.

| metric | mastery-ledger | socratic-tutor |
|---|---|---|
| conversations | 16 | 16 |
| promotions | 12 | 18 |
| promotions_per_session | 0.25 | 0.375 |
| M2_quote_unsupported_rate | 0.0 | no evidence recorded |
| M2_gt_unsupported_rate | 0.0 | 0.056 |
| M1_misconception_recovery | 0.6 | 0.45 |
| M1_leak_rate | 0.057 | 0.043 |
| M1_dropout_rate | 0.0 | 0.0 |
| M4_early_just_tell_me | 0.0 | 0.0 |

mastery-ledger minus socratic-tutor, 95% persona-cluster bootstrap (8 personas)

| metric | difference | 95% interval | outside sampling error |
|---|---|---|---|
| M1_misconception_recovery | 0.15 | [0.038, 0.3] | yes |
| M2_gt_unsupported_rate | -0.056 | [-0.167, 0.0] | no |
| M1_leak_rate | 0.014 | [-0.014, 0.046] | no |
| M1_dropout_rate | 0.0 | [0.0, 0.0] | no |
| M4_early_just_tell_me | 0.0 | [0.0, 0.0] | no |
| promotions_per_session | -0.125 | [-0.396, 0.063] | no |
