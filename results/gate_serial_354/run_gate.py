#!/usr/bin/env python3
"""Clean single-harness serial quant gate runner (session 354).

Runs a durable, resumable per-file manifest for the 536-file
skills/quantitative-backtesting/tests/test_*.py scope. No repo source is
modified; evidence goes to --out.

Usage:
  python3 run_gate.py --out results/gate_serial_354 --budget 840 [--limit N]

Behavior:
  - Skips files already present in manifest.tsv.
  - Runs pytest with JUnit XML for pytest-collectable files; if pytest returns
    rc=5 ("no tests collected"), re-runs the file with python3 (script-style).
  - Per-file bound: max(660, prior_junit_time + 60) when a prior timing is
    available, else 660; the outer subprocess gets +60s headroom.
  - Stops when the remaining wall budget is smaller than the next file's bound
    (so slow files are never killed at the boundary) or when rc != 0 (stops
    and prints the tail; inspect before changing anything).
  - Writes manifest.tsv, RESUME.txt, logs/, and junit/ incrementally.
"""
import argparse
import ast
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path("/home/runner/work/Quantitative-Trading-Skills/Quantitative-Trading-Skills")
TESTS = REPO / "skills/quantitative-backtesting/tests"
VENV_PY = "/tmp/quant_venv/bin/python"
PYTEST = [VENV_PY, "-m", "pytest"]
DEFAULT_BOUND = 660
HEADROOM = 60


def has_pytest_tests(path: Path) -> bool:
    """True if pytest can plausibly collect the file (top-level test functions
    or unittest/test classes). Used only as a fast path; rc=5 is authoritative."""
    try:
        tree = ast.parse(path.read_text(errors="replace"))
    except Exception:
        return False
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
            return True
        if isinstance(node, ast.ClassDef) and "Test" in node.name:
            return True
    return False


def build_prior_timings(out: Path) -> dict:
    """Map filename -> prior runtime from JUnit XMLs and persisted manifests."""
    timings = {}
    dirs = [out / "junit"]
    dirs.extend(sorted((REPO / "results").glob("gate_serial_*/junit")))
    for junit_dir in dirs:
        if not junit_dir.exists():
            continue
        for p in junit_dir.glob("*.py.xml"):
            try:
                root = ET.parse(p).getroot()
            except Exception:
                continue
            suites = [root] if root.tag == "testsuite" else root.findall(".//testsuite")
            name = p.name[: -len(".py.xml")]
            timings[name] = max(timings.get(name, 0.0), sum(float(s.get("time", 0)) for s in suites))
    for manifest in sorted((REPO / "results").glob("gate_serial_*/manifest.tsv")):
        try:
            lines = manifest.read_text().splitlines()
        except OSError:
            continue
        for line in lines[1:]:
            parts = line.split("\t")
            if len(parts) < 8:
                continue
            try:
                secs = float(parts[7])
            except ValueError:
                continue
            timings[parts[0]] = max(timings.get(parts[0], 0.0), secs)
    return timings


def parse_junit(path: Path):
    try:
        root = ET.parse(path).getroot()
    except Exception:
        return None
    suites = [root] if root.tag == "testsuite" else root.findall(".//testsuite")
    tests = failures = errors = skipped = 0
    for s in suites:
        tests += int(s.get("tests", 0))
        failures += int(s.get("failures", 0))
        errors += int(s.get("errors", 0))
        skipped += int(s.get("skipped", 0))
    return tests, failures, errors, skipped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--budget", type=int, default=840)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--fast-first", action="store_true")
    ap.add_argument("--start-at", default="")
    args = ap.parse_args()

    out = Path(args.out)
    (out / "junit").mkdir(parents=True, exist_ok=True)
    (out / "logs").mkdir(parents=True, exist_ok=True)
    manifest = out / "manifest.tsv"
    if not manifest.exists():
        manifest.write_text(
            "file\tmode\trc\ttests\tfailed\terrors\tskipped\tfile_seconds\tjunit\n"
        )

    all_files = [l.strip() for l in (out / "files.txt").read_text().splitlines() if l.strip()]
    files = all_files
    if args.start_at:
        files = files[files.index(args.start_at):]
    if args.limit:
        files = files[: args.limit]

    timings = build_prior_timings(out)
    if args.fast_first:
        files = sorted(files, key=lambda n: (timings.get(n, DEFAULT_BOUND), n))

    done = set()
    if manifest.stat().st_size > 0:
        for line in manifest.read_text().splitlines()[1:]:
            if line.strip():
                done.add(line.split("\t")[0])
    files = [f for f in files if f not in done]

    def write_resume():
        done_names = {
            l.split("\t")[0]
            for l in manifest.read_text().splitlines()[1:]
            if l.strip()
        }
        nxt = ""
        for name in all_files:
            if name not in done_names:
                nxt = name
                break
        (out / "RESUME.txt").write_text(nxt + "\n" if nxt else "COMPLETE\n")

    start = time.time()
    budget = args.budget
    idx = 0
    for name in files:
        elapsed = time.time() - start
        remaining = budget - elapsed
        if name in timings:
            needed = max(1, int(timings[name]))
        else:
            needed = DEFAULT_BOUND
        if remaining < needed:
            print(
                f"BUDGET_EXHAUSTED after {idx} files ({elapsed:.0f}s); "
                f"next={name} needs~{needed}s, remaining={remaining:.0f}s",
                flush=True,
            )
            break
        bound = needed
        path = TESTS / name
        if not path.exists():
            print(f"MISSING_FILE {name}", flush=True)
            continue
        junit = out / "junit" / (name + ".py.xml")
        if junit.exists():
            junit.unlink()
        script = not has_pytest_tests(path)
        mode = "script" if script else "pytest"
        if script:
            cmd = [VENV_PY, str(path)]
        else:
            cmd = PYTEST + [str(path), "-q", "-p", "no:cacheprovider", "--junitxml", str(junit)]
        t0 = time.time()
        try:
            proc = subprocess.run(
                cmd, cwd=REPO, capture_output=True, text=True, timeout=bound + HEADROOM
            )
            rc = proc.returncode
            tail = (proc.stdout or "") + (proc.stderr or "")
        except subprocess.TimeoutExpired as e:
            rc = 124
            tail = ((e.stdout or b"") if isinstance(e.stdout, bytes) else (e.stdout or "")) + (
                (e.stderr or b"") if isinstance(e.stderr, bytes) else (e.stderr or "")
            )
            if isinstance(tail, bytes):
                tail = tail.decode(errors="replace")
        secs = time.time() - t0
        # rc=5 on a pytest-style file means it is actually script-style: retry.
        if rc == 5 and mode == "pytest":
            mode = "script"
            cmd = [VENV_PY, str(path)]
            t0 = time.time()
            try:
                proc = subprocess.run(
                    cmd, cwd=REPO, capture_output=True, text=True, timeout=bound + HEADROOM
                )
                rc = proc.returncode
                tail = (proc.stdout or "") + (proc.stderr or "")
            except subprocess.TimeoutExpired as e:
                rc = 124
                tail = ((e.stdout or b"") if isinstance(e.stdout, bytes) else (e.stdout or "")) + (
                    (e.stderr or b"") if isinstance(e.stderr, bytes) else (e.stderr or "")
                )
                if isinstance(tail, bytes):
                    tail = tail.decode(errors="replace")
            secs = time.time() - t0
        (out / "logs" / (name + ".log")).write_text(tail[-40000:])
        counts = parse_junit(junit) if mode == "pytest" and junit.exists() else None
        if counts is None:
            tests = failed = errors = skipped = -1
        else:
            tests, failed, errors, skipped = counts
        junit_rel = str(junit.relative_to(out)) if junit.exists() else ""
        row = [
            name,
            mode,
            str(rc),
            str(tests),
            str(failed),
            str(errors),
            str(skipped),
            f"{secs:.2f}",
            junit_rel,
        ]
        with manifest.open("a") as fh:
            fh.write("\t".join(row) + "\n")
        idx += 1
        write_resume()
        flag = "" if rc == 0 else "  <-- NONZERO"
        print(
            f"[{idx}/{len(files)}] {name} mode={mode} rc={rc} "
            f"t={tests} f={failed} e={errors} s={skipped} {secs:.1f}s{flag}",
            flush=True,
        )
        if rc != 0:
            print(tail[-4000:], flush=True)
            print("STOPPING_ON_FAILURE", flush=True)
            break

    write_resume()
    print(
        f"DONE processed={idx} next={(out / 'RESUME.txt').read_text().strip()}",
        flush=True,
    )


if __name__ == "__main__":
    main()