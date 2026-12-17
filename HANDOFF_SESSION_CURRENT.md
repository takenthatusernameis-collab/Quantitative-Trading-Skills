# Handoff — cross-asset-class borrow/cost realism audit executed (pre-registration measured)

## What changed

No repo code changes. Working tree clean. Read-only measurement only:
- Executed `NEXT_DIRECTION_PREREGISTRATION_METHODOLOGICAL_COST_REALISM.md` (authored 2026-12-17, before any measurement; grid/criteria locked there).
- Ran 6 committed real-fixture asset classes × 4 borrow/funding cost levels = 24 walk-forwards via `walk_forward_analysis` (time_series_momentum, `allow_short=True`, `lookback=[63,126,252]`, Protocol C 24/12/12, `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`, `panel_warmup=False`, 3 bps round-trip).
- Crypto classes out of scope (Yahoo spot lacks funding rates; chronology-locked).
- Full per-class/per-level results saved to `/tmp/borrow_cost_audit_results.json` (scratch only, not committed).

## What was actually verified (evidence)

Per class — Sharpe / Total Return / DSR p-value / Alpha p-value at cost 0.00 → 0.01 → 0.03 → 0.05 (borrow == funding):

| class | 0.00 Sharpe | 0.05 Sharpe | 0.00 Ret | 0.05 Ret | DSR p (0.00→0.05) | Alpha p (0.00→0.05) |
|---|---|---|---|---|---|---|
| futures | 0.4033 | 0.2513 | 0.2679 | 0.1747 | 0.9633→0.9918 | 0.1278→0.2335 |
| fx | −0.2970 | −0.9102 | 0.0156 | −0.0404 | 0.9346→0.9938 | 0.7177→0.5779 |
| commodity | −0.2834 | −0.4119 | −0.1134 | −0.2031 | 0.9714→0.9890 | 0.7751→0.5929 |
| sector_etf | −0.7935 | −0.9407 | −0.2493 | −0.2971 | 0.9968→0.9988 | 0.1660→0.0900 |
| index_etf | −0.0238 | −0.1638 | 0.0444 | −0.0253 | 0.9078→0.9519 | 0.7353→0.9591 |
| largecap_single_name | 0.6854 | 0.5917 | 0.5337 | 0.4542 | 0.7421→0.8171 | 0.2872→0.3829 |

Criteria 1–5 (thresholds: c1 Sharpe↓ each step; c2 Return↓ each step; c3 Sharpe>0 at frictionless; c4 DSR p<0.10 all levels; c5 alpha p<0.05 all levels):

| class | c1 | c2 | c3 | c4 | c5 | directional claim (c1&c2) |
|---|---|---|---|---|---|---|
| futures | PASS | PASS | PASS | FAIL | FAIL | PASS |
| fx | PASS | PASS | FAIL | FAIL | FAIL | PASS |
| commodity | **FAIL** | PASS | FAIL | FAIL | FAIL | **FAIL** |
| sector_etf | PASS | PASS | FAIL | FAIL | FAIL | PASS |
| index_etf | PASS | PASS | FAIL | FAIL | FAIL | PASS |
| largecap_single_name | PASS | PASS | PASS | FAIL | FAIL | PASS |

- Directional claim (higher cost → lower Sharpe & return) holds for **5/6 classes**; **FAILS for commodity** (Sharpe rises −0.2834 → −0.2751 at the 0.00→0.01 step; return monotonically falls). Reported honestly, not cherry-picked.
- No class is SUPPORTED: c4 (DSR p<0.10) fails at all levels for all classes (p ∈ [0.74, 0.99]); c5 (alpha p<0.05) fails at all levels for all classes. Consistent with the equity baseline (`AUDIT_BORROW_COST_REALISM.md`, DSR p ∈ [0.45, 0.49]).
- **No profitability claim made**; honest sensitivity analysis on committed fixtures only.

Regression guards green:
- `test_walk_forward_time_series_momentum_borrow_cost_realism_short_capable_real_triple_aapl_msft_googl.py` → 1 passed
- `test_walk_forward_benchmark_common_window.py` + `test_panel_book_normalization_regression.py` → 48 passed (1 pre-existing unrelated warning)
- `git status` clean; no `.py` or data changes.

## What remains unresolved

- The audit deliverable (per-class results table + directional-claim pass/fail) exists only in `/tmp/borrow_cost_audit_results.json` scratch; it has not been consolidated into a durable repo audit report (mirroring `AUDIT_BORROW_COST_REALISM.md` style). Creating that doc is the next agent's choice (do not proactively create docs per repo convention).
- The commodity directional-claim failure is an open methodological question worth a follow-up pre-registration if pursued.
- Falsification chain closed: 64/64 NOT SUPPORTED; no V65; `QUANT_ALLOW_HELDOUT` unset; §8.5 crypto funding-rate limitation chronology-locked.

## Approaches already failed / avoided (do not repeat)

- No code was changed for this session (measurement-only), so no failed-code approaches.
- Multi-grid confounded sweeps avoided per prior handoffs; this run used the locked single grid from the pre-registration only.
- Crypto funding-rate audit not re-opened (chronology-locked).

## One precise next task

Consolidate `/tmp/borrow_cost_audit_results.json` into a durable cross-asset-class borrow/cost realism audit report in the repo (analogous to `AUDIT_BORROW_COST_REALISM.md`): per-class results table (level × Sharpe × return × DSR p × alpha p × verdict), directional-claim pass/fail per class, the commodity failure highlighted honestly, and an explicit "no profitability claim" statement scoped to committed fixtures. Do not commit unless explicitly asked; keep `QUANT_ALLOW_HELDOUT` unset; crypto out of scope; do not weaken validation or change pins/fixtures/CLI defaults.

Constraints (preserve): `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no V65; do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change CLI defaults; tally 64/64; no commits unless explicitly asked; real data only for evaluations.

(End of file)
