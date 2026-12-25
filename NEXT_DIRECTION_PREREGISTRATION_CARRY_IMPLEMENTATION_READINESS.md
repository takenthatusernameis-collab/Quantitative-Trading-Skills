# Next Methodological Direction — Pre-Registration: ETF Carry Implementation Readiness

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-25
**Type:** Methodological pre-registration (NOT a falsification evaluation; no V-number)
**Parent:** `HANDOFF_SESSION_CURRENT.md` (session 389 next task); `FALSIFICATION_CHAIN_FINAL_REPORT.md` §10/§12 (terminal evaluative state; Carry NOT IMPLEMENTED / data-blocked); `results/carry_data_gap_356/` (SOURCING_PLAN.md, SUMMARY.md, manifest.tsv, probe.py)
**Chronology:** Authored before any measurement; data requirements, conversion checklist, acceptance criteria, and evaluation criteria are locked here, not tuned to any result. No carry evaluation may run until real carry data is provisioned.

---

## 0. Why this direction is genuinely distinct

The falsification chain is closed (V1–V64 all NOT SUPPORTED) and the real-market evaluative search space on current fixtures is exhausted. The single remaining open item is ETF Carry:

- `CarryStrategy` IS implemented in `skills/quantitative-backtesting/scripts/strategy_builder.py` and requires an explicit `annualized_carry` column (or the documented MultiIndex `carry` field, which the existing test `test_multiindex_carry_alias_is_true_carry_not_proxy` locks as true carry, not a momentum proxy). The 12-month price-return proxy is an explicit `allow_momentum_proxy=true` opt-in only, never the default. `test_carry_strategy_requires_explicit_carry.py`: 10 passed.
- The ETF suite carry module (`skills/quantitative-backtesting/tests/test_walk_forward_etf_carry_benchmark_aware.py`) remains `not_implemented=True`: `test_etf_carry_not_implemented.py` (4 passed) pins the NOT IMPLEMENTED marker, all metrics `None`, DSR `n_trials == 0`, and a data-blocked message naming `annualized_carry`.
- `results/carry_data_gap_356/probe.py` (exit 0, gap_confirmed): 125 CSV fixtures (74 real / 51 synthetic), **0 real-market files** with `annualized_carry`/`carry`/`dividend*`/`roll_yield`; 27 synthetic FX/futures files carry `annualized_carry` and are inadmissible for a real-market ETF verdict.

This pre-registration specifies what must be true before the ETF carry stub can be converted and evaluated: a point-in-time, provenance-documented real carry series per asset. It does not evaluate, does not fabricate carry, and does not relabel any proxy result as carry.

---

## 1. Chosen direction

**ETF carry implementation readiness: lock the data requirements, stub-conversion protocol, acceptance criteria, and carry evaluation criteria; mark this document as the execution boundary.**

- **In-scope:** the committed ETF universe fixtures (`skills/quantitative-backtesting/assets/example_data/real_market_data/`, 8 core ETF fixtures SPY/QQQ/IWM/EFA/EEM/TLT/GLD/DBC at 2,608 rows, 2015-01-02..2024-12-31, per `PROVENANCE_ETF.json`) plus any additional committed real ETF/sector/commodity/index-ETF fixtures that later receive real carry data.
- **Out of scope:** synthetic fixtures (including the 27 synthetic FX/futures files with `annualized_carry`); crypto asset classes (Yahoo spot lacks funding rates; chronology-locked per `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.5); the momentum-proxy test `test_walk_forward_carry_benchmark_aware_index_etf_real.py` (reported as proxy, not true carry; must not be relabeled).
- **Hypothesis class:** time-series carry on ETFs via `build_strategy("carry", ...)`, `allow_short=True`, explicit carry input only.
- **Pricing / cost convention:** `panel_pricing="book"`, book-based transaction costs on gross turnover, borrow on short legs, funding on gross exposure; 3 bps round-trip base (2 bps commission + 1 bps slippage), consistent with the chain convention.
- **Walk-forward protocol:** Protocol C (train 24 months / test 12 months / step 12 months), book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`, held-out window excluded in code (`QUANT_ALLOW_HELDOUT` unset).
- **Locked data requirements (all must hold):**
  1. One point-in-time annualized carry series per asset, aligned to the committed OHLCV date index, known at each signal date — no revised or backward-looking dividends/roll yields.
  2. Units: annualized decimal (e.g. 0.02 = 2%), explicit sign convention (positive carry = long), documented missing-data rule.
  3. Provenance: source, retrieval date, units, real/synthetic flag, and any adjustment/mapping, recorded in `PROVENANCE_ETF.json` (or the relevant per-class provenance JSON) without altering OHLCV values.
  4. Carry must not be a deterministic function of close or return (no OHLCV-derived proxy).
  5. Real only: synthetic carry is inadmissible for a real-market ETF verdict.
- **Conversion checklist (locked, adopted from `results/carry_data_gap_356/SOURCING_PLAN.md` §5):**
  1. Source real carry data per asset; align to the date index; validate finite values, no look-ahead, documented missing-data rule before running.
  2. Add an `annualized_carry` column to each ETF CSV (schema version bump) and record provenance; do not alter OHLCV values.
  3. Convert the ETF carry stub's `NotImplementedError` factory to a `build_strategy("carry", json.dumps(params))` lookup from `strategy_builder.registry`, keeping the pre-registered `PARAM_GRID`, Protocol C, 3 bps costs, book pricing, deflation, and PIT validation.
  4. Run under the pre-registered criteria below; a null or NOT SUPPORTED verdict is valid; do not tune after seeing results.
  5. Update `test_etf_carry_not_implemented.py` only when the stub is intentionally converted; retain the mutation check and the NOT IMPLEMENTED classification for the data-blocked state.
  6. Re-run `results/carry_data_gap_356/probe.py`; once real carry data is added its expected exit becomes 1 and the manifest must be regenerated with source and synthetic flags.
- **MultiIndex `carry` alias:** locked by `test_multiindex_carry_alias_is_true_carry_not_proxy` as an explicit true-carry input equivalent to `annualized_carry`, requiring no `allow_momentum_proxy` opt-in. It is documented here as true carry, not a bypass of the explicitness requirement; no code change is made to it by this pre-registration.

---

## 2. Pre-registered carry evaluation criteria (falsification criteria)

All criteria are reported honestly per asset, per swept level, once data lands. **No profitability claim is made regardless of results; a NOT SUPPORTED or null verdict is valid.**

| # | Criterion | Threshold | Use |
|---|-----------|-----------|-----|
| C1 | Directional: net OOS Sharpe decreases monotonically as borrow/funding cost rises across swept levels | Every adjacent pair | Cost-sensitivity context |
| C2 | Directional: net OOS total return decreases monotonically as borrow/funding cost rises across swept levels | Every adjacent pair | Cost-sensitivity context |
| C3 | OOS Sharpe finite and non-NaN at frictionless (0.00 cost) level | Reported | Executability sanity check |
| C4 | Deflated Sharpe Ratio p-value < 0.10 at each swept level | Reported pass/fail | Multiple-testing context |
| C5 | Benchmark alpha p-value < 0.05 vs. ETF buy-and-hold benchmark at each swept level | Reported pass/fail | Benchmark-relative context |

**Cost sweep (locked):** `borrow_cost == funding_cost ∈ {0.00, 0.01, 0.03, 0.05}` (annual decimals).

**Classification:** an asset class is "carry cost-realism-consistent" only if C1 and C2 hold at all levels; C3–C5 are sensitivity context, not a profitability verdict. No SUPPORTED/NOT SUPPORTED profitability verdict is issued by this pre-registration.

---

## 3. Execution boundary (this document is the boundary)

- No measurement happens in this session and none may happen on current fixtures (no real carry fields exist).
- A subsequent session may provision real carry data per §1 (§1 data requirements + SOURCING_PLAN.md conversion checklist), re-run `results/carry_data_gap_356/probe.py` (expected exit 1 with regenerated manifest), then execute the carry evaluation per §2 against the locked grid and criteria, recording results as a new artifact (not as a rewrite of `test_etf_carry_not_implemented.py` unless the stub is intentionally converted per checklist step 5).
- Until then, `test_etf_carry_not_implemented.py` stays green with `not_implemented=True` and no fabricated metrics; `test_carry_strategy_requires_explicit_carry.py` stays green.

---

## 4. Chronology note (honesty disclosure)

Authored before any fixed carry measurement. The audit's commodity rows and all locked audit results in `results/cross_asset_borrow_cost_realism.json` are unrelated to this pre-registration and are not modified. The ETF synthetic line (4 of 5 implemented classes NOT SUPPORTED on synthetic fixtures; Carry NOT IMPLEMENTED) remains as recorded in `FALSIFICATION_CHAIN_FINAL_REPORT.md` §10/§12.

---

## 5. Constraints (unchanged from the chain)

- `QUANT_ALLOW_HELDOUT` unset; no held-out evaluation; no `panel_warmup=True` flip.
- Offline, committed fixtures only for this pre-registration; no live network; no synthetic data for real-market verdicts.
- No V65; do not extend the falsification evaluation chain.
- Do not weaken validation, move thresholds/pins/fixtures/CLI defaults, or fabricate carry from OHLCV.
- Do not present the price-return proxy test as a true carry verdict; do not use synthetic FX/futures carry for a real ETF verdict.
- All existing regression guards remain green; do not commit unless explicitly authorized.

---

## 6. Deliverable

This pre-registration (`NEXT_DIRECTION_PREREGISTRATION_CARRY_IMPLEMENTATION_READINESS.md`) is the deliverable and execution boundary. Evidence to re-verify before execution:
- `skills/quantitative-backtesting/tests/test_carry_strategy_requires_explicit_carry.py` — 10 passed.
- `skills/quantitative-backtesting/tests/test_etf_carry_not_implemented.py` — 4 passed, `not_implemented=True`, all metrics `None`, DSR `n_trials == 0`.
- `results/carry_data_gap_356/probe.py` — exit 0, `gap_confirmed: true`, 0 real carry fields.
- `git diff --check` clean; no source/test/threshold/pin/fixture/CLI-default changes introduced by this pre-registration.
