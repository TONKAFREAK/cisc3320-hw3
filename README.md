# HW3 · CPU scheduler simulator

CISC 3320 Operating Systems

Use Python 3.10 or newer. No third-party packages are required.

```sh
python3 simulator.py --workload sample.csv --compare
python3 simulator.py --workload sample.csv --algorithm RR --quantum 2
```

The CSV identifies a process by name and gives its arrival, CPU burst and optional
priority. FCFS, SJF and Priority are non-preemptive. Earlier arrivals win ties,
then CSV order. Smaller priority values win. Round Robin defaults to two ticks.
MLFQ has three FIFO queues with 2, 4 and 8 ticks at the default quantum. Jobs start
in the first queue and demote after using their allotment. New arrivals preempt
lower queues, which keep their unused allotment. Every 20 ticks a global priority
boost returns ready jobs to the first queue and resets their allotments. The boost
interval is ten times the base quantum.

Turnaround is completion minus arrival. Waiting is turnaround minus CPU burst.
Response is first dispatch minus arrival. Each algorithm receives a fresh workload.

| Algorithm | Mean waiting | Mean turnaround | Mean response |
|---|---:|---:|---:|
| FCFS | 8.00 | 12.25 | 8.00 |
| SJF | 6.00 | 10.25 | 6.00 |
| RR | 6.00 | 10.25 | 2.25 |
| Priority | 7.25 | 11.50 | 7.25 |
| MLFQ | 5.00 | 9.25 | 1.25 |

The table uses the four-process workload designed for this project in `sample.csv`. On a separate synthetic
fixture with zero arrivals and bursts of 4, 8, 2, and 4, FCFS and SJF yield waiting
averages of 7.5 and 4.5. The Lecture 5 input is needed to verify its exact trace.
