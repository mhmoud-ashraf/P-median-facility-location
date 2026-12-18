"""Direct deterministic equivalent, independent of the Benders implementation."""

import argparse

import gurobipy as gp
from gurobipy import GRB

from InstanceReader import instance


class model:
    def __init__(self, instance):
        self.data = instance

    def create_model(self):
        J, I, C, P, K, f, g, cost, demand, probability = self.data
        m = gp.Model("extensive_form")
        m.Params.OutputFlag = 0
        m.Params.MIPGap = 0
        m.Params.Threads = 4
        y = m.addVars(J, vtype=GRB.BINARY, name="y")
        w = m.addVars(J, name="w")
        x = m.addVars(I, J, K, name="x")
        m.setObjective(
            gp.quicksum(f[j] * y[j] + g[j] * w[j] for j in J)
            + gp.quicksum(probability[k] * cost[i, j] * demand[i, k] * x[i, j, k]
                          for i in I for j in J for k in K)
        )
        m.addConstrs((x[i, j, k] <= y[j] for i in I for j in J for k in K), name="link")
        m.addConstrs(
            (gp.quicksum(demand[i, k] * x[i, j, k] for i in I) <= w[j]
             for j in J for k in K), name="capacity"
        )
        m.addConstrs((x.sum(i, "*", k) == 1 for i in I for k in K), name="assignment")
        m.addConstrs((w[j] <= C * y[j] for j in J), name="opening")
        m.addConstr(y.sum() <= P, name="sites")
        m.update()
        return m

    def solve(self, scenarios=None, *, start=None):
        m = self.create_model()
        if start is not None:
            m.read(start)
        m.optimize()
        if m.Status != GRB.OPTIMAL:
            status = m.Status
            m.dispose()
            raise RuntimeError(f"Direct model did not solve to optimality (status {status})")
        return m

    def load(self, scenarios):
        return self.solve(start=f"Instance_{scenarios}.sol")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("scenarios", nargs="?", default="3", help="scenario count or input path")
    data = instance.from_argument(parser.parse_args().scenarios).parse_instance()
    with model(data).solve() as m:
        print(f"Objective: {m.ObjVal:.6f}, solver time: {m.Runtime:.3f}s")
        for v in m.getVars():
            if v.VarName.startswith("w[") and v.X > 1e-6:
                print(v.VarName, v.X)
