# SWARM project instructions

- Read `PLAN.md` and `PROJECT_STATUS.md` before starting a phase. Preserve the phase boundary set by the user and record the files changed, verification commands and results, and known limitations after each phase.
- Keep the Windows entry point `streamlit run app.py`. Keep visualization and UI code separate from the importable dataset and algorithm modules. Implement core searches from scratch with Python data structures. Use type hints and docstrings where they clarify contracts.
- Use zero-based `(x, y)` positions and NumPy indexing `[y, x]`. Model four cardinal moves with unit cost and discrete synchronized time. Space-time planners also allow a unit-cost wait. Agents occupy their goal indefinitely after arrival.
- Preserve the supplied ZIPs and original benchmark ordering. Validate map identity, dimensions, and endpoint traversability before planning. Treat Moving AI reference distances as source metadata under its diagonal movement model.
- Validate computed trajectories independently before reporting success. Distinguish feasible solutions, failures, timeouts, and search limits. Document assumptions, correctness, and complexity using defined variables. Keep algorithm claims proportional to the evidence.
- Use identical seeded instances for comparisons. Record timing and memory in separate runs when tracing would alter timing. Compare solution quality only between valid solutions for the same instance. Document input selection and measurement methods.
- Run the relevant pytest checks and a smoke test through the feature's entry point. Keep documentation and reproduced results consistent with the tests, data, and observed behavior.
