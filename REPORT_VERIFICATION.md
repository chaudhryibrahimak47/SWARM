# SWARM report verification

The submission is capped at 15 pages including the cover, abstract, contents, and appendices. Its 18 numbered sections cover all instructor requirements. Section 9 gives the seven algorithms’ purpose, operation, pseudocode, dry run, correctness, time, space, and limitations in compact subsections. The report includes 19 numbered figures, 11 numbered data tables, seven editable equation blocks, and 11 cited references.

## Evidence and checks

| Check | Observed result |
| --- | --- |
| Full Python test suite | 112 passed in 7.54 s, zero failed. Coverage includes independent validation, statuses, bounded CBS, benchmark controls, and Streamlit behavior. |
| Archive verification | 1,683 extracted files verified across the three supplied ZIPs. |
| Warehouse audit | Four layouts, 200 warehouse scenario files, and 171,130 valid start/goal pairs. |
| Fresh static comparisons | Same validated optimal costs of 174 and 89 for BFS, Dijkstra and A*. The two report CSVs contain 11 untraced timing repetitions per measured median and separately traced peak bytes. |
| Archived fleet reference | 656 attempts, 470 valid solves and 186 timeouts. In 104 common solved repetitions, congestion-aware SOC was lower than fixed in 4, equal in 70, and higher in 30. |
| Archived small CBS suite | 60 attempts on six seeded cases, including 12/12 CBS solves and a maximum of 357 CBS high-level nodes. |
| Scripted fixture runs | Actual intersection, swap and narrow-corridor outputs in report_assets/fixture-trajectories.csv. Confirmed the default congestion scores 1.75 and 2.20 and three expanded CBS high-level nodes on the corridor. |
| Application smoke test | Opened all seven depicted views in the running Streamlit app. Executed a single-agent comparison and fixed-order and synchronized fleet simulations. |
| References | Checked author/publisher copies or official documentation for all 11 entries. Every entry is cited in the body and links to its source. |

The reference data is in results/mapf_trials.csv; the separate small-fleet data is in results/cbs_trials.csv. The reference attempt logs use a 650-tick horizon and 0.45 s deadline. The CBS log uses 35 ticks and the same clock cap. All quantitative route-quality comparisons exclude unsolved runs and compare the same case and trial. Allocation medians exclude absent or noncomparable traced results. The original fleet results were retained.

## Figure provenance

| Figures | Source |
| --- | --- |
| 1–2 | Fixture geometry and the parsed Boolean masks from the four supplied warehouse maps. |
| 3–4 | The actual application, planner and experiment module boundaries and call sequence. |
| 5–8 | Executed BFS/Dijkstra/A* expansion order, executed timed intersection paths, actual CBS tree decisions for the corridor, and the congestion scoring implementation. |
| 9–15 | Actual 1400 × 1050 browser captures of Overview, Live, Single-Agent, Multi-Agent, Experimental Analysis, Dataset Explorer, and About. |
| 16–19 | Fresh static CSVs and archived reference, control and CBS rows. |

## Reproduction

Run from the SWARM project root with its Python environment activated. The generated artifact inputs are in report_assets/concise_report.md. Python-docx is used by the report generator in addition to the existing SWARM runtime dependencies.

~~~powershell
python -m pytest -q
python -m dataset.archives
python -m dataset.audit
python -m experiments.single_agent --trials 11
python -m experiments.single_agent --warehouse warehouse-20-40-10-2-2 --family even --scenario 25 --assignment 100 --trials 11
python report_assets/generate_figures.py
python generate_report.py --export
~~~

The delivered measured CSVs let the figure script reproduce the figures without rerunning the timed experiments. Microsoft Word export populates the automatic Word TOC and renders the PDF. The generated copy retains the source section, Letter dimensions, margins, blue border, logos and cover graphics. Compact styles and grouped images accommodate the shortened page budget.

## Document verification

The Word renderer paginated the report, updated the native contents field, and exported the 15-page Letter PDF. Reopening the delivered DOCX in Word returned 15 pages, one automatic contents field, and seven native equations. A separate export of the reopened copy had matching text on every page. The visible cover, logo page, contents, borders, figures, tables, equations, captions, page footers and reference page were inspected from rendered page images. A pixel comparison confirmed the delivered PDF matched all 15 inspected pages. All 22 contents links and page references were checked against the headings. The original template's four media parts were verified byte for byte in the report package. The template SHA-256 is fbfbbb4ff532cf04d81c74cd88e117baeaee875493b71cc51b3dbfbc3e0f1d21.

## Measurement limits

The recorded fleet trials use two seeds, repeated fixed instances, a shared cooperative clock, and a finite horizon. Runtime and allocation depend on the host and background load. Exact hardware and memory provenance for the archived fleet runs is unavailable. Traced allocation counts Python bytes. The CBS suite covers 2–4 robots and cannot establish larger-fleet performance. The concise report uses grouped renders for screenshots and some diagrams. Original-resolution assets are available for closer inspection.
