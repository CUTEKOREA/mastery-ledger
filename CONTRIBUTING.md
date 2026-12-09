# Contributing

Thanks for looking. The project is small on purpose: one skill file, one standard-library script, tests.

## Before a pull request

```sh
python3 -m unittest discover -s tests   # all must pass, Python 3.9+
python3 scripts/demo.py                 # the README demo must still run
```

- A change to the promotion gate (`scripts/ledger.py`) needs a test that fails without it.
- If `scripts/demo.py` output changes, redraw the README animation: `python3 docs/make_demo_svg.py docs/images/demo.svg`.
- If you rerun the benchmark, add a new folder under `bench/results/` and redraw the chart with `bench/plot.py`; do not edit numbers in the README by hand. Every number there comes from files in that results folder (`summary.json`, `summary.md`, `config.json`, sensitivity notes).
- No new runtime dependencies.

## Reporting a wrong promotion

The most useful issue is a ledger promotion that should not have happened, or a correct one that was refused. Attach the topic JSON from `.ledger/` and the transcript lines involved (remove anything private).
