# Experiment protocol

The reference suite uses four Moving AI warehouses and both Random and Even scenario families. On the smallest and largest layouts it tests 1, 5, 10, 20, 30, 50 and 100 robots. The two intermediate layouts use 5 and 20 robots. Seeds 17 and 42 deterministically select a numbered scenario for each family. Every planner gets the original first N assignments from that file. The CLI writes the scenario number, seed, trial, planner, horizon, deadline, and actual obstacle density with each row.

The obstacle experiment holds terrain size, robot endpoints, and seed fixed while adding a nested subset of obstacles at target densities 0%, 10%, and 22%. Candidate obstacles occupy odd x and y coordinates. This leaves connected open lanes around them. The congestion experiment holds dimensions, obstacle count, endpoints, and seed fixed. Obstacles are dispersed between the endpoint regions in one condition and form a wall with a single opening in the other. The small CBS suite uses a 7 × 5 gated floor with 2, 3 and 4 robots, and runs all four priority strategies on the same cases.

## Reproduce the results

Run from the project root in the prepared environment.

```powershell
python -m dataset.archives
python -m dataset.audit
python -m experiments.benchmark --suite reference --trials 2
python -m experiments.benchmark --suite cbs --trials 2 --output results/cbs_trials.csv
python -m experiments.charts
```

Use `--suite quick` for a shorter warehouse sweep and `--skip-memory` when collecting repeated timing samples only. `--seeds`, `--trials`, `--timeout`, `--horizon`, and `--output` are configurable. Compare a rerun with the recorded CSVs using its own output path so both samples remain available. The reference caps each planner at 0.45 seconds and 650 ticks. The small CBS suite uses the same deadline and a 35-tick horizon.

## Interpret the results

- `case_id` and `trial` identify paired rows. `status` records the actual returned outcome. `solved=1` means complete, independently validated fleet trajectories. `timed_out=1` means the shared search deadline expired.
- Runtime covers the end-to-end planner call, including preliminary searches and final route validation, and excludes file parsing, memory profiling, and plotting. The first planner rotates across cases and trials. Runtime summaries include the full mix of outcomes, including timed-out attempts.
- Peak traced Python bytes come from a separate run with additional, bounded profiling time to allow for `tracemalloc` overhead. A timeout or changed outcome leaves the value empty. Reported memory medians use the measured subset. Interpretation should account for this missingness.
- `expanded` counts low-level accepted states and completed static search expansions. CBS reports high-level nodes separately. For a timed-out static A* call only counts from previously completed searches are available. Travel distance counts actual moves, and waiting counts waits before arrival. Makespan is the last arrival tick and sum of costs adds individual arrival ticks.
- Pair solution-quality metrics by case and trial, then keep only cases where every planner being compared solved. The CBS figure compares each successful priority result with a valid CBS result for the same case and trial. The scalability chart uses only the smallest and largest warehouses, for which the full population grid is available.

The fixed sample, two seeds, and one machine support comparisons for these controlled cases. Numerical runtime and memory can vary across machines and Python versions. Generalization to other layouts, orderings, and deadline budgets requires more data. The live simulator assumes synchronized point robots with static shelves and no hardware dynamics.

## Recorded sample

The reference CSV contains 656 trials across 82 seeded cases. Shortest-first solved 142 of 164, fixed order solved 120, and longest-first and congestion-aware each solved 104. The other 186 attempts reached the timeout. In the 104 paired trials solved by all four strategies, congestion-aware cost was lower than fixed order four times, equal 70 times, and higher 30 times. The small CBS CSV contains 60 trials across six seeded cases. All 12 CBS attempts solved, with up to 357 conflict-tree nodes expanded. See the [reference data](../results/mapf_trials.csv), [small-instance data](../results/cbs_trials.csv), and [figures](../results/figures).
