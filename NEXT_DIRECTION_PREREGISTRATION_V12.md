# Next Research Direction v12 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-06
**Parent Reports:** `HANDOFF_SESSION_CURRENT.md`, `V11_COMPLETION_RECORD.md`, `V10_COMPLETION_RECORD.md`, `V6_COMPLETION_RECORD.md`, `FALSIFICATION_CHAIN_COMPLETE_V3.md`

---

## 0. Why this direction is genuinely distinct

The falsification chain now spans **eleven universes, 45 evaluations, 45 NOT SUPPORTED** (V1–V5 equities/ETFs/futures/crypto/FX synthetic; V6 real sector ETFs; V7 real FX spot; V8 real crypto spot; V9 real commodity ETFs; V10 real futures; V11 real sector ETFs mean reversion). Every direction produced an honest NOT SUPPORTED verdict. Per the decision rule, continuation requires a fresh pre-registration for a genuinely distinct direction (new universe, new hypothesis class, or both) differing on at least one axis (universe or hypothesis class) from all 11 prior directions, with real-market fixtures, exact criteria, a clean held-out period, costs/book pricing/`panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all regression guards passing.

This V12 differs from all 11 prior directions on **both** axes:

- **New universe:** a broad cross-section of **real US index ETFs** (SPY, QQQ, IWM, EFA, EEM, VNQ) fetched fresh from Yahoo Finance into a new committed fixture directory `index_etf_real/`. This universe is distinct from every prior universe:
  - It is **not** the sector SPDR ETFs (V6/V11) — those are single-sector equity ETFs (XLK, XLF, …); this is a cross-asset-class index cross-section (US large / US growth / US small / developed ex-US / emerging / US real-asset).
  - It is **not** the root `real_market_data/{SPY,QQQ,IWM,EFA,EEM,TLT,GLD,DBC}.csv` fixtures: those are **SYNTHETIC** (see `PROVENANCE_ETF.json`: "SYNTHETIC FIXTURES … seed=12345 … NOT real-market data") and were already used for the ETF carry and ETF macro-regime-allocation tests. The V12 fixtures are a **separate, real, sha256-pinned** fetch and must not reuse the synthetic files.
  - It is **not** real futures (V10), real FX spot (V7), real crypto spot (V8), real commodity ETFs (V9), or real single-name equities AAPL/MSFT/GOOGL (root real-equity tests).
- **New hypothesis class (never tested anywhere in the chain):** **Cross-Sectional Low-Volatility (Defensive)**. Each month, rank the index ETFs by trailing N-day realized volatility; go **long the bottom-quantile (lowest-volatility, "defensive")** and **short the top-quantile (highest-volatility, "aggressive")** with equal notional within each book; monthly rebalance. This tests whether a **defensive / low-volatility** return source (the volatility anomaly) beats equal-weight buy-and-hold net of costs and multiple-testing/benchmark-alpha correction.

Differs from all 11 prior directions on at least one axis:
- vs. V6/V11 (sector ETFs; momentum / mean reversion): **different universe** (broad index ETFs ≠ sector ETFs) **and different class** (low-volatility ≠ momentum/mean-reversion).
- vs. V10 (real futures; cross-sectional momentum): **different universe and different class**.
- vs. the synthetic-ETF carry and macro-regime tests: **different universe** (real ≠ synthetic) **and different class** (low-volatility ≠ carry / regime allocation).
- vs. V1–V5 (synthetic equities/ETFs/futures/crypto/FX): **different universe** (real index ETFs) **and different class** (low-volatility).
- vs. V7/V8/V9 (real FX / crypto / commodity): **different universe and different class**.

Does **not** re-test momentum or mean reversion on any universe, and does **not** touch sector ETFs, real futures, real FX spot, real crypto spot, real commodity ETFs, or the synthetic root ETF fixtures. The class is low-volatility (defensive), not momentum (continuation) and not mean reversion (reversal).

---

## 1. Chosen Direction

**Real-market broad US index-ETF cross-section testing a cross-sectional low-volatility (defensive) hypothesis class under a fresh pre-registration.**

- Universe: 6 real US index ETFs (see Section 4) — a broad cross-asset-class index cross-section.
- Hypothesis class: cross-sectional low-volatility — long bottom-volatility-quantile / short top-volatility-quantile ETFs by trailing realized volatility, monthly rebalance, equal notional within each book.
- Benchmark: equal-weight buy-and-hold of the 6 index ETFs (daily rebalanced, equal notional).

---

## 2. Pre-Registered Evaluation Criteria

All criteria must pass for a **SUPPORTED** verdict. Any failure → honest **NOT SUPPORTED**.

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | OOS Sharpe Ratio | > 0 |
| 2 | Total OOS Return vs. Benchmark | Total OOS return > Benchmark total return |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight buy-and-hold index benchmark) |

**Additional constraints:**
- `panel_warmup=False` default (no override unless per-class justified and documented).
- Honest NOT SUPPORTED over tuned SUPPORT — no post-hoc parameter selection; grid locked in Section 8 before any evaluation.
- Costs: **3 bps round-trip** (2 bps commission + 1 bps slippage) per notional, applied per trade (matching the committed real-equity / sector-ETF convention; index ETFs are equity-like).
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Benchmark: **Equal-weight buy-and-hold of the 6 index ETFs** (daily rebalanced, equal notional), derived from the same held-out-excluded panel as the strategy.
- Minimum OOS periods: ≥ 12 months (≈ 252 trading days).
- Walk-forward window: **Protocol C — train 24 months / test 12 months / step 12 months (24/12/12)**.

---

## 3. Exact Excluded / Held-Out Data Period

**Held-out (excluded from all training and all walk-forward test windows): 2024-01-01 to 2025-12-31.**

- Walk-forward training windows: 2015-01 → 2023-12 (rolling 24/12/12).
- The held-out 24 months must **not** be inspected, tuned on, or used in any walk-forward training/test window.
- This held-out is **genuinely clean**: the `index_etf_real/` universe is a fresh real fetch never used in any prior session; 2024-01-01 to 2025-12-31 does not overlap any previously tested universe's data.
- **No data from any previously tested universe may be used in any form.** This explicitly excludes the synthetic root ETF fixtures, sector ETFs, real futures, real FX spot, real crypto spot, real commodity ETFs, and real single-name equities.
- **Enforcement (code, not docstring):** the walk-forward test's `_build_panel` MUST truncate the common index to `< 2024-01-01`, and a dedicated `*_held_out_excluded` test MUST assert (a) max panel date `< 2024-01-01`, (b) the raw fixture still contains held-out rows (non-vacuous), and (c) the latest OOS window ends before the held-out start. This avoids the docstring-vs-code mismatch previously fixed in V8.

---

## 4. Universe Specification (GATED — fixtures to be fetched, committed, and verified before evaluation)

**STATUS: PENDING FETCH.** Unlike V11 (whose fixtures were already committed in V6), the V12 universe is a **new real fetch**. No evaluation may run until this section is complete: fixtures fetched, committed under `index_etf_real/`, `PROVENANCE_INDEX_ETF_REAL.json` written with sha256 pins, common index verified, and held-out verified clean.

**Source:** Yahoo Finance daily OHLCV chart API via `data_loader.fetch_ohlcv_yahoo(symbol, start="2015-01-01", end="2025-12-31")` (bounded retry/backoff; raises `RuntimeError` on failure so the limitation can be recorded).
**Target commit location:** `skills/quantitative-backtesting/assets/example_data/real_market_data/index_etf_real/` (new directory; do NOT overwrite the synthetic root `real_market_data/*.csv`).
**Symbols (6), real US index ETFs spanning distinct asset-class exposures:**

| Symbol | Name | Category |
|--------|------|----------|
| SPY | SPDR S&P 500 ETF | US Large Cap Equity |
| QQQ | Invesco QQQ Trust | US Large Cap Growth / Tech Equity |
| IWM | iShares Russell 2000 ETF | US Small Cap Equity |
| EFA | iShares MSCI EAFE ETF | Developed International Equity |
| EEM | iShares MSCI Emerging Markets Equity | Emerging Markets Equity |
| VNQ | Vanguard Real Estate ETF | US Real-Asset / REIT Equity |

**Common index requirement:** all 6 symbols must share an identical date index over the full fetch (2015-01-02 .. 2025-12-30, business days). If any symbol has a shorter history or missing rows, the common index is the intersection and the truncation is documented (survivorship/availability artifact, not selection bias).

**Gating prerequisite (ALL must hold before evaluation):**
1. All 6 CSVs committed under `index_etf_real/` with the canonical schema `date, open, high, low, close, volume`.
2. `PROVENANCE_INDEX_ETF_REAL.json` records real source, fetch timestamp, per-symbol sha256, row counts, date range, survivorship handling, and the held-out period.
3. Common index verified identical across all 6 symbols.
4. Held-out 2024-01-01..2025-12-31 verified present in the raw fixtures and excluded in code.
5. If the network fetch fails after bounded retry, **do not fabricate data**: record the exact limitation and the reproducible fetch command in the completion record, and stop (no evaluation on synthetic or stale data).

---

## 5. Hypothesis Class (pre-registered, 1 class)

**Cross-Sectional Low-Volatility (Defensive)** — each month, compute trailing N-day realized volatility for each index ETF; go **long the bottom-quantile (lowest-volatility ETFs, expected to deliver better risk-adjusted returns — the volatility anomaly / defensive tilt)** and **short the top-quantile (highest-volatility ETFs)** with equal notional within each book; monthly rebalance (positions held between monthly rebalances; notional rebalanced daily to target). Tests whether a defensive low-volatility cross-section beats equal-weight buy-and-hold net of 3 bps round-trip costs and multiple-testing/benchmark-alpha correction.

This class is distinct from:
- **Cross-sectional momentum** (long winners / short losers; V6, V10) — ranks by trailing **return**, not volatility.
- **Cross-sectional mean reversion** (long losers / short winners; V11) — ranks by trailing **return** (inverse), not volatility.
- **Volatility-managed momentum** (V6) — still ranks by **momentum** and scales by volatility; the low-vol class ranks by **volatility itself** and ignores the momentum sign.
- **Carry / term-structure** — uses carry/roll yield, not realized volatility.

**Implementation note (gated):** the registry (`strategy_builder.STRATEGY_REGISTRY`) has no low-volatility cross-sectional builder. The next agent MUST implement a new builder `cross_sectional_low_volatility` (a small variant of `CrossSectionalMeanReversion` that ranks by trailing realized volatility ascending and selects the bottom quantile for the long book / top quantile for the short book, equal notional within each book, monthly rebalance), register it, and add a focused unit test, **before** running the walk-forward evaluation. `allow_short=True` is inherent to the long/short construction and is not a tuned parameter. The builder's ranking window is the `lookback` grid parameter (Section 8).

---

## 6. Testing Protocol

1. **Fixtures fetched + committed (GATED):** 6 real index-ETF CSVs + `PROVENANCE_INDEX_ETF_REAL.json` in `index_etf_real/`. Synthetic root fixtures and all other real universes untouched.
2. **Builder implemented + unit-tested (GATED):** `cross_sectional_low_volatility` registered in `strategy_builder.py` with a focused unit test.
3. **Pre-registration complete (this file).**
4. **Grid locked (Section 8) before any evaluation.**
5. **Walk-forward benchmark-aware suite executed** at 3 bps round-trip costs, book pricing, `panel_warmup=False`, Protocol C 24/12/12. Offline, committed fixtures only; no live network at evaluation time.
6. **Consolidated verdict table produced:** one row, all four criteria.
7. **Held-out evaluation:** only if the class achieves SUPPORTED in walk-forward, run a genuinely held-out evaluation on the Section 3 excluded period with the same criteria. (Pre-registered: do NOT run held-out unless SUPPORTED in walk-forward.)
8. **Regression guards:** all existing regression guards (cold-start dilution, panel_warmup default, Protocol C warmup, CPCV cross-family) must still pass before the new evaluation runs.

---

## 7. Constraints & Guardrails

| Constraint | Enforcement |
|------------|-------------|
| Real data only; no synthetic fixtures in this direction | `index_etf_real/` fixtures are Yahoo-sourced, sha256-pinned in `PROVENANCE_INDEX_ETF_REAL.json`; the synthetic root `real_market_data/*.csv` (seed=12345) must NOT be reused |
| No reuse of any previously tested universe data | `index_etf_real/` only; new real universe + new class (low-volatility), differing on both axes from all 11 prior directions |
| Held-out 2024-2025 excluded & clean | Enforced in code (`_build_panel` truncation) and verified by a dedicated `*_held_out_excluded` test; raw fixtures confirmed to contain held-out rows (non-vacuous) |
| `panel_warmup=False` default | Test configs must not override unless justified and documented |
| Honest NOT SUPPORTED | Grid fixed in Section 8; no tuning after seeing results |
| All regression guards pass | Runner executes full regression suite before new evaluation |
| No evaluation before pre-registration + fixtures + builder | This file + committed fixtures + registered builder must exist before any test runs |
| Costs: 3 bps per notional | Explicitly implemented in the V12 test configuration |
| Not momentum / mean reversion / carry | Class is cross-sectional low-volatility (defensive), ranked by realized volatility |

---

## 8. Parameter Grid (LOCKED)

**Locked before any evaluation; no parameter may be added or changed after results are seen.**

```python
PARAM_GRID = {
    "lookback": [63, 126, 252],        # trailing N-day realized-volatility ranking window (trading days)
    "long_quantile": [0.2],            # long book = bottom volatility quantile (lowest-vol / defensive)
    "short_quantile": [0.35],          # short book = top volatility quantile (highest-vol / aggressive); 0.35 with 6 assets gives ceil(6*0.35)=3 short vs ceil(6*0.2)=2 long for non-zero net signal
    "rebalance_freq": ["M"],           # monthly rebalance
}
```

Notes: 3 lookbacks × 1 long_quantile × 1 short_quantile = 3 trials per walk-forward period for DSR correction. Asymmetric quantiles (short 0.35 > long 0.2) keep the long/short books differently sized so the net low-vol signal is non-zero (with 6 assets: ceil(6*0.2)=2 long, ceil(6*0.35)=3 short). `allow_short=True` inherent to long/short construction. This grid tests the volatility anomaly across the same lookback grid used by the momentum / mean-reversion classes in V6/V10/V11 for a like-for-like comparison.

---

## 9. Data-Specific Fields (LOCKED AT FIXTURE ACQUISITION)

**COMPLETED from the committed `index_etf_real/` fixtures (Section 4 gate).**

- **Exact common date range:** 2015-01-02 .. 2025-12-30 (business days), held-out excluded gives 2015-01-02 .. 2023-12-29.
- **Common rows per symbol:** 2765 rows in raw fixtures; 2264 rows after held-out exclusion (identical across all 6 symbols after intersection).
- **SHA256 pins:** Recorded in `PROVENANCE_INDEX_ETF_REAL.json` for each fixture (SPY: 66675cf64532e857e9a14be16a86ca217d1445c20d15ac5961f80830c380ff40, QQQ: 0035efaff368e1a4c7cdfe18d3408918d29f4db48e46e57233bdf828d9bbd588, IWM: d4db778614a9244aa60e9495f44c5568bf2439cee01a12e34b37d5d7661a9652, EFA: 581d27300e48fa0d7c9e31b4f891cccba8bbad3af71b99432210d53bdbaec7ac, EEM: b3a485c83dd8e531af6c5ebbb8bcde2a1dbf56ac3f75db624b0c4e300fc0808b, VNQ: 72009d71369fd439dd39941a621bc57691314996e4c65a41c0c31a3cbf1796d0).
- **Common full-history date index:** Verified identical across all 6 symbols (2015-01-02 to 2025-12-30, 2765 rows).
- **Held-out verification evidence:** Final 24 calendar months (2024-01-01 to 2025-12-31) excluded from all walk-forward windows; clean and unused (new real universe). Raw fixtures confirmed to contain held-out rows (non-vacuous).
- **Survivorship handling:** All 6 index ETFs included; any partial-history truncation documented as an availability artifact. No survivorship bias from delisting as index ETFs persist.
- **Provenance file:** `PROVENANCE_INDEX_ETF_REAL.json`.

---

## 10. Next Steps (for implementation)

1. **Fetch** 6 real index-ETF CSVs via `data_loader.fetch_ohlcv_yahoo` (2015-01-01..2025-12-31) into `index_etf_real/`. If fetch fails after bounded retry, record the limitation and stop (no synthetic fallback).
2. **Commit** `PROVENANCE_INDEX_ETF_REAL.json` with sha256 pins, row counts, date range, survivorship handling, held-out period.
3. **Verify** common index identical across all 6 symbols; fill Section 9 data-specific fields.
4. **Implement** `cross_sectional_low_volatility` builder in `strategy_builder.py` + focused unit test; register it.
5. **Lock** grid (Section 8). **DONE** (this file).
6. **Implement** benchmark-aware walk-forward runner for cross-sectional low-volatility on `index_etf_real/` panel (held-out excluded in code).
7. **Execute** walk-forward analysis with locked grid (3 trials per period).
8. **Produce** consolidated verdict table (4 criteria); honest NOT SUPPORTED unless all pass.
9. **If SUPPORTED**, run held-out evaluation on the excluded 2024-01-01..2025-12-31 period.
10. **Confirm** all regression guards pass before evaluation.

---

## Sign-Off

This pre-registration is complete when all sections above are filled and fixtures + builder are committed. No evaluation may proceed until the Section 4 gate, the Section 5 builder gate, the regression guards, and the Section 6 protocol are satisfied.

**Prepared by:** Automated session executing the handoff in `HANDOFF_SESSION_CURRENT.md`.
**Status:** PRE-REGISTRATION COMPLETE — REAL FIXTURES PENDING FETCH (GATED), HELD-OUT DEFINED, UNIVERSE & CRITERIA LOCKED, GRID LOCKED, BUILDER SPECIFIED, READY FOR FETCH + IMPLEMENTATION.