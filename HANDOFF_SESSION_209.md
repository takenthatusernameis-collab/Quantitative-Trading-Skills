# Handoff — Session 209: Joint Romano-Wolf stepdown + power adequacy artifact

## Prior assignment executed

HANDOFF_SESSION_208's next task: pair the Romano-Wolf stepdown across families (session 207) with the power adequacy assessment (session 208) into a single joint methodological artifact — one test that records both stepdown p-values/adjusted p-values AND per-family power gaps, with a joint unfalsifiability statement, avoiding duplicate CPCV runs.

## What changed (one file modified)

- `skills/quantitative-backtesting/tests/test_cpcv_protocol_c_cross_family_comparison.py`:
  - Added `test_cpcv_protocol_c_joint_stepdown_and_power`: runs each of the 4 Protocol C families' CPCV analysis exactly once, caches the results, then (a) runs `romano_wolf_stepdown` on the pooled per-family OOS return matrix (same aligned (T, 4) construction as session 207) and (b) records per-family power adequacy fields (`test_resolution`/`minimum_detectable_sharpe` vs observed OOS Sharpe, same extraction as session 208) from the cached summaries — no duplicate CPCV runs.
  - Asserts structural validity only: stepdown dict, n_strategies==4, n_observations>=2, 4 finite p-values/adjusted_p/rejected flags; all power fields present/finite/typed. No rejection, superiority, or profitability claim.
  - Prints a combined traceability record: stepdown results + per-family power gaps + `joint_unfalsifiable_at_n5_folds` (true when all power gaps > 0 AND n_rejected == 0).
  - Registered the new test in `TEST_REGISTRY` (so `main()` picks it up automatically).
  - Nothing existing modified; purely additive; offline only; committed fixtures only; `panel_warmup` default left False.

## What was actually verified (evidence)

```
python3 skills/quantitative-backtesting/tests/test_cpcv_protocol_c_cross_family_comparison.py
```
8/8 tests PASS (baseline was 7/7; the new joint test is the 8th):
- 4 per-family non-vacuous finite-sharpe tests PASS
- `cpcv_protocol_c_romano_wolf_stepdown_across_families` PASS (n_observations=232, n_rejected=0)
- `cpcv_protocol_c_all_families_non_vacuous_summary` PASS
- `cpcv_protocol_c_power_adequacy_falsifiability` PASS
- `cpcv_protocol_c_joint_stepdown_and_power` PASS

Joint traceability output (excerpt):
```
CPCV Protocol C Joint Stepdown + Power Adequacy (n=5 folds, UNDERPOWERED): {
  "stepdown": {
    "n_observations": 232, "n_rejected": 0,
    "p_values": [0.125, 0.37, 0.33, 0.36],
    "adjusted_p": [0.125, 0.37, 0.37, 0.37],
    "rejected": [false, false, false, false]
  },
  "power": { per-family MDE vs observed Sharpe, all power_gap > 0 },
  "joint_unfalsifiable_at_n5_folds": true
}
```
All 4 families: MDE >> observed Sharpe (power gaps 0.26–1.60), stepdown n_rejected=0 → joint unfalsifiability confirmed at n=5 folds. No performance claim; methodological finding only.

## What remains unresolved

- Power still inadequate for formal cross-family comparison: n=5 folds yields MDE >> observed Sharpe for all families and n_rejected=0 under Romano-Wolf.
- `panel_warmup` default remains False (not flipped per constraints).
- Offline-only: only AAPL/MSFT/GOOGL committed real fixtures; panel cannot be expanded for power without new data.
- No profitability/capacity claim; committed verdicts remain NOT SUPPORTED.

## Approaches already tried / failed

- None this session; joint test implemented correctly on first attempt by composing the two established patterns (session 207 stepdown + session 208 power extraction) over one cached CPCV pass.

## One precise next task

**Decide whether to invest in expanding statistical power (e.g., more symbols/fixtures, more CPCV folds, or larger test windows) or to close out the Protocol C cross-family comparison as a documented underpowered methodological scaffold.**

Evidence to work from: the joint artifact now shows, in one record, that at n=5 folds the Romano-Wolf stepdown rejects nothing (n_rejected=0, all p/adjusted p in [0.125, 0.37]) and every family's MDE exceeds its observed Sharpe (power gaps 0.26–1.60, `joint_unfalsifiable_at_n5_folds=true`). The next agent should evaluate, against the repository's quantitative research objective (AGENTS.md section 2), whether (a) adding committed real-market fixtures/symbols to the panel would materially improve power and falsifiability, or (b) the cross-family comparison should be finalized as an explicitly underpowered scaffold with no further inference attempted. The deliverable is either a concrete plan to expand the panel with evidence of expected power gain, or a closing summary marking the Protocol C cross-family comparison as complete-as-scaffold with the joint unfalsifiability finding recorded.

Constraints:
- Offline only; committed fixtures only unless new data acquisition is explicitly part of the plan.
- No profitability/robustness/significance claim; `panel_warmup` default NOT flipped.
- Do not modify existing non-test code; keep changes additive.
- Do not commit unless explicitly asked.
- Baseline: 8/8 tests pass on `test_cpcv_protocol_c_cross_family_comparison.py`.

## Context pointers

- Test file: `skills/quantitative-backtesting/tests/test_cpcv_protocol_c_cross_family_comparison.py` (new test at end; registered in TEST_REGISTRY)
- `romano_wolf_stepdown`: `skills/quantitative-backtesting/scripts/utils.py:2852`
- `cpcv_analysis` return keys (`folds`, `oos_returns`, `summary`): `skills/quantitative-backtesting/scripts/walk_forward.py:5782`
- `test_resolution`/`minimum_detectable_sharpe` population: `walk_forward.py:5503-5562`
- Latest prior handoffs: `HANDOFF_SESSION_208.md` (power adequacy added), `HANDOFF_SESSION_207.md` (Romano-Wolf stepdown added)
