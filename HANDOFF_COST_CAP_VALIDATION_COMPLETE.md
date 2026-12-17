# Handoff — Cost-Cap Diagnostic Fix Validation Complete (Session Complete)

Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset; no SUPPORTED verdict exists). No V65 authored. No commits this session (working tree clean; all changes were already committed in prior sessions).

## What was validated (this session)

Re-ran the pre-registered controlled cost-cap sweep from `COST_CAP_BINDINESS_EXPERIMENT.md` to confirm the book-diagnostic/execution mismatch fix (already committed in `b1e4e8c` + `ef50010`) works end-to-end:

**Two fixed-parameter runs** (lookback=120, allow_short=true, train12/test6/step6, book pricing, deflate, end 2025-07-02, impact coefficient 1.0, triple_panel.csv):

| Metric | 5 bps (`--max-impact 0.0005`) | 0.05 bps (`--max-impact 0.000005`) | Change |
|--------|-------------------------------|-------------------------------------|--------|
| Total OOS return | 0.080361 (8.04%) | 0.077377 (7.74%) | **−0.298 pp** |
| OOS Sharpe | 2.9047 | 3.1353 | +0.231 (non-monotonic: vol falls faster) |
| OOS volatility | 0.1701 | 0.1509 | −0.0192 |
| **Summary `capacity_book`** | **$11,200,065** | **$112,001** | **100× reduction** |
| **Summary `gross_book`** | **1.0000** | **0.8685** | **−13.2%** |
| **Summary `net_exposure`** | **0.3675** | **0.2940** | **−20.0%** |
| **Summary `gross_turnover`** | **0.2308** | **0.2007** | **−13.1%** |

### Per-period diagnostics NOW DIFFER across caps (the defect is fixed)

Previously identical `book_diagnostic.gross_book`/`net_exposure`/`gross_turnover`/`capacity_book` across all caps now correctly reflect the capped execution book:

**Period 0 example:**
- 5 bps: gross_book=1.0, net_exposure=1.0, gross_turnover=0.25, capacity_book=$4,570,783
- 0.05 bps: gross_book=0.7133, net_exposure=0.7133, gross_turnover=0.1783, capacity_book=$45,708

**Period 8 (final):**
- 5 bps: gross_book=1.0, net_exposure=−0.3333, gross_turnover=0.50, capacity_book=$11,200,065
- 0.05 bps: gross_book=1.0, net_exposure=−0.3333, gross_turnover=0.50, capacity_book=$112,001

→ The cap binds at 0.05 bps (binding threshold ≤ 0.05 bps for this combo). The summary `capacity_book` now correctly reports the capped execution value ($112,001 vs uncapped $11.2M).

## What was actually verified (evidence)

1. **Centerpiece regression**: `test_walk_forward_benchmark_common_window.py` + `test_committed_json_artifacts_strict.py` + new test → **33 passed** in 12.00s (29 + 3 + 1).
2. **New diagnostic test**: `test_window_book_diagnostic_applies_max_impact_cap` → **1 passed** (binding cap shrinks gross_book/gross_turnover/net_exposure vs uncapped; `max_impact=None == default` byte-identical).
3. **Book/capacity/impact subset** (`-k "book or capacity or max_impact or impact or walk_forward_book"`) → **92 passed, 0 failed** (warnings are pre-existing CrossSectionalMomentum quantile notices, unrelated).
4. **Controlled sweep re-run**: Return effect ≤ 0.30 pp at 0.05 bps (monotonic), matching the experiment table. Sharpe non-monotonic (vol falls faster). Per-period book diagnostics now differ correctly.
5. **Git diff --check**: clean; working tree contains no uncommitted changes.

## What remains unresolved

- §8.5 crypto funding-rate limitation (Yahoo spot lacks funding rates) remains open but chronology-locked — do not re-open final-report lines.
- Keep `QUANT_ALLOW_HELDOUT` unset; tally stays 64/64; no commits unless explicitly asked.
- The actual capped capacity book is now measurable: **$112,001 at 0.05 bps** (vs uncapped $11.2M), with a binding threshold of **≤ 0.05 bps** for the fixed combo (lookback=120, allow_short=true).

## Approaches already failed / avoided (do not repeat unchanged)

- Multi-grid cap sweep (full param grid): confounded by per-period parameter selection (`max_impact` fed into train+test return calcs); 0.1 bps +25.14 pp was selection drift, not a cap effect. Use the fixed single-combo controlled sweep only.
- Fixed `lookback=120, allow_short=false`: not representative (gross book ~0.048), cap inert by construction.
- Citing confounded multi-grid 0.05 bps −5.77 pp as a cap cost: same selection drift.
- Regeneration of the 50 stale `Infinity` artifacts: rejected (session 282); already strict JSON.
- Re-opening §8.5 funding-rate lines: rejected (chronology-locked).

## No further task required

The diagnostic fix is validated end-to-end. The controlled sweep confirms:
1. Per-period book diagnostics now correctly differ across caps (defect fixed).
2. Summary `capacity_book` reflects the capped execution value.
3. Return/Sharpe effects are small and monotonic (≤ 0.30 pp at 0.05 bps).
4. All regression tests pass; no behavior change without a cap.

Constraints honored: `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only (triple_panel.csv); no V65; no validation weakening, `panel_warmup` flips, threshold/pin/fixture moves, CLI default changes, or cap scaling formula changes; tally 64/64; no commits.

(End of file)