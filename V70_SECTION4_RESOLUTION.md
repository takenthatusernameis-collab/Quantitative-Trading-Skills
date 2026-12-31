# V70 §4 resolution — V69 reproduction cell order (evidence from frozen results)

Status: **RESOLVED for a V69 reproduction.** The frozen V69 results use the ascending
cell order. A deliberate 500-first study would be a separate new design requiring a new
pre-registration and authorization; it is not a V69 correction.

## Evidence

`skills/quantitative-backtesting/results/v69_dsr_expected_max_diagnostic.json`
(sha256 `6dd50e3be5ec743c852f82fe13bc05c40a9ed4e5fa6bb91bd21b2494820e0ac4`, the hash pinned in
`V69_COMPLETION_RECORD.md` and `NEXT_DIRECTION_PREREGISTRATION_V70.md`):

1. `design.cell_order` is literally `"T outer ascending (250, 500, 1000, 2500), N inner ascending (5, 20, 100, 1000)"`.
2. The 16 `cells` entries, in committed order, are:

   ```
   (0, 250, 5, 2000)    (4, 500, 5, 2000)    (8, 1000, 5, 2000)    (12, 2500, 5, 2000)
   (1, 250, 20, 2000)   (5, 500, 20, 2000)   (9, 1000, 20, 2000)   (13, 2500, 20, 2000)
   (2, 250, 100, 2000)  (6, 500, 100, 2000)  (10, 1000, 100, 2000) (14, 2500, 100, 2000)
   (3, 250, 1000, 500)  (7, 500, 1000, 500)  (11, 1000, 1000, 500) (15, 2500, 1000, 500)
   ```

   i.e. cell 0 is `(T=250, N=5)`, not `(500, 5)`.
3. The runner derives each replication's RNG from
   `numpy.random.SeedSequence([MASTER_SEED, cell_index, rep])` where `cell_index` is the
   position in that committed order (`scripts/v69_dsr_expected_max_diagnostic.py:207`). Any
   reordering reassigns seeds to `(T, N)` and changes every realized draw.
4. `V69_COMPLETION_RECORD.md` independently states that V69 executed ascending and that the
   500-first table in the V69 pre-registration was a text slip.

Conclusion: the committed V69 measurement was produced in ascending order. A V69 reproduction
must therefore use ascending order with master seed `20261228`, `M` as pinned, and the same
variants/alpha/null. The session 441 phrase "locked 500-first cell order" is superseded by the
frozen results and this note.

## What is still a design choice

Using 500-first deliberately for a **new** study is not a correction of V69 and is not authorized
by this note. It would require a new pre-registration, explicit authorization, and a new result
set with its own seeds; it must not be substituted into the V69 reproduction or presented as a
V69 result.

## Re-verification

```
sha256sum skills/quantitative-backtesting/results/v69_dsr_expected_max_diagnostic.json
# expect 6dd50e3be5ec743c852f82fe13bc05c40a9ed4e5fa6bb91bd21b2494820e0ac4

/tmp/quant_venv/bin/python - <<'PY'
import json
r = json.load(open('skills/quantitative-backtesting/results/v69_dsr_expected_max_diagnostic.json'))
print([(c['cell_index'], c['t_observations'], c['n_trials'], c['m_replications']) for c in r['cells']][:4)
print(r['design']['cell_order'])
PY
```

No frozen V69 file, runner, results JSON, guard, or pre-registration was edited by this note.