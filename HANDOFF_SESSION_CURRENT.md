# HANDOFF_SESSION_CURRENT.md — Session after 231 (2026-12-11)

Identical in substance to HANDOFF_NEXT.md. Read that file first.

Chain tally: **64/64 NOT SUPPORTED (V1–V64), chain closed** per
`FALSIFICATION_CHAIN_FINAL_REPORT.md`. No held-out evaluation was run
(`QUANT_ALLOW_HELDOUT` never set; no SUPPORTED verdict exists).

## What changed this session

Regenerated
`skills/quantitative-backtesting/results/protocol_soundness_probe.json`
via `skills/quantitative-backtesting/scripts/_probe_protocol_soundness.py`
(12 walk-forward runs, deterministic across repeated runs).

The doc's premise that only `multi_pair_zscore_mean_reversion` records would
change did **not** hold. Diff vs committed JSON:

- Protocol A (24/6/6, warmup=False): sma_crossover 0.7438→0.6198, ret 1.0347→0.3185;
  time_series_momentum 1.3244→1.1307, ret 1.5363→0.3860;
  dual_momentum **unchanged** 0.1833/0.1235;
  multi_pair 0.6671→0.3816, ret 0.4255→0.1338.
- Protocol B (24/12/12, warmup=False): sma_crossover 0.1315→0.0363, ret -0.0404→0.0463;
  tsmom/dual vacuous unchanged; multi_pair 0.4534→0.1790, ret 0.2507→0.0850.
- Protocol C (24/12/12, warmup=True): sma_crossover 0.0602→-0.0260, ret -0.1653→0.0119;
  time_series_momentum 0.2409→0.1698, ret -0.0126→0.1067;
  dual_momentum **unchanged** -0.1589/-0.1193;
  multi_pair 0.5673→0.2986, ret 0.3189→0.1047.

So 8 rows moved (sma ×3, tsmom ×2, multi_pair ×3); dual_momentum unchanged everywhere.

## Root-cause check (inconclusive)

- `walk_forward.py`, `_probe_protocol_soundness.py`, and the CSV fixtures
  are unchanged since the JSON was last committed (cee372c == HEAD for all three).
- The only code change since cee372c is `strategy_builder.py` (commit 1233dd4),
  which divides `MultiPairZScoreMeanReversion` weights by pair count — it affects
  only multi_pair, yet dual_momentum is unchanged and sma/tsmom moved anyway.
- Committed doc numbers (0.7438/1.0347 etc.) are **not reproducible** from any
  code version between cee372c and HEAD; running the probe with cee372c's
  `strategy_builder.py` + HEAD everything else already yields the new sma/tsmom
  numbers (0.6198/1.1307). The committed JSON appears to predate reproducible
  code or was otherwise not regenerated after an earlier walk_forward change.

## Verification (actually run this session)

- Probe re-run: byte-identical output (deterministic).
- Regression guards (5 suites): **23 passed** —
  test_panel_warmup_default_locked_regression, test_walk_forward_cold_start_dilution,
  test_protocol_c_24_12_12_warmup_true_regression,
  test_cpcv_protocol_c_cross_family_comparison, test_panel_warmup_default_locked.
- Core guards (4 suites): **31 passed** —
  test_anti_vacuous_collection_guard (4), test_panel_book_normalization_regression (15),
  test_resolution_extrapolation (8), test_falsification_chain_inventory_regression (4).
- `git diff --check` clean. Working tree: only the regenerated JSON modified.

## Unresolved (stop condition triggered, per HANDOFF_NEXT.md §2)

`PROTOCOL_SOUNDNESS_24_6_6_SHORT_VS_24_12_12_STD.md` was **not** updated.
The safeguard ("if any family other than multi_pair moves, stop and report —
do not hand-edit numbers") fired because sma_crossover and tsmom rows also
changed. Doc rows that would change once root cause is known:

- Protocol A table: lines 52 (sma), 53 (tsmom), 54 (multi_pair).
- Protocol B table: lines 64 (multi_pair), 65 (sma).
- Protocol C table: lines 81 (multi_pair), 82 (tsmom), 83 (sma).

## Approaches tried

- (Worked) Sourcing values by re-running the committed probe script with current
  code; deterministic; exposed that committed sma/tsmom/multi_pair numbers are
  stale relative to current code.
- (Blocked) Doc update — cannot hand-edit per safeguard until the sma/tsmom drift
  root cause is understood.

## One precise next task

**Investigate why sma_crossover and tsmom probe numbers changed despite no
apparent change to walk_forward.py / probe script / CSV fixtures between
cee372c and HEAD** (e.g., check whether walk_forward behavior changed in a commit
before cee372c that the JSON failed to capture, or whether the committed JSON was
hand-edited). Once the root cause is understood and the drift is confirmed
legitimate, update the affected rows in
`PROTOCOL_SOUNDNESS_24_6_6_SHORT_VS_24_12_12_STD.md` from the regenerated JSON
(lines above), confirm the vacuous/non-vacuous conclusions and n_periods/pwp are
unchanged structurally, re-run the 23 regression + 31 core guards, and confirm
`git diff --check` clean.

Constraints (unchanged): do not run held-out; do not author V65; do not flip
`panel_warmup=True` defaults or move thresholds; probe protocol C is probe-only
evidence, not a default change.
