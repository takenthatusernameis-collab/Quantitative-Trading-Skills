# Handoff — commodity TSMOM regime falsification verified; next task: pin it with a regression test (2026-12-20)

## What changed

Nothing in source. The assigned task — execute `NEXT_DIRECTION_PREREGISTRATION_COMMODITY_TSMOM_REGIME.md` (regime-conditioned TSMOM falsification on the commodity futures panel) — had already been committed (script `skills/quantitative-backtesting/examples/commodity_tsmom_regime_hypothesis.py`, result `results/commodity_tsmom_regime_hypothesis.json`, assessment `results/commodity_tsmom_regime_hypothesis_assessment.md` in commits bb68a07f/83b3ec8f/f894d943). This session re-ran the script in `/tmp/quantenv` and confirmed it reproduces the committed NOT SUPPORTED result byte-for-byte (working tree clean, `git diff` empty). Working tree remains clean at `f894d943`. No commit made.

## What was actually verified (evidence)

**Commodity TSMOM regime hypothesis** — `/tmp/quantenv/bin/python examples/commodity_tsmom_regime_hypothesis.py` from `skills/quantitative-backtesting/`:
- Verdict: NOT SUPPORTED (3 of 6 criteria pass), identical to committed JSON.
- Regime-conditioned WF OOS: Sharpe 0.0150 (>0 PASS), total return -1.46% (not >0 FAIL), 9 periods, 1310 OOS observations, PIT passed.
- Unconditional baseline: Sharpe -0.2938, total return -23.10%.
- Regime beats unconditional on Sharpe (0.0150 > -0.2938 PASS) and return (-1.46% > -23.10% PASS).
- Deflated Sharpe p-value 0.9684 (not < 0.10 FAIL), N_TRIALS=6.
- HMM regime concentration = "fragile" (FAIL); bull 396 obs, sideways 893, bear 21.
- CPCV diagnostic Sharpe -0.3636 (secondary, not part of verdict).
- Cost sweep (5 levels) and borrow/funding sweep (4 levels) ran as regression guards.
- Committed commodity_real fixtures only (DBA, DBC, GLD, SLV, UNG, USO), 2015-01-02..2025-12-30, offline, `QUANT_ALLOW_HELDOUT` unset.
- Regenerated `results/commodity_tsmom_regime_hypothesis.json` is byte-identical to committed (no tracked-file drift).

## What remains unresolved

- **No regression test pins the commodity TSMOM regime verdict** — `skills/quantitative-backtesting/tests/` has no `test_commodity_tsmom_regime_hypothesis.py`, unlike every other hypothesis script. A silent code change could flip the NOT SUPPORTED verdict undetected.
- **Resolution-floor provenance gap** (accepted, not fixable in-repo): Oct-era commits absent from shallow clone; HEAD captures diverged from Oct captures; DIVERGED gate stands.
- Falsification tally stays 64/64 NOT SUPPORTED; no V65; `QUANT_ALLOW_HELDOUT` unset.

## Approaches already failed / avoided (do not repeat)

- Re-running the full multi-hour cost sweep — prohibited until cause isolated (resolution floor); not done.
- Re-opening the 64/64 falsification tally, authoring V65, or re-opening §8.5 crypto funding — classification intentional, chronology-locked; not done.
- Flipping `panel_warmup=True`, moving thresholds/pins/fixtures/CLI defaults, weakening validation — not done.
- No commits unless explicitly asked.

## One precise next task for the next agent

**Add a pinned regression test `skills/quantitative-backtesting/tests/test_commodity_tsmom_regime_hypothesis.py`** that guards the just-completed commodity TSMOM regime NOT SUPPORTED verdict.

Follow the pattern of `tests/test_time_series_momentum_hypothesis_real_aapl.py`:
- Add `skills/quantitative-backtesting/examples` to `sys.path`, import `run_hypothesis_test` from `commodity_tsmom_regime_hypothesis`, call it with no args (it loads the committed commodity panel internally), capture stdout.
- Assert `result["verdict"] == "NOT SUPPORTED"`, `result["all_pass"] is False`, `len(result["criteria"]) == 6`.
- Assert each criterion pass/fail matches the committed result:
  - regime_tsmom_oos_sharpe_gt_zero: True
  - regime_tsmom_oos_total_return_gt_zero: False
  - regime_tsmom_deflated_sharpe_pvalue_lt_0.10: False
  - regime_beats_unconditional_sharpe: True
  - regime_beats_unconditional_return: True
  - regime_concentration_not_fragile: False
- Pin metrics with relative tolerance 1e-6 (from committed `results/commodity_tsmom_regime_hypothesis.json`):
  - walk_forward_regime_conditioned.oos_sharpe ≈ 0.015043585257570772
  - walk_forward_regime_conditioned.oos_total_return ≈ -0.014632496543988016
  - walk_forward_unconditional.oos_sharpe ≈ -0.2937776089926213
  - walk_forward_unconditional.oos_total_return ≈ -0.23096261747986335
  - deflated_sharpe.p_value ≈ 0.9683566841813469
  - deflated_sharpe.deflated_sharpe_ratio ≈ 0.03164331581865315
  - walk_forward_regime_conditioned.n_periods == 9, oos_observations == 1310
  - both walk-forward runs: pit_passed == True
- Assert stdout contains "VERDICT:" and "NOT SUPPORTED".
- Constraints: offline, committed commodity_real fixtures only, no live network, `QUANT_ALLOW_HELDOUT` unset, no V65 / no chain extension, do not weaken validation or flip panel_warmup, real data only, no profitability claim, do not commit unless explicitly asked. Test is slow (full hypothesis ≈ several minutes); run under `/tmp/quantenv` with the same pip pins (numpy 2.5.4, pandas 3.1.1, scipy 1.18.1, scikit-learn 1.10.0, hmmlearn 0.3.3, pytest 9.2.0). The script rewrites `results/commodity_tsmom_regime_hypothesis.json` with byte-identical content (verified), so no tracked-file drift.

Deliverable: the test file, plus confirmation it passes under `/tmp/quantenv`. Do not commit unless explicitly asked.
