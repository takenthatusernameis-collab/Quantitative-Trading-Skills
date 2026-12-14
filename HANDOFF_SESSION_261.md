Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset throughout; no SUPPORTED verdict exists).

## What changed (this session, 261 — verification + evidence-gap fix of the orphan-landed §11 slice)

The slice assigned in session 259's handoff (§8.3 liquidity-event
validation, pre-register addendum §11, then pin arithmetic only) was
found already landed as orphan commit `25830ad` with **no handoff** —
the pattern from sessions 244–245, 258, 259. Unlike session 259's
slice, this one was sound: every §11 number reproduced exactly by
independent probe this session (below), and its 4 tests passed. One
evidence gap was found and fixed:

- **Gap:** the central falsification ("capacity does not contract in
  the stress window") rested in the tests only on volume medians
  asserted `> 0`; no test compared in-window vs pre-window *capacity*.
  Added a fifth test,
  `test_pre_vs_stress_window_median_capacity_loop_recomputation` in
  `tests/test_liquidity_event_capacity_validation_real_aapl.py`:
  explicit per-bar loop over raw bars (rolling mean window sliced per
  bar) vs the pandas-rolling helper, pinning both windows' median
  capacity and median ADV notional (pre n=32, stress n=24). Loop and
  rolling agree exactly at probe time; in-window median capacity is
  above pre-window — recorded in the test docstring, **not** asserted
  as an inequality, per §11's locked scope. Module docstring gained a
  session-261 paragraph.
- `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`:
  §11 session-261 verification addendum appended (probe results, gap,
  fifth-test form). Locked §11 scope unchanged.
- `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.3: session-261 sentences
  appended to the session-260 bullet (the "(4 tests)" line kept as
  history and superseded in the new sentences' own terms).
- No script, fixture, detector, threshold, or CLI changes. Changes
  are **uncommitted** in the working tree (3 files modified + this
  handoff); commit only per repo convention/instruction.
- Environment: shared venv
  (`/home/runner/work/_temp/kilo-tmp/kilo/venv`), Python 3.14.4 /
  numpy 2.5.4 / pandas 3.1.1 / pytest 9.2.0 — same as sessions 254–260.

## Verified (actually run this session)

- Independent probe from raw AAPL bars (before any edit): 1507 bars,
  2020-01-02..2025-12-30; 24 stress bars all `unknown`; volume medians
  286,017,400 (in-window) vs 124,333,400 (pre) reproduce exactly;
  trend aggregates min 8344844.135280609 / median 11789353.257350922 /
  max 25517328.373504486 / last 11614740.393886566 reproduce exactly;
  flat and regime-capped `estimated_capacity` are bit-identical
  (11614740.393886566; last regime `bull_low` is unmapped, so the
  regime reading's effective rate is `None` — equality holds via
  impact binding, 0.001 < every mapped cap).
- Capacity-median probe (the gap): loop recomputation matches the
  rolling helper to 0.0 max abs difference; median recomputed capacity
  pre-window 10588808.27 (n=32) vs in-window 13486978.22 (n=24),
  ratio 1.2737 — so the falsification direction is correct, it was
  merely not pinned. The new test pins both medians by loop.
- Pre-edit baseline: liquidity file 4 + caps 47 = **51 passed**;
  three guard suites (anti-vacuous, inventory, resolution-table)
  **10 passed**; run_backtest capacity/max-impact opt-in guards
  **2 passed**; `test_walk_forward.py -k "estimate_capacity or
  participation"` **42 passed**, `-k "monte_carlo or monte-carlo"`
  **16 passed**, `-k optimize` **15 passed** — all identical to prior
  counts, so no published number moved.
- Post-edit: liquidity file (now 5 tests) + caps (47) + the three
  guard suites = **62 passed**. `git diff --check`: clean.
  `QUANT_ALLOW_HELDOUT` unset throughout.

## Approaches tried / failed — do not repeat

- (Sessions 242–259, carried forward) Build benchmark series on the
  panel index explicitly; do not hardcode split bars; do not combine
  CPCV-heavy suites in one 120s call; do not surface summary-only keys
  in sweep rows; do not put a partially-consumed flag on the common
  CLI parser; probe actual artifacts (rc, keys, scalar-vs-dict) before
  asserting against them; do not assume CLI `"null"` spells unset;
  recreate/verify the venv before comparing numbers.
- (Session 260, landed) Do not let a falsification conclusion rest on
  a proxy asserted only for positivity: §11's tests computed volume
  medians but asserted only `> 0`, so the capacity-contraction claim
  could have flipped without any test failing. Pin the quantity the
  hypothesis is about (here, window median capacity), by an
  independent construction, while still recording — not asserting —
  the direction.
- Do not assume a scoping probe is a pre-registration: the MSFT/GOOGL
  numbers under "next task" were probed this session for scoping and
  are disclosed as such; §12 must lock scope before pins are written
  and the next agent must re-derive, not hardcode, them.

## What remains unresolved

- §8.3 is complete on the AAPL fixture (notional-weighted impact,
  regime participation threading on every path, liquidity-event
  validation §11). The single-name scope is the remaining limitation:
  the falsified contraction hypothesis is pinned on AAPL only.
- §8.5: borrow-cost audit detail (`AUDIT_BORROW_COST_REALISM.md` is
  RESOLVED & VERIFIED for the short-capable TSMOM triple) and the
  crypto funding-rate limitation (Yahoo spot lacks funding rates)
  remain open. The §8.5 real-split pin series is complete in the tree
  on all three aggregate paths, single + list branches (incl.
  `test_oos_list_real_split_benchmark_common_recomputes_from_helper`
  at `test_walk_forward_benchmark_common_window.py:1171`); the final
  report's session-247 "remains the follow-on" line is
  chronology-locked history, superseded in the tree — do not re-open.
- Backtest-loop participation scaling still uses only the flat
  `max_participation_rate`; regime caps affect the reported capacity
  estimate only (unchanged in every slice, sessions 253–261).

## One precise next task

**§8.3 liquidity-event validation extension to MSFT + GOOGL —
pre-register addendum §12 first, probe, then pin arithmetic only.**
Scoping probe this session (re-derive before editing; do not hardcode
these numbers into tests): both committed fixtures span 1507 bars
2020-01-02..2025-12-30; in the same window 2020-02-19..2020-03-23
(24 bars) the causal detector also labels every bar `unknown` on both
names; median volume roughly doubles in-window on both (MSFT
71,353,900 vs 27,748,950 pre; GOOGL 59,446,000 vs 30,258,000 pre);
median recomputed capacity (impact 0.5, max_impact 0.0005, adv 20,
flat 0.10) rises in-window on both (MSFT ratio ≈2.12, GOOGL ≈1.20) —
recorded as scoping evidence, not a result.

- §12 locks, before any test is written: same window, impact
  coefficient, `max_impact`, `adv_window`, flat rate, and regime caps
  as §11; fixtures MSFT.csv / GOOGL.csv only; the loop-recomputation
  median pin form added in session 261 (direction recorded, never
  asserted as an inequality); trend aggregates, last-bar equality,
  and flat == regime-capped equality per name.
- Implementation: a dedicated
  `tests/test_liquidity_event_capacity_validation_real_msft_googl.py`
  following the AAPL file's committed-fixture pattern (`ASSETS_DIR`
  under `assets/example_data/real_market_data`), or a clearly-scoped
  parametrization of the AAPL file if the next agent judges duplication
  worse — decide and record in §12. Update final-report §8.3 with the
  result bullet either way; a name on which capacity *does* contract
  would be reported as such (two-sided hypothesis, per-name verdicts).
- Constraints: do not author V65; keep `QUANT_ALLOW_HELDOUT` unset;
  real data only for evaluations; no detector/threshold changes; no
  CLI default changes; guard suites and the walk-forward
  capacity/monte_carlo/optimize subsets (42 / 16 / 15), the 47 caps
  tests, and the 5 AAPL liquidity tests must stay green.
