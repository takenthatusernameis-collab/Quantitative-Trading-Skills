# Handoff — Next Session

## Prior assignment executed (this session)
Closed the reproducibility gap on the warmup-restart asymmetry. The documented
headline numbers (`WARMUP_ASYMMETRY_ANALYSIS.md`) previously lived only in
ephemeral `/tmp`. I added a committed regression test that re-derives them from
the committed triple panel and pins them:
`skills/quantitative-backtesting/tests/test_warmup_asymmetry_documented_numbers.py`.

Verified all documented numbers reproduce exactly (CSMOM -1.84%/-1.463 cold vs
+22.60%/+0.273 warm; DMOM +51.93%/+0.654 vs +32.73%/+0.308; TSMOM
+139.04%/+0.898 vs +167.23%/+0.673), 9 periods each, runtime ~78s, prints `OK`.

## One precise next task (bounded, evidence-based, this tree)
Add a one-line entry for the new test to the **Test Coverage** section of
`skills/quantitative-backtesting/SKILL.md` (near line 758), and if the repo has a
slow-test marker, mark the test slow (it is ~78s). Evidence file:
`skills/quantitative-backtesting/tests/test_warmup_asymmetry_documented_numbers.py`.

## Constraints
- Do not commit unless the user explicitly asks. Offline; committed fixtures only.
- Do NOT change defaults or any published/pinned number; default path must stay byte-identical.
- `pytest` not on PATH; use direct `python3 <file>`.
- `background_process` uses a separate FS namespace; foreground `python3` only.
- `results/` stale omega (1.3748) — BLOCKED offline. Do NOT retry offline.

## What remains unresolved (background, not this task)
- `results/` stale omega (1.3748) — BLOCKED offline.
- Default `panel_warmup` change needs a full regression-repin plan + user approval.

(End of file)