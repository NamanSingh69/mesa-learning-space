# Campus shuttle

Shuttle buses drive around a ring road with 12 stops. Students arrive at random, queue, and ride to another stop.

The buses start evenly spaced, but they bunch up. A late bus finds more students waiting, takes longer to board them and gets even later, while the bus behind it catches up. With `hold=True`, a bus that is too early and has free places waits at the stop until the gap to the bus before it is large enough.

## Result

Average of 20 runs of 600 minutes, with the default settings (`python experiment.py`):

| | Mean wait | Spread of the gaps between buses (0 is regular) | Finished trips |
|---|---|---|---|
| Without holding | 11.7 min | 1.56 | 3448 |
| With holding | 3.5 min | 0.09 | 3482 |

Holding does not always help. These are mean waits with one setting changed (20 runs each, +/- is the spread between runs):

| Changed setting | Without holding | With holding |
|---|---|---|
| `arrival_rate=0.8` | 12.5 +/- 1.5 | 8.9 +/- 1.7 |
| `bus_capacity=25` | 10.5 +/- 1.0 | 5.4 +/- 0.7 |
| `bus_capacity=20` | 22.6 +/- 4.7 | 28.8 +/- 5.2 |

With too little room on the buses, waiting at stops makes things worse. The buses start evenly spaced, so the numbers without holding would be higher in a longer run.

## Mesa features

- `Network` on a directed ring, with the stops as `FixedAgent` and the buses and students as `CellAgent`
- `schedule_event` for arrivals, boarding and driving, so nothing has to be checked every step
- `DataCollector`, with one row per minute

## Run

```bash
python experiment.py
pytest test_model.py
```

It needs the development version of Mesa 4.

## What I learned

(Naman writes this.)

AI use: (one sentence, agreed with Naman.)
