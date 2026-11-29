# Handoff — Session 184 — First-principles reproducibility test for core performance metrics (4/4)

## Prior assignment executed
HANDOFF_SESSION_183.md assigned: close the parallel `regime_cost_multipliers`
gap in the two Monte Carlo `parameter_optimization(...)` calls and extend the
test. **That task was already complete in this tree** (single commit `bba5148`,
clean working tree): both call sites forward `regime_cost_multipliers`
(`scripts/walk_forward.py:11300` and `:11793`) and
`tests/test_monte_carlo.py::test_monte_carlo_parameter_optimization_forwards_regime_impact`
already asserts BOTH `regime_impact_coefficients` and `regime_cost_multipliers`
from both entry points. Verified: `python3 tests/test_monte_carlo.py` →
**28/28 passed**, EXIT 0. No change needed there.

## New task selected (bounded, high-value, this tree)
Audit of `tests/test_performance.py` (34 tests) showed it exercises the engine's
OWN behaviour (total return, annualization, trade analytics, benchmark alpha)
but **never independently recomputes the core risk/return statistics**. A sign
flip, a percentile-convention change, a population-vs-sample std switch, or a
raw-vs-excess kurtosis change would leave every existing test green. This is the
same gap the DSR/DAR reproducibility tests were written to close.

## What changed
ONE new file only (no production code, no fixture, no hash, no catalog touched):
- `skills/quantitative-backtesting/tests/test_performance_metrics_reproducibility.py`
  (+~330 lines). Builds one deterministic, non-degenerate daily return series
  (seed 12345, 504 bdays, injected drawdown at bars 100–140), recomputes 16
  metrics from first principles with numpy/scipy (independent code path — no
  engine formula helper is called; only `_annualization_factor` is reused, and
  that is separately pinned), and asserts `calculate_metrics` reproduces each to
  `REL_TOL=1e-9`. Pins: total_return, annualized_return, annualized_volatility,
  sharpe_ratio, sortino_ratio, calmar_ratio, max_drawdown, avg_drawdown, var_95,
  cvar_95, var_99, cvar_99, skewness, kurtosis, tail_ratio, omega_ratio.
  Registered in the file's `TEST_REGISTRY` with the standard
  `test_main_registers_every_module_level_test` structural guard.

## What was actually verified (evidence)
- `python3 -m py_compile tests/test_performance_metrics_reproducibility.py` → COMPILE_OK.
- `python3 tests/test_performance_metrics_reproducibility.py` → **4/4 passed**, EXIT 0.
- Deterministic: two consecutive runs byte-identical (`DETERMINISTIC_IDENTICAL`).
- Non-vacuity PROVEN (throwaway probe, no file change): a ddof=0 (population std)
  sharpe would NOT match the engine (`test_would_catch_ddof_regression: True`), and
  a raw (Pearson) kurtosis would NOT match (`test_would_catch_raw_kurtosis: True`).
- Existing suite still green: `python3 tests/test_performance.py` → **34/34 passed**.
- `git status --short` → only the new untracked test file; nothing else modified.
- Nothing committed.

## What remains unresolved
- **OMEGA RATIO DEVIATION (new, evidence-based next task):** the engine computes
  `omega_ratio = (1 + sum(gains)) / |sum(losses)|` (`scripts/performance.py:634`)
  but `references/metrics_definitions.md:137` documents
  `sum(gains) / |sum(losses)|`. On the fixture the two differ materially:
  engine **1.524** vs documented **1.034** (~47% overstatement). No test pinned
  omega before this session. `test_omega_ratio_deviation_from_documented`
  CHARACTERIZES the current behaviour and will FAIL (forcing a deliberate
  update) if the formula is corrected — it does not endorse the `1+`.
- Committed example artifacts carry the inflated omega and would go stale on a
  fix: `examples/example_reproducible_output/{metrics.json,tear_sheet.html}`
  (omega 1.62), `examples/example_panel_output/...` (2.44), `results/...`.
  `test_reproducible_backtest_example.py` only checks two FRESH runs are
  byte-identical (not committed values), so a code fix would NOT break it — but
  the committed artifacts must be regenerated for consistency.
- DATA PROVENANCE (pre-existing, blocked offline): committed `real_market_data`
  CSVs contested (PROVENANCE.json vs HANDOFF_SESSION_164.md). Needs network; do
  NOT fabricate or edit pinned hashes.
- matplotlib is a DECLARED dep (`requirements.txt`: matplotlib==3.11.2) but is
  absent in this sandbox, so `tests/test_reporting.py` shows ~11 figure-test
  failures that are pure environment, not code defects. Install per
  requirements.txt to run them.

## Approaches that already failed (do not repeat)
- `pytest` absent in this env; run quant-backtesting tests directly with
  `python3 tests/<file>.py` (foreground).
- `background_process` runs in a separate FS namespace where the repo is NOT
  visible — run tests foreground.
- Do NOT re-attempt offline data-provenance restoration.
- Do NOT assert `train_start < test_start` for CPCV folds (leak guard is
  purge/embargo, not chronological order).
- Full `test_walk_forward.py` needs tool `timeout` 600000 + inner `timeout 580`.

## One precise next task (bounded, evidence-based, this tree)
Decide and implement the omega-ratio correction as a deliberate, verified change:
1. Fix `scripts/performance.py:634` to the documented formula
   `returns[returns > 0].sum() / abs(returns[returns < 0].sum())` (drop the
   `1 +`), and update the short comment there.
2. Update `test_omega_ratio_deviation_from_documented` in
   `tests/test_performance_metrics_reproducibility.py` to instead assert the
   engine now MATCHES the documented formula (rename to
   `test_omega_ratio_matches_documented`), and drop the deviation note from the
   module docstring.
3. Regenerate the committed example artifacts that carry omega so they stay
   consistent (`examples/example_reproducible_output/`,
   `examples/example_panel_output/`, `results/`) using the existing generators;
   do NOT hand-edit pinned hashes.
4. Verify: `python3 tests/test_performance.py` (34/34),
   `python3 tests/test_performance_metrics_reproducibility.py` (4/4),
   `python3 tests/test_reproducible_backtest_example.py`, and a quick
   `python3 tests/test_reporting.py` (needs matplotlib per requirements.txt).
   Scope to `performance.py` + the two test files + regenerated artifacts; do NOT
   touch the inherited marketplace catalog or pinned data hashes. Do NOT commit
   unless asked.
- Anchor: `scripts/performance.py:632-646`; doc `references/metrics_definitions.md:134-140`;
  characterization test `tests/test_performance_metrics_reproducibility.py::test_omega_ratio_deviation_from_documented`.