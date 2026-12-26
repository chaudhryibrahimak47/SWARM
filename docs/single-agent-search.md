# Single-agent search

SWARM searches a warehouse graph G = (V, E). V is the set of traversable grid cells and E is the set of legal cardinal edges. A valid path p = (v₀, …, vₖ) starts at s, ends on first arrival at g, and moves along one legal edge at each step. Its cost is the sum of its edge costs. With unit costs the cost is k, and the start-at-goal path costs zero. The independent validator checks the endpoints, all cells, and every displacement using coordinates and the floor mask. It uses no search queue, parent pointers, or neighbor enumeration.

All three solvers expose a path, cost, and the order in which they accept nodes from the frontier. The reported expansion count includes the accepted goal and excludes stale heap entries. Invalid endpoints raise `ValueError`. Exhausting the frontier yields `path=None` and `cost=None`.

Let n = |V| and m = |E|, counting each legal direction separately when edges have different costs. Every warehouse cell has at most four outgoing edges, so m ≤ 4n. Bounds below include storing the explored order and reconstructing the returned route. They use expected constant-time hash table operations.

## Breadth-first search

**Design.** Uninformed graph traversal by increasing number of moves. A FIFO deque stores discovered cells still to be processed. A dictionary records each discovered cell's parent and doubles as the membership set.

```text
enqueue start and set its parent to null
while the queue is nonempty:
    remove the oldest cell
    if it is the goal, reconstruct the route through the parents
    for each neighbor that has no parent record:
        set its parent to the current cell and enqueue it
return unreachable
```

**Invariant.** The queue processes cells in nondecreasing distance from the start. Every neighbor queued from layer d belongs to layer d + 1, and any neighbor with a shorter route would have been discovered from an earlier layer. The first parent chain to a cell therefore has minimum length. Each reachable cell is eventually processed or the search returns a goal first.

**Complexity.** O(n + m) time and O(n) auxiliary space. BFS is complete on finite graphs and optimal for equal positive edge costs.

## Dijkstra's algorithm

**Design.** Greedy shortest-path search. A min-heap orders frontier records by the best known path cost g(v). Dictionaries record costs and parents. Each improvement adds a new heap record, and a popped record is skipped if its stored cost differs from the current best cost. Equal priorities are broken by insertion order.

```text
best[start] = 0 and parent[start] = null
push start with priority 0
while the heap is nonempty:
    pop cell u with its stored g value
    skip u if this g differs from best[u]
    if u is the goal, reconstruct the route through the parents
    for each legal successor v:
        candidate = best[u] + cost(u, v)
        if candidate improves best[v]:
            record candidate and u as its parent and push v with priority candidate
return unreachable
```

**Invariant.** When the minimum current record for u is removed, its cost is final. If a cheaper path reached u, its first unsettled vertex would have been discovered by relaxing the edge from its settled predecessor. Nonnegative remaining edges imply that vertex's tentative cost would be smaller than u's, contradicting the heap choice. Strict improvements prevent zero-cost cycles from repeatedly adding equal-cost records. [Dijkstra's original paper](https://www.cs.utexas.edu/~EWD/ewd08xx/EWD841a.PDF)

**Complexity and scope.** O(n + m log(2 + m)) time and O(n + m) auxiliary space with lazy heap entries. On the warehouse grid these bounds simplify to O(n log(2 + n)) and O(n). The search is complete and optimal for finite nonnegative weights under the numeric model. The Python API accepts an optional map from directed edges to integer or floating-point costs. Missing edges cost one. The solver verifies every supplied override before search. Floating-point comparisons use Python arithmetic, and exhaustion after encountering an unrepresentable sum raises a numerical error.

## A* search

**Design.** Heuristic best-first search. The heap orders cells by f(v) = g(v) + h(v), where g(v) is the best known cost from the start and h(v) = |xᵥ − x𝓰| + |yᵥ − y𝓰| is the Manhattan distance to the goal. A* uses the same heap, parent, relaxation, and tie-breaking rules as Dijkstra.

```text
best[start] = 0 and parent[start] = null
push start with priority Manhattan(start, goal)
while the heap is nonempty:
    pop cell u with its stored g value
    skip u if this g differs from best[u]
    if u is the goal, reconstruct the route through the parents
    for each legal successor v:
        candidate = best[u] + 1
        if candidate improves best[v]:
            record candidate and u as its parent
            push v with priority candidate + Manhattan(v, goal)
return unreachable
```

**Invariant.** Traversing a cardinal edge reduces Manhattan distance by at most one. Hence h(u) ≤ 1 + h(v) for every edge and h(goal) = 0. The heuristic is consistent and is a lower bound on the remaining cost. Equivalently, reweighting each edge to 1 + h(v) − h(u) gives nonnegative weights. Each path's reweighted cost differs from g + h by the constant −h(start). The heap therefore settles vertices as Dijkstra would under those weights, and minimizing the reweighted cost to the goal also minimizes the original cost. [Hart, Nilsson, and Raphael's A* paper](https://ieeexplore.ieee.org/abstract/document/4082128/authors)

**Complexity and scope.** The same worst-case bounds as heap-based Dijkstra apply. The heuristic can reduce the portion of the graph explored. A* is complete and returns an optimal route for this finite unit-cost grid. FIFO tie-breaking can still expand many cells with equal f values. Obstacles may make Manhattan distance a weak estimate. Dijkstra's optional weighted mode has a separate API because Manhattan consistency here relies on unit costs.

## Comparison method

- All solvers receive the same in-memory map and the same assignment. Movement costs are one. The benchmark's source distance is recorded in the scenario metadata under its diagonal model. [Moving AI format specification](https://movingai.com/benchmarks/formats.html)
- Each solver runs once before measurement. SWARM validates each returned route, checks its unit cost, and checks agreement on the cost or unreachable outcome. These checks run outside the timing trials.
- Runtime is the median of repeated `perf_counter_ns` measurements. The first solver rotates deterministically across trials. Map loading, validation, memory tracing, and chart rendering are outside the measured interval.
- Peak memory comes from a distinct `tracemalloc` run for each solver. The result includes traced Python allocations for the algorithm and its output. OS memory and native allocations outside Python's tracer are outside this measurement. Use the command-line runner for a quieter process when collecting report data.
- Search effort and route length are deterministic for the fixed inputs and traversal order. Measured runtime varies with hardware and system load. The benchmark here compares one assignment at a time. [Measured examples and reproduction commands](../PROJECT_STATUS.md)
