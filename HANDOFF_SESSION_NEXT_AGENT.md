# Handoff — next agent task: RESOLVED (capacity_book option (b) verified)

## Resolution

**Session 291 step 4 for `capacity_book` is RESOLVED.** Option (b) was already implemented and tested.

### Evidence

1. **Fix already in place**: `_window_book_diagnostic` (walk_forward.py:5131-5173) threads `max_impact` through all four call sites and applies linear/sqrt cap scaling.

2. **Test confirms option (b)**: `test_capacity_book_reflects_run_max_impact` in `test_walk_forward_book_diagnostic_max_impact.py` asserts:
   - Unset (None) keeps structural reference capacity
   - Binding cap shrinks `capacity_book` below it
   - Reading is deterministic

3. **35-test regression slice passes**: 4 new tests + 29 benchmark common window + 2 panel reference pinned = **35 passed, 0 failed**.

4. **Binding threshold mapped** (cross_sectional_momentum, lookback=20, top_q=0.4, bottom_q=0.2, book pricing, impact_coefficient=1.0):
   - Inert: max_impact ≥ 0.00005 (0.5 bps) — gross_book = 0.419048
   - **Binding: max_impact = 0.00001 (0.1 bps)** — gross_book = 0.221926, capacity_book = 22,512
   - Strongly binding: max_impact = 0.000001 (0.01 bps) — gross_book = 0.022193, capacity_book = 2,251

### Constraints (unchanged)

- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no V65
- Do not weaken validation, flip `panel_warmup`, move thresholds/pins/fixtures, or change CLI defaults
- Falsification tally stays 64/64; no commits unless explicitly asked
- §8.5 crypto funding-rate limitation remains chronology-locked

### Next task

No immediate next task for this strand. The ETF walk-forward falsification direction remains closed (64/64 NOT SUPPORTED, Carry not implemented, no V65). Any new quantitative research direction requires a new pre-registration.

(End of file)