# Consolidated gate evidence — session 448 (2026-12-30)

## What this is

`results/gate_serial_448/manifest.tsv` is a consolidated evidence manifest. It adds a fresh row for the session-448 guard test `test_walk_forward_cap_sweep_help_contract.py`, which was noted in `HANDOFF_SESSION_448.md` as absent from the `results/gate_serial_384|443|445` manifests.

No source, test, fixture, metric, threshold, grid, pin, or CLI default changed. The test was added by session 448 (committed as `05b0775`); this manifest only records its green status.

## Verification

Independently re-run in this session (not taken on prior-session report) using `/tmp/quant_venv/bin/python` (Python 3.14.4, numpy 2.5.4, pandas 3.1.1, scipy 1.18.1, pytest 9.2.0):

```
/tmp/quant_venv/bin/python -m pytest \
  tests/test_walk_forward_cap_sweep_help_contract.py \
  -q -p no:cacheprovider --tb=short
# 10 passed in 0.84s
```

Parsed JUnit: tests=10, failures=0, errors=0, skipped=0, time=0.841s, rc=0.

```
384: rows=568 unique=568 rc={0} ... (historical, unchanged)
448: rows=1  unique=1  rc={0} modes={pytest:1}
     pytest totals: tests=10 failed=0 errors=0 skipped=0
     manifest/JUnit inconsistencies=0
```

## Standing constraints (unchanged)

- Real-market carry data absent offline (`real_carry_paths: []`); carry tests DATA-BLOCKED.
- Held-out 2024-12-31..2025-12-31 gated (`QUANT_ALLOW_HELDOUT` unset).
- `resolution_floor` bisect not runnable in shallow clone.
- Falsification chain 64/64 NOT SUPPORTED; 2026 OOS SMA NOT SUPPORTED (DAR 0.2597 < 0.5).
- V65/V66 not authorized.

No bounded research task is available until one of these constraints lifts. This manifest only records the session-448 guard test's green status in the ledger.
