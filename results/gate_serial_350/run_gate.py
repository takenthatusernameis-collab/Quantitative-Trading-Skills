#!/usr/bin/env python3
"""Resilient serial quant gate runner (session 350).

Reads an ordered list of test files, runs each with the project venv,
records authoritative counts parsed from junit XML, and stops on a wall
budget while writing a durable manifest + RESUME pointer.

No repo source is modified. Evidence goes to --out.
"""
import argparse
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path("/home/runner/work/Quantitative-Trading-Skills/Quantitative-Trading-Skills")
VENV_PY = "/tmp/quant_venv/bin/python"
PYTEST = [VENV_PY, "-m", "pytest"]


def is_script_style(path: Path) -> bool:
    import ast

    try:
        tree = ast.parse(path.read_text(errors="replace"))
    except Exception:
        return False
    has_test = any(
        isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        and n.name.startswith("test_")
        for n in tree.body
    )
    has_main = any(
        isinstance(n, ast.If)
        and isinstance(n.test, ast.Compare)
        and getattr(n.test.left, "id", None) == "__name__"
        for n in tree.body
    )
    return (not has_test) and has_main


def per_file_timeout(name: str) -> int:
    # 660s floor for every file: slow real-data/example-coverage tests have
    # observed runtimes up to ~572s, and a 300s default kills them (and
    # crashed the runner on the resulting bytes/str concat). The outer
    # subprocess gets +60s headroom.
    return 660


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
    ap.add_argument("--missing", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--budget", type=int, default=900)
    ap.add_argument("--limit", type=int, default=0)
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

    files = [l.strip() for l in Path(args.missing).read_text().splitlines() if l.strip()]
    if args.start_at:
        files = files[files.index(args.start_at):]
    if args.limit:
        files = files[: args.limit]

    done = set()
    if manifest.exists() and manifest.stat().st_size > 0:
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
        for name in files:
            if name not in done_names:
                nxt = name
                break
        (out / "RESUME.txt").write_text(nxt + "\n" if nxt else "COMPLETE\n")

    start = time.time()
    budget = args.budget
    idx = 0
    for name in files:
        elapsed = time.time() - start
        if elapsed >= budget:
            print(f"BUDGET_EXHAUSTED after {idx} files ({elapsed:.0f}s)", flush=True)
            break
        path = REPO / "skills/quantitative-backtesting/tests" / name
        if not path.exists():
            print(f"MISSING_FILE {name}", flush=True)
            continue
        script = is_script_style(path)
        mode = "script" if script else "pytest"
        junit = out / "junit" / (name + ".py.xml")
        if junit.exists():
            junit.unlink()
        timeout = per_file_timeout(name)
        cmd = (
            [VENV_PY, str(path)]
            if script
            else PYTEST + [str(path), "-q", "-p", "no:cacheprovider", "--junitxml", str(junit)]
        )
        t0 = time.time()
        try:
            proc = subprocess.run(
                cmd, cwd=REPO, capture_output=True, text=True, timeout=timeout + 60
            )
            rc = proc.returncode
            tail = (proc.stdout or "") + (proc.stderr or "")
        except subprocess.TimeoutExpired as e:
            rc = 124
            out = e.stdout or b""
            err = e.stderr or b""
            if isinstance(out, str):
                out = out.encode(errors="replace")
            if isinstance(err, str):
                err = err.encode(errors="replace")
            tail = (out + err).decode(errors="replace")
        secs = time.time() - t0
        (out / "logs" / (name + ".log")).write_text(tail[-20000:])
        counts = parse_junit(junit) if not script and junit.exists() else None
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
        flag = "" if rc == 0 else "  <-- NONZERO"
        print(
            f"[{idx+1}/{len(files)}] {name} mode={mode} rc={rc} "
            f"t={tests} f={failed} e={errors} s={skipped} {secs:.1f}s{flag}",
            flush=True,
        )
        idx += 1
        write_resume()
        if rc != 0:
            print(tail[-3000:], flush=True)

    write_resume()
    print(f"DONE processed={idx} next={ (out / 'RESUME.txt').read_text().strip() }", flush=True)


if __name__ == "__main__":
    main()