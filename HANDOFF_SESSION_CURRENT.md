# Handoff — Session Current — Registry EMA crossover panel support + base-triple test

## Prior assignment executed (and found already done — stale premise)
HANDOFF_SESSION_NEXT.md (and HANDOFF_SESSION_CURRENT.md before it) assigned:
"Add a base triple-panel walk-forward test for the simple-momentum
parameterization (`sma_crossover` fast=10 / slow=30) on AAPL/MSFT/GOOGL."

**The premise was false — the task was already complete.** HEAD `fdf2a92`
(committed 22:12:41, after the handoffs were last written in `aa952eb`) already
added `test_walk_forward_simple_momentum_real_triple_aapl_msft_googl.py`
(178 lines, pinned to exactly the metrics a fresh probe reproduces:
total_oos_return -0.018362099502448603, oos_sharpe 0.15685227773063273,
DSR p 0.8959807485389821, NOT SUPPORTED) **and** the enabling
`strategy_builder.py` SMA-crossover panel support (+94/-1). Verified this
session: that test runs `OK` / EXIT 0. No duplicate was created.

This is the **third consecutive stale handoff premise** (dual-momentum triple
"missing" → already present under a different word order; simple-momentum
triple "missing" → already committed in HEAD; cross-family "sharper Reality
Check" follow-up → already done in
`test_walk_forward_cross_family_reality_check_real_triple.py`). The handoff
files are not being updated by the sessions that complete the work. Do NOT
blindly trust `HANDOFF_SESSION_NEXT.md`; verify the premise against the tree
first.

## What changed (this session) — a genuine, evidence-based gap
Instead of re-doing a completed task, I fixed a **demonstrable defect** and
filled the adjacent real coverage gap:

**Defect (reproduced):** running the registry `ema_crossover` strategy on a
multi-asset panel with `panel_pricing="book"` printed "RAN OK" but produced
`periods_with_position: 0`, `total_oos_return: null` — a **silent vacuous
result**. Mechanism: `EMACrossoverStrategy.generate_signals` only handled a
single DataFrame, so `data["close"]` raised `KeyError` on the dict panel; the
engine catches that as a failed grid combination (`walk_forward.py:967`), so
every combo is "flat" and the run reports no position instead of surfacing the
error. The existing EMA triple tests
(`test_ema_crossover_capacity_sensitivity_real_triple_...`,
`..._net_exposure_...`) work around this by defining a **local**
`PanelEMACrossoverStrategy` subclass inside the test file. SMA crossover got
registry panel support in `fdf2a92`; EMA did not.

**Fix (smallest change mirroring the SMA precedent):**
1. `skills/quantitative-backtesting/scripts/strategy_builder.py` — added
   multi-asset panel support to `EMACrossoverStrategy`, mirroring
   `SMACrossoverStrategy` exactly: `_ema_position_series`, `_panel_positions`,
   `generate_signals` (dict / MultiIndex / single-asset fallback) and
   `generate_target_weights` (dict / MultiIndex / None). Single-asset path is
   byte-for-byte the previous behaviour. +99/-3.
2. `skills/quantitative-backtesting/tests/test_walk_forward_ema_crossover_real_triple_aapl_msft_googl.py`
   (new, 187 lines) — base-triple walk-forward test using the **registry**
   `ema_crossover` (fast=12 / slow=26), `panel_pricing="book"`, 12/12/12,
   committed fixtures only, offline. Two tests: runs/structural + pinned-metrics
   regression guard (rel tol 1e-6) asserting the honest verdict.

## What was actually verified (evidence)
- New test run twice foreground: `python3 tests/test_walk_forward_ema_crossover_real_triple_aapl_msft_googl.py` → `OK`, EXIT 0 both runs (deterministic).
- `python3 -m py_compile` on both changed files → COMPILE_OK.
- **Parity proof**: the registry `ema_crossover` now produces results
  *identical* (to 1e-9) to the established local `PanelEMACrossoverStrategy`
  from the capacity test — total_oos_return 1.4420539927599987, oos_sharpe
  0.6784666299260348, DSR p 0.5662898723649623, n_periods_with_book 815 all
  match. So the registry implementation is correct, not merely non-vacuous.
- No regression (all EXIT 0): `test_ema_crossover_capacity_sensitivity_real_triple_aapl_msft_googl`,
  `..._net_exposure_...`, `test_ema_cross_benchmark_aware_real_triple_...`,
  `test_walk_forward_ema_crossover_real_aapl`,
  `test_walk_forward_ema_crossover_protocol_sensitivity_real_aapl` (4/4),
  `test_ema_cross_hypothesis_real_aapl`, `test_strategy_builder` (33/33).
- `git status --short`: only the two intended files (1 modified, 1 new). A
  test run regenerated `results/simple_momentum_hypothesis.json` (timestamp
  churn only) — reverted with `git checkout`. Nothing committed (not requested).

## Pinned metrics (new EMA base-triple test, book pricing, 12/12/12)
- n_periods = 4, periods_with_position = 4, bias_controls_engaged = True
- total_oos_return = 1.4420539927599987
- oos_sharpe = 0.6784666299260348
- oos_volatility = 0.45816795850499786
- n_positive_periods = 442.0, win_rate_periods = 0.44332998996990974
- deflated_sharpe.p_value = 0.5662898723649623, n_trials = 4
- book_diagnostic.n_periods_with_book = 815, charged_turnover = 0.11534603811434303
- **Verdict NOT SUPPORTED**: raw Sharpe > 0 (pass) AND total return > 0 (pass),
  but DSR p 0.5663 >= 0.10 (fail). A positive raw Sharpe and +144% raw return
  are NOT a demonstrated edge once the parameter search is corrected for.

## Pre-existing, unrelated findings (not caused by this session)
- matplotlib absent → `tests/test_reporting.py` ~11 skipped (env, not a defect).
- Data provenance for `real_market_data` CSVs still blocked offline (unchanged).
- `pytest` absent; run quant-backtesting tests directly with `python3 tests/<file>.py`.
- `background_process` hides the repo; run tests foreground.

## Approaches that already failed / cautions (do not repeat)
- Do NOT re-add a simple-momentum triple base test — already in HEAD `fdf2a92`.
- Do NOT re-run the cross-family Reality Check / Romano-Wolf follow-up — done.
- Do NOT create a duplicate EMA base-triple test under a different name — the
  canonical one is `test_walk_forward_ema_crossover_real_triple_aapl_msft_googl.py`.
- Do NOT edit pinned hashes/verdicts or attempt offline data-provenance restore.
- Always `git checkout` the regenerated `results/*.json` timestamp churn before
  checkpointing.

## One precise next task (bounded, evidence-based, this tree)
**Add multi-asset panel support to the registry `donchian_breakout` strategy and
a base-triple walk-forward test, mirroring the EMA work done here.**

Evidence: `donchian_breakout` is in `STRATEGY_REGISTRY`
(`strategy_builder.py:1721`), has a worked example
(`examples/donchian_breakout_hypothesis.py`), but its `generate_signals`
(`strategy_builder.py:411`) only handles a single DataFrame and it has no
`generate_target_weights` — so a panel run is silently vacuous exactly as EMA
was, and there is no triple-panel base test for it. Steps:
1. Add `_donchian_position_series` / `_panel_positions` / dict+MultiIndex
   `generate_signals` / `generate_target_weights` to `DonchianChannelBreakout`,
   mirroring `EMACrossoverStrategy` (this session) and `SMACrossoverStrategy`
   (`fdf2a92`). Keep the single-asset path unchanged.
2. Probe the registry `donchian_breakout` on the committed AAPL/MSFT/GOOGL
   panel (`panel_pricing="book"`, 12/12/12, advertised params) to obtain pinned
   metrics; confirm `periods_with_position == 4` (non-vacuous).
3. Add `test_walk_forward_donchian_breakout_real_triple_aapl_msft_googl.py`
   mirroring `test_walk_forward_ema_crossover_real_triple_aapl_msft_googl.py`
   (rel tol 1e-6, honest verdict — do not force SUPPORT).
4. Verify: new test twice + existing donchian tests + `test_strategy_builder`
   all EXIT 0; `git checkout` any regenerated `results/*.json` churn.

Constraint: committed fixtures only; offline; run `python3 <file>` foreground.
No commit unless explicitly asked.

## Alternative high-value tasks (if donchian not preferred)
1. **Refactor the two EMA capacity-sensitivity tests to use the registry
   `ema_crossover`** (now panel-capable) and delete their local
   `PanelEMACrossoverStrategy` copies — removes duplication the registry change
   made redundant. Verify the pinned capacity numbers are unchanged (parity
   already proven this session).
2. **General engine guard against silent vacuous panel results**: when a
   `panel_pricing="book"` run takes no position in any period AND the strategy
   exposes no book, surface a clear diagnostic instead of a bare
   `total_oos_return: null` (root cause of the EMA defect; would also cover
   macd / bollinger_bands / volatility_targeting / kelly_criterion). This is a
   broader change — weigh against the "smallest reversible change" principle.

(End of file)