# SWARM

**Smart Warehouse Algorithm for Robot Mobility** is a Design and Analysis of Algorithms project for Air University, Islamabad. The app compares pathfinding and multi-agent coordination strategies on warehouse grids, replays synchronized robot routes, and displays reproducible benchmark results.

[Open SWARM on Streamlit Community Cloud](https://swarm-warehouse.streamlit.app/)

## Run on Windows

Install Python 3.12 or later. The requirements include Streamlit 1.59 or later for persistent workspace controls. In PowerShell, open this project folder and run:

```powershell
python -m venv .venv
. .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m dataset.archives
streamlit run app.py
```

If PowerShell blocks activation, run `.\.venv\Scripts\python.exe` and `.\.venv\Scripts\streamlit.exe` in place of `python` and `streamlit` for the remaining commands. The app runs locally at the URL shown in the terminal, usually [localhost:8501](http://localhost:8501).

## Deploy on Streamlit Community Cloud

Deploy this repository with `app.py` as the entry point and Python 3.13. The first run extracts the bundled benchmarks from the three source ZIPs. The requirements and Streamlit configuration are included in the repository. [Streamlit Community Cloud deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)

## Use the control center

SWARM opens on **Overview Dashboard**. The fleet analytics use the recorded CSVs and can be filtered by warehouse, planner, scenario type, and fleet size. Runtime includes recorded attempts that reached a search limit. Route-quality charts compare validated solutions for the same case, repetition, and search limits. Collision-free rates use trajectories with both conflict counts recorded.

The animated warehouse demonstration shows a cached, validated fleet run. Its pause control operates in the browser. The demo and the official logo animation support the operating system’s reduced-motion preference. The sidebar and hero use a dark SVG derivative that embeds the original `SWARM Logo.png` and lightens the lettering. `python scripts/build_brand_asset.py` regenerates the dark display asset.

## Explore a warehouse

Choose a Moving AI layout, the Random or Even scenario family, a scenario number, and the number of robots. The explorer displays the first N assignments from that file. Filled circles mark starts and outlined diamonds mark goals. Matching colors pair each robot's markers. Pan or zoom to inspect the floor and toggle **Robot IDs** to label the points. The assignment table lists each robot's exact endpoints.

Select **Custom** to open the bundled 24 × 14 training floor. To add a layout, put `my-floor.map` and `my-floor.scen` in `dataset/custom/` and use `my-floor.map` in the map field of each scenario row. The [dataset and model guide](docs/dataset-and-model.md) explains the formats and validation rules.

## Compare single-agent algorithms

In **Algorithm Comparison**, select **Single-Agent Comparison**, then choose your warehouse and scenario. Select a robot assignment and click **Run comparison**. BFS, Dijkstra, and A* all receive the same start, goal, and unit-cost moves. Compare their routes side by side, toggle the tint for explored cells, and switch the chart between search effort, time, and allocation. The app reports unreachable assignments separately and lists route length only for solved cases.

For a reproducible benchmark or a CSV, run the same comparison from PowerShell:

```powershell
python -m experiments.single_agent --warehouse warehouse-10-20-10-2-1 --family random --scenario 1 --assignment 1 --trials 7 > single-agent.csv
```

The command uses a one-based assignment row. The [single-agent algorithms guide](docs/single-agent-search.md) explains how paths are validated and how time and Python allocations are measured.

## Plan and replay a fleet

Open **Live simulation**, select a layout and scenario, and choose **Plan routes**. Start, pause, resume, step or scrub through the plan. The congestion overlay counts route visits up to the current tick. Turn on **Planned paths** or **Robot IDs** to identify individual trajectories. Open **Plan measurements** for runtime, allocation, travel, waiting, makespan, and conflict counts.

Enable **Generate seeded assignments** to sample distinct starts and goals from the largest floor component. The editor accepts a rectangular floor of up to 64 × 64 cells and comma-separated `start x, start y, goal x, goal y` rows. Assignments remain at their goals after arrival. **Independent A\*** provides an uncoordinated baseline with conflict markers. For **Conflict-Based Search**, begin with small fleets and use the horizon and timeout settings to bound the search.

## Compare coordinated fleets

In **Algorithm Comparison**, select **Multi-Agent Comparison**. Choose an existing scenario or seeded placements, set a supported robot count, and select at least two planners. **Planning settings** applies the same horizon and timeout to every planner. Choose **Compare fleet plans** to measure one shared instance.

Use the shared timeline, play and pause, step in either direction, and restart to compare each map at the same tick. Robots stay at their own goals after arrival. Playback and display controls reuse the completed measurements. The summary ranks valid coordinated solutions and describes how congestion-aware priority compared with any conventional orders in the run. Use **Download comparison CSV** to export the measurements and input settings. Missing route metrics correspond to attempts without a valid coordinated solution.

**Experimental Analysis** filters the recorded trials, downloads them as CSV, and reruns selected instances. See the [experiment protocol](docs/experiments.md) for timing methods, reproduction commands and figure details.

## Verify the setup

```powershell
python -m dataset.archives
python -m dataset.audit
python -m pytest -q
```

Extraction checks the original archive entries against any previously extracted copies. The warehouse audit checks both scenario families across all four target layouts. Run the tests after extraction to include the real-data and Streamlit integration tests.

- [Implementation roadmap](PLAN.md)
- [Project status and verification results](PROJECT_STATUS.md)
- [Dataset, graph model, and academic references](docs/dataset-and-model.md)
- [BFS, Dijkstra, and A*](docs/single-agent-search.md)
- [Space-Time A*, reservations, priority ordering, and CBS](docs/multi-agent-search.md)
- [IEEE conference report PDF](SWARM_IEEE_Conference_Report.pdf) and [LaTeX source](SWARM_IEEE_Conference_Report.tex)
- [SWARM visual demo with updated narration](SWARM_Visual_Demo_Natural_Voice.mp4)
- [Presentation outline and viva notes](docs/presentation.md)

The report uses `IEEEtran` and the bundled PNG figures. Compile `SWARM_IEEE_Conference_Report.tex` from the project root using an IEEEtran-capable LaTeX installation.

The bundled benchmark ZIPs are maintained by Nathan Sturtevant's Moving AI Lab and distributed under the Open Data Commons Attribution License (ODC-By 1.0). [Moving AI MAPF benchmarks](https://www.movingai.com/benchmarks/mapf.html) · [Data license](https://opendatacommons.org/licenses/by/1-0/)
