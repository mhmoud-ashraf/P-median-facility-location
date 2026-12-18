import argparse

from Benders import Benders, run


class model(Benders):
    multi = False


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("scenarios", nargs="?", default="3", help="scenario count or input path")
    parser.add_argument("--gap", type=float, default=0.005, help="relative gap (default 0.005)")
    args = parser.parse_args()
    run(model, args.scenarios, args.gap)
