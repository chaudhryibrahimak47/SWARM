# SWARM project status

## GitHub and Streamlit deployment

`app.py` prepares the bundled Moving AI files on the first run of a fresh checkout. `requirements.txt` declares Pillow, `.gitignore` excludes local secrets and temporary files, and `README.md` documents Community Cloud setup and the benchmark license. The Git snapshot includes the source ZIPs, the final IEEE report and LaTeX source, and the revised demo MP4.

The test suite passed **114 tests**. A fresh checkout of the staged files began without the extracted benchmark data. Its Streamlit smoke test extracted all **1,683 files**, opened Dataset Explorer, and planned a fleet in Live Simulation.

Published the verified snapshot to the [private SWARM GitHub repository](https://github.com/chaudhryibrahimak47/SWARM) on `main`, then deployed `app.py` on [Streamlit Community Cloud](https://swarm-warehouse.streamlit.app/) with Python 3.13. The live overview displayed five warehouse layouts, 200 benchmark scenarios, and 716 recorded trials. The hosted Dataset Explorer displayed benchmark assignments, and Live Simulation produced a collision-free plan for five robots. The app is public with the project's approval. A fresh signed-out session followed Streamlit’s automatic redirects and reached the app shell with HTTP 200 without a sign-in prompt.

## Workspace cleanup

Moved `tmp/`, pytest and Python bytecode caches, and the stale Word lock file to the Windows Recycle Bin. The temporary files occupied about 524 MiB in the project. SHA-256 checks matched before and after cleanup for both report PDFs, the editable report sources, both demo videos, and the three supplied dataset ZIPs. SWARM source files, the virtual environment, data, and report assets were retained.

With Python bytecode output disabled, `python -m pytest -q -p no:cacheprovider` passed **114 tests**. A local `streamlit run app.py` smoke test returned `ok` from the health endpoint and HTTP 200 from the app page. The recycled cache and temporary directories stayed absent during verification.

## Visual project demo

Created the three-minute, 1080p submission video, `SWARM_Visual_Demo.mp4`. It records the Streamlit Dataset Explorer, a single-agent benchmark comparison, a crossing conflict and its coordinated solution, and a one-aisle planning failure followed by validated Longest-first and CBS plans. The walkthrough shows excerpts of the scenario parser, Space-Time A*, and the independent trajectory validator. The recording uses local synthesized narration and on-screen captions.

Verified the capture at the normal Streamlit entry point with live planning actions. The reference case returned equal 174-move routes, the crossing raised one conflict under independent A*, and the aisle CBS run returned cost 7. The project test suite passed 114 tests. The final MP4 decoded successfully with H.264 video and AAC narration. Sampled frames verified the captions and all 13 chapters.

The alternate export, `SWARM_Visual_Demo_Natural_Voice.mp4`, replaces the original narration with a conversational synthesized read. The export aligned thirteen speech sections to the existing cues and copied the video stream. FFmpeg decoded the revised 3:00 file and verified that the video stream hash and all 5,398 packet timestamps match the original. The original MP4 remains available.

## IEEE conference report

Created `SWARM_IEEE_Conference_Report.tex` and its eight-page `SWARM_IEEE_Conference_Report.pdf` using the two-column IEEEtran conference template. The paper contains a literature review, six pseudocode listings covering seven methods, correctness arguments, time and space bounds, and results reconciled against 716 archived fleet trials. The LaTeX source uses existing charts in `report_assets/`.

`tectonic -X compile -C --keep-logs -o tmp/pdfs SWARM_IEEE_Conference_Report.tex` built successfully. Poppler and PDF text checks confirmed the page count, visually checked all eight pages, and found no unresolved references. `python -m pytest -q` passed 114 tests. Fleet results describe the archived workloads and search limits. The archive does not record the hardware or system load of those runs.

## Overview animation and Home control

The warehouse illustration now has looping route highlights and robot beacons. The hero logo sends pulses along the original emblem links, and its hub emits a ring. Both effects honor the Reduce motion switch and the system preference. The overview term badge was removed. The sidebar shows a larger centered emblem that returns to the Overview Dashboard in either sidebar mode.

Updated `views/branding.py`, `views/workspace.css`, `static/warehouse-hero-traffic.svg`, `static/swarm-signals.svg`, and the Home navigation regression in `tests/test_app.py`. The full `python -m pytest -q` run passed **114 tests**. Browser checks confirmed Home navigation, the missing badge, reduced motion, and visible frame changes in both animation regions. The warehouse motion consists of decorative light effects on the illustration.

## SWARM 2.0 light interface

The desktop reference guided the grouped sidebar, warehouse hero, compact KPI rows, and side-by-side traffic and planning outcomes panels. The same light visual system extends to Live Simulation, both comparison modes, Experimental Analysis, Dataset Explorer, and About the Algorithms.

| Area | Modified files and behavior |
| --- | --- |
| Shell and branding | `app.py`, `.streamlit/config.toml`, `views/branding.py`, `views/workspace.css`, `views/ui.py`, `static/swarm-emblem.svg`, and `static/warehouse-hero.jpg`. The icon rail, tooltips, layout, original emblem, page entrances, and reduced-motion controls share one design system. |
| Overview | `views/project.py`, `views/dashboard_preview.py`, `assets/dashboard-metrics.js`, `assets/warehouse-preview.css`, and `assets/warehouse-preview.js`. Eight computed KPIs open details. A filtered donut reports actual outcomes. The validated browser playback supports robot selection, scrubbing, paths, and speed. |
| Live and comparison | `views/live.py`, `views/single_agent.py`, `views/fleet_compare.py`, `views/fleet_playback.py`, and `visualizations/fleet.py`. The robot inspector uses actual route progress. Comparison charts can focus the corresponding map. Shared playback and CSV exports use the existing run data. |
| Research and learning | `views/analysis.py`, `views/dataset_gallery.py`, `views/learning.py`, `visualizations/theme.py`, and `visualizations/warehouse.py`. Research filters use recorded measurements, five thumbnails represent actual floors, and the learning workspaces step through actual solver outputs. |
| UI regressions | `tests/test_app.py` covers the compact rail with a retained fleet plan, KPI navigation, gallery selection, assignment inspection, and a learning step. |

### Verification

- `python -m pytest -q` passed **114 tests** with Streamlit 1.67.0. The prior suite passed 112 tests before work began.
- `python -m dataset.archives` verified **1,683** extracted members. `python -m dataset.audit` checked **171,130** endpoint pairs across **200** warehouse scenarios.
- SHA-256 comparison verified all **1,718** baseline algorithm, simulation, experiment, dataset, and results files covered by the check. The supplied logo and three ZIPs also matched their baseline hashes.
- `streamlit run app.py` was browser-checked across all six workspaces and both comparison modes. Checks included the icon rail, reduced motion, KPI drill-down, preview timeline and controls, live planning and pause/resume, fleet synchronization, research cross-filtering, CSV downloads, all five warehouse thumbnails, and algorithm step-through. The overview was also inspected at a 390-pixel viewport. No console errors were observed in the final overview session.

The hero depicts illustrative activity. The validated overview demo interpolates visually between computed ticks, and live and comparison maps show the exact simulation ticks. The workspace uses CSS for entrances and Plotly for chart interactions. Git status was unavailable because this checkout has no Git metadata.

### Hero asset

`static/warehouse-hero.jpg` was generated with the built-in ImageGen tool, using the supplied screenshot as a reference for the warehouse vignette.

> Use case: stylized-concept. Generate only the wide warehouse image asset for the right half of a light enterprise robotics dashboard hero. Use the attached dashboard screenshot exclusively as a visual reference for its existing right-hand warehouse vignette. Create an original polished semi-photoreal 3D render of an automated warehouse, from a high three-quarter isometric camera. Rows of blue metal shelving, neatly stacked kraft cardboard boxes, silver-blue tiled floor grid, galvanized walls with clerestory light, four small low-profile blue or turquoise autonomous mobile robots carrying cartons, each near fine electric-cyan dashed route traces that curve along the clear floor. Calm clean daylight, realistic materials, crisp details, pale steel blue atmosphere, bright enough for light UI. Wide landscape composition about 2.2:1, crop-friendly, place the strongest shelving perspective and robots around the center and lower half, leave the upper right reasonably quiet for a separate logo graphic. Near the left edge, use lighter blue wall/floor tones so it can blend into a pale blue hero card. No text, no letters, no numbers, no logos, no interface panels, no buttons, no badges, no dashboard, no frame or borders. Only the illustration.

## Dashboard and comparison revision — 28 November 2026

The app opens on the Overview Dashboard. All six workspaces use icon navigation with a persistent active page. Live and comparison playback retain their last tick and pause when the user leaves the workspace.

| Area | Files and behavior |
| --- | --- |
| Navigation and official branding | `app.py`, `views/branding.py`, `views/workspace.css`, `.streamlit/config.toml`, `static/swarm-dark.svg`, `static/swarm-signals.svg`, `scripts/build_brand_asset.py`. The dark SVG embeds the source PNG byte-for-byte and recolors the wordmark in a clipped layer. The communication overlay uses CSS animations aligned to the five source links. |
| Overview dashboard | `views/project.py`, `views/dashboard_data.py`, `views/algorithm_registry.py`, `views/dashboard_preview.py`, `assets/warehouse-preview.css`. Eight computed KPIs, six analytics panels, recent recorded results, algorithm descriptions, and the requested attribution. The preview reuses a cached plan validated by the existing trajectory checker. Its browser-side motion does not rerun planning. |
| Algorithm comparison | `views/fleet_compare.py`, `views/fleet_playback.py`, `views/fleet_results.py`, `views/live.py`, `views/single_agent.py`, `visualizations/fleet.py`, `experiments/single_agent.py`. The fleet view measures identical inputs, checks full trajectories, replays all planners at one tick, compares valid solution quality, and exports metrics and setup to CSV. Single-agent comparison remains available as a separate mode. |

`python -m pytest -q` passed **112 tests** on Windows with Python 3.13.7 and Streamlit 1.67.0. The new tests cover recorded-data aggregation, the dark asset source, the validated demo, navigation and playback state, seeded fleet comparisons, and failure handling. Browser checks at desktop and 390 px covered navigation highlighting, both logos, the animated preview and its pause control, synchronized fleet playback, CSV download, and the exact attribution. `python -m dataset.archives` and `python -m dataset.audit` reverified all 1,683 extracted files and 171,130 warehouse assignments. SHA-256 values for the original logo, both recorded CSVs, and all three ZIPs matched the pre-revision values.

Overview analytics describe recorded fleet trials. The comparison view reports missing peak memory when the separate profiling run does not produce a comparable measurement. Unsuccessful planners retain their actual outcome and do not contribute to route-quality summaries. Session state persists across workspace changes and uses a new session after a full browser reload. See [README.md](README.md) for local launch and replay instructions.

## Phase 8 — Integrated release

**Phases 1–8 complete on 28 November 2026.** The local Windows app combines all six workspaces, verified fleet playback, and same-instance comparisons. The final changes refine route visibility, keep the independent baseline explicitly labeled, and include both result suites in the overview counts.

| Check | Observed result |
| --- | --- |
| `python -m pytest -q` | 97 passed, including the Phase 1–2 regression tests, space-time and priority planning, exhaustive small CBS comparisons, benchmark controls, and Streamlit workflow tests. |
| `python -m dataset.archives` and `python -m dataset.audit` | All 1,683 extracted files matched their archive members. The warehouse audit validated 171,130 endpoint pairs in 200 scenarios. |
| `python -m experiments.benchmark --suite reference --trials 2` | 656 trial records from 82 seeded cases. All 470 reported successes have complete validated paths. The 186 other attempts timed out. |
| `python -m experiments.benchmark --suite cbs --trials 2 --output results/cbs_trials.csv` | 60 trial records from six seeded cases. All 12 CBS attempts solved within the horizon and deadline. |
| `python -m experiments.charts` | Three publication figures in PNG and SVG formats. |
| `streamlit run app.py` | Browser-checked route planning, play, pause, resume, stepping, congestion visibility, CBS, the experiment page and its CSV export control, and the overview count of 716 recorded trials. |
| IEEE report source | Checked LaTeX structure, citation keys and figure references against the delivered files. The report is provided as editable LaTeX source. |

- [Reference trial CSV](results/mapf_trials.csv) · [Small CBS trial CSV](results/cbs_trials.csv) · [Scalability figure](results/figures/warehouse_scalability.png)
- [Experiment protocol and limitations](docs/experiments.md) · [Multi-agent algorithms and bounds](docs/multi-agent-search.md)
- [IEEE conference LaTeX draft](docs/ieee-report.tex) · [Slide outline and viva notes](docs/presentation.md)

Verification used Python 3.13.7 on Windows 11 AMD64. The deliverables target discrete simulation on static four-neighbor grids. High robot counts can reach configured search limits. The report documents the two-seed sample and the fixed time budgets used for the recorded data.

### Semester report delivery

The final submission uses a modified copy of the supplied Word template and fits the user's 15-page cap. Deliverables include the editable DOCX, Word-rendered PDF, report assets, generation script, and verification record. Rechecked the full pytest suite (112 passing), the three archives (1,683 members), all warehouse scenarios (171,130 pairs), two single-robot benchmarks, and the running application captures. Timing and memory measurements retain their recorded scope and the original fleet CSVs. See [REPORT_VERIFICATION.md](REPORT_VERIFICATION.md) for commands, evidence, template checks and reproducibility limits.

## Phase 7 — Conflict-Based Search

`algorithms/cbs.py` performs sum-of-costs best-first search over conflict constraints. Each child replans only the robot receiving a vertex or directed-edge ban. The same horizon and deadline apply to the entire search. `tests/test_cbs.py` matched an independent joint-state uniform-cost oracle on 144 ordered assignments and a narrow gate case. Run `python -m pytest -q tests/test_cbs.py` and `python -m experiments.benchmark --suite cbs --trials 2 --output results/cbs_trials.csv`. CBS returns a bounded optimum when it solves. Timeouts and horizon limits can prevent a result. See [multi-agent algorithms](docs/multi-agent-search.md).

## Phase 6 — Experimental framework

`experiments/benchmark.py` pairs planners on reproducible cases, rotates execution order, records statuses, and writes one CSV row per trial. `experiments/measurement.py` times untraced searches and profiles allocations in a separate bounded pass. `experiments/charts.py` produces PNG and SVG research figures. **Experimental analysis** filters and exports results and compares route quality on matched solved instances. The timed workload covers four warehouse layouts, both scenario families, populations up to 100, controlled obstacle density, and two equal-density congestion layouts. Matched endpoints stay fixed across the synthetic controls. See the final integration record for the completed runs and figure commands.

## Phase 5 — Warehouse simulation and comparison UI

Added the overview, live simulator, fleet comparison and algorithm reference alongside the dataset explorer and single-agent comparison. The simulator uses a timed Streamlit fragment for playback and supports seeded inputs, edited obstacle grids, assignment edits, route and congestion overlays, status, and per-tick conflict markers. `visualizations/fleet.py` renders the static map as one heatmap. The fleet AppTest verifies planning, stepping, seeking and reset. The suite passed 91 tests at this gate. Run `streamlit run app.py` and open **Live simulation**. Playback replays a complete plan under synchronized discrete time.

## Phase 4 — Priority-based planning

Added fixed, shortest-first, longest-first, and configurable congestion-aware priorities in `algorithms/prioritized_planning.py` and `algorithms/congestion_aware.py`. Distance-based orders use static A* distances. Congestion ranks normalized distance, route overlap, low-degree cells, and anticipated vertex or swap conflicts. The independent baseline explicitly flags colliding trajectories. Run `python -m pytest -q tests/test_priorities.py tests/test_space_time.py`. The corridor test shows a feasible task that exhausts the horizon under fixed order and solves under longest-first. A fixed reservation order supplies neither completeness nor joint optimality.

## Phase 3 — Space-time search and simulator

Implemented cardinal moves and waits over `(cell, tick)` states, vertex and reverse-edge reservations, permanent goal occupancy, and an independent trajectory validator. `core/simulator.py` derives synchronized robot status and route visits. `experiments/metrics.py` derives travel distance, waiting, makespan, sum of costs, and conflict counts. `algorithms/space_time_astar.py` reports horizon exhaustion and timeout separately. Run `python -m pytest -q tests/test_space_time.py tests/test_single_agent.py` to reproduce the 36 passing checks at this gate. The low-level search solves one robot under fixed restrictions and uses a finite configured horizon.

## Phase 2 — Single-agent search and comparison

**Complete on 28 November 2026.** BFS uses a FIFO queue, Dijkstra uses a min-heap ordered by path cost, and A* adds a Manhattan estimate to that heap priority. The **Algorithm comparison** workspace runs all three searches on the same selected assignment. It displays validated routes, explored cells, minimum travel cost, nodes expanded, median runtime, and peak Python allocation.

| Area | Paths |
| --- | --- |
| Searches and results | `algorithms/bfs.py`, `algorithms/dijkstra.py`, `algorithms/astar.py`, `algorithms/_heap_search.py`, `algorithms/search_result.py` |
| Validation and measurement | `core/validator.py`, `experiments/single_agent.py` |
| Comparison screen | `app.py`, `views/single_agent.py`, `visualizations/warehouse.py` |
| Tests and documentation | `tests/test_single_agent.py`, `tests/test_app.py`, `docs/single-agent-search.md`, `README.md`, `PLAN.md`, `PROJECT_STATUS.md` |

### Verification

- `python -m pytest -q` passed 80 tests. The single-agent tests compare all three solvers with Floyd–Warshall over all 64 obstacle configurations and all 672 valid ordered endpoint pairs on a 2 × 3 grid. They also check weighted and unreachable routes, zero-cost edges, zero-length paths, invalid transitions, and the Streamlit comparison flow.
- `streamlit run app.py` was verified in the browser. The benchmark case displayed all three routes, and the explored-cell toggle and memory chart worked on the selected assignment.

### Measured single-agent examples

The recorded examples used Python 3.13.7 on Windows with seven untraced timing trials per solver. Each memory value comes from a separate `tracemalloc` run. The start and goal for Random 1 / row 1 are `(143, 57)` and `(10, 16)`. The start and goal for Even 25 / row 100 are `(72, 61)` and `(69, 145)`.

| Assignment | Algorithm | Moves | Nodes expanded | Median time (ms) | Peak Python allocation (bytes) |
| --- | --- | ---: | ---: | ---: | ---: |
| `warehouse-10-20-10-2-1` · Random 1 · row 1 | BFS | 174 | 5,390 | 8.977 | 431,832 |
| Same assignment | Dijkstra | 174 | 5,390 | 12.334 | 579,132 |
| Same assignment | A* | 174 | 2,778 | 6.640 | 437,276 |
| `warehouse-20-40-10-2-2` · Even 25 · row 100 | BFS | 89 | 10,281 | 18.559 | 940,352 |
| Same assignment | Dijkstra | 89 | 10,281 | 26.064 | 1,239,712 |
| Same assignment | A* | 89 | 259 | 0.715 | 50,464 |

A* expanded fewer nodes in both examples while matching the route costs. BFS used the least peak Python allocation on the first example. These are two fixed assignments. Timing and allocation can vary between runs.

```powershell
python -m experiments.single_agent --warehouse warehouse-10-20-10-2-1 --family random --scenario 1 --assignment 1 --trials 7
python -m experiments.single_agent --warehouse warehouse-20-40-10-2-2 --family even --scenario 25 --assignment 100 --trials 7
```

### Phase 2 limits

- The comparison uses unit costs and one robot per run. Dijkstra's directed edge overrides are available through its Python API.
- The memory metric measures traced Python allocations. The published figures are single-instance examples for each selected warehouse, and the experiment suite for broader comparisons belongs to Phase 6.
- Phase 3 adds time-indexed search, waiting, reservations, collision checks, and synchronized simulation. [Algorithm descriptions and proofs](docs/single-agent-search.md)

## Phase 1 — Dataset foundation and warehouse explorer

**Complete on 28 November 2026.** The local Streamlit app opens four Moving AI warehouse layouts and a bundled 24 × 14 custom floor. It displays computed grid and assignment counts, color-paired starts and goals, and the exact coordinates in a table. The phase uses a Boolean NumPy grid, constant-time cardinal neighbor queries, and a stack-based component audit for endpoint reachability.

### Files added

| Area | Paths |
| --- | --- |
| Project setup | `PLAN.md`, `AGENTS.md`, `.gitignore`, `requirements.txt`, `.streamlit/config.toml` |
| Models and parsers | `core/warehouse.py`, `core/scenario.py`, `core/robot.py` |
| Dataset tools | `dataset/archives.py`, `dataset/catalog.py`, `dataset/audit.py`, `dataset/custom/training-floor.map`, `dataset/custom/training-floor.scen` |
| Explorer | `app.py`, `visualizations/warehouse.py` |
| Tests | `tests/test_parsing.py`, `tests/test_dataset.py`, `tests/test_app.py` |
| Documentation | `README.md`, `docs/dataset-and-model.md`, `PROJECT_STATUS.md` |

### Verification

| Check | Observed result |
| --- | --- |
| `python -m dataset.archives` | Extracted 33 maps, 825 Random scenarios, and 825 Even scenarios. A second run verified all 1,683 files against the source bytes. The source ZIP hashes matched the initial inspection. |
| `python -m dataset.audit` | Verified 200 scenario files and 171,130 start–goal pairs across all four focus layouts. Each file has distinct starts and distinct goals, and each pair shares a four-connected component. |
| `python -m pytest -q` | 49 passed, including parser rules, extraction, real-data integration, and Streamlit control tests. |
| `streamlit run app.py` | Verified the local HTTP health endpoint and inspected the default benchmark, Even scenario selection, marker labels, and the custom floor in the browser. Checked map rendering at desktop and 390 px viewport widths. |

The Windows virtual environment used Python 3.13.7, NumPy 2.5.5, Pandas 3.1.1, Plotly 6.9.0, Streamlit 1.67.0, and pytest 9.2.0. Run the commands above from the project root after following the Windows setup in [README.md](README.md).

### Phase 1 limits

- The binary terrain model supports `.`, `G`, `T`, `@`, and `O`. Custom inputs use a matched `.map` and `.scen` pair.
- The explorer shows static endpoint markers. The cardinal reachability audit applies to the four focus layouts and checks robots individually.
