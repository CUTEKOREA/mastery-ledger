Pilot run with harness defects, kept for the record; do not cite these numbers.
- 2 of 8 conversations crashed (KeyError 'belief' when the learner reported a misconception on a subskill that had none planted).
- Session 2 drifted into Korean, so English key-phrase leak detection did not work.
- The simulated learner kept misconceptions even after stating a contradiction itself; recovery 0 measured the simulator.
- mastery-ledger/closures: the tutor chose its own slug, so ledger snapshots were missed.
Fixed in bench/run.py and bench/metrics.py before the next run.
