# Handoff — session 292

## What changed

No repo code changes and no commits this session. Scratch-only work in `/tmp`; the sole new repo file is this handoff.

1. **Executed the assigned crypto parity negative control** (the open item in `HANDOFF_SESSION_CURRENT.md`).
2. **Ran a diagnostic that exposed a pre-existing integrity defect in the ETF suite** — the ETF carry class is a hardcoded stub reported as a tested, NOT SUPPORTED hypothesis. Not fixed; assigned below.

Scratch outputs (outside the repo):
- `/tmp/perturb_crypto_parity.py` — wrapper that monkeypatches the gate's `run_class_test` and scales exactly one class's `benchmark_returns` by `1 + 1e-9`.
- `/tmp/crypto_parity_perturbed.out` — perturbed run, exit 1.
- `/tmp/etf_window_diagnostic.py` — prints each implemented ETF class's realized OOS window and `benchmark_total_return`.
- `/tmp/carry_probe.py`, `/tmp/carry_probe2.py` — probe of the ETF carry stub's return shape.
- `/tmp/etf_suite_run.out`, `/tmp/etf_suite_root_run.out` — full outputs of both ETF runners.

## Assigned task status: crypto parity negative control — CLOSED

Environment: `/home/runner/work/_temp/kilo-tmp/kilo/venv` (numpy 2.5.5, pandas 3.1.2, pytest 9.2.0). All runs with `env -u QUANT_ALLOW_HELDOUT`.

**Intact gate** (`skills/quantitative-backtesting/tests/verify_crypto_common_window_benchmark_parity.py`): exit 0; common window 2022-04-01..2022-12-30 (196 bars); common-window benchmark return 0.802172; max pairwise spread `0.000e+00`; all 5 classes NOT SUPPORTED; `PARITY CHECK PASSED`.

**Perturbed gate** (exactly one class's `benchmark_returns` × `(1 + 1e-9)`): exit 1,
```
FAIL: common-window benchmark return values differ by 8.664e-10 (tolerance 1e-12)
```
with `Max pairwise spread: 8.664e-10`. The 6-decimal per-class table still prints 0.802172 for every class — the `FAIL:` line at full precision is the reliable evidence (same lesson as the futures control).

**Correction to `HANDOFF_SESSION_CURRENT.md`:** it stated the crypto class keys retain the `crypto_` prefix. They do not — `extract_class_name` strips `test_walk_forward_crypto_` and `_benchmark_aware`, leaving `cross_sectional_momentum`, `time_series_momentum`, `carry`, `volatility_risk_premium`, `macro_regime_allocation`. The wrapper above keys on the **module name**, not the class key, so it is correct; any future wrapper must do the same. (The futures wrapper correctly used the bare key for the same reason.)

The crypto gate now has intact-path evidence, real-pipeline failure-mode evidence, and the 9 synthetic logic cases in `test_verify_crypto_common_window_parity_logic.py`. Its non-vacuity is fully demonstrated.

## New finding (evidence, not fixed): the ETF carry class is a fabricated NOT SUPPORTED

Both ETF runners exit 0 and print `ALL NOT SUPPORTED (5/5)`, but the Carry row is hardcoded constants, not a backtest:

```
Carry    -1.0000   -0.1000   0.0000   1.0000   1.0000  NOT SUPPORTED
```

- `skills/quantitative-backtesting/tests/test_walk_forward_etf_carry_benchmark_aware.py:71-93` — `_factory` raises `NotImplementedError`; `_run()` returns a dict with `oos_sharpe=-1.0`, `total_oos_return=-0.1`, `benchmark_total_return=0.0`, `alpha_pvalue=1.0`, `deflated_sharpe={"p_value":1.0,"n_trials":0}`, and `oos_returns=[]`/`oos_window=None`. Module docstring line 8: "This test is a placeholder that returns a structured NOT SUPPORTED result."
- `skills/quantitative-backtesting/tests/run_benchmark_aware_etf_suite.py:58-99` — `run_class_test` derives the verdict purely from those constants (`oos_sharpe > 0`, `total > benchmark`, p-values), so the stub is reported as a tested, NOT SUPPORTED class; `main` exits 0 and prints `ALL NOT SUPPORTED` (line 175).
- `scripts/run_benchmark_aware_etf_suite.py:201+` is a second, divergent copy (347 diff lines vs the skills copy) with the same outcome: exit 0, `ALL NOT SUPPORTED`, same fabricated Carry row.
- Docs assert the false claim: `FALSIFICATION_CHAIN_COMPLETE.md:250,289`, `FALSIFICATION_CHAIN_COMPLETE_V2.md:289`, `ETF_FALSIFICATION.md:53,107`, `NEXT_DIRECTION_PREREGISTRATION_V3.md:111` all say "5/5" / "ALL NOT SUPPORTED" for ETFs.

Root cause: a missing strategy is encoded as a plausible-looking negative result, and the runner treats "not implemented" as "tested and failed". That is exactly the vacuous pass the repo's methodology rules forbid.

Supporting diagnostic (for a follow-on): the four *implemented* ETF classes have heterogeneous realized OOS windows — CSM 2017-01-04..2024-01-01 (n=1812), TSMOM 2017-12-21..2024-01-01 (n=1561), VRP 2017-06-28..2024-01-01 (n=937), macro 2017-01-04..2024-01-01 (n=1812). Their common intersection is 2017-12-21..2024-01-01 (n=1561), so an ETF common-window parity gate is also warranted (same pattern as futures/crypto). Secondary, not this task.

## What remains unresolved

- **Higher-risk core fix still open from the prior session (`HANDOFF_SESSION_291.md`):** `_window_book_diagnostic` in `skills/quantitative-backtesting/scripts/walk_forward.py` (~line 5023) regenerates the uncapped target book and does not apply `max_impact`, so `capacity_book` under a binding cap is the uncapped-target value and is not comparable across caps. Fix + regression test remain unassigned here; see that file for the full scope, evidence, and acceptance criteria. It is the more invasive change (core execution path) and must keep default/uncapped behavior byte-identical.
- ETF carry: not implemented for the close-only synthetic fixture (no yield/dividend input). Decide explicitly whether to implement it (requires enriching the fixture and its own preregistration) or keep it as a documented, explicitly-not-implemented class. Either way it must not appear as a tested NOT SUPPORTED.
- Two divergent ETF runners (`scripts/run_benchmark_aware_etf_suite.py` vs `skills/quantitative-backtesting/tests/run_benchmark_aware_etf_suite.py`); determine which is canonical or fix both consistently. Do not silently leave one reporting a fabricated pass.
- ETF common-window parity gate not added (secondary follow-up).

## Approaches already failed / avoided (do not repeat unchanged)

- Re-running the intact crypto gate a third time without a new perturbation: marginal value; intact exit 0 already recorded twice.
- Trusting the 6-decimal per-class table as divergence evidence: it rounds to the same value for all classes; the full-precision `FAIL:` line is the signal.
- Keying a perturbation wrapper on the crypto class name: the class key lacks the `crypto_` prefix; key on the module name.
- Treating the ETF stub's negative constants as a real result: they are literals, not computed from data.
- "Fixing" the ETF carry numbers by rerunning: the class has no strategy, so any rerun reproduces the same literals.
- Overwriting an existing `HANDOFF_SESSION_291.md`: it was already used by the prior session (cost-cap bindiness + book-diagnostic defect). Use a fresh number; never clobber an existing handoff without reading it first.

## One precise next task

**Remove the vacuous ETF carry pass: make "not implemented" distinguishable from "tested and NOT SUPPORTED", in both runners, with a regression test.** (Smaller and higher-confidence than the 291 core fix; do it first unless the next agent chooses to continue the 291 chain.)

Scope:
1. `skills/quantitative-backtesting/tests/test_walk_forward_etf_carry_benchmark_aware.py`: replace the hardcoded negative constants with an explicit marker (e.g. `summary["not_implemented"] = True` and metric fields `None`/empty), keeping the `"Carry strategy not implemented in strategy_builder.py"` warning. No fabricated numbers.
2. `skills/quantitative-backtesting/tests/run_benchmark_aware_etf_suite.py`: in `run_class_test`, return a distinct verdict (e.g. `NOT IMPLEMENTED`) when the marker is present; in `main`, print that row distinctly and exit nonzero (it must not print `ALL NOT SUPPORTED`). Handle `None` metrics in the table formatting.
3. `scripts/run_benchmark_aware_etf_suite.py`: apply the same fix consistently, or document why it is stale and remove it from any cited path — but do not leave one copy reporting a fabricated pass. Determine canonicality by grep, not assumption.
4. Add `skills/quantitative-backtesting/tests/test_etf_carry_not_implemented.py` (pytest) asserting: the stub carries the marker and no fabricated metrics; `run_class_test` on that module yields a verdict other than `NOT SUPPORTED`; and a mutation check that reverting to the current hardcoded dict makes the new test fail.
5. Re-scope every doc claim that says ETFs are 5/5 or `ALL NOT SUPPORTED` to "4/5 implemented, carry not implemented" (`FALSIFICATION_CHAIN_COMPLETE.md:250,289`, `FALSIFICATION_CHAIN_COMPLETE_V2.md:289`, `ETF_FALSIFICATION.md:53,107`, `NEXT_DIRECTION_PREREGISTRATION_V3.md:111`, and any others found by grep). Keep the four implemented classes' exact numbers and verdicts unchanged.
6. Re-run both ETF runners and capture exit codes/outputs: expect exit nonzero, Carry row `NOT IMPLEMENTED`, the other four rows numerically identical to the current values (−0.0593/0.1231/0.2161/0.9790/0.4450; −0.3240/−0.0021/0.1299/1.0000/0.7486; 0.0115/0.0685/0.4518/0.9998/0.1725; 0.1384/0.2086/0.2161/1.0000/0.2927).

Acceptance: the stub cannot produce a passing-looking NOT SUPPORTED; both runners exit nonzero and label it NOT IMPLEMENTED; the new pytest passes and its mutation check fails on the old stub; the four implemented classes are unchanged; docs no longer claim 5/5.

Constraints: `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures; no V65; do not weaken any other verdict, threshold, pin, or fixture; do not implement the carry strategy in this task (that needs yield/dividend data and its own preregistration); do not flip `panel_warmup`; no commits unless asked.

Why this task: it removes a demonstrated vacuous pass from a report that currently claims five tested hypotheses — a direct integrity defect in the repo's honest-reporting objective — and is bounded to one stub, two runners, one test, and doc re-scoping.

## Constraints (unchanged)

`QUANT_ALLOW_HELDOUT` stays unset; do not author V65; do not weaken validation, move thresholds/pins/fixtures, or change CLI defaults; real data only for evaluations; falsification tally stays 64/64 NOT SUPPORTED; §8.5 crypto funding-rate limitation remains chronology-locked; no commits unless asked.

(End of file)