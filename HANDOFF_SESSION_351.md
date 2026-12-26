# Handoff — session 351: assigned static signed-alpha guards verified; 14dc927/6f170c3 dedupe cycle resolved losslessly; 350 manifest measured

## What changed
- No production/test/threshold/pin/fixture/CLI-default changes.
- Added this handoff note (uncommitted; commit only if explicitly authorized).
- Disclosure: my first write accidentally overwrote the tracked `HANDOFF_SESSION_350.md` (session 350 full-gate handoff). I restored it byte-for-byte from `HEAD` (`19345b2`) and verified `git status` clean; the original is preserved at `/tmp/HANDOFF_SESSION_350_ORIGINAL.md` and in git. This session is 351 because 350 was already used.
- Investigated the `14dc927` → `6f170c3` pair on `test_walk_forward_benchmark_common_window.py`. `14dc927` appended byte-identical duplicate definitions of 3 tests; `6f170c3` removed exactly those duplicates. Current file has the same 27 unique test functions (29 test cases) as the intended baseline; the CPCV/OOS list single-benchmark real-split pins at lines 1047/1177 are intact. No coverage loss.

## What was actually verified
- `pytest skills/quantitative-backtesting/tests/test_benchmark_alpha_criterion_signed_guard.py skills/quantitative-backtesting/tests/test_benchmark_alpha_sign_consistency_guard.py skills/quantitative-backtesting/tests/test_example_benchmark_alpha_sign_guard.py -q -p no:cacheprovider --tb=short` → **43 passed in 2.04s**.
- `pytest skills/quantitative-backtesting/tests/test_sma_crossover_benchmark_aware_real_triple_aapl_msft_googl.py -q` → **3 passed in 14.97s**.
- `pytest skills/quantitative-backtesting/tests/test_walk_forward_benchmark_common_window.py -q` → **29 passed in 6.48s** (includes WF/CPCV/OOS list and single-benchmark real-split pins).
- `pytest skills/quantitative-backtesting/tests/test_examples_compile_guard.py -q` → **44 passed in 0.19s**.
- Consolidated baseline guards (`test_capacity_normalization_all_artifacts_regression.py`, `test_capacity_sensitivity_normalized_regression.py`, `test_normalized_book_tsmom_artifacts_regression.py`, `test_committed_json_artifacts_strict.py`, `test_panel_book_normalization_regression.py`) → **34 passed in 3.29s** (1 documented warning re: symmetric-quantile flat CSMOM signal).
- AST comparison current vs `14dc927`: current-only and old-only test-function sets are empty; duplicates were byte-identical (`test_cpcv_list...` old=3/current=1, `test_oos_list...` old=2/current=1). No pin or test was lost by the commit pair.
- Measured `results/gate_serial_350/FULL_MANIFEST.tsv`: **539 data rows** (410 tagged `349`, 129 tagged `350`); **65 manifest-only rows** (62 no-junit + 3 script-manifest), of which **8 are sentinel rows with `-1` counts** (5 crypto WF files + 3 verify scripts) and `rc=0`; the other 474 rows are junit-backed. No row has a non-zero real failure/error count.
- `git status --short`: clean (after restoring 350); `git diff --check`: clean (exit 0).

## Approaches already tried / failed
- None new this session. Prior blockers remain unchanged: full continuous 2781-test gate not re-run (deterministic ~2h blocker); carry sourcing offline (64/64 NOT SUPPORTED); held-out gated (`QUANT_ALLOW_HELDOUT` unset).
- The `14dc927`/`6f170c3` empty-message commit pair is a lossless duplicate-definition dedupe / control-marker cycle, not project progress; do not re-litigate it.

## What remains unresolved
- No bounded code task available under current constraints (offline/committed fixtures only; no threshold/pin/fixture/CLI-default moves; no weakened validation; commit only if explicitly authorized). Do not fabricate one.
- Full continuous 2781-test gate still not re-run; do not re-run unchanged.
- Carry remains data-blocked offline; 64/64 NOT SUPPORTED and the committed-fixture space unchanged.
- `config.panel_pricing` metadata omission for CSMOM/dual_momentum remains documented-only (option a).
- The 349/350 manifests are a union, not one continuous run; 65 manifest-only rows and 8 sentinel `-1` rows lack attached per-test evidence.

## One precise next task (next agent)
1. Refresh only the evidence gaps in `results/gate_serial_350/FULL_MANIFEST.tsv`: re-run the **8 sentinel rows** (5 crypto WF files + 3 `verify_*_common_window_benchmark_parity.py` scripts) and attach junit/exit evidence; optionally attach junit to the remaining 57 manifest-only rows. Emit one authoritative 539-row manifest with real counts. **Do not re-run the 474 junit-backed rows unchanged.**
2. If network/data access arrives: acquire real carry/ETF provenance and author a V66+ pre-registration with explicit falsification criteria before any code change.
3. Do not fabricate a bounded code task; do not re-run the full continuous gate unchanged; do not re-open carry sourcing offline, closed falsifications (64/64), V65/V66, held-out, or regenerate committed artifacts; do not flip `panel_warmup`, move thresholds/pins/fixtures/CLI defaults, or weaken validation.

## Verification commands
```
python3 -m pytest skills/quantitative-backtesting/tests/test_benchmark_alpha_criterion_signed_guard.py skills/quantitative-backtesting/tests/test_benchmark_alpha_sign_consistency_guard.py skills/quantitative-backtesting/tests/test_example_benchmark_alpha_sign_guard.py -q -p no:cacheprovider --tb=short  # expect 43 passed
python3 -m pytest skills/quantitative-backtesting/tests/test_sma_crossover_benchmark_aware_real_triple_aapl_msft_googl.py -q -p no:cacheprovider --tb=short  # expect 3 passed
python3 -m pytest skills/quantitative-backtesting/tests/test_walk_forward_benchmark_common_window.py -q -p no:cacheprovider --tb=short  # expect 29 passed
python3 -m pytest skills/quantitative-backtesting/tests/test_examples_compile_guard.py -q -p no:cacheprovider --tb=short  # expect 44 passed
python3 -m pytest skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py skills/quantitative-backtesting/tests/test_committed_json_artifacts_strict.py skills/quantitative-backtesting/tests/test_panel_book_normalization_regression.py -q -p no:cacheprovider --tb=short  # expect 34 passed
python3 - <<'PY'
import csv
rows=list(csv.DictReader(open('results/gate_serial_350/FULL_MANIFEST.tsv'), delimiter='\t'))
print('rows', len(rows))
print('manifest-only', sum(1 for r in rows if r.get('evidence')!='junit'))
print('sentinel -1', sum(1 for r in rows if r.get('tests')=='-1'))
PY
git status --short
git diff --check
```
