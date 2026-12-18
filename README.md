# Stochastic capacitated p-median

Where should facilities open, and how much capacity should each site install before customer demand is known? This project compares three ways to minimize opening, capacity, and expected service costs in Python and Gurobi.

Developed for **IE 3051: Large-Scale and Computational Optimization** at the University of Pittsburgh · Spring 2024.

[Mathematical formulation](MODEL.md) · [Benchmark results](results/summary.csv) · [Iteration history](results/history.csv)

## What changes when we add a cut for each scenario?

Multi-cut Benders converged in fewer iterations, but that did not always make it the fastest method overall. On the 100-scenario course instance, it added **236** cuts versus **5** for single-cut, and the direct MILP was fastest. On the larger saved instance, both Benders variants were faster than the direct MILP in the recorded run.

| Benchmark | Direct MILP | Single-cut | Multi-cut |
| --- | ---: | ---: | ---: |
| 100-scenario course instance | **0.133 s** | 0.196 s | 0.171 s |
| 20-site, 50-customer saved instance | 0.814 s | 0.263 s | **0.250 s** |

These are elapsed times from one run, with Benders continued until its bounds matched within the absolute tolerance. At the assignment’s **0.5% relative gap** target, single-cut and multi-cut took **4 and 3 iterations**, respectively, on the 100-scenario instance. Both took **4 iterations** on the larger saved instance.

![Relative gap from iteration three onward. Multi-cut closes the gap two iterations earlier on both the 100-scenario course instance and the larger 20-site instance.](results/convergence.svg)

The panels use different vertical scales. Both plotted cases continued past the 0.5% threshold to check the final objective against the direct solver.

| Benchmark | Sites | Customers | Scenarios | Common optimum | Single-cut iterations | Multi-cut iterations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Course | 6 | 5 | 20 | 204.20 | 6 | 4 |
| Course | 6 | 5 | 100 | 205.07 | 6 | 4 |
| [Larger saved instance](Instance_20.txt) | 20 | 50 | 20 | 23,089.30 | 8 | 6 |
| [Small example](Instance_3.txt) | 8 | 5 | 3 | 580.67 | 3 | 3 |
| [Smallest example](Instance_2.txt) | 2 | 1 | 2 | 126.50 | 2 | 2 |

The course cases use seed 1, a capacity limit of 30 per site, at most three facilities, and equally likely scenarios with demand from 5 to 10 per customer. The generated 100-scenario case matches [Instance_100.txt](Instance_100.txt). **The saved 20-scenario file is a separate experiment** with demand up to 200 and capacity up to 1,000 per site. The benchmark generates the course cases in a temporary directory and preserves the original files.

## Run a comparison

Tested with Python 3.13.2, Gurobi 12.0.1, and NumPy 2.2.4. The full benchmark needs a Gurobi license that supports the 20,040-variable direct model. For a small smoke test, replace `100` with `3` below.

From the repository root on macOS or Linux, run

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python GurobiSolver.py 100
python SingleBenders.py 100 --gap 0
python MultiBenders.py 100 --gap 0
```

Each solver accepts either a saved scenario count or a file path. Benders defaults to a relative gap of `0.005` (0.5%). Use `--gap 0` to continue until the absolute gap is at most 0.000001. The direct solver optimizes the full formulation.

To generate both course files and solve the smaller one, run the following once in a directory without existing `Course_20.txt` or `Course_100.txt` files.

```bash
python InstanceGenerator.py
python MultiBenders.py Course_20.txt
```

## Reproduce the results

```bash
python -m unittest -v
python benchmark.py --output run
python -m pip install "matplotlib>=3.8,<4"
python plot_convergence.py --output run
```

[benchmark.py](benchmark.py) runs the direct model once per case and each Benders variant at both tolerances. It checks that every pair of bounds contains the direct optimum. The [tests](test_solvers.py) also reconstruct the cost of each returned plan, check capacity and demand balances, and exercise unequal probabilities, infeasibility, and iteration limits.

- [summary.csv](results/summary.csv) records the final bounds, iterations, cuts, cumulative Gurobi time and elapsed time in seconds. Empty fields indicate settings that do not apply to the direct model.
- [history.csv](results/history.csv) records the best lower and upper bounds and relative gap at each iteration. The tolerance column is a fraction and `gap_pct` is a percentage.
- [plot_convergence.py](plot_convergence.py) renders the SVG from the recorded histories. Matplotlib is optional for solving and benchmarking.

Timings come from one local run. Elapsed time includes model construction and Python overhead. Solver time sums Gurobi’s reported runtimes. Each master and direct solve uses up to four threads. Scenario LPs run sequentially with one thread each. Timing and iteration counts can vary across machines and solver versions.
