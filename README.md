# Job shop scheduling: dispatching rules, a genetic algorithm and OR-Tools

Final project for a simulation course (Group 20, three people). My part was the algorithms: the OR-Tools
model and the genetic algorithm. The other two members built the FlexSim models and prepared the slides.

In a job shop, every job visits every machine once, in its own fixed order. The goal is to finish all jobs
as early as possible (minimum makespan). We compared five ways to decide which waiting job a machine
takes next, on public DMU benchmark instances, and ran the resulting schedules in FlexSim.

| Method | Idea |
| --- | --- |
| FIFO | Take the job that arrived first |
| LIFO | Take the job that arrived last |
| RemainTime | Take the job with the most processing time left |
| GA | Genetic algorithm. A chromosome lists job numbers; the k-th appearance of a job is its k-th operation |
| OR-Tools | CP-SAT model with interval variables and no-overlap constraints, 2-minute limit |

## Results

Makespan, lower is better. Both instances have 20 jobs and 15 machines. "Best known" is the upper bound
quoted in our report.

| Method | DMU01 | DMU44 |
| --- | ---: | ---: |
| FIFO | 3,511 | 4,914 |
| LIFO | 3,367 | 4,638 |
| RemainTime, as reported | 3,421 | 4,545 |
| RemainTime, corrected | **3,237** | **4,435–4,446** |
| GA | 3,173 (65 min) | 4,503 (450 min) |
| OR-Tools | 2,587 (2 min) | 3,591 (2 min) |
| Best known | 2,563 | 3,475 |

- OR-Tools was clearly the best: within 1% (DMU01) and 3.3% (DMU44) of the best known makespan in two minutes.
- The GA was slow, and on DMU44 the corrected RemainTime rule, which needs no search at all, is better.
  The GA evaluates every chromosome with Python loops and has no local search.

## Corrections to the report

The slides and the Word report are kept as they were submitted. Later checks found three problems:

1. **The RemainTime rule in the FlexSim models is wrong.** A job is moved to its next queue, and sorted there,
   before its remaining time is updated, and the update then subtracts the wrong operation. Simulating the rule
   with this mistake gives the reported 3,421 and 4,545; the correct rule gives the values in the table.
   The `.fsm` files still contain the mistake.
2. **OR-Tools on DMU44.** The report says 3,564, but no saved schedule has that value. The table uses 3,591, the
   full schedule saved in `OR_Tools.ipynb`. The order stored in the FlexSim model gives 3,646.
3. **"Optimal Schedule Length" in `OR_Tools.ipynb` is not proven optimal.** The solver stopped at the time limit,
   so the value is the best schedule found.

`algorithm/check_results.py` recomputes the three rules, the GA schedule for DMU01 and the OR-Tools schedule for
DMU44. FlexSim's choice between events at the same moment is not known, so the script lists every makespan that
random tie-breaking can give; all reported rule results are among them. The GA result for DMU44 and the OR-Tools
result for DMU01 are taken from the report and were not recomputed.

## Files

| Path | Contents |
| --- | --- |
| `algorithm/GA.ipynb` | Genetic algorithm (DMU01) |
| `algorithm/OR_Tools.ipynb` | CP-SAT model (DMU44) |
| `algorithm/check_results.py` | Recomputes the results above |
| `algorithm/DMU/` | Four DMU instances (01, 06, 44, 46); `out_*.txt` is the same data as a Python list |
| `algorithm/*.xlsx` | The same instances for the GA notebook (`rcmax_1` = DMU01, `rcmax_2` = DMU06, `cscmax_*` = DMU44 and 46) |
| `algorithm/turn_into.cpp` | Converts an instance to the Python list |
| `flexsim/` | FlexSim models, one per instance and method |
| `*.pptx`, `*.docx` | Slides and report (Chinese) |

## Run

```bash
python algorithm/check_results.py
```

This needs Python 3.9 or newer and no packages, and takes a few seconds. The notebooks need
`pip install jupyter numpy pandas openpyxl matplotlib ortools`; run them from inside `algorithm/`.

## Sources

- OR-Tools job shop example: <https://developers.google.com/optimization/scheduling/job_shop>
- GA reference: <https://github.com/wurmen/Genetic-Algorithm-for-Job-Shop-Scheduling-and-NSGA-II>, and course material
