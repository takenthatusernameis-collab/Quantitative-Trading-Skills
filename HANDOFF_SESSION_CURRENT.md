# Handoff — Session — warmup asymmetry evidence made durable

## Prior assignment executed
The previous handoff's next task was "document the warmup-restart asymmetry in the
skill's documentation." That documentation was already present and committed
(`ebf9ed3` added it to `skills/quantitative-backtesting/SKILL.md`, the tip at
~lines 392-415). I **verified it is accurate** against the code
(`walk_forward.py:1028-1052`) and the analysis, then closed the remaining
reproducibility gap: the headline numbers lived only in ephemeral `/tmp`.

## What I changed (this session)
1. **New committed regression test**
   `skills/quantitative-backtesting/tests/test_warmup_asymmetry_documented_numbers.py`
   — re-derives the `WARMUP_ASYMMETRY_ANALYSIS.md` headline table from the
   committed triple panel with the exact documented protocol
   (train/test/step 12/6/6, `--panel-pricing book`, commission 2bps, slippage 1bps,
   `impact_coefficient=1.0`, `regime_impact_coefficients={bull_low:0.5,bear_high:1.0}`,
   grid `lookback[20,60,120]`, deflate, 9 periods) and pins:
   - the 6 documented total returns + Sharpes (tolerance ret 0.01 / SR 0.05),
   - the >10pp material return delta for all three strategies,
   - the strategy-dependent direction (CSMOM warm>cold both; DMOM warm<cold both;
     TSMOM warm return up but Sharpe down).
2. **SKILL.md tip** now points at the new test so the evidence is discoverable.

## What I verified (hard evidence)
- All documented numbers reproduce **exactly** from committed fixtures:
  | Strategy | Cold ret / SR | Warm ret / SR |
  |----------|---------------|---------------|
  | CSMOM | -0.0184 / -1.4628 | +0.2260 / +0.2730 |
  | DMOM  | +0.5193 / +0.6541 | +0.3273 / +0.3075 |
  | TSMOM | +1.3904 / +0.8982 | +1.6723 / +0.6733 |
  Volatilities also match (CSMOM 1.65/12.46%, DMOM 12.70/23.05%, TSMOM 22.66/46.10%).
- Full 6-run matrix runtime ~78s; new test prints `OK` (foreground `python3 <file>`).
- `test_execution_warmup.py` (8/8) and `test_walk_forward_panel_warmup_optin.py` still pass.
- `py_compile` clean on the new test.

## Constraints honored
- No commit made (user did not ask). Working tree has exactly 2 changes:
  `M SKILL.md`, `?? tests/test_warmup_asymmetry_documented_numbers.py`.
- No published/pinned number changed; default `panel_warmup=False` untouched.
- Offline, committed fixtures only; no `results/*.json` written.

## What remains unresolved (background, not this task)
- `results/` stale omega (1.3748) — **BLOCKED offline**. Do NOT retry offline.
- Changing the default `panel_warmup` still requires a full regression-repin plan + user approval.

## Approaches already failed / cautions (do not repeat)
- Do NOT change default `panel_warmup=False` (190+ session artifacts would change).
- `pytest` not on PATH; run tests via `python3 <file>`.
- `background_process` uses a separate FS namespace — foreground `python3` only.

## One precise next task
Add the new test to the skill's **Test Coverage** section in `SKILL.md`
(section near "Test Coverage", ~line 758) as a one-line entry, and (optionally)
wire it into `pytest.ini`/CI collection if a fast marker exists — the test is
~78s, so mark it slow if the repo has a slow marker. Evidence:
`skills/quantitative-backtesting/tests/test_warmup_asymmetry_documented_numbers.py`.
Do NOT commit unless the user explicitly asks.

(End of file)