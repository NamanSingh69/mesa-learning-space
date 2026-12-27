"""Shuttle buses on a ring road of a campus.

Buses start evenly spaced. A late bus finds more students waiting, needs longer
to board them and gets later still, while the bus behind it catches up. With
``hold=True`` a bus with free places waits at a stop until the gap to the bus
before it is large enough again.

One time unit is one minute.
"""

import networkx as nx

from mesa import DataCollector, Model
from mesa.discrete_space import CellAgent, FixedAgent, Network


class Stop(FixedAgent):
    """A bus stop where students arrive at random and queue."""

    def __init__(self, model, cell):
        """Create a stop and schedule its first student."""
        super().__init__(model)
        self.cell = cell
        self.queue = []
        self.last_departure = None
        self.headways = []
        self._schedule_next_student()

    def _schedule_next_student(self):
        gap = self.model.random.expovariate(self.model.arrival_rate)
        self.model.schedule_event(self.add_student, after=gap)

    def add_student(self):
        """Let one student join the queue and schedule the next one."""
        self.queue.append(Student(self.model, self.cell))
        self._schedule_next_student()

    def record_departure(self):
        """Store the time since the bus before left this stop."""
        if self.last_departure is not None:
            self.headways.append(self.model.time - self.last_departure)
        self.last_departure = self.model.time


class Student(CellAgent):
    """A student who waits for a bus and rides to another stop."""

    def __init__(self, model, cell):
        """Create a student at a stop with a random destination."""
        super().__init__(model)
        self.cell = cell
        self.arrived = model.time
        others = [c for c in model.stops_in_order if c is not cell]
        self.destination = model.random.choice(others)


class Bus(CellAgent):
    """A bus that drives around the ring and serves every stop."""

    def __init__(self, model, cell):
        """Create a bus at a stop and let it start serving it at once."""
        super().__init__(model)
        self.cell = cell
        self.riders = []
        self.model.schedule_event(self.arrive, after=0)

    @property
    def stop(self):
        """The stop this bus is at, or was at last."""
        return self.model.stop_at[self.cell]

    def arrive(self):
        """Let the riders for this stop get off, then start boarding."""
        leaving = [s for s in self.riders if s.destination is self.cell]
        self.riders = [s for s in self.riders if s.destination is not self.cell]
        for student in leaving:
            self.model.trips_finished += 1
            student.remove()
        self.board_next()

    def board_next(self):
        """Board one student, or leave when nobody waits or the bus is full."""
        queue = self.stop.queue
        if queue and len(self.riders) < self.model.bus_capacity:
            student = queue.pop(0)
            self.model.waits.append(self.model.time - student.arrived)
            student.cell = None  # on the bus, no longer at the stop
            self.riders.append(student)
            self.model.schedule_event(self.board_next, after=self.model.boarding_time)
        else:
            self.leave_or_hold()

    def leave_or_hold(self):
        """Leave now, or wait until the gap to the bus before is large enough."""
        last = self.stop.last_departure
        full = len(self.riders) >= self.model.bus_capacity
        if self.model.hold and not full and last is not None:
            earliest = last + self.model.min_headway
            if earliest > self.model.time:
                self.model.schedule_event(self.board_next, at=earliest)
                return
        self.depart()

    def depart(self):
        """Drive to the next stop."""
        self.stop.record_departure()
        noise = self.model.random.uniform(0.8, 1.2)
        self.model.schedule_event(
            self.reach_next_stop, after=self.model.travel_time * noise
        )

    def reach_next_stop(self):
        """Move to the next stop on the ring."""
        self.cell = self.model.next_stop[self.cell]
        self.arrive()


def count_waiting(model):
    """Count the students at the stops."""
    return sum(len(stop.queue) for stop in model.stop_at.values())


def count_riding(model):
    """Count the students on the buses."""
    return sum(len(bus.riders) for bus in model.agents_by_type[Bus])


def count_stops_with_a_bus(model):
    """Count the stops that a bus is at or left last; few of them means bunching."""
    return len({bus.cell for bus in model.agents_by_type[Bus]})


class CampusShuttle(Model):
    """Buses, stops and students on a ring road."""

    def __init__(
        self,
        n_stops=12,
        n_buses=4,
        arrival_rate=0.5,
        travel_time=2.0,
        boarding_time=0.1,
        bus_capacity=40,
        hold=False,
        min_headway=7.0,
        rng=None,
    ):
        """Create the ring with evenly spaced buses.

        Args:
            n_stops: Number of stops on the ring.
            n_buses: Number of buses, at most one per stop at the start.
            arrival_rate: Students per minute at each stop.
            travel_time: Mean minutes between two stops.
            boarding_time: Minutes for one student to board.
            bus_capacity: Largest number of riders on one bus.
            hold: Whether a bus that is too early waits at the stop.
            min_headway: Smallest gap in minutes that a holding bus keeps.
            rng: Seed or random number generator.
        """
        super().__init__(rng=rng)
        if n_stops < 2:
            raise ValueError("n_stops must be at least 2")
        if not 0 < n_buses <= n_stops:
            raise ValueError("n_buses must be between 1 and n_stops")
        self.arrival_rate = arrival_rate
        self.travel_time = travel_time
        self.boarding_time = boarding_time
        self.bus_capacity = bus_capacity
        self.hold = hold
        self.min_headway = min_headway
        self.waits = []
        self.trips_finished = 0

        ring = nx.cycle_graph(n_stops, create_using=nx.DiGraph)
        self.ring = Network(ring, random=self.random)
        self.stops_in_order = [self.ring[i] for i in range(n_stops)]
        self.next_stop = dict(
            zip(
                self.stops_in_order,
                self.stops_in_order[1:] + self.stops_in_order[:1],
                strict=True,
            )
        )
        self.stop_at = {cell: Stop(self, cell) for cell in self.stops_in_order}
        for i in range(n_buses):
            Bus(self, self.stops_in_order[i * n_stops // n_buses])

        self.datacollector = DataCollector(
            model_reporters={
                "waiting": count_waiting,
                "riding": count_riding,
                "stops with a bus": count_stops_with_a_bus,
            },
            agenttype_reporters={Bus: {"stop": "cell.coordinate"}},
        )
        self.datacollector.collect(self)

    def step(self):
        """Collect data once per minute; everything else happens in events."""
        self.datacollector.collect(self)

    def headway_variation(self):
        """Spread of the gaps between buses: 0 is perfectly regular."""
        gaps = [g for s in self.stop_at.values() for g in s.headways]
        mean = sum(gaps) / len(gaps)
        return (sum((g - mean) ** 2 for g in gaps) / len(gaps)) ** 0.5 / mean
