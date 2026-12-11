# Handoff — Next Session: probe regenerated; doc update blocked by stop condition

Chain tally: **64/64 NOT SUPPORTED (V1–V64), chain closed** per
`FALSIFICATION_CHAIN_FINAL_REPORT.md`. No held-out evaluation was run
(`QUANT_ALLOW_HELDOUT` never set; no SUPPORTED verdict exists).

## What changed

`skills/quantitative-backtesting/results/protocol_soundness_probe.json`
regenerated via `scripts/_probe_protocol_soundness.py` (deterministic across
repeated runs). Only the JSON is modified in the working tree.

## Root-cause check (inconclusive)

`walk_forward.py`, `_probe_protocol_soundness.py`, and the CSV fixtures are
unchanged since the JSON was last committed (cee372c == HEAD). The only code
change since cee372c is `strategy_builder.py` (1233dd4), which divides
`MultiPairZScoreMeanReversion` weights by pair count — affects only multi_pair,
yet dual_momentum is unchanged and sma/tsmom moved anyway. Committed doc numbers
are **not reproducible** from any code version between cee372c and HEAD.

## Verification (actually run this session)

- Probe re-run: byte-identical (deterministic).
- Regression guards (5 suites): **23 passed**.
- Core guards (4 suites): **31 passed** (anti-vacuous 4, normalization 15,
  extrapolation 8, inventory 4).
- `git diff --check` clean.

## Unresolved (stop condition triggered, do not hand-edit numbers)

The safeguard ("if any family other than multi_pair moves, stop and report")
fired: sma_crossover and tsmom rows also changed, not just multi_pair.
`PROTOCOL_SOUNDNESS_24_6_6_SHORT_VS_24_12_12_STD.md` was **not** updated.
Doc rows that would change once root cause is known:

- Protocol A table: lines 52 (sma), 53 (tsmom), 54 (multi_pair).
- Protocol B table: lines 64 (multi_pair), 65 (sma).
- Protocol C table: lines 81 (multi_pair), 82 (tsmom), 83 (sma).

## One precise next task

**Investigate why sma_crossover and tsmom probe numbers changed despite no
apparent change to walk_forward.py / probe script / CSV fixtures between
cee372c and HEAD** (e.g., check whether walk_forward behavior changed in a commit
before cee372c that the JSON failed to capture, or whether the committed JSON was
hand-edited). Once the root cause is understood and the drift is confirmed
legitimate, update the affected rows in
`PROTOCOL_SOUNDNESS_24_6_6_SHORT_VS_24_12_12_STD.md` from the regenerated JSON,
confirm the vacuous/non-vacuous conclusions and n_periods/pwp are unchanged
structurally, re-run the 23 regression + 31 core guards, and confirm
`git diff --check` clean.

Constraints (unchanged): do not run held-out; do not author V65; do not flip
`panel_warmup=True` defaults or move thresholds; probe protocol C is probe-only
evidence, not a default change.
