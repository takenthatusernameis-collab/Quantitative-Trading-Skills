# Handoff — Session: V6 + V7 Complete; V8 Pre-Registration Written (Fixture Acquisition Gated)

## What changed (this session)

- Verified the committed baseline is green:
  - Regression guards **20/20 pass** across 4 suites (cold-start dilution, panel_warmup default, Protocol C warmup true, CPCV cross-family) in 66.29s.
  - V6 suite `run_benchmark_aware_sector_etf_suite.py` → exit 0, both classes NOT SUPPORTED (matches `V6_COMPLETION_RECORD.md` table exactly).
  - V7 suite `run_benchmark_aware_fx_real_suite.py` → exit 0, NOT SUPPORTED (matches `V7_COMPLETION_RECORD.md` table exactly).
- Working tree clean. Program totals: **37 evaluations, 37 NOT SUPPORTED** across 7 universes (real equities, real sector ETFs, real FX spot; synthetic ETFs/futures/crypto/FX).
- Wrote `NEXT_DIRECTION_PREREGISTRATION_V8.md` — fresh pre-registration for a genuinely distinct direction: real-market crypto spot (BTC-USD, ETH-USD), time-series (absolute) momentum class, Protocol C 24/12/12, 10 bps round-trip (crypto-appropriate), book pricing, `panel_warmup=False`, held-out 2024-01-01..2025-12-31, benchmark = equal-weight BTC/ETH buy-and-hold, four pre-registered criteria (Sharpe>0, return>BM, DSR p<0.10, alpha p<0.05).
- V8 fixture acquisition is **gated**: Yahoo Finance returned HTTP 429 on 2026-12-06; real crypto spot fixtures are NOT committed and no evaluation may run until they are.

## What was actually verified (evidence)

- `python3 -m pytest <4 guard suites> -q` → 20 passed, 66.29s.
- `python3 skills/quantitative-backtesting/tests/run_benchmark_aware_sector_etf_suite.py` → exit 0, ALL NOT SUPPORTED.
- `python3 skills/quantitative-backtesting/tests/run_benchmark_aware_fx_real_suite.py` → exit 0, ALL NOT SUPPORTED.
- `NEXT_DIRECTION_PREREGISTRATION_V8.md` written (uncommitted), following the V6/V7 pre-registration template; fixtures/data-specific fields marked GATED.

## What remains unresolved

- Real crypto spot fixtures not committed (Yahoo rate-limited this session). `PROVENANCE_CRYPTO_REAL.json`, BTC-USD.csv, ETH-USD.csv, and held-out verification pending.
- V8 suite runner and test not yet created (depends on committed fixtures).
- Documented V8 limitation placeholder: Yahoo spot crypto does not include funding rates (conflation with momentum), analogous to V7's carry-proxy caveat — to be documented in the V8 completion record once fixtures exist.

## Approaches already tried / failed

- None this session; all checks passed on first run. Yahoo fixture fetch blocked by HTTP 429 — do not retry in a loop (rate-limit, rule 3); back off and retry in the next session.

## One precise next task (for the next agent)

**Execute V8: acquire real-market crypto spot fixtures (BTC-USD, ETH-USD), commit them at `skills/quantitative-backtesting/assets/example_data/real_market_data/crypto_real/` with `PROVENANCE_CRYPTO_REAL.json`, verify held-out 2024-01-01..2025-12-31 is clean and covered, confirm regression guards still pass (20/20), create and run the V8 walk-forward suite (10 bps, book pricing, `panel_warmup=False`, Protocol C 24/12/12), record the verdict table. Do NOT run held-out unless walk-forward is SUPPORTED; do not tune the grid post-hoc; do not weaken criteria. Commit per repo convention when done.**

## Constraints for any future session

- No further evaluation on the seven tested universes/families (`FALSIFICATION_CHAIN_COMPLETE_V3.md` §12).
- Any new direction requires a fresh pre-registration before evaluation (V8 satisfies this for crypto spot).
- No held-out run on 2024 (ETFs/futures/crypto/FX) or 2025 (equities) periods; do not weaken validation or flip `panel_warmup=True`.
- All existing regression guards must continue to pass.
- Do not commit unless explicitly asked (applies to this session; V8 work committed by its executing agent per repo convention).

## Verification commands (reference)

```bash
# Regression guards (20/20 must pass)
python3 -m pytest skills/quantitative-backtesting/tests/test_panel_warmup_default_locked_regression.py -v
python3 -m pytest skills/quantitative-backtesting/tests/test_walk_forward_cold_start_dilution.py -v
python3 -m pytest skills/quantitative-backtesting/tests/test_protocol_c_24_12_12_warmup_true_regression.py -v
python3 -m pytest skills/quantitative-backtesting/tests/test_cpcv_protocol_c_cross_family_comparison.py -v

# Existing suites (green baseline)
python3 skills/quantitative-backtesting/tests/run_benchmark_aware_sector_etf_suite.py
python3 skills/quantitative-backtesting/tests/run_benchmark_aware_fx_real_suite.py
```

---

*The program baseline is closed and green: 37 evaluations, 37 NOT SUPPORTED. V8 pre-registration is written; only fixture acquisition (gated by Yahoo rate-limit) separates the next session from the V8 evaluation.*
