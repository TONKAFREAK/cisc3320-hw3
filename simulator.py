"""HW3: deterministic, single-CPU scheduling with integer tick workloads."""

import argparse
import csv
from collections import deque
from dataclasses import dataclass
from statistics import mean


@dataclass(frozen=True)
class Process:
    name: str
    arrival: int
    burst: int
    priority: int = 0


@dataclass(frozen=True)
class Metrics:
    name: str
    waiting: int
    turnaround: int
    response: int


def _schedule(processes, algorithm, quantum):
    workload = list(processes)
    if len({process.name for process in workload}) != len(workload):
        raise ValueError("process names must be unique")
    if any(p.arrival < 0 or p.burst < 1 for p in workload):
        raise ValueError("arrivals must be nonnegative and bursts must be positive")
    quantum = 2 if quantum is None else quantum
    if quantum < 1:
        raise ValueError("quantum must be positive")

    incoming = deque(sorted(workload, key=lambda p: p.arrival))
    queues = [deque() for _ in range(3 if algorithm == "MLFQ" else 1)]
    remaining = {p.name: p.burst for p in workload}
    allotment = {}
    first_run = {}
    metrics = {}
    process = None
    level = budget = now = 0
    boost_interval = 10 * quantum
    while len(metrics) < len(workload):
        if process is None and not any(queues):
            now = max(now, incoming[0].arrival)
        while incoming and incoming[0].arrival <= now:
            queues[0].append(incoming.popleft())

        if algorithm == "MLFQ" and now and now % boost_interval == 0:
            allotment.clear()
            for queue in queues[1:]:
                queues[0].extend(queue)
                queue.clear()
            if process is not None:
                queues[0].append(process)
                process = None
        elif algorithm == "MLFQ" and process is not None and any(queues[:level]):
            # Resume the unused part of the current allotment after preemption.
            queues[level].appendleft(process)
            allotment[process.name] = budget
            process = None

        if process is None:
            level = next(index for index, queue in enumerate(queues) if queue)
            ready = queues[level]
            if algorithm in {"SJF", "Priority"}:
                process = min(ready, key=lambda p: p.burst if algorithm == "SJF" else p.priority)
                ready.remove(process)
            else:
                process = ready.popleft()
            budget = remaining[process.name]
            if algorithm in {"RR", "MLFQ"}:
                budget = allotment.pop(process.name, quantum * 2**level)
            first_run.setdefault(process.name, now)

        ticks = 1 if algorithm == "MLFQ" else min(budget, remaining[process.name])
        now += ticks
        budget -= ticks
        remaining[process.name] -= ticks
        if remaining[process.name] == 0:
            turnaround = now - process.arrival
            metrics[process.name] = Metrics(
                process.name, turnaround - process.burst, turnaround,
                first_run[process.name] - process.arrival,
            )
            process = None
        elif budget == 0:
            # At a quantum boundary, new arrivals enter before the expired job.
            while incoming and incoming[0].arrival <= now:
                queues[0].append(incoming.popleft())
            queues[min(level + 1, len(queues) - 1)].append(process)
            process = None

    return [metrics[p.name] for p in workload]


def fcfs(processes, quantum=None):
    return _schedule(processes, "FCFS", quantum)


def sjf(processes, quantum=None):
    return _schedule(processes, "SJF", quantum)


def round_robin(processes, quantum=None):
    return _schedule(processes, "RR", quantum)


def priority(processes, quantum=None):
    return _schedule(processes, "Priority", quantum)


def mlfq(processes, quantum=None):
    return _schedule(processes, "MLFQ", quantum)


SCHEDULERS = {"FCFS": fcfs, "SJF": sjf, "RR": round_robin, "Priority": priority, "MLFQ": mlfq}


def load_workload(path):
    with open(path, newline="", encoding="utf-8") as source:
        reader = csv.DictReader(source)
        if not {"name", "arrival", "burst"}.issubset(reader.fieldnames or ()):
            raise ValueError("CSV must contain name, arrival and burst columns")
        processes = []
        for row in reader:
            try:
                name = row["name"].strip()
                if not name:
                    raise ValueError("empty process name")
                processes.append(Process(name, int(row["arrival"]), int(row["burst"]),
                                         int(row.get("priority") or 0)))
            except (AttributeError, TypeError, ValueError) as error:
                raise ValueError(f"invalid process at CSV line {reader.line_num}") from error
    if not processes:
        raise ValueError("workload must contain at least one process")
    return processes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workload", required=True)
    parser.add_argument("--quantum", type=int, default=2)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--algorithm", choices=SCHEDULERS)
    mode.add_argument("--compare", action="store_true")
    args = parser.parse_args()
    try:
        processes = load_workload(args.workload)
        if args.compare:
            print(f"{'Algorithm':<12} {'Waiting':>10} {'Turnaround':>12} {'Response':>10}")
            for name, schedule in SCHEDULERS.items():
                records = schedule(processes.copy(), args.quantum)
                print(f"{name:<12} {mean(r.waiting for r in records):>10.2f} "
                      f"{mean(r.turnaround for r in records):>12.2f} "
                      f"{mean(r.response for r in records):>10.2f}")
        else:
            records = SCHEDULERS[args.algorithm](processes.copy(), args.quantum)
            print(f"{'Process':<12} {'Waiting':>10} {'Turnaround':>12} {'Response':>10}")
            for record in records:
                print(f"{record.name:<12} {record.waiting:>10} "
                      f"{record.turnaround:>12} {record.response:>10}")
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
