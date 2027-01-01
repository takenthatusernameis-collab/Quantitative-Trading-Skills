# Handoff — session tail-window paired bootstrap (2027-01-01)

## Task executed
Implemented pre-registered paired bootstrap restricted to post-warmup tail per prior handoff next task.

## What changed
- New script `skills/quantitative-backtesting/scripts/measure_sma_warmup_paired_tail_window.py`
- New artifact `WARMUP_SMA_PAIRED_TAIL_WINDOW_BOOTSTRAP.json`
- New pre-registration `PREREGISTRATION_SMA_WARMUP_PAIRED_TAIL_WINDOW.md`

## Result
Tail differences ~0.0006-0.0026; paired intervals exclude 0 (DISTINGUISHABLE_FROM_ZERO) for all protocols, i.e., tiny but nonzero tail effect. Warm-only intervals include zero.

## Next task
Add a guard test pinning committed JSON to fresh build (mirror early guard); re-run baseline guards.