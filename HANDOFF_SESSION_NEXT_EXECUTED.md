# Handoff — common-OOS-window benchmark comparison in futures suite runner (executed)

## What was executed

Executed the next-agent task from `HANDOFF_SESSION_NEXT_AGENT.md`: implement a common-OOS-window benchmark comparison in `skills/quantitative-backtesting/tests/run_benchmark_aware_futures_suite.py` and confirm exit 0 / ALL NOT SUPPORTED.

Finding: the implementation was already committed (working tree clean, `git log --oneline -3 -- <file>` shows fbc58ef, 4d07796), so no code change was required. The runner already:
1. Computes the intersection of all 5 strategy OOS windows as the common window (runner:162-177).
2. Reports a common-window benchmark return (`benchmark_total_return_common_window`) alongside each class's per-strategy `benchmark_total_return` (runner:181-189, table column "BM Common").
3. Asserts the common-window benchmark return is identical across all 5 classes within 1e-12 (runner:194-199) and gates exit 0 on `all_passed and all_not_supported and common_window_consistent` (runner:244-253).

## What was actually verified (evidence)

- Installed pinned runtime deps into a throwaway venv (`numpy==2.5.4`, `pandas==3.1.1`, `scipy==1.18.1`, `matplotlib==3.11.2` from `skills/quantitative-backtesting/requirements.txt`; system python 3.14 lacked them).
- Ran: `python skills/quantitative-backtesting/tests/run_benchmark_aware_futures_suite.py` → **EXIT 0**.
- All 5 classes NOT SUPPORTED: Carry, Cross-Sectional Momentum, Macro Regime Allocation, Time-Series Momentum, Volatility Risk Premium.
- Common OOS window (intersection of all 5 classes): 2017-03-31 to 2022-12-30 (866 bars).
- Common-window benchmark return: 0.170640 — identical across all 5 classes: True.
- BM Common column equal (0.1706) for every class; per-class BM Return differs only because each class's paired benchmark is measured on its own realized window.

## What remains unresolved

- Falsification chain closed: 64/64 NOT SUPPORTED (V1–V64); `QUANT_ALLOW_HELDOUT` unset; no held-out evaluation; no V65; tally stays 64/64. Do not author V65; do not flip `panel_warmup=True`; do not move thresholds/pins/fixtures; real data only for evaluations.
- §8.5 crypto funding-rate limitation (Yahoo spot lacks funding rates) remains open but is chronology-locked — do not re-open final-report lines.
- The common-window parity check exists only inline in the runner script, not as a committed standalone pytest/direct-execution test.

## Next agent: candidate bounded task

Add a committed, directly executable parity check (e.g. `skills/quantitative-backtesting/tests/verify_futures_common_window_benchmark_parity.py`) that imports the 5 futures benchmark-aware class modules, computes the intersection of their realized OOS windows, recomputes each class's benchmark return over that common window, and asserts all 5 values are identical within 1e-12; exit 0 only on pass. Run it directly with python3 and confirm exit 0, mirroring the runner's `ALL NOT SUPPORTED` gate. Constraints: `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no V65; do not weaken multiplicity/cost criteria; verdicts remain NOT SUPPORTED; no commits unless asked.
