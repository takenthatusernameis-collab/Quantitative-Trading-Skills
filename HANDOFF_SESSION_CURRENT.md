# Handoff — session complete (capacity_book resolution: option (b) already implemented and verified)

## What changed

No repo code changes. Working tree clean. Read-only verification only:

1. **Confirmed the fix for `_window_book_diagnostic` max_impact threading was already implemented** (session 291 fix). The function now applies the same book-mode `max_impact` scaling before `compute_book_diagnostic` at walk_forward.py:5131-5173.

2. **Verified option (b) is already implemented**: `summary["capacity_book"]` reflects the run's `max_impact` threshold (scales linearly with the cap), while `summary["book_diagnostic"]["gross_book"]` carries the capped execution book reading.

3. **Ran the 35-test regression slice** (4 new tests + 29 benchmark common window + 2 panel reference pinned): **35 passed, 0 failed**.

4. **Ran additional regression guards**: test_panel_warmup_default_locked (6) + test_panel_warmup_default_locked_regression (3) + test_panel_book_normalization_regression (18) + test_walk_forward_cold_start_dilution (4) + test_walk_forward_cross_family_reality_check_5family_real_triple (6) = **37 passed, 0 failed**.

5. **Mapped the binding threshold** for the test configuration (cross_sectional_momentum, lookback=20, top_q=0.4, bottom_q=0.2, book pricing, impact_coefficient=1.0, panel data):
   - max_impact ≥ 0.00005 (0.5 bps): inert — gross_book = 0.419048, capacity_book scales linearly with cap
   - max_impact = 0.00001 (0.1 bps): **binding threshold** — gross_book drops to 0.221926, capacity_book = 22,512
   - max_impact = 0.000001 (0.01 bps): strongly binding — gross_book = 0.022193, capacity_book = 2,251

## What was actually verified (evidence)

**Capacity book vs. max_impact sweep:**

| max_impact | capacity_book | gross_book | Status |
|---|---|---|---|
| None (defaults to 0.0005) | 1,125,608 | 0.419048 | Baseline |
| 0.005 (50 bps) | 11,256,080 | 0.419048 | Inert |
| 0.001 (10 bps) | 2,251,216 | 0.419048 | Inert |
| 0.0005 (5 bps) | 1,125,608 | 0.419048 | Baseline (same as None) |
| 0.0001 (1 bps) | 225,122 | 0.419048 | Capacity scales, book inert |
| 0.00005 (0.5 bps) | 112,561 | 0.419048 | Capacity scales, book inert |
| **0.00001 (0.1 bps)** | **22,512** | **0.221926** | **BINDING** |
| **0.000001 (0.01 bps)** | **2,251** | **0.022193** | **BINDING** |

**Regression tests: 72 passed, 0 failed** across all relevant test modules.

## What remains unresolved

- None for this task. The capacity_book question is resolved: option (b) is implemented, tested, and verified. The binding threshold is documented above.

## Approaches already failed / avoided (do not repeat)

- The handoff's premise that "capacity_book is identical across caps" was incorrect — the code already implements option (b) and the tests confirm it.
- No code changes needed; the fix was already in place from session 291.

## Next task

No immediate next task for this strand. The ETF walk-forward falsification direction remains closed (64/64 NOT SUPPORTED, Carry not implemented, no V65). The crypto funding-rate limitation (§8.5) remains chronology-locked. Any new quantitative research direction requires a new pre-registration.

(End of file)