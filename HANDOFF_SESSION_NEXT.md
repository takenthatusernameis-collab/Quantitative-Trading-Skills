# Handoff — `panel_warmup` protocol sweep executed (this session)

## Prior assignment executed
The previous `HANDOFF_SESSION_CURRENT.md` left one precise next task: a read-only
`panel_warmup` protocol sweep across signal families (SMA crossover,
time-series momentum, dual momentum, multi-pair z-score) on the committed
triple panel (AAPL/MSFT/GOOGL) at pinned lookbacks, comparing `panel_warmup`
ON vs OFF, confirming (a) the warmup-delta direction per family and (b)
whether any cell flips sign. This session executed that task.

## What changed
- **Nothing in the repo.** Working tree clean (`git status --short` empty).
- Read-only measurement script + outputs written to `/tmp/wf_warmup_sweep/` (outside the repo, deletable):
  - `/tmp/wf_warmup_sweep/sweep_panel_warmup.py` — sweep driver (direct `python3` runnable from the skill dir).
  - `/tmp/wf_warmup_sweep/results.json` — full per-cell results (32 cells: 4 families × 4 protocols × 2 warmup settings).
  - `/tmp/wf_warmup_sweep/results.md` — markdown table + sign-flip summary.
- No defaults flipped, no published numbers repinned, no existing file modified.

Sweep design (pinned configs from `test_walk_forward_*_protocol_sensitivity*` files):
| Family | Grid | Protocols (train/test/step) |
|---|---|---|
| sma_crossover | {fast_period:[20], slow_period:[50]} | 24/12/12, 36/12/12, 18/12/12, 30/12/12 |
| time_series_momentum | {lookback:[126,189,252]} | 24/12/12, 36/12/12, 18/12/12, 30/12/12 |
| dual_momentum | {lookback:[189,252], top_quantile:[0.5], risk_free_rate:[0.0]} | 12/12/12, 24/12/12, 36/12/12, 30/12/12 |
| multi_pair_zscore_mean_reversion | {period:[20], entry_z:[2.0], exit_z:[0.5]} | 24/12/12, 36/12/12, 18/12/12, 30/12/12 |

Each cell ran `walk_forward_analysis(data=dict panel, panel_pricing="book",
panel_warmup=<False|True>, apply_deflation=True, validate_pit=True,
commission=0.0002, slippage=0.0001)` and recorded OOS Sharpe, total OOS return,
DSR p-value, periods_with_position, leading cold-start zeros, plus warm-cold
deltas and a sign-flip check.

## What was actually verified (evidence)
- All 32 cells ran with no errors (`cold_error`/`warm_error` null everywhere).
- **Cross-validation vs pinned matrices (exact match):** cold-start numbers for
  `dual_momentum` (Sharpe 0.9481/0.9844/0.9844/0.9890; DSR p 0.1002/0.1130/0.1130/0.1186)
  and `multi_pair_zscore_mean_reversion` (Sharpe 0.4534/0.3291/0.6281/0.8042;
  DSR p 0.6691/0.5546/0.4342/0.2238) match the pinned EXPECTED matrices in
  `test_walk_forward_dual_momentum_protocol_sensitivity_real_triple_aapl_msft_googl.py`
  and `test_walk_forward_zscore_multi_pair_protocol_sensitivity_real_triple.py`
  exactly — the harness reproduces published protocol numbers.
- **Sign-flip result:** exactly **one** cell flips the sign of OOS Sharpe:
  `time_series_momentum` at (24,12,12): cold **-0.1241** → warm **+0.4294** (Δ +0.5534;
  DSR p 0.9178 → 0.8644; cold-start zeros 455 → 24). No other cell flips sign.
- **Delta direction per family is NOT uniform:** sma_crossover deltas are all
  negative (−0.07 to −0.54 Sharpe); time_series_momentum mixed (−0.39 to +0.90);
  dual_momentum mixed (−0.59 to +0.13); multi_pair_zscore mixed (−0.27 to +0.15).
  The warmup effect is family- and protocol-specific — consistent with
  `HANDOFF_SESSION_WARMUP_IMPACT.md`'s cross_sectional_momentum finding (Δ +0.08 at
  lookback 10/20, +0.03 at 50).
- Cold-start zeros are removed by warmup in every cell (e.g. 455→24, 564→24,
  583→0), confirming the mechanism engages; residual zeros remain where lookback
  exceeds warmup coverage at window edges.
- Reproduction: `python3 /tmp/wf_warmup_sweep/sweep_panel_warmup.py` (foreground;
  ~2–3 min; `background_process` repo not visible — do not use it).
- Note: SMA/TSMOM cold numbers differ from their per-asset protocol matrices
  (expected): those tests pool per-asset single-asset runs; this sweep runs
  panel/book mode (equal-weighted mean signal + book pricing) because
  `panel_warmup` is ignored for single-asset data (`walk_forward.py:822`).

## What remains unresolved
- `panel_warmup` default flip: now answered on evidence — **do NOT flip**.
  The TSMOM (24,12,12) sign flip (−0.1241 → +0.4294) means a blanket default
  change would flip a published OOS verdict. Keep opt-in `False` pending a
  per-family, per-protocol repin plan (if ever). This is the decision this
  measurement was meant to support.
- `results/` stale omega regeneration blocked offline (needs never-committed
  2515-row AAPL.csv + matplotlib). Do NOT retry offline.
- Pre-existing `test_reporting.py` skips/failures (matplotlib/backend env).
- Root scratch probes (`debug_*.py`, `_probe_*.py`) duplicate committed tests;
  retirement cosmetic/deferred.

## Approaches already failed / cautions (do not repeat)
- Do NOT flip `panel_warmup=True` by default (evidence: TSMOM 24/12/12 sign flip;
  non-uniform deltas; breaks all pinned panel numbers).
- Do NOT recover the 2515-row data or regenerate `results/` offline.
- `background_process` runs in a separate FS namespace where the repo is NOT
  visible — run scripts/tests foreground with `python3`.
- `pytest-timeout` not installed (harmless warnings); `pytest`/`matplotlib`
  absent on PATH (env-only failures).
- Do not commit unless explicitly asked.
- The repo's existing `scripts/measure_panel_warmup_impact.py` was NOT reused:
  it writes `PANEL_WARMUP_FAMILY_IMPACT.json/.md` into the skill dir (repo
  change) and uses non-pinned grids/windows; the /tmp sweep uses pinned
  protocol-sensitivity configs and writes only to /tmp.

## One precise next task
**Add a committed regression guard that locks the `panel_warmup=False` default.**
Write one small test file in
`skills/quantitative-backtesting/tests/` (sibling style: `_build_panel`,
`_factory`, `TEST_REGISTRY` + `main()`, direct `python3` runnable, pytest-not-required)
that:
1. Asserts `walk_forward_analysis(...)` with no `panel_warmup` argument records
   `summary["panel_warmup"] is False` (default locked off) — covers
   `walk_forward.py:1587`.
2. Snapshots the warm-vs-cold delta at each family's **pinned baseline protocol**
   (sma_crossover 24/12/12, time_series_momentum 24/12/12,
   dual_momentum 12/12/12, multi_pair_zscore_mean_reversion 24/12/12) using the
   pinned grids above, and asserts each delta matches
   `/tmp/wf_warmup_sweep/results.json` within a loose tolerance (e.g. 1e-3) —
   so any future default-flip PR must intentionally update these numbers and
   re-examine the sign-flip evidence.
3. Includes a non-vacuity assertion per cell (`periods_with_position > 0`,
   finite `oos_sharpe`) so an empty run cannot pass trivially.
Do NOT flip the default, do NOT repin published verdict numbers, do NOT modify
existing tests. Verification: direct `python3` run of the new file → all pass;
`git status --short` shows only the new test file. Evidence to build on:
`/tmp/wf_warmup_sweep/results.json` (all 32 cells, single sign flip documented),
`walk_forward.py:660` (parameter), `walk_forward.py:1086` (warmup branch),
`walk_forward.py:1587` (summary flag). Constraint: full quant gate cannot
complete in-session (~60+ min); this guard is 8 runs (4 baseline cells × 2
settings), seconds.

## Constraints
- Do not commit unless explicitly asked.
- Do not weaken existing `try/except` or CLI validation.
- Run foreground with `python3`; `background_process` repo not visible.

(End of file)
