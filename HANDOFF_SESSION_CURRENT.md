# Handoff — session complete (crypto common-OOS-window parity negative control executed)

## What changed

No repo code changes. One thing was done this session:

1. **Executed the real-pipeline negative control for the *crypto* common-OOS-window parity gate** (mirroring the futures control from the prior session), using a scratch `/tmp` wrapper that monkeypatches `run_class_test` to multiply exactly one class's `benchmark_returns` by `(1 + 1e-9)` and restores the unperturbed path. No repo files were modified.

The committed crypto parity gate's intact numbers remain byte-identical to session 290:

| Metric | Session 290 | Verified (this session) |
|--------|-------------|-------------------------|
| Common OOS window | 2022-04-01 to 2022-12-30 (196 bars) | 2022-04-01 to 2022-12-30 (196 bars) |
| Common-window benchmark return | 0.802172 | 0.802172 |
| Max pairwise spread (intact) | 0.000e+00 | 0.000e+00 |
| All 5 verdicts | NOT SUPPORTED | NOT SUPPORTED |

## What was actually verified (evidence)

Environment: `python3` (numpy 2.5.5, pandas 3.1.2). All runs via `env -u QUANT_ALLOW_HELDOUT` from repo root.

**Unperturbed gate (reconfirmed):**
- `python3 skills/quantitative-backtesting/tests/verify_crypto_common_window_benchmark_parity.py` → **EXIT 0**.
- Common window 2022-04-01 to 2022-12-30 (196 bars); common-window benchmark return 0.802172 identical across all 5 classes; max pairwise spread 0.000e+00 (tolerance 1e-12); all 5 NOT SUPPORTED; prints `PARITY CHECK PASSED`.

**Perturbed gate (executed this session):**
- `/tmp/perturb_crypto_parity.py` imports the gate, wraps `run_class_test`, and multiplies only `cross_sectional_momentum`'s `benchmark_returns` by `(1 + 1e-9)` (the class key is bare — `extract_class_name` strips the `test_walk_forward_crypto_` prefix, so `crypto_cross_sectional_momentum` would not match; the key is `cross_sectional_momentum`).
- Full re-run → **EXIT 1**, `identical across all 5 classes: False`, `FAIL: common-window benchmark returns differ by 8.664e-10 (tolerance 1e-12)`. The 6-decimal per-class table still reads 0.802172 for all classes; the divergence is only visible at full precision, which is why the `FAIL:` issue line (not the table) is the evidence.
- This proves the committed gate is not vacuous: it fails on a ~8.7e-10-scale real-pipeline perturbation and passes on the intact pipeline.

Scratch outputs: `/tmp/perturb_crypto_parity.py` (wrapper). No repo edits, no commits.

## What remains unresolved

- **§8.5 crypto funding-rate limitation** (Yahoo spot lacks funding rates) remains open but **chronology-locked** — do not re-open final-report lines.
- **Falsification chain closed**: 64/64 NOT SUPPORTED (V1–V64); `QUANT_ALLOW_HELDOUT` unset; no V65; tally stays 64/64.
- Both common-OOS-window parity gates (futures and crypto) now have their failure-mode evidence gaps closed. No further parity negative controls are pending.

## Approaches already failed / avoided (do not repeat)

- Using the prefixed class key `crypto_cross_sectional_momentum` in the wrapper: silently perturbed nothing and exited 0 (first attempt). The bare key `cross_sectional_momentum` is correct.
- Treating the 6-decimal per-class printout as proof of divergence: it rounds to 0.802172 for all classes; the `FAIL:` issue line at full precision is the reliable signal.
- Re-running the full unperturbed crypto parity a third time without a new perturbation: marginal value; the intact exit 0 is already recorded twice (session 290 and this session).
- Re-opening §8.5 funding-rate lines / authoring V65: rejected (chronology/chain protocol).
- Weakening validation, flipping `panel_warmup`, moving thresholds/pins/fixtures, changing CLI defaults: rejected.
- Multi-grid cap sweep: confounded by per-period parameter selection (selection drift, not a cap effect); use the fixed single-combo controlled sweep only.

## One precise next task

**No immediate parity-gate or falsification-chain tasks remain open.** The next agent should:

1. Inspect the repository for the current state of the `NEXT_DIRECTION_PREREGISTRATION_*` files and any `HANDOFF_SESSION_NEXT*.md` to identify the next preregistered methodological direction.
2. Check `REGENERATION_PLAN.md` and `IMPLEMENTATION_SUMMARY.md` for outstanding implementation items.
3. If a specific next task is not evident, review the `skills/quantitative-backtesting/` test suite for any failing tests or unimplemented preregistrations (e.g., walk-forward framework extensions, capacity/cost realism improvements, or new hypothesis classes).

**Constraints:** `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no V65; do not weaken validation, thresholds, pins, or fixtures; verdicts remain NOT SUPPORTED; §8.5 chronology-locked; do not flip `panel_warmup`; no commits unless asked.

(End of file)