# SWARM implementation roadmap

Build and verify each phase before advancing. See [PROJECT_STATUS.md](PROJECT_STATUS.md) for completed work and reproduction commands.

| Week | Phase | Deliverable and verification |
| --- | --- | --- |
| 1 | 1. Dataset foundation | Inspect and extract the supplied archives, parse maps and scenarios, validate the four warehouse layouts, and display their endpoints in a local Streamlit explorer. Exercise both scenario families and a small custom map. |
| 2 | 2. Single-agent search | Implement BFS, Dijkstra, and A* from scratch. Check reconstructed paths and optimal costs on known grids. Compare node expansions and runtime under unit costs. |
| 2 | 3. Space-time search | Add time-indexed vertices and edges, waits, reservations, configurable horizons, and a synchronized simulator. Test vertex conflicts, edge swaps, timeouts, and persistent goal occupancy. |
| 3 | 4. Prioritized planning | Implement fixed, shortest-first, longest-first, and configurable congestion-aware priorities. Validate every result independently and test cases where a priority order fails. |
| 4 | 5. Interactive simulation | Add the six application sections, playback controls, trajectories, congestion overlays, robot status, and metrics derived from actual plans and simulation states. Check controls and large-map rendering. |
| 4–5 | 6. Benchmarks and research material | Run repeatable trials across population, layout, obstacle density, congestion, scenario family, and priority order. Time unprofiled runs and measure peak Python allocations separately. Export labeled outcomes, CSVs, and paper-ready charts. Draft report and viva material. |
| 5 | 7. Conflict-Based Search | If the core is stable, implement sum-of-costs CBS and compare small cases with exhaustive or known optimal results. Document the impact of search limits. |
| 5 | 8. Integration and delivery | Test normal Windows setup and workflows, refine the interface, and finalize documented results, the IEEE report outline, and presentation material. |

## Phase 1 acceptance criteria

- Keep the source ZIPs intact and extract their original contents into repeatable dataset directories.
- Provide reusable Moving AI map and scenario loaders, a NumPy grid, and four-neighbor implicit graph operations.
- Validate both scenario families for the four warehouses and demonstrate the same model with a small custom map.
- Show the selected layout and a configurable prefix of start and goal markers in the local app.
- Run automated checks and record outputs, limitations, and reproduction commands in `PROJECT_STATUS.md`.

## Phase 2 acceptance criteria

- Implement queue-based BFS, heap-based Dijkstra with optional nonnegative costs, and Manhattan A*.
- Validate reconstructed paths and verify minimum costs against known cases and an independent exhaustive check on small grids.
- Compare the three algorithms on one selected assignment in the app, with side-by-side routes and computed timing, allocation, and search effort.
- Reproduce the comparison from the command line and document the algorithms, guarantees, and observed results.
