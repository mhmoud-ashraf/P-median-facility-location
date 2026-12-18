from InstanceReader import instance

scenarios = 100
instance_path = instance.from_count(scenarios).instance_path
inst = instance(instance_path).parse_instance()

if __name__ == "__main__":
    from Benders import run
    import MultiBenders
    import SingleBenders

    for solver in (SingleBenders, MultiBenders):
        run(solver.model, scenarios)
