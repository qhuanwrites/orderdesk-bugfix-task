#!/usr/bin/env python3
"""Copy ../workspace to a fresh directory and overlay the reference solution files."""
import argparse
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CODE_SUFFIXES = {".java", ".vue", ".js", ".json", ".yml", ".xml"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT.parent / "solution_workspace"))
    args = ap.parse_args()
    out = Path(args.out).resolve()
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(ROOT / "workspace", out, ignore=shutil.ignore_patterns("target", "node_modules", "dist"))
    n = 0
    for p in (ROOT / "solution").rglob("*"):
        if p.is_file() and p.suffix in CODE_SUFFIXES:
            rel = p.relative_to(ROOT / "solution")
            if rel.parts[0] in ("backend", "frontend"):
                dst = out / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, dst)
                n += 1
    print(f"overlaid {n} files -> {out}")


if __name__ == "__main__":
    main()
