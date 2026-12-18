"""Check both cut strategies against Gurobi and export convergence histories."""

import argparse
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import GurobiSolver
import MultiBenders
import SingleBenders
from InstanceGenerator import course_instance
from InstanceReader import instance


def cases(folder):
    for n in (20, 100):
        path = course_instance(n, seed=1).save_instance(folder / f"Course_{n}.txt")
        yield f"course-{n}", instance(path).parse_instance()
    for n in (2, 3, 20):
        yield f"saved-{n}", instance.from_count(n).parse_instance()


def compare(name, data, summary, history):
    start = perf_counter()
    with GurobiSolver.model(data).solve() as direct:
        optimum = direct.ObjVal
        summary.writerow([name, "direct", "", "", "", direct.ObjBound, optimum,
                          round(direct.Runtime, 6), round(perf_counter() - start, 6)])
    for gap in (0.005, 0.0):
        for label, module in (("single", SingleBenders), ("multi", MultiBenders)):
            solver = module.model(data)
            master, sub, upper, lower, elapsed = solver.solve_benders(bound_gap=gap)
            try:
                for step, lb, ub in solver.history:
                    if lb > optimum + 1e-5 or ub < optimum - 1e-5:
                        raise ArithmeticError(f"Invalid bounds for {name}, {label}, step {step}")
                    history.writerow([name, label, gap, step, lb, ub,
                                      round(100 * max(0, ub - lb) / ub, 8)])
                if upper - lower > max(1e-6, gap * upper) + 1e-8:
                    raise ArithmeticError(f"Tolerance missed for {name}, {label}")
                summary.writerow([name, label, gap, len(solver.history), solver.cuts,
                                  lower, upper, round(solver.solver_seconds, 6), round(elapsed, 6)])
            finally:
                master.dispose()
                for lp in sub.values():
                    lp.dispose()
    print(f"{name}: verified against {optimum:.6f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results"))
    folder = parser.parse_args().output
    folder.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp, (folder / "summary.csv").open("w", newline="") as a, \
            (folder / "history.csv").open("w", newline="") as b:
        summary = csv.writer(a, lineterminator="\n")
        history = csv.writer(b, lineterminator="\n")
        summary.writerow("case method tolerance iterations cuts lower upper solver_s wall_s".split())
        history.writerow("case method tolerance iteration lower upper gap_pct".split())
        for name, data in cases(Path(tmp)):
            compare(name, data, summary, history)


if __name__ == "__main__":
    main()
