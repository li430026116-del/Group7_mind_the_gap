"""Execute the authorized Part03 baseline stages without replacing archived results."""

import argparse, subprocess, sys
from pathlib import Path

p = Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument("--project-root", type=Path, default=p.parent)
ap.add_argument("--output-root", type=Path, default=p / "results")
args = ap.parse_args()
if args.output_root.exists() and any(args.output_root.iterdir()):
    raise SystemExit(
        "Choose a new empty --output-root; existing experiments are preserved."
    )
for stage in [
    "input",
    "clustering",
    "association",
    "network",
    "classification",
    "outliers",
]:
    subprocess.run(
        [
            sys.executable,
            str(p / "run_part03.py"),
            "--stage",
            stage,
            "--project-root",
            str(args.project_root),
            "--output-root",
            str(args.output_root),
        ],
        check=True,
    )
subprocess.run(
    [
        sys.executable,
        str(p / "audit_part03.py"),
        "--project-root",
        str(args.project_root),
        "--output-root",
        str(args.output_root),
    ],
    check=True,
)
