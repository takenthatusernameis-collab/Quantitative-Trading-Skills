# Resolution-floor code triage: cause pinned to code, specific metric-moving change not yet isolated

**Status:** investigation complete; no regression found; no code changed; no commit made.
**Scope:** `skills/quantitative-backtesting/scripts/walk_forward.py` and `measure_resolution_vs_sample_size.py` between the October capture commits (`6415fba1` WF window sweep, `42e7ebda` cost sweep) and HEAD (`ca7bb953`, measurement-identical head `40c48c2b`).

## Cause (already established)

Session 310's environment isolation (`RESOLUTION_FLOOR_ENV_ISOLATION.md`) proved the October-vs-HEAD resolution-floor divergence is **code, not environment**: each commit reproduces its own committed capture under a shared pinned environment (`E_mid` = py3.12.3/np2.5.5/pd3.1.2), yet the commits differ on every WF cell and ~903/1296 cost cells. The disposition (`RESOLUTION_FLOOR_DISPOSITION.md`) verified the estimator formulas (`_build_test_resolution`, `_solve_minimum_effect`, `deflated_sharpe_ratio`, `deflated_alpha_ratio`, etc.) are formula-identical between Oct and HEAD, so the divergence is downstream of the estimator — in run/cost/period handling or the measure-script metric aggregation.

## What this session ruled out (evidence-based elimination)

| Candidate | Finding | Evidence |
|---|---|---|
| Dependency/environment drift | RULED OUT | Session 310 isolation: each commit reproduces its capture under `E_mid`; commits still differ |
| Real-data CSV changed | RULED OUT | `assets/example_data/sample_ohlcv.csv`: 505 lines at both commits, `git diff` empty |
| Synthetic control fixture changed | RULED OUT | `generate_positive_control_data.py`: empty diff Oct..HEAD; constants fixed (CONTROL_PERIODS=5040, etc.) |
| Estimator formula change | RULED OUT | Disposition §3: all estimator functions formula-identical |
| `_calculate_strategy_returns` behavior change | NO-OP for captures | Every added lever (`regime_impact_coefficients`, sqrt impact, `regime_participation_rates`, `max_impact`, `max_participation_rate`) is opt-in with `None` default; docstrings state "None (the default) is a no-op: every published number is unchanged." Captures pass none of these. |
| Panel-alignment fix (commit `09a8168a`) | NO-OP for captures | Single-asset byte-identical (verified in that commit); captures are single-asset (`data_loader` single DataFrame; fixture is "a single synthetic price series") |
| Execution position handling | UNCHANGED | `fill_rate` / `latency` / `EXECUTION_WARMUP_BARS` / `positions = signals.shift(...)`: no non-comment diff |
| `parameter_optimization` call/signature | behavior-preserving refactor | Removed lines are moved PIT-validation + parameter-loop plumbing into `parameter_optimization`; added cost params (`borrow_cost`, `funding_cost`, …) are `None`-default |
| Measure-script cost routing | NO-OP for captures | `_resolved_costs(None)` returns `commission=COMMISSION, slippage=SLIPPAGE` — identical to Oct's hardcoded `commission=COMMISSION, slippage=SLIPPAGE`; `_cost_payload`/`_resolved_costs` are identity for `_cost_regime_record` inputs |
| Measure-script JSON keys | metadata only | `_observed_by_size` key int→string; `--extrapolate` flag; `summarize`/`_summarize_cpcv_sweep` additions are CPCV summarization/format |
| `deflated_alpha_ratio` guard | non-triggering | Disposition §3: input-validation guard added but did not trigger in the capture |

## Remaining candidate (not yet pinned)

All code-read candidates above are behavior-preserving for the locked captures, yet the metrics diverge systematically. The two locations not fully resolved by reading are:

1. **`walk_forward_analysis` / `cpcv_analysis` / `out_of_sample_validation` period-and-observation construction** — the drivers gained large additions (common-window benchmark, regime plumbing) alongside the moved parameter loop. A change to how windows/periods are constructed, how OOS returns are aggregated, or how `n_test_observations` is counted would move `min_detectable_sharpe`/`expected_max_sharpe` non-opt-in even with identical per-bar returns.
2. **Measure-script observed-metric aggregation** — how the measure script converts the framework's per-path results into the reported `min_detectable_sharpe`/`expected_max_sharpe` (not just JSON key format).

Reading `git diff` alone cannot isolate which one; the systematic (non-random) shift indicates a real behavior change, not float noise.

## Classification

| Change area | Intentional / bug fix / regression | Mechanism |
|---|---|---|
| `_calculate_strategy_returns` regime/impact/participation/max_impact levers | Intentional (opt-in features) | Opt-in; `None` default no-op; captured commands pass none |
| Panel-alignment fix (`09a8168a`, `axis=0` broadcast) | Intentional fix | Single-asset byte-identical; "panel caps now bind" |
| `parameter_optimization` / `walk_forward_analysis` loop relocation | Intentional refactor | Moves PIT-validation + param loop; preserves behavior |
| Measure-script cost routing (`_resolved_costs`, `_cost_payload`) | Intentional refactor | Identity for capture inputs |
| `summarize` / `_summarize_cpcv_sweep` growth | Intentional feature | CPCV summarization additions; not the locked WF/cost grids |
| `deflated_alpha_ratio` input-validation guard | Intentional hardening | Non-triggering for captures |

**No regression was identified.** All changes map to documented features/fixes/refactors with commit messages; none is an unintended behavior change of the locked capture paths.

## Recommendation

Per the disposition, the October captures remain the historical reference and HEAD recaptures are the current measurement; any resolution-floor conclusion must be restated for HEAD. Because no regression was found, **do not make a speculative code change** (that would risk reintroducing a behavior the pre-registration intentionally altered).

**Definitive next step (one precise task):** pinpoint the first commit where the single-asset WF/cost metric diverges from the October capture via a `git bisect` under a pinned Docker environment:

- Base-good: `6415fba1` (reproduces committed Oct WF capture exactly, verified).
- Base-bad: HEAD `ca7bb953` (reproduces committed HEAD capture, differs from Oct).
- Bisect predicate: at commit C, checkout C in a detached worktree, run the locked Oct WF command under pinned `E_mid` (py3.12.3/np2.5.5/pd3.1.2, `QUANT_ALLOW_HELDOUT` unset, committed fixtures only):
  `python3 skills/quantitative-backtesting/scripts/measure_resolution_vs_sample_size.py --sizes 504 --seeds 7 --wf-windows 3:2,6:1,6:2,6:3,6:6,12:2,24:2 --data skills/quantitative-backtesting/assets/example_data/sample_ohlcv.csv --json`
  and compare `sweeps[].min_detectable_sharpe`/`expected_max_sharpe`/per-window `n_test_observations` to the committed Oct capture. First commit where any cell differs = the metric-moving commit; inspect that commit's diff only.

Do not regenerate or overwrite any committed artifact under `results/resolution_floor/` or `results/resolution_floor_HEAD_20261218/` (disposition constraint). Keep full sweeps out of fast test paths; use locked capture commands only for captures. No V65; `QUANT_ALLOW_HELDOUT` stays unset; no commit unless explicitly asked.
