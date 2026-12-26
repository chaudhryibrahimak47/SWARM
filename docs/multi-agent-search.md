# Multi-agent planning and validation

SWARM uses the grid graph and conflict rules in the [dataset and model guide](dataset-and-model.md). Let V be the number of traversable cells, E the number of directed cardinal transitions, K the number of robots, H the maximum arrival tick, and L the total length in cells of all preliminary static routes. An edge swap uses the same arrival tick for both directions. Arriving at a goal makes that cell absorbing, including a robot that starts at its goal. A wait costs one before arrival and contributes to sum of costs. Post-arrival occupancy continues to affect conflicts.

## Space-Time A*

Construct the implicit directed graph of states `(cell, tick)` for ticks 0 to H. A transition moves one cardinal cell or waits, then advances one tick. Every transition costs one. The heuristic is Manhattan distance to the goal. The heap orders states by `tick + Manhattan`. Ties prefer larger ticks, followed by insertion order. Parents reconstruct a path when the search accepts a goal state.

```text
insert (start, 0) if its vertex is available
while the min-heap has states and the deadline is open:
    pop (cell, tick) with minimum f
    if cell is the goal:
        return its parent chain if it can remain forever here
        otherwise discard this state
    for target in cardinal neighbors and the wait action:
        reject blocked vertices and reverse-edge swaps at tick + 1
        reject this robot's forbidden vertices and directed transitions
        insert a previously unseen legal state if tick + 1 + h(target) <= H
return the applicable timeout, horizon or exhaustion status
```

The reservation table uses hashed vertex and directed edge keys indexed by tick. Permanent occupancy maps goals to arrival times. A last-visit dictionary makes future goal eligibility an expected constant-time query. A vertex reservation covers its precise tick. A reverse-edge lookup prevents swaps while allowing a following robot to enter a cell that another robot vacates in the same step. CBS adds per-robot vertex or directed edge constraints without reserving other robots wholesale.

The invariant is that each queued state has a legal prefix of cost equal to its tick. All prefixes ending in the same state have the same cost and the same future decisions. Manhattan is consistent because the heuristic falls by at most one for a move and stays constant for a wait. The first popped goal that is safe indefinitely therefore has minimum arrival time under the fixed restrictions and horizon. An admissible lower bound supports the `tick + h > H` cutoff. Goal states that would require leaving later are discarded. The implementation uses cooperative deadline checks and returns no path after a timeout.

The time-expanded graph has at most `(H + 1)V` states and `H(E + V)` transitions. For this implementation each state enters the heap at most once. The worst-case time is O((H+1)V log(2+(H+1)V) + H(E+V)), with expected constant-time hash lookups. Search space is O((H+1)V) plus reservations and constraints. Cooperative search with reservations is described in the AIIDE paper. [Silver, *Cooperative Pathfinding*](https://ocs.aaai.org/Papers/AIIDE/2005/AIIDE05-020.pdf)

## Prioritized planning

```text
choose a total order of the input robots
start with an empty reservation table
for robot in order:
    run Space-Time A* with the shared deadline and current reservations
    return the reported failure if a path is unavailable
    reserve the route and its permanent destination
validate the complete set of trajectories and return it
```

Fixed order uses scenario row order. Shortest-first and longest-first sort by static A* path length and break ties by input order. The reservation invariant is that planned paths share neither a cell at the same tick nor a swapped edge. Each insertion preserves it by checking the preceding routes and permanent goal occupancy. The final independent validator checks the invariant again against the trajectories. An early route choice can block later robots, so this greedy strategy is incomplete and has no global optimality guarantee.

Sequential planning performs at most K low-level searches, holds O(K(H+1)) reservation entries, and reuses low-level search memory. Distance-based ordering additionally performs K static A* calls and a stable O(K log K) sort. A complete output incurs an expected O(S + K(H+1)) validator cost for S explicit trajectory cells when the plan is conflict-free.

## Congestion-aware priority

Compute static shortest routes with A*, then rank robots by descending score. For robot i, let `Pᵢ` contain `nᵢ` cells, `dᵢ = nᵢ − 1`, and `dmax` be the maximum static distance. Let `traffic(v)` count preliminary routes containing v, and let `riskᵢ` count ticks with either a same-cell encounter or a reverse-edge encounter in the preliminary routes. Only explicit preliminary route cells contribute to that prediction. Final reservations still include parked robots indefinitely.

```text
D = dᵢ / max(1, dmax)
O = sum(traffic(v) - 1 for v in Pᵢ) / (nᵢ * max(1, K - 1))
B = count(v in Pᵢ with floor degree <= 2) / nᵢ
C = riskᵢ / nᵢ
score = w_distance * D + w_overlap * O + w_bottleneck * B + w_conflicts * C
```

Default weights are `(1, 2, 1, 2)`. Equal scores prefer the longer static route and then the original row order. In addition to static searches, sparse visit counts over positions, ticks and moves give expected O(L + K log K) time and O(L + K) space for ranking. A low-degree cell is a local aisle proxy. Several static shortest routes may tie, and the chosen route can change the estimate. The score is an experimental ordering heuristic with the same feasibility and optimality limits as ordinary prioritized planning.

## Conflict-Based Search

```text
find a shortest individually feasible route for every robot at the root
push the root ordered by sum of individual arrival ticks
while the conflict tree heap is nonempty and the deadline is open:
    pop a minimum-cost constraint set with its routes
    return the routes if independent validation finds no conflicts
    select the earliest detected conflict
    branch by forbidding one involved robot's action in each child
    replan only the constrained robot in each child
    push each feasible, previously unseen constraint set by sum of costs
return the applicable search limit or exhaustion status
```

A vertex conflict creates two separate bans on the shared cell and tick. A swap creates two bans on directed transitions in opposite directions. Any collision-free alternative must satisfy at least one ban. Each node's independently shortest routes give a lower bound on every solution satisfying its constraints. The min-heap therefore returns a minimum sum-of-costs solution among routes within H if it reaches a conflict-free node before timeout. A solved plan whose total cost is at most H is also globally optimal under this model, since any strictly cheaper plan must have each arrival by H. A smaller horizon or timeout limits the guarantee. Fixed-horizon exhaustion is distinct from a proof that an unrestricted instance is infeasible.

Let Q = O(K((H+1)V + HE)) be the universe of potential vertex and directed edge bans and N be the conflict-tree nodes processed. N can be exponential in Q. Each expanded node scans O(K(H+1)) positions until a conflict, and creates at most two constrained low-level searches. Constraint sets and route dictionaries are stored per queued node. A loose total memory bound is O(N(Q + K(H+1)) + (H+1)V). Finding optimal MAPF plans is computationally hard in general. The bounded implementation targets small fleets. [Sharon et al., *Conflict-based search for optimal multi-agent pathfinding*](https://www.movingai.com/papers/sharon2015cbsjournal.pdf) · [Stern et al., MAPF definitions and benchmarks](https://www.cs.du.edu/~sturtevant/papers/stern-mapf.pdf)

## Correctness and measurements

- The path validator checks identifiers, ordered endpoints, legal cells, cardinal displacements, waits, and the first-arrival rule. The conflict detector checks occupancy and opposing edges at each synchronized tick, padding completed paths at their goals. With C reported pair conflicts the scan uses expected O(K(H+1) + C) time. Output statuses with no complete plan leave route quality metrics empty.
- Tests compare CBS with exhaustive joint-state uniform-cost search on all 144 ordered two-robot assignments of an open 2 × 2 grid and a narrow aisle with a siding. Tests cover vertex collisions, edge swaps, waits, permanent goal occupancy, impossible goals, horizon exhaustion, and timeout.
- Independent A* is a demonstration of uncoordinated paths. Its conflicting output can be inspected during playback. The fleet comparison only reports route quality for valid solutions.
- The experiment runner pairs planners on identical cases. Allocation profiling runs separately and is reported when it reproduces the untraced result. Runtime includes static ordering searches, planning and final validation. Trajectory metrics are computed after the timing interval. [Experiment protocol](experiments.md)
