# Handoff — Session: FX Universe Evaluation Complete — Five-Universe Falsification Chain Documented

## What changed (this session)

- **Created 5 new FX hypothesis-class walk-forward benchmark-aware test modules:**
  - `test_walk_forward_fx_time_series_momentum_benchmark_aware.py` → NOT SUPPORTED
  - `test_walk_forward_fx_cross_sectional_momentum_benchmark_aware.py` → NOT SUPPORTED
  - `test_walk_forward_fx_carry_benchmark_aware.py` → NOT SUPPORTED
  - `test_walk_forward_fx_volatility_risk_premium_benchmark_aware.py` → NOT SUPPORTED
  - `test_walk_forward_fx_macro_regime_allocation_benchmark_aware.py` → NOT SUPPORTED

- **Created consolidated runner:** `run_benchmark_aware_fx_suite.py` executes all 5 tests and produces comparison table with "ALL NOT SUPPORTED" exit condition (exit 0)

- **Verified all 4 regression guard suites still pass** (17 tests total):
  - `test_panel_warmup_default_locked_regression.py` → 3/3 PASSED
  - `test_walk_forward_cold_start_dilution.py` → 4/4 PASSED
  - `test_protocol_c_24_12_12_warmup_true_regression.py` → 5/5 PASSED
  - `test_cpcv_protocol_c_cross_family_comparison.py` → 8/8 PASSED

- **Created updated falsification chain report:** `FALSIFICATION_CHAIN_COMPLETE_V3.md` documenting all five universes (35 total evaluations)

- **Working tree clean** — only 7 new files added (1 report + 6 test files), no existing files modified

## What was actually verified (evidence)

- **FX fixtures:** 10 symbols × 2608 rows (2015-01-02 to 2024-12-31), synthetic multi-factor model with annualized_carry, documented in `PROVENANCE_FX.json`
- **Held-out period:** 2024-01-01 to 2024-12-31 excluded from all walk-forward windows
- **Pre-registration v5 criteria:** OOS Sharpe > 0, return > benchmark, DSR p < 0.10, alpha p < 0.05, 2 bps costs, book pricing, Protocol C (24/12/12), `panel_warmup=False`
- **All 17 regression guard tests pass** — no silent behavioural regressions in the framework
- **FX universe OOS results (net of 2 bps/notional):**

| Hypothesis Class | OOS Sharpe | OOS Return | BM Return | DSR p-val | Alpha p-val | Verdict |
|-----------------|-----------:|-----------:|----------:|----------:|------------:|---------|
| Carry | 0.6824 | 1.2818 | 0.1266 | 0.5566 | 0.2880 | NOT SUPPORTED |
| Cross-Sectional Momentum | -1.0512 | -0.0306 | 0.0242 | 1.0000 | 0.6462 | NOT SUPPORTED |
| Macro Regime Allocation | 0.1796 | 0.2381 | 0.0242 | 0.9508 | 0.5420 | NOT SUPPORTED |
| Time-Series Momentum | -0.0972 | -0.1413 | 0.0242 | 0.9909 | 0.9624 | NOT SUPPORTED |
| Volatility Risk Premium | 0.3027 | 0.0514 | 0.0726 | 0.8985 | 0.8097 | NOT SUPPORTED |

- All 5 classes NOT SUPPORTED — no strategy beats the equal-weight buy-and-hold FX benchmark after multiple-testing correction (DSR p≥0.10) and benchmark alpha correction (α p≥0.05) net of 2 bps round-trip costs

- **Five universes now fully falsified with honest NOT SUPPORTED verdicts:**
  1. AAPL/MSFT/GOOGL (equities): 15 families NOT SUPPORTED, held-out 2025 contaminated
  2. SPY/QQQ/IWM/EFA/EEM/TLT/GLD/DBC (ETFs): 5 classes NOT SUPPORTED, held-out 2024 preserved
  3. ES/NQ/RTY/ZB/ZN/ZF/CL/NG/GC/SI/HG/ZC/ZW/ZS/6E/6J/6B (futures): 5 classes NOT SUPPORTED, held-out 2024 preserved
  4. BTC/ETH/SOL/BNB/XRP/ADA/AVAX/DOGE/LINK/MATIC (crypto): 5 classes NOT SUPPORTED, held-out 2024 preserved
  5. **EURUSD/USDJPY/GBPUSD/USDCHF/AUDUSD/USDCAD/USDCNY/EURGBP/EURJPY/AUDJPY (FX): 5 classes NOT SUPPORTED, held-out 2024 preserved**

- **Total: 35 evaluations, 35 NOT SUPPORTED verdicts** (15 + 5 + 5 + 5 + 5)

## What remains unresolved

- The FX universe fixtures are **synthetic** (multi-factor model with carry), not real-market data. The NOT SUPPORTED verdict is specific to these synthetic fixtures.

- No held-out evaluation triggered (pre-registered: only if a family achieves SUPPORTED; none has across any universe).

- All four prior universes' held-out periods remain preserved (2024 for ETFs/futures/crypto/FX) or contaminated (2025 for equities) per protocol.

## Approaches already tried / failed

- None; all test modules and runner created and executed successfully on first run

## One precise next task

**Create a new pre-registration document (`NEXT_DIRECTION_PREREGISTRATION_V6.md` or similar) for a genuinely distinct research direction.**

Per the decision in `FALSIFICATION_CHAIN_COMPLETE_V3.md` Section 12: if a future session wishes to continue, it must register a **genuinely distinct direction** with a fresh pre-registration (new universe, new hypothesis class, or both), using:
- Real-market fixtures with documented provenance (or explicitly synthetic with clear labeling)
- Exact pre-registered criteria and excluded held-out period not overlapping any data used so far
- Costs, book pricing, `panel_warmup=False` default appropriate to the universe
- Honest NOT SUPPORTED over tuned SUPPORT
- All existing regression guards passing

No evaluation may run until that pre-registration is complete and reviewed.

## Constraints for next session

- Do not commit unless explicitly asked.
- Do not run held-out evaluation on 2024 (ETFs/futures/crypto/FX) or 2025 (equities) periods (pre-registered: only if a family achieves SUPPORTED; none did).
- Do not weaken existing validation or flip `panel_warmup=True`.
- All existing regression guards must continue to pass.
- Foreground `python3` only; working tree must stay clean unless committing is explicitly requested.
- Foreground the completed falsification chain report (`FALSIFICATION_CHAIN_COMPLETE_V3.md`) as the primary evidence artifact.

---

*This research line is complete across five universes. The primary evidence artifact is the updated complete falsification chain report. Any continuation requires a fresh pre-registration for a genuinely distinct direction.*
