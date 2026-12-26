"""Build the SWARM report figures and execute the documented route fixtures."""

from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path
from statistics import median

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import FancyArrowPatch, Rectangle

ASSETS = Path(__file__).resolve().parent
ROOT = ASSETS.parent
sys.path.insert(0, str(ROOT))

from algorithms.astar import astar
from algorithms.bfs import bfs
from algorithms.cbs import cbs
from algorithms.congestion_aware import Weights, congestion_scores
from algorithms.dijkstra import dijkstra
from algorithms.prioritized_planning import Strategy, prioritized_plan
from core.planning import Deadline, SearchLimits, Status
from core.robot import Robot
from core.validator import validate_plan
from core.warehouse import parse_map, read_map
from dataset.catalog import WAREHOUSE_NAMES, map_path
from experiments.metrics import motion_metrics

BLUE, NAVY, TEAL, GRAY, PALE = "#2e74b5", "#193651", "#18766f", "#58687a", "#eaf2f9"
RED = "#a94142"
ORDER = ["Fixed order", "Shortest first", "Longest first", "Congestion-aware"]
SHORT = ["Fixed", "Shortest", "Longest", "Congestion"]
COLORS = [GRAY, BLUE, "#b47529", TEAL]
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "text.color": NAVY,
    "axes.labelcolor": NAVY, "axes.edgecolor": "#a1b2c3", "axes.spines.top": False,
    "axes.spines.right": False, "xtick.color": NAVY, "ytick.color": NAVY,
    "legend.frameon": False, "savefig.facecolor": "white",
})


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def save(fig, name):
    fig.savefig(ASSETS / name, dpi=300, bbox_inches="tight", pad_inches=0.10)
    plt.close(fig)


def board(rows, name):
    return parse_map(f"type octile\nheight {len(rows)}\nwidth {len(rows[0])}\nmap\n" +
                     "\n".join(rows), name=name)


def naked(ax, xlim=(0, 1), ylim=(0, 1)):
    ax.set(xlim=xlim, ylim=ylim)
    ax.axis("off")


def box(ax, x, y, content, size=10, shaded=True):
    ax.text(x, y, content, ha="center", va="center", fontsize=size,
            bbox=dict(boxstyle="round,pad=.42", fc=PALE if shaded else "white",
                      ec=BLUE, lw=0.9))


def arrow(ax, start, end, color=BLUE, shrink=7, bend=0):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", color=color, lw=1.4,
                                mutation_scale=12, shrinkA=shrink, shrinkB=shrink,
                                connectionstyle=f"arc3,rad={bend}"))


def draw_floor(ax, floor):
    ax.imshow(floor.grid, cmap=ListedColormap([NAVY, "#f1f6fb"]), vmin=0, vmax=1,
              interpolation="nearest")
    ax.set_xticks([x - .5 for x in range(floor.width + 1)], minor=True)
    ax.set_yticks([y - .5 for y in range(floor.height + 1)], minor=True)
    ax.grid(which="minor", color="white", alpha=.95)
    ax.tick_params(which="both", bottom=False, left=False, labelbottom=False, labelleft=False)
    for spine in ax.spines.values():
        spine.set_visible(False)


def fixture_figures():
    """Run the planner and independent validator on each documented fixture."""
    corridor = board([".....", "TT.TT"], "corridor")
    intersection = board(["T.T", "...", "T.T"], "intersection")
    swap = board([".."], "swap")
    aisle = (Robot(1, (2, 1), (2, 0)), Robot(2, (0, 0), (4, 0)))
    cross = (Robot(1, (1, 0), (1, 2)), Robot(2, (0, 1), (2, 1)))
    passing = (Robot(1, (0, 0), (1, 0)), Robot(2, (1, 0), (0, 0)))
    limits = SearchLimits(8, 2.0)
    fixtures = [
        (intersection, cross, [Strategy.INDEPENDENT, Strategy.FIXED]),
        (swap, passing, [Strategy.INDEPENDENT, Strategy.FIXED, Strategy.CBS]),
        (corridor, aisle, [Strategy.INDEPENDENT, Strategy.FIXED, Strategy.SHORTEST,
                           Strategy.LONGEST, Strategy.CONGESTION, Strategy.CBS]),
    ]
    outcomes = {}
    with (ASSETS / "fixture-trajectories.csv").open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["fixture", "planner", "status", "moves", "soc", "makespan", "waits",
                         "vertex", "edge", "expanded", "high_level", "paths"])
        for floor, robots, planners in fixtures:
            for strategy in planners:
                result = (cbs(floor, robots, limits) if strategy == Strategy.CBS
                          else prioritized_plan(floor, robots, limits, strategy))
                outcomes[floor.name, strategy] = result
                metrics = [""] * 6
                if result.paths:
                    found = validate_plan(floor, robots, result.paths)
                    assert (not found) == (result.status in (Status.SOLVED, Status.INDEPENDENT))
                    m = motion_metrics(result.paths)
                    metrics = [m.distance, m.sum_of_costs, m.makespan, m.waiting,
                               m.vertex_conflicts, m.edge_conflicts]
                writer.writerow([floor.name, strategy, result.status, *metrics, result.expanded,
                                 result.high_level_nodes, result.paths])

    routes = {r.id: astar(corridor, r.start, r.goal).path for r in aisle}
    assert congestion_scores(corridor, routes, Weights(), Deadline(2)) == {1: 1.75, 2: 2.2}
    assert outcomes["corridor", Strategy.CBS].high_level_nodes == 3
    timeline = outcomes["intersection", Strategy.FIXED].paths
    fig, axs = plt.subplots(1, 4, figsize=(7.3, 2.1))
    for tick, ax in enumerate(axs):
        draw_floor(ax, intersection)
        ax.set_title(f"Tick {tick}" + (" · B waits" if tick == 1 else ""), fontsize=10)
        for robot, color, label in ((1, BLUE, "A"), (2, TEAL, "B")):
            path = timeline[robot]
            x, y = path[min(tick, len(path) - 1)]
            ax.scatter(x, y, color=color, s=320, zorder=4)
            ax.text(x, y, label, color="white", ha="center", va="center", weight="bold", zorder=5)
    save(fig, "reservation.png")

    fig, axs = plt.subplots(1, 3, figsize=(7.7, 2.35), layout="constrained")
    each = [(intersection, "Vertex conflict · tick 1"),
            (swap, "Opposing swap · tick 1"), (corridor, "Aisle with a parking pocket")]
    for ax, (floor, title) in zip(axs, each, strict=True):
        draw_floor(ax, floor)
        ax.set_title(title, fontsize=9.4, pad=8, fontweight="bold")
    axs[0].scatter(1, 1, color=RED, marker="X", s=117, zorder=4)
    arrow(axs[0], (1, 0), (1, 1), BLUE, 10)
    arrow(axs[0], (0, 1), (1, 1), TEAL, 10)
    axs[0].text(1, 0, "A", va="center", ha="center", weight="bold")
    axs[0].text(0, 1, "B", va="center", ha="center", weight="bold")
    arrow(axs[1], (0, -.13), (1, -.13), BLUE, 11)
    arrow(axs[1], (1, .13), (0, .13), TEAL, 11)
    axs[1].text(0, .02, "A", va="center", ha="center", weight="bold")
    axs[1].text(1, .02, "B", va="center", ha="center", weight="bold")
    axs[2].plot([0, 4], [0, 0], color=TEAL, lw=2)
    arrow(axs[2], (2, .9), (2, 0), BLUE, 4)
    for position, label, color in (((0, 0), "B", TEAL), ((4, 0), "B′", TEAL),
                                    ((2, 1), "A", BLUE), ((2, 0), "A′", BLUE)):
        axs[2].scatter(*position, s=120, color=color, zorder=4)
        axs[2].text(*position, label, color="white", ha="center", va="center",
                    fontsize=8, weight="bold", zorder=5)
    save(fig, "collisions.png")


def model_figures():
    fig, axs = plt.subplots(2, 2, figsize=(7.3, 4.05), layout="constrained")
    for ax, name in zip(axs.flat, WAREHOUSE_NAMES, strict=True):
        floor = read_map(map_path(name))
        ax.imshow(floor.grid, cmap=ListedColormap([NAVY, "white"]), vmin=0, vmax=1,
                  interpolation="nearest")
        ax.set_title(f"{name} · {floor.width} × {floor.height}", fontsize=9, pad=5)
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_visible(True)
    save(fig, "warehouse-masks.png")

    floor = board(["...", "...", "..."], "open-three")
    fig, axs = plt.subplots(1, 3, figsize=(6.9, 2.35), layout="constrained")
    for solver, name, ax in zip((bfs, dijkstra, astar), ("BFS", "Dijkstra", "A*"), axs, strict=True):
        draw_floor(ax, floor)
        result = solver(floor, (0, 1), (2, 1))
        assert result.cost == 2
        for index, (x, y) in enumerate(result.explored, 1):
            ax.add_patch(Rectangle((x-.48, y-.48), .96, .96, facecolor="#cfe0f1", alpha=.8))
            ax.text(x, y - .18, str(index), ha="center", va="center", weight="bold", fontsize=11)
        ax.plot([0, 2], [1.17, 1.17], color=TEAL, lw=2)
        ax.scatter([0, 2], [1.17, 1.17], color=TEAL, s=35, zorder=3)
        ax.set_title(f"{name} · {result.nodes_expanded} accepted", fontsize=10)
    save(fig, "search-example.png")

    fig, ax = plt.subplots(figsize=(7.5, 3.45))
    naked(ax)
    locations = {
        "Moving AI or custom\nscenario inputs": (.18, .88),
        "Parse map and scenario\nvalidate dimensions / cells": (.51, .88),
        "Implicit grid graph\n+ ordered assignments": (.84, .88),
        "Planner selection\nand route search": (.18, .57),
        "Reservations or CBS\nconflict constraints": (.51, .57),
        "Independent trajectory\nvalidation": (.84, .57),
        "Streamlit dashboard\nand Plotly visualization": (.18, .25),
        "Synchronized\nsimulation engine": (.51, .25),
        "Untraced time / traced\nallocations + route metrics": (.84, .25),
        "Recorded CSVs and experimental analysis": (.5, .04),
    }
    for content, (x, y) in locations.items():
        box(ax, x, y, content, size=8)
    for start, end in [
        ((.292,.88),(.385,.88)), ((.63,.88),(.726,.88)),
        ((.84,.82),(.18,.64)), ((.28,.57),(.389,.57)), ((.621,.57),(.738,.57)),
        ((.80,.51),(.55,.31)), ((.398,.25),(.3,.25)),
        ((.84,.50),(.84,.32)), ((.76,.18),(.64,.07)), ((.355,.08),(.23,.18)),
    ]:
        arrow(ax, start, end, shrink=0)
    save(fig, "architecture.png")

    fig, ax = plt.subplots(figsize=(7.5, 2.15))
    naked(ax)
    for x, label in [(.16, "Select layout, seed\nand assignment prefix"),
                     (.5, "Run planner and\ncheck outcome"),
                     (.84, "Independently validate\ncomplete trajectories")]:
        box(ax, x, .76, label, size=9)
    box(ax, .18, .20, "Store status and elapsed time\nfor every attempt", size=9)
    box(ax, .53, .20, "Separate traced run\nfor comparable allocation", size=9)
    box(ax, .86, .20, "Replay valid paths and\ncompare matched quality", size=9)
    arrow(ax, (.277,.76),(.39,.76), shrink=1)
    arrow(ax, (.612,.76),(.71,.76), shrink=1)
    arrow(ax, (.46,.63),(.21,.34), shrink=3)
    arrow(ax, (.5,.63),(.53,.35), shrink=3)
    arrow(ax, (.84,.63),(.86,.35), shrink=3)
    save(fig, "methodology.png")

    fig, ax = plt.subplots(figsize=(7.45, 2.48))
    naked(ax)
    box(ax, .5, .85, "Root · SOC 5\nA and B share (2, 0) at tick 2", size=9)
    box(ax, .21, .50, "Ban A at tick 2 · SOC 7\nA arrives at tick 3 · valid", size=9)
    box(ax, .74, .50, "Ban B at tick 2 · SOC 6\nNext conflict at tick 3", size=9)
    box(ax, .58, .14, "Also ban A at tick 3\nSOC 9", size=8)
    box(ax, .88, .14, "Also ban B at tick 3\nSOC 7", size=8)
    for start, end in [((.46,.75),(.25,.6)), ((.55,.75),(.70,.6)),
                       ((.72,.4),(.6,.24)), ((.77,.4),(.86,.24))]:
        arrow(ax, start, end, shrink=4)
    save(fig, "cbs-tree.png")

    fig, ax = plt.subplots(figsize=(7.55, 1.66))
    naked(ax)
    for x, content in [(.12, "Static A*\npaths"),
                       (.366, "Distance, overlap,\nbottlenecks and risk"),
                       (.633, "Stable descending\nscore and length"),
                       (.882, "Space-time routes\nand reservations")]:
        box(ax, x, .57, content, size=9)
    for a, b in [(.205,.257),(.480,.522),(.741,.776)]:
        arrow(ax, (a,.57),(b,.57), shrink=0)
    ax.text(.50, .12, "Weights change ordering. Feasibility comes from timed constraints and validation.",
            ha="center", fontsize=9)
    save(fig, "congestion-workflow.png")


def chart_axes(ax, ylabel):
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", alpha=.6, color="#cbd7e4")
    ax.set_axisbelow(True)


def figures_from_results():
    single = [read_csv(ASSETS / f"single-{size}.csv") for size in ("small", "large")]
    fig, axs = plt.subplots(1, 3, figsize=(7.45, 2.65), layout="constrained")
    for ax, key, ylabel, divisor in zip(
        axs, ["median_runtime_ms", "peak_python_bytes", "nodes_expanded"],
        ["Median elapsed (ms)", "Peak Python (KiB)", "Accepted cells"], [1, 1024, 1], strict=True,
    ):
        for i, (sample, label, color) in enumerate(zip(single, ["Random row 1", "Even row 100"],
                                                          [BLUE, TEAL], strict=True)):
            ax.bar([x + (i-.5)*.32 for x in range(3)],
                   [float(row[key])/divisor for row in sample], width=.31, label=label, color=color)
        ax.set_xticks(range(3), ["BFS", "Dijkstra", "A*"])
        chart_axes(ax, ylabel)
    axs[0].legend(fontsize=7)
    save(fig, "single-metrics.png")

    reference = read_csv(ROOT / "results" / "mapf_trials.csv")
    fig, axs = plt.subplots(1, 2, figsize=(7.4, 2.95), layout="constrained")
    populations = [1, 5, 10, 20, 30, 50, 100]
    for marker, planner, color, label in zip("o^sD", ORDER, COLORS, SHORT, strict=True):
        bins = [[r for r in reference if r["warehouse"] in (WAREHOUSE_NAMES[0], WAREHOUSE_NAMES[-1])
                 and int(r["robots"]) == n and r["planner"] == planner] for n in populations]
        assert all(len(sample) == 16 for sample in bins)
        axs[0].plot(populations, [100*sum(int(r["solved"]) for r in sample)/len(sample)
                                 for sample in bins], color=color, marker=marker, lw=1.6, label=label)
        axs[1].plot(populations, [median(float(r["runtime_ms"]) for r in sample)
                                 for sample in bins], color=color, marker=marker, lw=1.6)
    for ax, ylabel in zip(axs, ("Solved attempts (%)", "Median elapsed (ms)"), strict=True):
        chart_axes(ax, ylabel)
        ax.set_xlabel("Robots")
        ax.set_xscale("log")
        ax.set_xticks(populations, populations)
    axs[1].axhline(450, lw=.8, ls=":", color=GRAY)
    axs[0].legend(fontsize=7, loc="lower left", ncol=2)
    save(fig, "scaling.png")

    fig, axs = plt.subplots(1, 2, figsize=(7.15, 2.55), layout="constrained")
    for ax, conditions, labels, title in zip(
        axs, (("0% target", "10% target", "22% target"), ("dispersed", "single-gate")),
        (("0%", "10.1%", "22.0%"), ("Dispersed", "One gate")),
        ("20 robots · density control", "10 robots · arrangement control"), strict=True,
    ):
        sets = [[r for r in reference if r["condition"] == name] for name in conditions]
        ax.bar(range(len(sets)), [median(int(r["sum_of_costs"]) for r in sample) for sample in sets],
               color=[BLUE, TEAL, GRAY][:len(sets)], width=.55)
        ax.set_xticks(range(len(sets)), labels)
        ax.set_title(title, fontsize=9)
        chart_axes(ax, "Median sum of costs (ticks)")
    save(fig, "controls.png")

    small = read_csv(ROOT / "results" / "cbs_trials.csv")
    planners = [*ORDER, "Conflict-Based Search"]
    pairs = defaultdict(dict)
    for row in small:
        pairs[row["case_id"], row["trial"]][row["planner"]] = row
    assert len(pairs) == 12 and all(int(row["solved"]) for row in small)
    fig, axs = plt.subplots(1, 2, figsize=(7.45, 2.7), layout="constrained")
    labels = [*SHORT, "CBS"]
    axs[0].bar(range(5), [median(float(r["runtime_ms"]) for r in small if r["planner"] == planner)
                          for planner in planners], color=[*COLORS, NAVY])
    axs[0].set_xticks(range(5), labels, rotation=19)
    chart_axes(axs[0], "Median elapsed (ms)")
    tied, higher = [], []
    for planner in ORDER:
        deltas = [int(pair[planner]["sum_of_costs"]) -
                  int(pair[planners[-1]]["sum_of_costs"]) for pair in pairs.values()]
        assert min(deltas) >= 0
        tied.append(deltas.count(0))
        higher.append(sum(n > 0 for n in deltas))
    axs[1].bar(range(4), tied, color=BLUE, label="Equal SOC")
    axs[1].bar(range(4), higher, bottom=tied, color="#b47529", label="Higher SOC")
    axs[1].set_xticks(range(4), SHORT, rotation=19)
    axs[1].set_ylim(0, 14)
    chart_axes(axs[1], "Paired attempts vs CBS")
    axs[1].legend(loc="upper left", fontsize=7, ncol=2)
    save(fig, "cbs-results.png")


if __name__ == "__main__":
    fixture_figures()
    model_figures()
    figures_from_results()
