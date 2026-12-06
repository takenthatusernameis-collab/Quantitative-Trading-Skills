# Handoff — Session: V6 Pre-Registration + Real Sector-ETF Fixtures Committed (No Evaluation Run)

## What changed (this session)

- **Diagnosed a methodological limitation the prior five handoffs did not foreground:** of the 35
  prior NOT SUPPORTED verdicts, only the equities universe (AAPL/MSFT/GOOGL) used real data, and its
  held-out (2025) is contaminated. The other four universes (ETFs, futures, crypto, FX) are
  **synthetic factor-model fixtures (seed=12345) calibrated with positive drift**, so the
  equal-weight buy-and-hold benchmark structurally captures that drift and NOT SUPPORTED is nearly
  baked in. This is an external-validity threat, not a clean falsification.

- **Committed a genuinely distinct, real-market universe** (breaks the circularity):
  - `skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/` — 9 real US
    sector SPDR ETFs (XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB), fetched live from Yahoo Finance
    on 2026-12-06, 2015-01-02..2025-12-30, 2765 rows each, identical date index.
  - `PROVENANCE_SECTOR_ETF.json` — real source URL, sha256 pins per file, survivorship note
    (XLRE/XLC excluded for partial history), and held-out period documented.

- **Wrote `NEXT_DIRECTION_PREREGISTRATION_V6.md`** — fresh pre-registration for the real sector-ETF
  direction with a **clean, never-used held-out (2024-01-01..2025-12-31)**, 2 pre-registered classes
  (cross-sectional sector momentum; volatility-managed sector momentum), locked grids, 3 bps costs,
  book pricing, `panel_warmup=False`, Protocol C 24/12/12.

- **No existing files modified. No evaluation executed** (gate honored).

## What was actually verified (evidence)

- **Real fixtures fetched and validated:** all 9 sector ETFs share an identical 2765-date index
  (2015-01-02..2025-12-30); OHLC valid (high≥low, close>0, no NaN); sha256 pinned in provenance.
- **Provenance JSON valid:** 9 fixtures, held_out 2024-01-01..2025-12-31, no URL typo.
- **Regression guards pass (20/20 across 4 suites):**
  - `test_panel_warmup_default_locked_regression.py`
  - `test_walk_forward_cold_start_dilution.py`
  - `test_protocol_c_24_12_12_warmup_true_regression.py`
  - `test_cpcv_protocol_c_cross_family_comparison.py`
- **Working tree:** only 2 new untracked paths (`NEXT_DIRECTION_PREREGISTRATION_V6.md`,
  `sector_etf/`); nothing existing modified.

## What remains unresolved

- The V6 sector-ETF direction has **not been evaluated** — by design (pre-registration gate). No
  walk-forward or held-out numbers exist yet for this universe.
- Real prices are Yahoo **close (no dividend adjustment)**, consistent with the root real-equity
  fixtures; total-return effects from dividends are excluded (documented limitation).
- The synthetic-circularity limitation applies to the 30 synthetic-universe verdicts in
  `FALSIFICATION_CHAIN_COMPLETE_V3.md`; those verdicts should be read as "active fails to beat
  buy-and-hold on data constructed to reward buy-and-hold", not as clean real-price falsification.

## Approaches already tried / failed

- None this session; fetching, provenance generation, and pre-registration all succeeded on first run.
- (Prior sessions: 5 synthetic/real universes, all NOT SUPPORTED — see `FALSIFICATION_CHAIN_COMPLETE_V3.md`.)

## One precise next task

**Implement and run the V6 walk-forward benchmark-aware suite** for the real sector-ETF universe,
following `NEXT_DIRECTION_PREREGISTRATION_V6.md` Section 6:

1. Create `test_walk_forward_sector_etf_cross_sectional_momentum_benchmark_aware.py` and
   `test_walk_forward_sector_etf_volatility_managed_momentum_benchmark_aware.py` (mirror the
   existing `test_walk_forward_etf_*_benchmark_aware.py` modules, but load from `sector_etf/`, use the
   Section 9 grids, 3 bps costs, `panel_warmup=False`, Protocol C 24/12/12).
2. Create `run_benchmark_aware_sector_etf_suite.py` (mirror `run_benchmark_aware_etf_suite.py`).
3. Run the suite; produce the consolidated verdict table.
4. **Do NOT run the held-out (2024-2025) evaluation unless a class is SUPPORTED in walk-forward.**
5. Re-run the 4 regression guards; all must still pass.

## Constraints for next session

- Do not commit unless explicitly asked.
- Do not run held-out evaluation on 2024-2025 (sector ETFs) unless a class is SUPPORTED in walk-forward.
- Do not weaken validation or flip `panel_warmup=True`.
- All existing regression guards must continue to pass.
- Foreground `NEXT_DIRECTION_PREREGISTRATION_V6.md` + `PROVENANCE_SECTOR_ETF.json` as the primary
  evidence artifacts for this direction.

## Verification commands (reference)

```bash
# Regression guards
python3 -m pytest skills/quantitative-backtesting/tests/test_panel_warmup_default_locked_regression.py -v
python3 -m pytest skills/quantitative-backtesting/tests/test_walk_forward_cold_start_dilution.py -v
python3 -m pytest skills/quantitative-backtesting/tests/test_protocol_c_24_12_12_warmup_true_regression.py -v
python3 -m pytest skills/quantitative-backtesting/tests/test_cpcv_protocol_c_cross_family_comparison.py -v
```

---

*This session delivered a genuinely distinct, real-data direction with a clean held-out period and
committed fixtures. The next session implements and runs the V6 suite (no held-out unless SUPPORTED).*