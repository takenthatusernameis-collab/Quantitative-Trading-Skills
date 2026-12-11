# Handoff

## What changed
- `skills/quantitative-backtesting/tests/test_heldout_evaluation_top2_families.py`: added module-level gate (`pytest.skip(..., allow_module_level=True)`) so the 2 held-out tests are not even collected under a blanket `pytest tests/` run. They remain runnable with `QUANT_ALLOW_HELDOUT=1`.

## Verified
- `--collect-only` on the file: 0 items collected / 1 skipped (was 2).
- Full `tests/` collection: 2321 tests collected, 0 held-out tests collected.

## Next task
Update stale pre-normalization Sharpe docstrings (0.948 / 0.490) in the held-out test file to reflect post-normalization multi-pair book sizing, or regenerate the held-out grid-selection values once a SUPPORTED training verdict exists.