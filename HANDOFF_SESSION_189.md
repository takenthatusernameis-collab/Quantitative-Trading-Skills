# Handoff — Session 189 — Warmup-restart dilution probe COMPLETE (read-only)

## Prior assignment executed (HANDOFF_SESSION_188.md / HANDOFF_SESSION_CURRENT.md / HANDOFF_SESSION_NEXT.md)
Built a read-only probe quantifying the walk-forward cold-start (warmup-restart)
dilution for `sma_crossover` on the committed AAPL/MSFT/GOOGL triple, and persisted
the finding as a short markdown. No published number changed; no `results/*.json`
written; `walk_forward.py`, any `test_*`, and the fixtures untouched. Not committed.

## What changed (two new files only)
- `skills/quantitative-backtesting/tests/_probe_walk_forward_warmup_dilution.py`
  (a `_probe_*`, NOT a `test_*`; pytest does not collect it — verified: no `def test_`).
- `WARMUP_RESTART_DILUTION_PROBE.md` (repo root) — exact numbers + interpretation.

`git status --porcelain` after all runs: only those two `??` files. No churn.

## What was actually verified (evidence)
- Probe ran foreground `python3 tests/_probe_walk_forward_warmup_dilution.py` from
  `skills/quantitative-backtesting/`, EXIT 0.
- Fidelity check: probe `keep` portfolio OOS Sharpe for (24,12,12) = **+0.0363**,
  exactly the pinned `EXPECTED[(24,12,12)]["sharpe"]` in
  `test_walk_forward_sma_crossover_protocol_sensitivity_real_triple_aapl_msft_googl.py`.
  So `keep` reproduces the published convention bit-for-bit.
- Existing pinned test re-run foreground: **4/4 PASS, EXIT 0** (nothing disturbed).
- Cold-start dilution = **49 cold bars / ~250-bar window = ~19.5%** in every cell,
  all assets, all four informative protocols (24/12/12, 36/12/12, 18/12/12, 30/12/12).

### Key finding (decision-relevant)
Portfolio OOS Sharpe, keep (published) → drop (cold bars removed) → warmup (the fix):
- (24,12,12): +0.0363 → +0.0703 → **-0.0260**
- (36,12,12): +1.0848 → +1.2353 → +0.9980
- (18,12,12): +0.2336 → +0.2916 → **+0.0330**
- (30,12,12): +0.7025 → +0.8133 → **+0.1819**

The cold-start zeros were *diluting* the published Sharpe downward (drop raises it
slightly), but the **real** early-window returns are on average negative, so the
warmup fix (real signals on early bars) **lowers** portfolio OOS Sharpe in 3 of 4
protocols and leaves the best cell roughly flat. **Conclusion: the warmup fix does
NOT rescue the verdict — every cell stays NOT SUPPORTED; the pinned verdicts are
robust to the correction. A dedicated `walk_forward.py:970` repin session is NOT
justified on verdict-changing grounds** (it remains a methodological-correctness
improvement only).

## What remains unresolved
- `results/` stale omega (1.3748) — BLOCKED offline (needs never-committed 2515-row
  AAPL.csv + matplotlib). Do NOT retry offline; do NOT wholesale-regenerate
  (see HANDOFF_SESSION_186.md).
- The warmup fix itself (changing `walk_forward.py:970` to prepend history) is still
  unimplemented by design — it would change every published walk-forward number and
  break all pinned tests. The probe shows it is not verdict-changing, so defer it.
- `pytest` absent on PATH; matplotlib absent (reporting-figure tests fail — env only).

## Approaches already failed / cautions (do not repeat)
- Do NOT re-implement donchian panel support — exists & tested
  (`scripts/strategy_builder.py:540-600`).
- Do NOT recover the 2515-row data from git or regenerate `results/` offline.
- `background_process` runs in a separate FS namespace where the repo is NOT visible —
  run foreground `python3 <file>`.
- Handoff bare filenames are relative to `skills/quantitative-backtesting/tests/`.
- Do NOT redo the walk-forward triple regression sweep (HANDOFF_SESSION_188.md, all green).

## One precise next task (bounded, evidence-based, read-only, this tree)
Extend the SAME probe pattern to the **cross-sectional / time-series / dual momentum**
walk-forward variants (which are panel strategies, not per-asset) to confirm whether
the ~19.5% cold-start dilution and the "fix-lowers-Sharpe" direction generalise, OR
pick a different bounded quant-methodology task if that is judged low-value. Keep it
read-only: a new `_probe_*` (not `test_*`), committed fixtures only, foreground
`python3 <file>` from the skill dir, no `walk_forward.py` / `test_*` / `results/*.json`
edits, no commit unless asked. Anchor: `scripts/walk_forward.py:970` (cold-start) vs
`:4385-4407` (warmup path). Evidence: `WARMUP_RESTART_DILUTION_PROBE.md`.

## Constraints for next session
- Do not commit unless explicitly asked. Offline; committed fixtures only.
- `pytest` unavailable; use direct foreground `python3 <file>` from the skill dir.
- Preserve all pinned verdicts (NOT SUPPORTED) and the clean working tree
  (only the two new untracked files from this session).