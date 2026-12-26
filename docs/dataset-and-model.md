# Dataset and graph model

## Moving AI inputs

The original archives are stored in the project root. Their members are copied byte-for-byte to the following directories. The archives remain the source of truth for these generated directories.

| Archive | Layout inside ZIP | Extraction target | Files |
| --- | --- | --- | ---: |
| `mapf-map.zip` | `*.map` | `dataset/maps/` | 33 |
| `mapf-scen-random.zip` | `scen-random/*.scen` | `dataset/scenarios_random/` | 825 |
| `mapf-scen-even.zip` | `scen-even/*.scen` | `dataset/scenarios_even/` | 825 |

The four focus layouts each have 25 Even files and 25 Random files, numbered 1 through 25. Source files and formats are published by Moving AI. [MAPF benchmark and downloads](https://movingai.com/benchmarks/mapf/index.html) · [Map and scenario specifications](https://movingai.com/benchmarks/formats.html)

| Warehouse | Width × height | Traversable cells | Blocked cells | Random pairs | Even pairs |
| --- | ---: | ---: | ---: | ---: | ---: |
| `warehouse-10-20-10-2-1` | 161 × 63 | 5,699 | 4,444 | 25,000 | 11,170 |
| `warehouse-10-20-10-2-2` | 170 × 84 | 9,776 | 4,504 | 25,000 | 12,230 |
| `warehouse-20-40-10-2-1` | 321 × 123 | 22,599 | 16,884 | 25,000 | 22,740 |
| `warehouse-20-40-10-2-2` | 340 × 164 | 38,756 | 17,004 | 25,000 | 24,990 |

### Maps and scenarios

An octile `.map` starts with `type octile`, `height H`, `width W`, and `map` on consecutive lines. The next H rows contain W cells each. `.` and `G` are traversable, and `T`, `@`, and `O` are blocked. The parser rejects any remaining characters, including `S` and `W`, whose terrain rules fall outside SWARM's binary model. The supplied archives use `.`, `T`, and `@`. The `octile` header identifies the input format. SWARM defines its legal moves separately.

A `.scen` starts with `version 1` or `version 1.0`. Each assignment row contains nine whitespace-separated fields in this order:

```text
bucket map_file width height start_x start_y goal_x goal_y source_distance
```

The parser checks map identity, dimensions, numeric fields, and bounds and traversability of both endpoints. `Scenario.select(N)` keeps the first N rows and checks uniqueness of starts and goals separately. A cell can be one robot's start and another robot's goal. An assignment can also start at its own goal.

The Moving AI distance field assumes diagonal moves of cost √2 and no corner cutting. For example, the first Even scenario for `warehouse-10-20-10-2-1` starts with `(69, 39)` to `(139, 11)`. Its supplied distance is `95.65685425` while its four-direction Manhattan lower bound is `98`. SWARM keeps the supplied field as metadata. [Moving AI scenario specification](https://movingai.com/benchmarks/formats.html)

## MAPF formulation

Let the grid have width W and height H. Let G = (V, E) be the undirected graph with one vertex per traversable cell and an edge between traversable cells at Manhattan distance 1. An `(x, y)` position uses zero-based coordinates measured rightward and downward from the top-left. Its value is stored at `grid[y, x]` in a NumPy Boolean array.

For k robots, robot i has start sᵢ, goal gᵢ, and trajectory pᵢ(t) for integer t ≥ 0. Time advances synchronously. At t = 0, pᵢ(0) = sᵢ. A step either follows an edge of G or waits at the current vertex. Movement and pre-arrival waiting each cost one time step. If robot i arrives at time Tᵢ, then pᵢ(t) = gᵢ for all t ≥ Tᵢ.

- A **vertex conflict** occurs if pᵢ(t) = pⱼ(t) for two distinct robots.
- An **edge swap** occurs if distinct robots at different cells exchange their positions in one step.
- A **feasible joint solution** reaches every goal, uses legal cells and steps, and avoids both conflict types. A following move into a cell vacated on the same tick is allowed when it satisfies both conflict rules.
- **Sum of costs** is Σᵢ Tᵢ. **Makespan** is maxᵢ Tᵢ. **Travel distance** counts actual moves. **Waiting time** counts wait steps before arrival. Persistent goal occupancy still affects feasibility.

The audit establishes that each endpoint pair in the focus dataset shares a four-connected component. Feasibility for several robots depends on their synchronized trajectories and will be checked with a trajectory validator in a later phase. [Stern et al., *Multi-Agent Pathfinding: Definitions, Variants, and Benchmarks* (2019)](https://www.cs.du.edu/~sturtevant/papers/stern-mapf.pdf)

## Graph representation and audit

For a valid origin, `Warehouse.neighbors` checks four offsets and yields only in-bounds, traversable cells. Every yielded destination differs by one cardinal step, and every graph neighbor corresponds to one checked offset. Each query therefore takes O(1) time and auxiliary space. The grid takes O(WH) space. Edges are implicit.

Map ingestion takes O(WH) time and space for a well-formed grid. For a scenario with B bytes and R rows, parsing takes O(B) time with O(B + R) peak space for the source, parsed lines, and records. Selecting a prefix of k rows takes O(k) time and space because it uses sets to check repeated starts and goals.

The audit scans the grid and labels connected components with a stack-based flood fill:

```text
for each traversable cell without a label:
    assign a new component label and push the cell onto a stack
    while the stack is nonempty:
        pop a cell
        label and push each of its unlabeled neighbors
for each scenario on this map:
    parse the assignments and check both endpoint sets for duplicates
    require equal component labels for each start and goal
```

A cell receives its label before it is pushed. Each cell is therefore processed once, all reached cells are connected to the seed, and every reachable cell is eventually processed. For each map, the grid scan and label construction take O(WH + |V| + |E|) time and O(|V|) auxiliary space. Subsequent component lookups take expected O(1) per endpoint.

## Reading for later phases

- David Silver, “Cooperative Pathfinding,” *AIIDE*, 2005. Cooperative space-time search and reservation-based planning. [AAAI proceedings](https://ojs.aaai.org/index.php/AIIDE/article/download/18726/18503/22369)
- Guni Sharon, Roni Stern, Ariel Felner, and Nathan R. Sturtevant, “Conflict-based search for optimal multi-agent pathfinding,” *Artificial Intelligence*, vol. 219, pp. 40–66, 2015. Two-level constraint search. [Publisher](https://www.sciencedirect.com/science/article/pii/S0004370214001386)
