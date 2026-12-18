from ast import literal_eval
from math import isclose
from pathlib import Path


class instance:
    def __init__(self, instance_path):
        self.instance_path = Path(instance_path)

    @classmethod
    def from_count(cls, n):
        return cls(Path(__file__).with_name(f"Instance_{n}.txt"))

    @classmethod
    def from_argument(cls, value):
        return cls.from_count(int(value)) if str(value).isdigit() else cls(value)

    def parse_instance(self):
        rows = {}
        for line in self.instance_path.read_text().splitlines():
            if line.strip():
                name, value = line.split("=", 1)
                rows[name.strip()] = literal_eval(value.strip())
        J, I, K = [list(range(1, rows[name] + 1)) for name in ("J", "I", "Omega")]
        f, g, cost, d, p = (rows[name] for name in ("f", "g", "l", "d", "p"))
        if not J or not I or not K or any(d[i, k] <= 0 for i in I for k in K):
            raise ValueError("Expected nonempty sets and positive demand")
        if any(p[k] < 0 for k in K) or not isclose(sum(p[k] for k in K), 1):
            raise ValueError("Invalid scenario probabilities")
        if any(cost[i, j] < 0 for i in I for j in J):
            raise ValueError("Expected nonnegative service costs")
        return J, I, rows["C"], rows["P"], K, f, g, cost, d, p
