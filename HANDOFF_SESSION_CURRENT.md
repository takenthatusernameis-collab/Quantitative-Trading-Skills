# Handoff — `panel_warmup` default policy DECIDED

## Decision
**Keep default `panel_warmup=False`** (preserves byte-identical reproduction of all 190+ session artifacts and published numbers).

## Evidence Basis
| Strategy | Cold (default) | Warm (`--panel-warmup`) | Delta | Verdict |
|----------|----------------|-------------------------|-------|---------|
| **TSMOM** (24/12/12) | Sharpe −0.124, Return −0.144 | Sharpe **+0.429**, Return **+0.381** | **+0.553 / +0.525** | **SIGN FLIP** (both) |
| **CSMOM** (12/6/6, lookback 20/60/120) | Sharpe −1.463, Return −1.84% | Sharpe **+0.273**, Return **+22.60%** | **+1.736 / +24.44pp** | Warmup helps dramatically |
| **DMOM** (12/6/6, lookback 20/60/120) | Sharpe +0.654, Return +51.93% | Sharpe +0.308, Return +32.73% | −0.347 / −19.20pp | Cold-start helps (accidental regime filter) |
| **Multi-pair z-score** (24/12/12) | Sharpe +0.453, Return +0.251 | Sharpe +0.567, Return +0.319 | +0.114 / +0.068 | Warmup helps both |
| **SMA crossover** (24/12/12) | Sharpe +0.132, Return −0.040 | Sharpe +0.060, Return −0.165 | −0.071 / −0.125 | Cold-start helps |

## Rationale for Keeping Default `False`
1. **No universal direction**: The asymmetry is strategy-dependent (helps CSMOM/TSMOM/z-score, hurts DMOM/SMA). No single "correct" default exists across strategies.
2. **Byte-identical preservation**: All 190+ session artifacts and pinned tests were produced with `panel_warmup=False`. Changing the default would invalidate every published number.
3. **Methodologically correct mode available**: `--panel-warmup` flag exposes the CPCV-style warmup path for users who need it.
4. **Explicit documentation**: The CLI help now warns prominently that the default is methodologically incorrect for panel book strategies and can flip OOS verdicts.

## Actions Taken
- Updated CLI help text for `--panel-warmup` in `walk_forward.py:13345-13357` with prominent warning about sign-flip risk and reference to `WARMUP_ASYMMETRY_ANALYSIS.md` / `SKILL.md`.
- SKILL.md already documents the asymmetry comprehensively (lines 443-468).
- Test `test_warmup_asymmetry_documented_numbers.py` guards the documented numbers against silent drift.

## What Remains
- Users must explicitly opt into `--panel-warmup` for methodologically-correct panel book backtests.
- Future research should run both modes and report both, stating which warmup convention produced each number.
- If the team later decides to flip the default, a dedicated regression-repin session (re-running all 190+ artifacts with `--panel-warmup`) is required with explicit approval before committing.

## Next Task
**None assigned — this decision closes the warmup-asymmetry investigation loop.** The next agent should select a new bounded methodological robustness gap from the extensive coverage (protocol sensitivity, capacity sensitivity, multiple-testing controls, regime diagnostics, borrow-cost realism, etc.) or pick up any open item from `HANDOFF_SESSION_NEXT.md` alternatives.

---

*Decision recorded. Tree remains clean (only `walk_forward.py` CLI help text modified).*