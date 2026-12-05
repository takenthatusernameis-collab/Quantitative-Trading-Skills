# Handoff — panel_warmup protocol sweep across signal families (read-only, complete)

## What changed
- **No repo changes** — read-only verification only; working tree clean (`git status --short` empty).
- Ran `panel_warmup` ON vs OFF comparison for four signal families on the committed triple (AAPL/MSFT/GOOGL) at their pinned baseline protocols, using the `test_walk_forward_*_protocol_sensitivity*` files as the source of pinned configs.
- All outputs written to `/tmp/warmup_sweep_results.{csv,json}` (outside repo).

## What was actually verified

### Per-cell OOS Sharpe (warmup ON vs OFF)

| Family | Mode | Protocol | Sharpe ON | Sharpe OFF | Delta (ON−OFF) | Return ON | Return OFF | Sign Flip |
|--------|------|----------|-----------|------------|----------------|-----------|------------|-----------|
| SMA Crossover | pooled | 24/12/12 | 0.036332 | 0.036332 | **0.000000** | 0.046278 | 0.046278 | No |
| TSMOM (AAPL) | per_asset | 24/12/12 | -0.388511 | -0.388511 | **0.000000** | -0.059843 | -0.059843 | No |
| TSMOM (MSFT) | per_asset | 24/12/12 | -0.413811 | -0.413811 | **0.000000** | -0.101820 | -0.101820 | No |
| TSMOM (GOOGL) | per_asset | 24/12/12 | -0.116217 | -0.116217 | **0.000000** | -0.024470 | -0.024470 | No |
| Dual Momentum | panel | 12/12/12 | 0.747668 | 0.948056 | **-0.200388** | 0.872562 | 0.391400 | No |
| Multi-Pair Z-Score | panel | 24/12/12 | 0.567298 | 0.453404 | **+0.113894** | 0.318910 | 0.250724 | No |

### Key findings
1. **Per-asset strategies (SMA Crossover, TSMOM)**: `panel_warmup` has **zero effect** (delta = 0.000000). This is expected — `panel_warmup` only activates when `panel_pricing="book"` (see `walk_forward.py:1086`), and these strategies run per-asset with default `panel_pricing="net-exposure"`.

2. **Panel strategies with book pricing (Dual Momentum, Multi-Pair Z-Score)**: `panel_warmup` **does affect** results:
   - **Dual Momentum**: warmup **reduces** OOS Sharpe (delta = -0.2004), but **increases** total return (+0.4812). Periods with position increases from 3 to 4.
   - **Multi-Pair Z-Score**: warmup **increases** OOS Sharpe (delta = +0.1139) and total return (+0.0682). Periods with position unchanged (3/3).

3. **No sign flips**: All six cells maintain the same Sharpe sign (positive for SMA/Dual/Z-Score, negative for TSMOM) under both warmup settings.

4. **Direction is not consistent** across panel families: Dual Momentum delta is negative, Multi-Pair Z-Score delta is positive. This mirrors the non-monotonic lookback dependence observed for cross_sectional_momentum in `HANDOFF_SESSION_WARMUP_IMPACT.md`.

5. **PIT validation engaged** on every cell (`bias_controls_engaged=True` verified).

## What remains unresolved
- The warmup delta direction is **mixed across panel families** (negative for Dual Momentum, positive for Multi-Pair Z-Score and cross_sectional_momentum). No universal rule can be inferred.
- `panel_warmup` default remains `False` (unchanged); flipping it would change every published panel number and break pinned tests — deferred to a dedicated repin session.
- `results/` stale omega regeneration — blocked offline (needs never-committed 2515-row AAPL.csv + matplotlib). Do NOT retry offline.
- `pytest` absent on PATH; matplotlib absent (reporting-figure tests fail — environment only).

## Approaches already failed / cautions (do not repeat)
- Do NOT make `panel_warmup=True` the default without a full regression-repin plan (mixed Sharpe impact across protocols, breaks all pinned panel numbers).
- Do NOT recover the 2515-row data from git or regenerate `results/` offline.
- `background_process` runs in a separate FS namespace where the repo is NOT visible — run tests foreground with `python3 <file>`.
- `--data` takes ONE path; `--multi-symbol` needs a `symbol`/`ticker` column (concatenate per-symbol CSVs first).
- `walk-forward` requires `--param-grid` (JSON string, e.g. `'{"lookback":[20]}'`).
- `panel_warmup` only takes effect when `panel_pricing="book"` — per-asset strategies are unaffected.

## One precise next task for the next agent
Given the mixed warmup-delta direction across panel families, the safe bounded next step is **no default change**. If a future session wishes to revisit the default, it should:
1. Run a broader warmup sweep across more lookback values per family (not just the single pinned baseline).
2. Quantify the warmup delta across the full protocol matrix (as in `HANDOFF_SESSION_WARMUP_IMPACT.md` for cross_sectional_momentum).
3. Only if the direction is consistent AND sign-safe across all families/protocols, schedule a dedicated repin session with user approval.

Until then, the current `panel_warmup=False` default stands, and the read-only evidence above is preserved in `/tmp/warmup_sweep_results.{csv,json}`.

(End of file)