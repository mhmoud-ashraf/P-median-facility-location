"""Generate independent demand scenarios without replacing the benchmark files."""

from pathlib import Path

import numpy as np


class instance:
    def __init__(self, J, I, C, P, Omega, f, g, l, d, seed):
        self.J, self.I, self.C, self.P, self.Omega = J, I, C, P, Omega
        self.ranges = f, g, l, d
        self.seed = seed

    def generator(self):
        rng = np.random.RandomState(self.seed)

        def draw(bounds):
            return int(rng.randint(bounds[0], bounds[1] + 1))

        sites = range(1, self.J + 1)
        customers = range(1, self.I + 1)
        scenarios = range(1, self.Omega + 1)
        f, g, cost, demand = self.ranges
        self.f = {j: draw(f) for j in sites}
        self.g = {j: draw(g) for j in sites}
        self.l = {(i, j): draw(cost) for i in customers for j in sites}
        self.d = {(i, k): draw(demand) for i in customers for k in scenarios}
        self.p = {k: 1 / self.Omega for k in scenarios}
        return self

    def save_instance(self, path=None):
        target = Path(path or f"Instance_{self.Omega}.txt")
        with target.open("x") as stream:
            for name in ("J", "I", "C", "P", "Omega", "f", "g", "l", "d", "p"):
                print(name, "=", getattr(self, name), file=stream)
        return target


def course_instance(n, seed=1):
    return instance(6, 5, 30, 3, n, (5, 15), (1, 10), (1, 5), (5, 10), seed).generator()


if __name__ == "__main__":
    for n in (20, 100):
        print(course_instance(n).save_instance(f"Course_{n}.txt"))
