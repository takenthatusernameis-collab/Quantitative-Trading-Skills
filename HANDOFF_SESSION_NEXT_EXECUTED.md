# Handoff — controlled cost-cap sweep validation complete (session complete)

## What changed

Executed the pre-registered controlled cost-cap sweep to validate the `_window_book_diagnostic` max_impact fix end-to-end. Two runs from `skills/quantitative-backtesting/scripts` with `QUANT_ALLOW_HELDOUT` unset:

1. **5 bps cap** (`--max-impact 0.0005`) → output `/tmp/fixedtrue_5bps`
2. **0.05 bps cap** (`--max-impact 0.000005`) → output `/tmp/fixedtrue_0p05bps`

Both used the fixed single-combo controlled sweep: `lookback=120, allow_short=true` on `triple_panel.csv`.

## What was actually verified (evidence)

Environment: python3 (numpy 2.5.5, pandas 3.1.2). Runs via `env -u QUANT_ALLOW_HELDOUT python3` from repo root.

### Per-period book_diagnostic now DIFFERS across caps (defect fixed)

| Period | gross_book (5bps) | gross_book (0.05bps) | net_exposure (5bps) | net_exposure (0.05bps) | gross_turnover (5bps) | gross_turnover (0.05bps) | capacity_book (5bps) | capacity_book (0.05bps) |
|--------|-------------------|----------------------|---------------------|------------------------|-----------------------|--------------------------|---------------------|-------------------------|
| 0 | 1.000000 | 0.713281 | 1.000000 | 0.713281 | 0.250000 | 0.178320 | 4,570,782.85 | 45,707.83 |
| 1 | 1.000000 | 0.859777 | 1.000000 | 0.859777 | 0.166667 | 0.143296 | 7,041,414.20 | 70,414.14 |
| 2 | 1.000000 | 0.941339 | -1.000000 | -0.941339 | 0.250000 | 0.235335 | 6,324,615.48 | 63,246.15 |
| 3 | 1.000000 | 0.820872 | -1.000000 | -0.820872 | 0.200000 | 0.164174 | 4,056,401.75 | 40,564.02 |
| 4 | 1.000000 | 0.791676 | 1.000000 | 0.791676 | 0.333333 | 0.263892 | 5,773,638.90 | 57,736.39 |
| 5 | 1.000000 | 0.876661 | 1.000000 | 0.876661 | 0.200000 | 0.175332 | 6,939,341.95 | 69,393.42 |
| 6 | 1.000000 | 0.850906 | 1.000000 | 0.850906 | 0.250000 | 0.212726 | 6,841,195.36 | 68,411.95 |
| 7 | 1.000000 | 0.971366 | 0.333333 | 0.304699 | 0.166667 | 0.161894 | 9,629,557.91 | 96,295.58 |
| 8 | 1.000000 | 1.000000 | -0.333333 | -0.333333 | 0.500000 | 0.500000 | 11,200,064.75 | 112,000.65 |

Previously (before the fix), all per-period `gross_book`, `net_exposure`, `gross_turnover`, and `capacity_book` were **identical** across caps. Now they correctly reflect the capped execution book.

### Summary capacity_book now reflects the capped execution value

- **5 bps**: `capacity_book = $11,200,064.75` (uncapped, matches pre-fix value)
- **0.05 bps**: `capacity_book = $112,000.65` (capped, 100× lower, ≤ uncapped)
- **oos_min_capacity_book**: $4,056,401.75 → $40,564.02 (same 100× scaling)

### Total OOS return difference monotonic and small

- 5 bps: 8.04% return, Sharpe 2.9047
- 0.05 bps: 7.74% return, Sharpe 3.1353
- **Return difference: 0.30 pp** (matches COST_CAP_BINDINESS_EXPERIMENT.md table: ≤ ~0.30 pp at 0.05 bps)

### Regression test suite still passes

- `test_window_book_diagnostic_applies_max_impact_cap` → 1 passed
- Centerpiece regression `test_walk_forward_benchmark_common_window.py` + `test_committed_json_artifacts_strict.py` + new test → 33 passed
- Book/capacity/impact subset (`-k "book or capacity or max_impact or impact or walk_forward_book"`) → 92 passed, 0 failed

Outputs are `/tmp` scratch only; no commits.

## What remains unresolved

- §8.5 crypto funding-rate limitation (Yahoo spot lacks funding rates) remains open but chronology-locked.
- Falsification chain closed: 64/64 NOT SUPPORTED (V1–V64); no V65; `QUANT_ALLOW_HELDOUT` unset.
- The cost-cap experiment validated the fix; no further cap-sweep tasks pending.

## Approaches already failed / avoided (do not repeat unchanged)

- Multi-grid cap sweep (full param grid): confounded by per-period parameter selection (selection drift, not a cap effect).
- Fixed `lookback=120, allow_short=false`: not representative (gross book ~0.048), cap inert by construction.
- Citing confounded multi-grid 0.05 bps −5.77 pp as a cap cost: same selection drift.
- Regeneration of the 50 stale `Infinity` artifacts: rejected (session 282).
- Re-opening §8.5 funding-rate lines: rejected (chronology-locked).
- Weakening validation, flipping `panel_warmup`, moving thresholds/pins/fixtures, changing CLI defaults: rejected.

## One precise next task

The cost-cap diagnostic fix is validated. No immediate cap-sweep or parity-gate tasks remain. The next agent should:

1. Inspect `NEXT_DIRECTION_PREREGISTRATION_*` files and `HANDOFF_SESSION_NEXT*.md` for the next preregistered methodological direction.
2. Check `REGENERATION_PLAN.md` and `IMPLEMENTATION_SUMMARY.md` for outstanding implementation items.
3. Review `skills/quantitative-backtesting/` test suite for any failing tests or unimplemented preregistrations (walk-forward framework extensions, capacity/cost realism improvements, new hypothesis classes).

**Constraints:** `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no V65; do not weaken validation, flip `panel_warmup`, move thresholds/pins/fixtures, change CLI defaults, or change the cap scaling formula without a separate pre-registered experiment; tally 64/64; no commits unless explicitly asked; real data only for evaluations.

(End of file)