# Handoff — fix duplicated real-market test block (falsifiable hypothesis suite)

## What changed
- `skills/quantitative-backtesting/tests/test_falsifiable_hypothesis_example.py`:
  `test_falsifiable_machinery_on_aapl_real_market_data_alt_benchmark` was documented
  as "AAPL primary, GOOGL benchmark" but its body contained a **duplicated
  GOOGL-primary / MSFT-benchmark block** appended after the real AAPL/GOOGL
  assertions (a copy-paste defect). The effective assertions therefore ran against
  the wrong pair, the docstring was misleading, and an expensive walk-forward ran
  twice inside one test.
- Fix (smallest reversible change): inserted a `def` + docstring to split the
  duplicated block into its own test,
  `test_falsifiable_machinery_on_googl_real_market_data_msft_benchmark`, and
  registered it in `TEST_REGISTRY`. No test logic/assertions were altered; GOOGL/MSFT
  real-market coverage is preserved (previously it existed only via the accidental
  duplicate).
- Diff: +4 lines (one `def` line, one docstring line, one blank, one registry entry).

## What was actually verified
- `python3 -c "ast.parse(...)"` → syntax OK.
- `pytest` on the two affected tests → 2 passed in 9.69s.
- Full file via its own registry runner
  (`python3 tests/test_falsifiable_hypothesis_example.py`) → **39/39 passed
  (0 skipped)**; was 38 before (the extracted test adds exactly one). The
  network-dependent `test_falsifiable_machinery_on_live_fetched_real_market_data`
  PASSED this session (not skipped), i.e. the live Yahoo fetch path worked.
- `git status --short` shows only the one intended file modified.

## Environment notes (verified this session)
- `pytest 9.2.0` IS available now (`python3 -m pytest`); `pytest-timeout` is NOT
  installed, so `pytest.ini`'s `timeout`/`timeout_method` emit "Unknown config
  option" warnings (harmless).
- `matplotlib` is still absent (reporting-figure tests that import it will fail —
  environment only).
- The full file takes ~4.5 min; the bash tool default timeout is 120s, so pass a
  larger tool `timeout` (e.g. 960000 ms) when running it.

## What remains unresolved
- Independent real-market OOS coverage is now broad (AAPL/GOOGL/MSFT pairs + cost
  sweeps + live fetch). Further pairs add little marginal value.
- `results/` stale omega regeneration remains blocked offline (needs never-committed
  2515-row AAPL.csv + matplotlib). Do NOT retry offline.
- `panel_warmup` default stays `False` (mixed Sharpe impact across panel families;
  see HANDOFF_SESSION_CURRENT.md). Do not flip without a full repin plan.

## Approaches already failed / cautions (do not repeat)
- Do NOT flip `panel_warmup=True` by default (breaks pinned panel numbers).
- Do NOT recover the 2515-row data from git or regenerate `results/` offline.
- `background_process` runs in a separate FS namespace where the repo is NOT
  visible — run tests foreground with `python3 <file>`.
- When running the falsifiable suite, always use a large tool timeout; the file is
  inherently slow (each `run_hypothesis_test` re-runs walk-forward).

## One precise next task for the next agent
- Guard against recurrence of the copy-paste defect class: add a lightweight
  structural test (in this same file or a small sibling) asserting that every
  `test_falsifiable_machinery_on_*_real_market_data*` function's source contains
  exactly ONE `run_hypothesis_test(` call and that its docstring names the same
  (primary, benchmark) pair the body copies. This is a cheap deterministic
  invariant that would have caught the duplicated block. Evidence: the defect was a
  single function whose body called `run_hypothesis_test` twice with two different
  copied pairs. Relevant file:
  `skills/quantitative-backtesting/tests/test_falsifiable_hypothesis_example.py`.
  Do not commit unless explicitly asked.

(End of file)