# Handoff — session 349: verified signed-alpha guards green; baseline maintained

## What changed
- No code changed. Executed the focused signed-alpha verification slice from
  `HANDOFF_SESSION_NEXT.md` (session 348).

## What was actually verified
- `test_benchmark_alpha_criterion_signed_guard.py`,
  `test_benchmark_alpha_sign_consistency_guard.py`,
  `test_example_benchmark_alpha_sign_guard.py`,
  `test_sma_crossover_benchmark_aware_real_triple_aapl_msft_googl.py`
  → 46 passed in 18.39s.
- `git status --short` empty; `git diff --check` exit 0.

## What remains unresolved
- No bounded code task available under current constraints (offline/committed
  fixtures only; network blocked — Yahoo 429 / Stooq timeout; no threshold/pin/
  fixture/CLI-default moves; no weakened validation; no full 2781-gate re-run
  unchanged; commit only if explicitly authorized, not authorized).
- Full 2781-test gate still not re-run (deterministic ~2h blocker); do not re-run unchanged.
- Carry remains data-blocked offline; 64/64 NOT SUPPORTED; exhausted committed-fixture space.
- Chronology-locked / blocked (do NOT reopen): resolution_floor code triage; §8.5 crypto funding-rate limitation; held-out `test_heldout_evaluation_top2_families.py` (gated); V65/V66 not authored (no data/pre-registration basis).

## One precise next task
1. Maintain the verified baseline: after any change, re-run the consolidated
   capacity guards (expect 12 passed), the warmup/cold-start tests (expect 51
   passed), the borrow-cost monotonicity guard (expect 8 passed), the CPCV
   regression slice (expect 360 passed), and the signed-alpha guards (expect 46
   passed); check `git status`/`git diff --check` before any commit; commit only
   if explicitly authorized.
2. Do NOT re-run the full 2781 gate unchanged; do not re-open carry sourcing
   offline, closed falsifications (64/64), V65/V66, resolution_floor/§8.5/held-out;
   do not flip `panel_warmup`; do not move thresholds/pins/fixtures/CLI defaults;
   do not weaken validation; do not fabricate carry; serial pytest only.
3. If real network/data access arrives (Yahoo 429 resolved or Stooq reachable):
   acquire real carry/ETF provenance with a documented source, point-in-time
   correctness, and survivorship controls; author a V66+ pre-registration with
   explicit falsification criteria, cost/slippage/borrow assumptions, and
   chronological train/validation/test separation BEFORE any code change; run
   only focused tests. Do not tune to force SUPPORT; do not synthesize carry
   from OHLCV.
EOF