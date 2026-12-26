# Abstract
SWARM compares seven search and coordination methods on four Moving AI warehouses and controlled floors. A* matched BFS and Dijkstra on both tested costs and expanded fewer cells. Of 164 attempts per priority order, shortest-first solved 142, fixed 120, and longest-first and congestion-aware 104 each. Congestion ordering helped in a corridor but more often increased paired costs against fixed order. Conflict-Based Search solved its 12 bounded small-fleet attempts.

@small **Index terms** — Multi-agent pathfinding, warehouse robotics, A*, reservation tables, CBS.
@toc

# 1. Introduction
Warehouse robots share aisles, intersections and service cells. Teams can execute several assignments together only if their route timings are compatible. SWARM makes that constraint explicit through four-connected, synchronous grid planning and replay. It applies CS-322 concepts such as graph traversal, heaps, greedy choice, admissible heuristics and combinatorial search to reproducible navigation problems.

# 2. Problem Description
Static shelves narrow the legal floor graph. A vertex conflict places two robots in the same cell at one tick; a swap sends them across the same edge in opposite directions. A parking goal can permanently block a corridor. A wait may resolve a crossing but delays arrival. Narrow aisles reduce detours, increasing the chance of blocked orders or deadlock. More robots add interactions and higher search effort. Independent shortest paths ignore all of these timed interactions.

@figure collisions.png|1. Vertex conflict, opposing swap and shared aisle. A′ and B′ indicate goals.|4.55

# 3. Project Objectives and Research Questions
Build and independently validate a benchmark loader, static and fleet planners, synchronized playback, and paired experiments. **RQ1** How does Manhattan A* affect static effort? **RQ2** Which fleet orders solve more cases? **RQ3** What changes as the population grows? **RQ4** How do geometry and scenario family affect workload? **RQ5** When does congestion ordering help? **RQ6** What are the runtime, allocation and route-quality trade-offs?

# 4. Literature Review
BFS processes unit-cost graphs in distance layers [1]. Dijkstra’s greedy settlement extends shortest paths to nonnegative weights [2]. Hart et al. show how admissible heuristic guidance can preserve optimality [3]. Silver’s Cooperative A* adds space-time reservations [4]. Ma et al. search over partial priority orders and show why the choice of order matters [5]. SWARM evaluates fixed total orders and a path-feature score. Sharon et al.’s CBS branches on conflicts and replans affected agents [6]. Stern et al. distinguish collision models, stay-at-target policies, objectives and benchmarks [7]. The Moving AI catalog supplies shared layouts and scenarios [8].

@page
# 5. Dataset
The three supplied ZIPs contain 33 maps and 825 files per scenario family. SWARM verified all 1,683 extracted members. The warehouse subset has 25 Random and 25 Even files per layout, totaling 200 files and 171,130 validated endpoint pairs.

@table 2. Four supplied benchmark warehouses and their scenario records.
Layout ID|Size|Free|Blocked|Random pairs|Even pairs
warehouse-10-20-10-2-1|161 × 63|5,699|4,444|25,000|11,170
warehouse-10-20-10-2-2|170 × 84|9,776|4,504|25,000|12,230
warehouse-20-40-10-2-1|321 × 123|22,599|16,884|25,000|22,740
warehouse-20-40-10-2-2|340 × 164|38,756|17,004|25,000|24,990
@end

@figure warehouse-masks.png|2. Actual parsed floor masks. Dark cells are blocked terrain.|4.15

@small **Map format [9].** The first warehouse begins with “type octile”, “height 63”, “width 161”, and “map”, then 63 rows of 161 symbols. The top row consists of T. SWARM treats . and G as passable and @, O and T as blocked.
@small **Scenario format [9].** Random file 1 begins “version 1”. Its first row is “40 warehouse-10-20-10-2-1.map 161 63 143 57 10 16 160.52691193” (bucket, filename, W, L, start, goal, reference distance). The reference allows weighted diagonal moves. This assignment costs 174 cardinal moves in SWARM.
@small **Intake.** Extraction preserves names and row ordering. Parsing validates map identity, shape, symbols and in-bounds traversable endpoints. Scenario number selects a file and population k selects its first k rows. Fleets require distinct IDs, starts and goals. The app also supports a supplied training floor, edited obstacle grids and seeded assignment generation.

# 6. Mathematical Problem Formulation
G=(V,E) has n traversable cells and m directed cardinal edges. Positions are zero-based (x,y) on grid[y,x]. For k robots with starts sᵢ and goals gᵢ, pᵢ(t) is position at integer tick t. H caps arrival. Every move or wait costs one tick.

@eq (1)|E = {(u,v)∈V² ∣ ‖u−v‖₁=1},  p_i(0)=s_i,  p_i(t+1)∈{p_i(t)}∪N(p_i(t))
@eq (2)|τ_i=min{t ∣ p_i(t)=g_i},    p_i(t)=g_i  for  t≥τ_i
@eq (3)|p_i(t)≠p_j(t),    ¬(p_i(t)=p_j(t+1) ∧ p_i(t+1)=p_j(t))  for  i≠j
@eq (4)|SOC=Σ_i τ_i,   M=max_i τ_i,   D=Σ_i Σ_{t<τᵢ} 1[p_i(t+1)≠p_i(t)],   W=SOC−D
@small Vertex bans specify (cell, tick); edge bans specify (source, target, arrival tick). Constraints (2)–(3) enforce absorbing goals and collision-free execution. SOC is sum of costs, M is makespan, D counts moves, and W counts pre-arrival waits.

@page
# 7. System Architecture and Methodology
The parser yields a Boolean warehouse mask and an ordered scenario. Dispatch selects a planner. The planner reads the graph and maintains reservation or CBS constraints as applicable. The independent validator consumes the resulting paths and original assignments. Valid trajectories feed synchronized replay and matched quality analysis. Failed attempts still contribute status and elapsed time.

@figure architecture.png|3. Input, planning, validation, replay and experiment components.|4.52
@figure methodology.png|4. Scenario-to-results flow with separate timing and allocation runs.|4.30

@small Python implements the searches. NumPy stores masks, pandas handles trial data, Plotly renders interactive views and Matplotlib creates figures. Streamlit fragments maintain playback [10]. Core and experiment modules are importable independently of the UI.

# 8. Data Structures and Design Techniques
@table 3. Algorithm design concepts in SWARM.
Representation|Use|Computational role
Graph and matrix|Four cardinal offsets in a Boolean floor array.|O(1) neighbors per cell. O(width × height) mask.
FIFO deque and dictionary|BFS queue with one parent per discovered cell.|O(n+m) traversal.
Heaps and keyed maps|Dijkstra/A* frontier, best costs and CBS node costs.|Logarithmic heap operations, expected O(1) lookup.
Reservations and sets|Timed vertices, reverse edges, and goal arrivals.|Sparse storage and hashed legality checks.
Stable sort and greedy choice|Rank paths and reserve sequentially.|O(k log k) sort plus one timed search per robot.
Constraint tree|Split conflicts and replan one agent.|Systematic search with exponential worst case.
@end

@page
# 9. Algorithm Design, Pseudocode and Analysis
@small Use n=|V|, m=|E|≤4n, k robots and horizon H. A practical static heap bound is A=n+m log(2+m). Set T=(H+1)n, U=H(m+n), and B=T log(2+T)+U. Bounds exclude the shared grid and assume expected constant-time hash operations.

### 9.1 Breadth-First Search
@small **Overview and working.** The FIFO deque accepts cells by hop count. Store the first discovered parent and reconstruct at the goal.
@code
queue ← [start]; parent[start] ← nil
while queue: pop oldest u; if goal, return its parent chain
    for each undiscovered neighbor v: parent[v] ← u; append v
return unreachable
@end
@small **Dry run.** Figure 5 accepts start, north, south, east, two detour cells, then goal. Route length is two. **Correctness.** If a layer d+1 discovery had a shorter path, a predecessor in an earlier layer would already have discovered it. **Time.** Each vertex and edge examined at most once, O(n+m). **Space.** Deque, parents and expansion list O(n). **Strength and limit.** Exact with unit costs and no guidance; weighted edges require another method.

### 9.2 Dijkstra’s Algorithm
@small **Overview and working.** Greedily pop the least tentative g. Relax legal edges and create new heap records on strict improvement. Skip stale records.
@code
best[start] ← 0; push start by g
while heap: pop (u, g); skip stale; return route if goal
    for u→v: if g+cost(u,v) < best[v], record and push improvement
return unreachable
@end
@small **Dry run.** With unit costs it matches BFS’s seven accepted cells in Figure 5. Raising the second direct edge to five makes a four-cost perimeter path cheaper than the six-cost direct path. **Correctness.** On a cheaper path to a popped cell, its first unsettled vertex would have a smaller tentative cost via its settled predecessor. Nonnegative weights make this a contradiction. **Time.** At most O(m) improving heap entries, O(A). **Space.** O(n+m). **Strength and limit.** Supports nonnegative overrides; heap overhead pays little on these unit-cost runs.

### 9.3 A* Search
@small **Overview and working.** Use Dijkstra’s relaxation and stale-record checks with priority f=g+h and Manhattan h=|x−xg|+|y−yg|. Equal priorities use insertion order.
@code
push start by h(start)
while heap: pop minimum f, skip stale g, return route at goal
    for u→v: improve g(v) by g(u)+1 and push by g(v)+h(v)
return unreachable
@end
@small **Dry run.** The three direct cells have f=2 and the initial side branches f=4. **Correctness.** Since h(u)≤1+h(v), reweighted edges 1+h(v)−h(u) are nonnegative. Costs telescope, preserving route order to the goal. **Time/space.** Same O(A) and O(n+m) upper bounds as Dijkstra. **Strength and limit.** Manhattan reduces useful search work when accurate. Obstacles and ties can weaken it.
@figure search-example.png|5. Acceptance indices on the same open 3 × 3 floor. A* finds the same two-move route with fewer accepted cells.|4.35

@page
### 9.4 Space-Time A*
@small **Overview and working.** Search (cell, tick) with t+Manhattan, breaking ties by later ticks then insertion order. Add waits, reject occupied cells, swaps and per-agent bans. Accept a goal only if first arrival can be permanent.
@code
push available (start,0)
while heap and deadline open: pop best (u,t)
    if goal: return route if safe to park; otherwise discard
    enqueue unseen legal moves/wait with t+1+h(target) ≤ H
return timeout or applicable exhaustion status
@end
@small **Dry run.** In the cross grid, B waits at tick 1 while A occupies the center, then enters at tick 2 (Fig. 6). **Correctness.** All legal prefixes to a state cost t and share the same future. Manhattan is consistent and the cutoff preserves all arrivals within H. **Time/space.** O(B) and O(T), plus reservation/ban storage. **Strength and limit.** Finds earliest constrained arrival when allowed to finish; work grows with H.

### 9.5 Prioritized Multi-Agent Planning
@small **Overview and working.** Use input order or stable shortest-/longest-first static distances. Solve and reserve each route, including permanent goals.
@code
order ← input list or sorted static A* distances
for i in order: search by Space-Time A* with current reservations
    if no path: return corresponding status; else reserve path
verify all trajectories independently and return
@end
@small **Dry run.** In the corridor, A parks in B’s only crossing. B-first lets A wait two ticks and park. **Correctness.** Every insertion excludes earlier vertex and swap conflicts and checks safe parking. **Time/space.** O(kB) time and O(T+k(H+1)) space. Ranked variants add O(kA+k log k) time and storage for static routes and heap. **Strength and limit.** Sequential planning scales broadly on easy cases. Its commitments can lose feasible or cheaper solutions.

### 9.6 Congestion-Aware Prioritized Planning
@small **Overview and working.** Rank static A* routes by normalized length, overlap, low-degree exposure and timed conflict risk. Section 10 gives the exact weights and tie order.
@code
estimate static paths; count visits, timed vertices and timed moves
score each path; stable-sort by descending (score, path length)
run prioritized reservation planning and validate
@end
@small **Dry run.** Corridor scores B=2.20 and A=1.75 reverse the input order. **Correctness.** The same reservation invariant applies for any score ordering. **Time/space.** L preliminary cells add expected O(L+k log k) ranking time and O(L+k) ranking space beyond static and timed searches. **Strength and limit.** Terms are interpretable; preliminary paths and local degree can misrepresent traffic, and the ordering is incomplete.

### 9.7 Conflict-Based Search
@small **Overview and working.** Start with independent minima. Pop minimum SOC, detect the first conflict, branch by one participant’s ban per child, and replan that agent only.
@code
heap ← root with individually shortest timed paths
while heap and deadline open: pop minimum SOC
    if paths validate, return; otherwise split the earliest conflict
    for each ban: if constraint set unseen, replan affected robot
        queue feasible child with updated SOC
@end
@small **Dry run.** The corridor root at cost 5 conflicts at tick 2; banning A’s occupation there yields a valid cost-7 child (Fig. 7). **Correctness.** Every valid solution obeys at least one ban, and optimal individual routes lower-bound joint cost. **Time/space.** With N generated/processed nodes and Q=O(k(T+Hm)) potential bans, time is O(kB+N(B+Q+k(H+1)+log(2+N))) and space O(N(Q+k(H+1))+T). N may be exponential in Q. **Strength and limit.** Exact SOC within H if completed; expensive for interacting fleets.

@page
@table 4. Comparative guarantees and worst-case bounds. The graph is finite and fleet results are bounded by H and the shared deadline.
Algorithm / use|Paradigm and structure|Time|Space|Guarantee
BFS · single|FIFO graph search|O(n+m)|O(n)|Complete and exact for unit costs.
Dijkstra · single|Greedy min-heap|O(A)|O(n+m)|Complete and exact with nonnegative weights.
A* · single|Heuristic min-heap|O(A)|O(n+m)|Complete and exact with Manhattan on this grid.
Space-Time A*|Timed heap, restrictions|O(B)|O(T) + restrictions|Earliest arrival within H under fixed restrictions.
Prioritized · fleet|Greedy sort, reservations|O(kB); ranked adds O(kA+k log k)|O(T+k(H+1)) plus static state if ranked|Validated feasibility on success; no completeness or global optimality.
Congestion · fleet|Counters, sort, reservations|O(kA+kB+L+k log k)|O(n+m+T+L+k(H+1))|Same as prioritized.
CBS · fleet|Constraint tree, two heaps|See §9.7|See §9.7|Complete within H absent interruption; minimum SOC for a solved result.
@end

@group reservation.png|6. Intersection replay after B waits.||cbs-tree.png|7. CBS corridor constraint split.||congestion-workflow.png|8. Rank paths, then plan using reservations.

# 10. Congestion-Aware Planning Strategy
For path Pᵢ, let nᵢ=|Pᵢ|, dᵢ=nᵢ−1, dmax=maxᵢ dᵢ, traffic(v) the route visit count, and riskᵢ the count of distinct explicit ticks with a vertex encounter or swap. The degree proxy is computed on the static graph.

@eq (5)|Score_i=w_d D_i+w_o O_i+w_b B_i+w_c C_i,    (w_d,w_o,w_b,w_c)=(1,2,1,2)
@eq (6)|D_i=@frac{d_i}{max(1,d_max)},     O_i=@frac{Σ_{v∈Pᵢ}(traffic(v)−1)}{n_i max(1,k−1)}
@eq (7)|B_i=@frac{|{v∈P_i ∣ deg(v)≤2}|}{n_i},     C_i=@frac{risk_i}{n_i}

@table 5. Corridor ranking. A and B share a degree-three crossing; A’s explicit path ends before B crosses.
Robot|d_i|D_i|O_i|B_i|C_i|Score
A|1|0.25|0.50|0.50|0|1.75
B|4|1.00|0.20|0.80|0|2.20
@end

@small Stable ties prefer longer static paths and then input order. Explicit encounter counts exclude post-arrival occupancy; final reservations enforce it. Fixed and shortest-first choose A first here. Longest-first and congestion order B first and solve. The score adds interpretable information to the order but does not search alternatives or guarantee improvement. Section 15 evaluates its costs and success on matched inputs.

@page
# 11. Python Implementation
@table 6. Core modules and contracts.
Modules|Role
core/warehouse.py, core/scenario.py, dataset/|Read masks and scenario records, validate source and endpoints, select rows or generate assignments.
algorithms/|Return static SearchResult, low-level TimedPath or fleet Plan with status, paths and expansion counts.
core/reservation_table.py, core/validator.py, core/simulator.py|Track occupancy, validate complete paths independently and replay their synchronized ticks.
experiments/, app.py, views/, visualizations/|Pair trials and export metrics; hold Streamlit session state and render Plotly floors and overlays.
@end
@small Positions are Python (x,y) tuples and the Warehouse grid is a read-only Boolean array. Reservation lookup checks reverse moves, previous visits and parked goals. The source below implements the last two operations.
@snippet core/reservation_table.py|^    def swap|^        return cell not in self.parked

# 12. Interactive Application and Visual Demonstration
@small The six sidebar destinations include one comparison workspace with two modes. The SWARM logo animates robot communication in the live UI. These seven captures are actual local views. The full-resolution images are included with the report assets.
@group ui-overview.jpg|9. Overview. 716 archived trials, 530 solves and coordinated aisle preview.||ui-live.jpg|10. Live. Benchmark floor, five robots, tick 1 and playback controls.
@small **Overview and live.** Dashboard KPIs aggregate the two recorded suites. Live allows warehouse/family/robot/planner selection, editable settings, route and congestion overlays, play/pause, stepping, seeking and reset.

@page
### 12.1 Compare, analyze and inspect
@group ui-single.jpg|11. Single-agent comparison. Equal 174-move cost on one assignment.||ui-multi.jpg|12. Fleet comparison at a synchronized tick with two selected strategies.
@small **Algorithm Comparison.** Single-agent mode compares paths, explored cells, time, memory and expansions on one row. Multi-agent mode reuses the same scenario across planners and advances all displayed trajectories on one shared timeline.
@group ui-experiments.jpg|13. Experimental Analysis. Case filters, timing and success plots.||ui-dataset.jpg|14. Dataset Explorer. Benchmark floor, endpoints and coordinates.||ui-about.jpg|15. About the Algorithms. Expandable strategy descriptions and limits.
@small **Experimental Analysis and Dataset Explorer.** Filter recorded workloads and export the selected CSV results. Inspect the floor, coordinate records, reference distances, and the first k selected endpoints before planning.

@page
# 13. Use Cases and Simulation Scenarios
The intersection uses a three-cell cross per direction. A travels (1,0)→(1,2) and B (0,1)→(2,1). The edge swap exchanges the two cells of “..”. The aisle is “..... / TT.TT”, with A (2,1)→(2,0) and B (0,0)→(4,0). The fixture runs used H=8 and a shared 2 s deadline. Section 15 also compares single-robot assignments, fleet populations up to 100, and all four warehouse layouts.
@generated fixture-table
@small Independent A* collides at the intersection (tick 1), on the swapped edge (tick 1), and with parked A in the aisle (tick 2). The intersection reservation plan makes B yield. The aisle’s B-first orders and CBS solve with two waits. In the two-cell exchange, both robots occupy the only available cells. Any move is a vertex conflict or swap, so a safe exchange cannot begin.

# 14. Experimental Methodology
@small Verification and fresh static measurements ran on Windows 11 AMD64, Intel Core i7-13650HX, Python 3.13.7, NumPy 2.5.5, pandas 3.1.1, Plotly 6.9.0, Matplotlib 3.11.2, Streamlit 1.67.0 and pytest 9.2.0. Archive hardware, RAM and background load were not recorded.
@table 8. Cases and resource limits.
Workload|Paired inputs|Attempts|Limits
Static|Random 1 row 1 on smallest; Even 25 row 100 on largest.|2 cases × 3 solvers, 11 timed repeats each.|Finite static graph.
Warehouse|Random/Even, seeds 17/42; extreme layouts 1,5,10,20,30,50,100; others 5,20.|72 × 2 repeats × 4 orders = 576.|H=650, 0.45 s.
Controls|20 robots in 14×12 density floors; ten in 17×11 dispersed and gated floors.|10 × 2 × 4 = 80.|H=650, 0.45 s.
CBS|7×5 gate, seeds 17/42, k=2,3,4.|6 × 2 × 5 = 60.|H=35, 0.45 s.
@end
@small **Metrics.** Monotonic elapsed time in ms is untraced, including validation for fleet planning. Static timing isolates search. Separate tracemalloc passes give peak Python KiB [11]. Expansion counts exclude stale records; CBS high-level nodes are separate. Moves, SOC, M and waits follow Eq. (4). Padded trajectories provide vertex and swap counts. Validity means all paths pass independent endpoint, movement, parking and collision checks. Success is solved attempts over all attempts.
@small **Controls.** Compare identical cases using (case_id, trial). Rotate order across repetitions. Match only solved trajectories for quality. Missing or changed profiled outcomes remain empty. Timeout is a clock event, horizon exhaustion is a tick limit, priority failure follows a committed order, and static disconnection or an exhaustive proof can establish infeasibility. A bounded failure alone cannot settle unrestricted feasibility.

@page
# 15. Experimental Results and Discussion
### 15.1 Static search and fleet outcomes
@generated single-table
@small A* expanded 48.5% and 97.5% fewer cells than BFS on the two rows. The larger warehouse’s (72,61)→(69,145) assignment has Manhattan 87 and optimum 89, so its lower bound is tight. Dijkstra’s unit-cost expansions match BFS; its heap adds runtime and allocation. On the first row, A* still held tentative cells and used slightly more traced memory than BFS.

@table 11. Reference trials. Time includes all attempts and memory covers comparable traced runs. Quality medians use the 104 matched successes.
Order|Solved/164|Time ms|Peak KiB (n)|Distance / SOC|M / wait
Fixed|120|15.236|248.50 (114)|640 / 640|170.5 / 0
Shortest|142|67.461|784.63 (138)|621 / 621|170.5 / 0
Longest|104|119.473|531.18 (104)|656 / 674.5|170.5 / 0
Congestion|104|121.329|525.99 (102)|661 / 674.5|170.5 / 0
@end
@small Across 656 reference runs there were 470 validated solves and 186 timeouts. All valid trajectories had zero conflicts. Paired SOC counts (lower/equal/higher than Fixed): shortest 26/76/2, longest 2/74/28 and congestion 4/70/30. One successful corridor example therefore coexists with weaker reference results for default congestion weights.
@group single-metrics.png|16. Static time, peak Python allocation and expansions.||scaling.png|17. Extreme-layout scalability, 16 attempts per point per planner.
@small All orders solved through k=10 on the two extreme layouts. At k=100, shortest-first solved 8/16 and the other orders 0/16. High loads leave fewer unreserved time windows. Runtime near the shared clock cap is censored.

@page
### 15.2 Geometry, controlled congestion and CBS
@table 13. Warehouse-only outcomes across all four orders. Extreme layouts share the full population sweep.
Grouping|Solved / attempts|Median ms|Profiles
warehouse-10-20-10-2-1|156 / 224|84.528|153
warehouse-10-20-10-2-2|60 / 64|42.554|58
warehouse-20-40-10-2-1|44 / 64|77.793|42
warehouse-20-40-10-2-2|130 / 224|315.324|125
Random / Even|210 / 288 · 180 / 288|84.755 · 115.800|204 · 174
@end
@small All 80 controlled runs solved. Density medians were SOC 199, 202 and 207 at 0%, 10.1% and 22.0%. At the same 5.35% obstacle density, the single gate raised median SOC from 160 to 195, waits from 6.0 to 9.5, elapsed time from 3.166 to 6.825 ms and expansions from 906.5 to 2,144. Fewer approaches through the gate reduced route and timing alternatives.
@small In the separately bounded CBS suite, all 60 attempts solved, including CBS 12/12 with up to 357 tree nodes. CBS had median 1.655 ms and 10.11 KiB, versus fixed order’s 0.207 ms and 6.86 KiB. CBS tied fixed, shortest and congestion on all 12 SOC pairs, and beat longest on two, tying ten. Each algorithm had median SOC 24.
@group controls.png|18. Median costs for control conditions, 16 attempts per condition.||cbs-results.png|19. Runtime and matched SOC on the small CBS suite.
### 15.3 Answers to the research questions
@small **RQ1.** A* accepted fewer states with equal optimal costs on both rows. **RQ2.** Shortest-first solved the most reference trials; CBS matched or improved all paired bounded costs on small fleets. **RQ3.** Success declined as population rose. **RQ4.** Gate topology raised effort and waiting, and Even files solved less often in this sample. **RQ5.** The score helped the aisle but neither success nor paired SOC improved consistently. **RQ6.** Heuristic/constraint work trades time and storage for guidance or an optimality certificate. Memory samples and censored times qualify aggregate comparisons.

@page
# 16. Testing and Correctness Validation
The executed pytest suite returned **112 passed, zero failed**. A separate browser smoke test opened all seven views and ran static and fleet planning with synchronized stepping. The independent validator checks robot IDs, starts, goals, obstacles, displacements, waits and first-arrival stopping. It pads finished routes at their goals and scans for pair conflicts. For H ticks and C reported conflicts, synchronized checking takes expected O(k(H+1)+C) after path checks.
@table 14. Representative checks and validated behaviors.
Test area|Coverage verified
Static search|Known minimum costs, obstacles, unreachable goal, start equals goal and weighted alternatives.
Timed search|Vertex and edge-swap detection, waits, following moves, permanent goal occupancy.
Multi-robot validity|Invalid endpoints and moves, parking departures, corridor ordering failures.
Bounded outcomes|Timeout, horizon exhaustion and known disconnection are distinguishable.
CBS oracle|Agreement on 144 ordered two-robot cases on a 2×2 floor, plus narrow-aisle checks.
App and benchmark|Case pairing, export, planner status, replay controls and UI workflow.
@end

# 17. Limitations and Future Work
SWARM assumes static shelves, point robots, unit cardinal moves and synchronized ticks. It omits vehicle dynamics, uncertainty, changing tasks and continuous-time execution. Greedy orders can lose feasible solutions. A local degree score can misidentify strategically important cells, and tied static paths can alter the score. CBS is exponential in the worst case and was tested only on small gates. Finite time and horizons censor searches. Two seeds and missing machine provenance limit inference about broader workloads and runtime. Traced allocation excludes total process and native memory.

Future work could compare different tie routes and scoring terms on held-out seeds, allow limited priority backtracking and study richer reservations for moving obstacles or asynchronous motion. Larger trial sets with documented machine conditions, multiple horizons and calibrated budgets would test how robust the observed ordering differences are.

# 18. Conclusion
SWARM shows how static optimal search, time-indexed reservations and bounded conflict branching address different parts of warehouse navigation. Manhattan A* saved expansions on both tested assignments. Shortest-first led the reference success counts. Congestion-aware scoring repaired a specific ordering problem without delivering a general empirical improvement, and CBS certified bounded optima at higher computational cost in its small suite. The paired measurements, traceable implementations and independent verifier make these conclusions reproducible.

@page
# References
@reference [1] T. H. Cormen, C. E. Leiserson, R. L. Rivest, and C. Stein, Introduction to Algorithms, 4th ed. MIT Press, 2022, sec. 20.2.|https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/
@reference [2] E. W. Dijkstra, “A note on two problems in connexion with graphs,” Numer. Math., vol. 1, pp. 269–271, 1959, doi: 10.1007/BF01386390.|https://www.cs.utexas.edu/~EWD/ewd08xx/EWD841a.PDF
@reference [3] P. E. Hart, N. J. Nilsson, and B. Raphael, “A formal basis for the heuristic determination of minimum cost paths,” IEEE Trans. Syst. Sci. Cybern., vol. 4, no. 2, pp. 100–107, 1968, doi: 10.1109/TSSC.1968.300136.|https://ieeexplore.ieee.org/document/4082128
@reference [4] D. Silver, “Cooperative pathfinding,” in Proc. AIIDE, 2005, pp. 117–122, doi: 10.1609/aiide.v1i1.18726.|https://ojs.aaai.org/index.php/AIIDE/article/download/18726/18503/22369
@reference [5] H. Ma, D. Harabor, P. J. Stuckey, J. Li, and S. Koenig, “Searching with consistent prioritization for multi-agent path finding,” in Proc. AAAI, 2019, pp. 7643–7650.|https://arxiv.org/abs/1812.06356
@reference [6] G. Sharon, R. Stern, A. Felner, and N. R. Sturtevant, “Conflict-based search for optimal multi-agent pathfinding,” Artif. Intell., vol. 219, pp. 40–66, 2015, doi: 10.1016/j.artint.2014.11.006.|https://www.sciencedirect.com/science/article/pii/S0004370214001386
@reference [7] R. Stern et al., “Multi-agent pathfinding: Definitions, variants, and benchmarks,” in Proc. SoCS, 2019, pp. 151–158.|https://www.cs.du.edu/~sturtevant/papers/stern-mapf.pdf
@reference [8] Moving AI Lab, “Multi-agent pathfinding benchmarks,” accessed Nov. 28, 2026.|https://movingai.com/benchmarks/mapf/
@reference [9] Moving AI Lab, “Map and scenario file formats,” accessed Nov. 28, 2026.|https://movingai.com/benchmarks/formats.html
@reference [10] Streamlit, “st.fragment,” API reference, accessed Nov. 28, 2026.|https://docs.streamlit.io/develop/api-reference/execution-flow/st.fragment
@reference [11] Python Software Foundation, “tracemalloc,” Python standard library, accessed Nov. 28, 2026.|https://docs.python.org/3/library/tracemalloc.html

# Appendix A. Setup and Source
@small From the project root, activate a Python 3.13 virtual environment and run the commands below. The editable project modules are listed in Table 5. The original ZIPs, CSVs, report source and figure scripts are in the supplied workspace.
@code
python -m pip install -r requirements.txt
python -m dataset.archives
python -m dataset.audit
python -m pytest -q
streamlit run app.py
@end

# Appendix B. Experiment Reproduction
@small Run the reference and CBS suites with separate output paths to retain the archived data. Section 14 lists the seeds, limits and populations. Use the same case and trial filters for comparisons. The verification file has the second static assignment command, report export steps and screenshot/figure provenance.
@code
python -m experiments.single_agent --trials 11
python -m experiments.benchmark --suite reference --trials 2 --output results/ref_rerun.csv
python -m experiments.benchmark --suite cbs --trials 2 --output results/cbs_rerun.csv
@end
