"""Recompute the results quoted in the README from the files in this folder.

Usage: python check_results.py      (Python 3.9+, no packages needed)

1. Dispatching rules: a small event simulation of FIFO, LIFO and RemainTime.
   FlexSim does not document which event it handles first when several happen at the same time, so each
   rule is run 1,000 times with random tie-breaking and every makespan that occurs is listed.
2. GA on DMU01 and OR-Tools on DMU44: read the schedules saved in the notebooks and check them.
"""
import heapq
import json
import random
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(name):
    """Jobs as lists of (machine, processing time), machines numbered from 0."""
    numbers = [int(v) for v in (HERE / "DMU" / f"{name}.txt").read_text(encoding="utf-8").split()]
    n_jobs, n_machines, rest = numbers[0], numbers[1], numbers[2:]
    pairs = list(zip(rest[::2], rest[1::2]))
    return [pairs[i * n_machines:(i + 1) * n_machines] for i in range(n_jobs)]


def simulate(jobs, rule, rng):
    """Makespan of one run. rule: "FIFO", "LIFO", "RemainTime as modelled" or "RemainTime corrected"."""
    remaining = [sum(time for _, time in job) for job in jobs]
    step = [0] * len(jobs)                       # index of each job's current operation
    queues = [[] for _ in jobs[0]]
    busy = [False] * len(queues)
    events, makespan = [], 0                     # events: (finish time, random tie-breaker, machine, job)

    def arrive(j):
        machine, time = jobs[j][step[j]]
        queue = queues[machine]
        if rule == "FIFO":
            place = len(queue)
        elif rule == "LIFO":
            place = 0
        else:                                    # longest remaining time first
            place = next((i for i, other in enumerate(queue) if remaining[other] < remaining[j]), len(queue))
        queue.insert(place, j)
        if rule == "RemainTime as modelled":     # the FlexSim model updates the label after the job was sorted,
            remaining[j] -= time                 # and subtracts the operation the job is now waiting for

    def start(machine, now):
        if queues[machine] and not busy[machine]:
            j = queues[machine].pop(0)
            busy[machine] = True
            heapq.heappush(events, (now + jobs[j][step[j]][1], rng.random(), machine, j))

    at_once = rng.random() < 0.5                 # does the first arrival start before the others have queued?
    for j in range(len(jobs)):
        arrive(j)
        if at_once:
            start(jobs[j][0][0], 0)
    for machine in range(len(queues)):
        start(machine, 0)
    while events:
        now, _, machine, j = heapq.heappop(events)
        makespan, busy[machine] = now, False
        if rule == "RemainTime corrected":       # update first, then join the next queue
            remaining[j] -= jobs[j][step[j]][1]
        step[j] += 1
        if rng.random() < 0.5:                   # the machine may take its next job before this one moves on
            start(machine, now)
        if step[j] < len(jobs[j]):
            arrive(j)
        if not events or events[0][0] > now:     # everything at this moment is done: idle machines start
            for k in range(len(queues)):
                start(k, now)
    return makespan


def order_makespan(jobs, orders):
    """Makespan when every machine processes the jobs in the given order; None if the orders block each other."""
    step, job_free, machine_free = [0] * len(jobs), [0] * len(jobs), [0] * len(orders)
    waiting = [list(order) for order in orders]
    moved = True
    while moved:
        moved = False
        for machine, order in enumerate(waiting):
            while order and step[order[0]] < len(jobs[order[0]]) and jobs[order[0]][step[order[0]]][0] == machine:
                j = order.pop(0)
                job_free[j] = machine_free[machine] = max(job_free[j], machine_free[machine]) + jobs[j][step[j]][1]
                step[j] += 1
                moved = True
    return None if any(waiting) else max(job_free)


def cell_text(notebook, index):
    cell = json.loads((HERE / notebook).read_text(encoding="utf-8"))["cells"][index]
    return "".join("".join(output.get("text", "")) for output in cell["outputs"])


def ga_orders():
    """Machine orders printed by the last cell of GA.ipynb (DMU01, jobs numbered from 1)."""
    lines = [line for line in cell_text("GA.ipynb", 14).splitlines() if line.strip()]
    return [[int(v) - 1 for v in re.findall(r"\d+", line)] for line in lines]


def ortools_schedule():
    """Schedule printed by OR_Tools.ipynb (DMU44): {(job, operation): (machine, start, end)}."""
    lines, schedule = cell_text("OR_Tools.ipynb", 6).splitlines(), {}
    for names, times in zip(lines, lines[1:]):
        if names.startswith("Machine"):
            machine = int(re.match(r"Machine (\d+)", names).group(1))
            tasks = re.findall(r"job_(\d+)_task_(\d+)", names)
            for (j, k), (start, end) in zip(tasks, re.findall(r"\[(\d+),(\d+)\]", times)):
                schedule[int(j), int(k)] = (machine, int(start), int(end))
    return schedule


def valid(jobs, schedule):
    """Every operation once, on the right machine, for the right time, in order, and no overlap on a machine."""
    if len(schedule) != sum(len(job) for job in jobs):
        return False
    for (j, k), (machine, start, end) in schedule.items():
        if (machine, end - start) != jobs[j][k] or (k and schedule[j, k - 1][2] > start):
            return False
    for machine in range(len(jobs[0])):
        times = sorted((start, end) for m, start, end in schedule.values() if m == machine)
        if any(nxt[0] < previous[1] for previous, nxt in zip(times, times[1:])):
            return False
    return True


if __name__ == "__main__":
    for name in ("dmu01", "dmu44"):
        jobs = load(name)
        print(name)
        for rule in ("FIFO", "LIFO", "RemainTime as modelled", "RemainTime corrected"):
            found = Counter(simulate(jobs, rule, random.Random(seed)) for seed in range(1000))
            print(f"  {rule}: {', '.join(str(v) for v in sorted(found))}")
    print("GA, dmu01, order saved in GA.ipynb:", order_makespan(load("dmu01"), ga_orders()))
    schedule = ortools_schedule()
    print("OR-Tools, dmu44, schedule saved in OR_Tools.ipynb:", max(end for _, _, end in schedule.values()),
          "valid" if valid(load("dmu44"), schedule) else "NOT VALID")
