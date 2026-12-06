# Handoff — Session: V6 Walk-Forward Benchmark-Aware Suite Complete (Sector ETFs, Real Data)

## What changed (this session)

Implemented and ran the V6 walk-forward benchmark-aware suite for the real US sector SPDR ETF
universe, following `NEXT_DIRECTION_PREREGISTRATION_V6.md` Section 6. Three new files committed
(working tree; not committed to git unless asked):

- `skills/quantitative-backtesting/tests/test_walk_forward_sector_etf_cross_sectional_momentum_benchmark_aware.py`
- `skills/quantitative-backtesting/tests/test_walk_forward_sector_etf_volatility_managed_momentum_benchmark_aware.py`
- `skills/quantitative-backtesting/tests/run_benchmark_aware_sector_etf_suite.py`

Mirror the existing `test_walk_forward_etf_*_benchmark_aware.py` / `run_benchmark_aware_etf_surve.py`
modules, but load from `assets/example_data/real_market_data/sector_etf/` (9 real sector SPDRs:
XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB; 2015-01-02..2025-12-30; identical 2765-date index;
sha256-pinned in `PROVENANCE_SECTOR_ETF.json`).

Pre-registered settings honored: Protocol C 24/12/12, `panel_warmup=False` (default, not flipped),
3 bps round-trip (2 bps commission + 1 bps slippage), `panel_pricing="book"`,
`apply_deflation=True`, `validate_pit=True`, benchmark = equal-weight buy-and-hold of the 9 sector
ETFs, held-out 2024-01-01..2025-12-31 EXCLUDED from all walk-forward windows. Grids locked
(Appendix A: 6 trials/period; Appendix B: 12 trials/period). No parameter tuning after results.

## What was actually verified (evidence)

**V6 suite run — `run_benchmark_aware_sector_etf_suite.py` exit 0, ALL NOT SUPPORTED:**

| Hypothesis Class | OOS Sharpe | OOS Return | BM Return | DSR p-val | Alpha p-val | Verdict |
|---|---:|---:|---:|---:|---:|---|
| Cross-Sectional Sector Momentum | -0.1823 | 0.1137 | 1.1262 | 0.9994 | 0.4068 | NOT SUPPORTED |
| Volatility-Managed Sector Momentum | -0.1698 | -0.5396 | 1.0244 | 0.9953 | 0.9489 | NOT SUPPORTED |

Both classes fail all four SUPPORT criteria (oos_sharpe > 0, total return > benchmark,
DSR p < 0.10, alpha p < 0.05) net of 3 bps costs. Honest NOT SUPPORTED — no class warrants
held-out evaluation.

**Regression guards: 20/20 pass across 4 suites** (panel_warmup default, cold-start dilution,
Protocol C warmup true, CPCV cross-family) — unchanged, still green.

**No held-out evaluation run** — per pre-registration Section 6 step 5, held-out (2024-2025) is
only run if a class is SUPPORTED in walk-forward; none are. This is consistent with the constraint
and avoids contaminating the clean held-out period.

## What remains unresolved

- Documented V6 limitations (real prices are Yahoo close, no dividend adjustment; total-return
  effects from dividends excluded; consistent with committed root real-equity fixtures).
- The V6 verdicts extend the program's finding to a 6th, genuinely real-market universe with a
  clean held-out period: active sector momentum does not beat equal-weight buy-and-hold net of
  costs.
- No further evaluation on this universe/families is warranted (per the pre-registration and the
  five-universe decision rule): no class SUPPORTED → no held-out; no post-hoc tuning.

## Approaches already tried / failed

- None; fetching, provenance, pre-registration, suite implementation, suite run, and regression
  guards all succeeded on first run.

## One precise next task

**Write a short V6 completion record** capturing the consolidated verdict table, the four
pre-registered criteria results per class, the documented limitations (close prices/no dividends,
3 bps costs, book pricing, clean held-out excluded), and the conclusion that the real-sector-ETF
direction is closed (honest NOT SUPPORTED for both classes; no held-out run; no further
optimization). Attach the evidence: `NEXT_DIRECTION_PREREGISTRATION_V6.md`,
`PROVENANCE_SECTOR_ETF.json`, the suite runner output table, and the 20/20 regression-guard pass.

**Constraints:**
- Do NOT run the held-out (2024-2025) evaluation — no class is SUPPORTED in walk-forward.
- Do NOT flip `panel_warmup=True` or weaken validation/costs.
- All regression guards must continue to pass.
- Do not commit unless explicitly asked.

## Verification commands (reference)

```bash
# V6 suite
python3 skills/quantitative-backtesting/tests/run_benchmark_aware_sector_etf_suite.py

# Regression guards (20/20 must pass)
python3 -m pytest skills/quantitative-backtesting/tests/test_panel_warmup_default_locked_regression.py -v
python3 -m pytest skills/quantitative-backtesting/tests/test_walk_forward_cold_start_dilution.py -v
python3 -m pytest skills/quantitative-backtesting/tests/test_protocol_c_24_12_12_warmup_true_regression.py -v
python3 -m pytest skills/quantitative-backtesting/tests/test_cpcv_protocol_c_cross_family_comparison.py -v
```

---

*The V6 direction is complete: real-market sector-ETF fixtures, locked pre-registration,
benchmark-aware walk-forward executed, both classes NOT SUPPORTED, regression guards green, held-out
correctly not run.*
