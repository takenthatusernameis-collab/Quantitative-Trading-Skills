# Handoff — resolution_floor code triage prerequisites (2026-12-27)

## What was attempted

Task: confirm prerequisites for resolution_floor code triage before working it.

1. `git fetch origin 6415fba1 42e7ebda 40c48c2b` → fatal: couldn't find remote ref 6415fba1. All three SHAs remain "Not a valid object name" locally. Oct-era commits are NOT available.
2. E_mid environment: no numpy/pandas installed anywhere on host (`ModuleNotFoundError`); no in-repo Dockerfile for E_mid; only Python 3.14.4. Docker 29.4.2 is available but no pinned image and no way to build E_mid (py3.12.3/np2.5.5/pd3.1.2) from committed files.

## Outcome

Blocked. The bisect predicate (base-good 6415fba1, base-bad 40c48c2b, locked Oct WF command) cannot run: neither the base commits nor the required Python/numpy/pandas environment exist. No code changes made; no artifacts touched; `git status` clean.

## What remains unresolved

- resolution_floor code triage remains blocked pending (a) availability of commits 6415fba1/42e7ebda/40c48c2b and (b) an E_mid environment with py3.12.3/np2.5.5/pd3.1.2.
- Carry still data-blocked (confirmed 0 real carry fields).
- §8.5 crypto funding-rate limitation and held-out `test_heldout_evaluation_top2_families.py` chronology-locked.
- Full 2781-test gate deferred.

## Next precise task

Do not retry fetch-by-SHA blindly. Instead, first verify whether the commits exist under any remote ref or in `workflow_backups/`/`results/resolution_floor*` artifacts; if a mirror or bundle is available, restore from it. Separately, determine whether E_mid can be provisioned (e.g. via pyenv/conda/micromamba or a public pinned image) without modifying repo files. Only proceed to bisect once both prerequisites are concretely confirmed; otherwise leave resolution_floor triage blocked and pick another bounded, offline-verifiable task (e.g. a cheap guard or documentation of an already-verified invariant). No commits unless authorized.
