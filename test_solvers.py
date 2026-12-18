"""Regression checks against the independent extensive formulation."""

import tempfile
import unittest
from pathlib import Path

import GurobiSolver
import MultiBenders
import SingleBenders
from InstanceGenerator import course_instance
from InstanceReader import instance


class SolverTests(unittest.TestCase):
    def check_solvers(self, data, expected):
        J, I, C, P, K, f, g, cost, d, p = data
        with GurobiSolver.model(data).solve() as direct:
            optimum = direct.ObjVal
            self.assertAlmostEqual(optimum, expected, places=5)
        for method in (SingleBenders, MultiBenders):
            with self.subTest(method=method.__name__, scenarios=len(K)):
                solver = method.model(data)
                master, sub, ub, lb, _ = solver.solve_benders(bound_gap=0)
                try:
                    for _, lower, upper in solver.history:
                        self.assertLessEqual(lower, optimum + 1e-5)
                        self.assertGreaterEqual(upper, optimum - 1e-5)
                    self.assertAlmostEqual(lb, optimum, places=5)
                    self.assertAlmostEqual(ub, optimum, places=5)
                    self.check_plan(data, master, sub, ub)
                finally:
                    master.dispose()
                    for lp in sub.values():
                        lp.dispose()

    def check_plan(self, data, master, sub, ub):
        J, I, C, P, K, f, g, cost, d, p = data
        y = {j: master.getVarByName(f"y[{j}]").X for j in J}
        w = {j: master.getVarByName(f"w[{j}]").X for j in J}
        self.assertLessEqual(sum(y.values()), P + 1e-6)
        total = sum(f[j] * y[j] + g[j] * w[j] for j in J)
        for k, lp in sub.items():
            flow = {(i, j): lp.getVarByName(f"flow[{i},{j}]").X for i in I for j in J}
            for i in I:
                self.assertAlmostEqual(sum(flow[i, j] for j in J), d[i, k], places=5)
            for j in J:
                self.assertLessEqual(sum(flow[i, j] for i in I), w[j] + 1e-5)
                self.assertLessEqual(w[j], C * y[j] + 1e-5)
            total += p[k] * sum(cost[key] * value for key, value in flow.items())
        self.assertAlmostEqual(total, ub, places=5)

    def test_saved_instances(self):
        for n, expected in [(2, 126.5), (3, 1742 / 3), (20, 23089.3), (100, 205.07)]:
            with self.subTest(n=n):
                self.check_solvers(instance.from_count(n).parse_instance(), expected)

    def test_course_instances(self):
        with tempfile.TemporaryDirectory() as folder:
            for n in (20, 100):
                path = course_instance(n).save_instance(Path(folder) / f"Course_{n}.txt")
                data = instance(path).parse_instance()
                self.assertTrue(all(5 <= v <= 10 for v in data[8].values()))
                if n == 100:
                    self.assertEqual(data, instance.from_count(100).parse_instance())
                else:
                    self.check_solvers(data, 204.2)

    def test_nonuniform_probabilities(self):
        data = instance.from_count(2).parse_instance()
        data[-1].update({1: 0.8, 2: 0.2})
        self.check_solvers(data, 123.2)

    def test_infeasibility_and_iteration_limit(self):
        data = instance.from_count(3).parse_instance()
        for method in (SingleBenders, MultiBenders):
            with self.assertRaisesRegex(RuntimeError, "Iteration limit"):
                method.model(data).solve_benders(max_iter=1)
            with self.assertRaisesRegex(ValueError, "Peak demand"):
                method.model((*data[:2], 1, *data[3:])).solve_benders()
