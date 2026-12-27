"""Compare buses with and without holding over several seeds."""

from statistics import mean, stdev

from model import CampusShuttle

if __name__ == "__main__":
    print("hold   mean wait (min)   spread of gaps   finished trips")
    for hold in (False, True):
        runs = []
        for seed in range(20):
            model = CampusShuttle(hold=hold, rng=seed)
            model.run_for(600)
            runs.append(
                (mean(model.waits), model.headway_variation(), model.trips_finished)
            )
        waits, spreads, trips = zip(*runs, strict=True)
        print(
            f"{hold!s:5}  {mean(waits):5.2f} +/- {stdev(waits):4.2f}     "
            f"{mean(spreads):4.2f} +/- {stdev(spreads):4.2f}     {mean(trips):7.0f}"
        )
