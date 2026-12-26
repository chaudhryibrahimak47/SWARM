# SWARM final presentation and viva notes

**Air University, Islamabad · Design and Analysis of Algorithms**

## Slide 1 — Why route coordination matters

Show two opposite-facing robots in a narrow aisle. Explain that individually shortest routes can intersect in space or swap cells in the same tick. State the research question about planning order and success within a fixed computing budget.

## Slide 2 — Model and data

- Four cardinal moves and waits on a synchronized grid.
- Vertex conflicts and opposite-direction swaps are forbidden. Goals remain occupied.
- Four Moving AI warehouses, 200 warehouse scenario files, and 171,130 audited endpoint pairs.
- Explain why Moving AI diagonal source distances are metadata for this project.

## Slide 3 — Single-agent baseline

Show the same 174-move assignment in all three algorithm cards. BFS and Dijkstra expanded 5,390 cells each, and A* expanded 2,778. Explain the queue, min-heap, and Manhattan heuristic. A shorter explored list in this instance did not change the optimal route cost.

## Slide 4 — Space-time planning and reservations

Diagram an intersection with two robots approaching at tick 1. Extend a cell label to `(x, y, tick)`. Show one wait action and the reverse-edge lookup. Explain that the validator reads the resulting trajectories independently of the reservation table.

## Slide 5 — Congestion-aware priority

Show the four score components and the weights 1, 2, 1 and 2. Explain that the static routes estimate pressure on a cell and timed conflicts. The score determines the planning order. The low-level planner is unchanged across all four priorities. Case-specific route choices can change the predicted congestion.

## Slide 6 — Experiment design and results

Use [the scalability figure](../results/figures/warehouse_scalability.png). Explain paired planner runs, two seeds, two repeats, and the 0.45-second reference deadline. Shortest-first solved 142 of 164 trials, fixed order 120, and longest-first and congestion-aware 104 each. On the 104 trials where every priority solved, congestion-aware beat fixed four times, matched it 70 times, and used more moves or waits 30 times.

## Slide 7 — CBS and small cases

Use [the CBS figure](../results/figures/small_cbs.png). Sketch a conflict-tree node with two children, each forbidding one robot's action. Explain the lower-bound argument for best-first sum-of-costs ordering and the 35-tick experiment horizon. All 12 sampled CBS attempts solved. The most demanding sample expanded 357 high-level nodes.

## Slide 8 — Live demonstration

In **Live simulation**, open the floor editor and enter:

```text
.....
TT.TT
```

Enter assignments `2,1,2,0` and `0,0,4,0` on separate lines. Set the horizon to 8. Run **Fixed order** to demonstrate the blocking choice, then **Longest first** to let the through-traffic pass first. Use **Step** to show the first robot waiting in the siding. Switch to **Conflict-Based Search** to show the seven-tick sum-of-costs optimum. The experiment page provides the CSV and seeded reproduction commands if a live demonstration is unavailable.

## Slide 9 — Conclusions and limitations

- Priority choice changes the rate of successful plans and their cost.
- The default congestion score had mixed outcomes in the recorded sample.
- CBS provides optimal bounded results for small cases, with increasing search effort.
- The findings reflect the selected seeds, static point-robot model, and compute budget.

## Viva prompts

| Question | Points to explain |
| --- | --- |
| Why is Manhattan valid? | Each legal move reduces it by at most one, and obstacles can only lengthen a route. A wait leaves it unchanged. |
| Why add time to a state? | The same floor cell may be blocked now and legal one tick later. States with equal cells and different ticks have distinct futures. |
| What prevents two robots swapping positions? | At the arrival tick, check whether the reverse directed move is reserved. A CBS swap branches on both directed moves. |
| Why is prioritized planning incomplete? | Reservation insertion never revisits a higher-priority choice. A robot can park where another needs to cross. |
| Why does CBS minimize sum of costs? | The low-level routes lower-bound each constraint set. The heap expands that lower bound first and the branches cover every valid resolution. State the horizon and timeout conditions. |
| How did you validate the algorithms? | Check legal trajectories and conflicts independently. Compare single-agent costs with Floyd–Warshall and small CBS costs with exhaustive joint-state search. |
| Did the proposed score improve performance? | Its cost improved on some paired cases, tied on many, and worsened on others. Shortest-first had the highest recorded solve rate. |
