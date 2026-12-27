"""Compare different numbers of buses, with and without holding."""

from statistics import mean

from model import CampusShuttle

ROUND_TRIP = 28.2  # minutes, driving and boarding, with the default settings


def mean_wait(n_buses, hold):
    """Return the mean wait in minutes over 10 runs of 600 minutes."""
    waits = []
    for seed in range(10):
        model = CampusShuttle(
            n_buses=n_buses,
            hold=hold,
            min_headway=0.99 * ROUND_TRIP / n_buses,
            rng=seed,
        )
        model.run_for(600)
        waits.append(mean(model.waits))
    return mean(waits)


if __name__ == "__main__":
    print("buses   mean wait without holding   with holding (min)")
    for n_buses in (2, 3, 4, 6, 8):
        print(
            f"{n_buses:5}   {mean_wait(n_buses, False):25.1f}"
            f"   {mean_wait(n_buses, True):12.1f}"
        )
