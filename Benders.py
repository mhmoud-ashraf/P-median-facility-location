"""Benders decomposition for complete, splittable customer assignments."""

from contextlib import ExitStack
from math import isclose, inf
from time import perf_counter

import gurobipy as gp
from gurobipy import GRB

from InstanceReader import instance


def optimize(m):
    m.optimize()
    if m.Status != GRB.OPTIMAL:
        raise RuntimeError(f"{m.ModelName}: expected optimal status, got {m.Status}")


class Scenario:
    """Reuse the transportation LP and its simplex basis across iterations."""

    def __init__(self, lp, data, k):
        J, I, _, _, _, _, _, cost, demand, _ = data
        self.lp = lp
        lp.Params.OutputFlag = 0
        lp.Params.Method = 1
        lp.Params.Threads = 1
        # Flow is demand times assignment fraction. Closed sites have zero
        # capacity, and positive demands make separate opening links redundant.
        flow = lp.addVars(I, J, obj=cost, name="flow")
        self.capacity = lp.addConstrs((flow.sum("*", j) <= 0 for j in J), name="capacity")
        self.balance = lp.addConstrs(
            (flow.sum(i, "*") == demand[i, k] for i in I), name="demand"
        )

    def evaluate(self, values, w):
        for j, row in self.capacity.items():
            row.RHS = values[j]
        optimize(self.lp)
        # Each dual belongs to exactly one row. Check strong duality before
        # using this affine lower bound on the scenario's service cost.
        intercept = sum(row.Pi * row.RHS for row in self.balance.values())
        slopes = {j: row.Pi for j, row in self.capacity.items()}
        at_point = intercept + sum(slopes[j] * values[j] for j in w)
        if not isclose(at_point, self.lp.ObjVal, abs_tol=1e-5, rel_tol=1e-8):
            raise ArithmeticError("Scenario cut is not tight at its generating point")
        return self.lp.ObjVal, intercept + gp.quicksum(slopes[j] * w[j] for j in w)


class Benders:
    multi = False

    def __init__(self, instance):
        self.data = instance

    def solve_benders(self, bound_gap=0.005, epsilon=1e-6, max_iter=500):
        """Return the incumbent master, scenario LPs, upper/lower bounds and seconds."""
        start = perf_counter()
        J, I, C, P, K, f, g, cost, d, p = self.data
        peak = max(sum(d[i, k] for i in I) for k in K)
        if peak > C * min(P, len(J)):
            raise ValueError("Peak demand exceeds available capacity")
        if bound_gap < 0 or epsilon < 0 or max_iter < 1:
            raise ValueError("Invalid tolerances or iteration limit")
        self.history = []
        self.solver_seconds = 0.0
        self.cuts = 0
        with ExitStack() as stack:
            mp = stack.enter_context(gp.Model("master"))
            mp.Params.OutputFlag = 0
            mp.Params.MIPGap = 0
            mp.Params.Threads = 4
            y = mp.addVars(J, vtype=GRB.BINARY, name="y")
            w = mp.addVars(J, name="w")
            eta = mp.addVars(K if self.multi else [0], name="eta")
            fixed = gp.quicksum(f[j] * y[j] + g[j] * w[j] for j in J)
            recourse = gp.quicksum(p[k] * eta[k] for k in K) if self.multi else eta[0]
            mp.setObjective(fixed + recourse)
            mp.addConstrs((w[j] <= C * y[j] for j in J), name="capacity")
            mp.addConstr(y.sum() <= P, name="sites")
            # Every customer can split demand among all open sites.
            mp.addConstr(w.sum() >= peak, name="peak")
            scenarios = {
                k: Scenario(stack.enter_context(gp.Model(f"scenario_{k}")), self.data, k)
                for k in K
            }
            ub, lb = inf, -inf
            for iteration in range(1, max_iter + 1):
                optimize(mp)
                self.solver_seconds += mp.Runtime
                lb = max(lb, mp.ObjBound)
                values = mp.getAttr("X", w)
                candidate = fixed.getValue()
                cuts = {}
                for k, scenario in scenarios.items():
                    value, cut = scenario.evaluate(values, w)
                    self.solver_seconds += scenario.lp.Runtime
                    candidate += p[k] * value
                    if not self.multi or value > eta[k].X + epsilon:
                        cuts[k] = cut
                if candidate < ub:
                    ub = candidate
                    best = values
                    openings = mp.getAttr("X", y)
                if lb > ub + 1e-5:
                    raise ArithmeticError(f"Invalid bounds: {lb} > {ub}")
                gap = max(0, ub - lb)
                self.history.append((iteration, lb, ub))
                if gap <= max(epsilon, bound_gap * abs(ub)):
                    break
                if iteration == max_iter:
                    raise RuntimeError(f"Iteration limit reached: LB={lb}, UB={ub}")
                if self.multi:
                    for k, cut in cuts.items():
                        mp.addConstr(eta[k] >= cut)
                    self.cuts += len(cuts)
                else:
                    mp.addConstr(eta[0] >= gp.quicksum(p[k] * cuts[k] for k in K))
                    self.cuts += 1

            # A previous iteration can own the best feasible plan. Return
            # solutions for that plan and keep the global bound in history.
            if candidate > ub:
                for j in J:
                    y[j].LB = y[j].UB = round(openings[j])
                    w[j].LB = w[j].UB = best[j]
                optimize(mp)
                self.solver_seconds += mp.Runtime
                for scenario in scenarios.values():
                    scenario.evaluate(best, w)
                    self.solver_seconds += scenario.lp.Runtime
            stack.pop_all()
            return mp, {k: s.lp for k, s in scenarios.items()}, ub, lb, perf_counter() - start


def run(cls, n, gap=0.005):
    data = instance.from_argument(n).parse_instance()
    solver = cls(data)
    mp, sub, ub, lb, elapsed = solver.solve_benders(bound_gap=gap)
    label = "MultiBenders" if cls.multi else "SingleBenders"
    print(f"{label} {n}: LB={lb:.6f} UB={ub:.6f} "
          f"iterations={len(solver.history)} cuts={solver.cuts} "
          f"solver={solver.solver_seconds:.3f}s total={elapsed:.3f}s")
    for m in [mp, *sub.values()]:
        m.dispose()
