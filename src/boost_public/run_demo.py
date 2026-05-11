from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from boost_public.pipeline import DemoPaths, run_demo


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def main() -> None:
    root = repo_root()
    parser = argparse.ArgumentParser(description="Run the anonymized public report automation demo.")
    parser.add_argument("--raw", type=Path, default=root / "sample_data" / "raw" / "storeart_rank_sample.csv")
    parser.add_argument("--master", type=Path, default=root / "sample_data" / "master" / "master_table_sample.csv")
    parser.add_argument("--contacts", type=Path, default=root / "sample_data" / "config" / "client_contacts_sample.csv")
    parser.add_argument("--out-dir", type=Path, default=root / "sample_data" / "generated")
    args = parser.parse_args()

    outputs = run_demo(DemoPaths(raw=args.raw, master=args.master, contacts=args.contacts, out_dir=args.out_dir))
    print("Demo pipeline completed.")
    print(f"- processed: {outputs['processed']}")
    print(f"- report_ready: {outputs['report_ready']}")
    for path in outputs["reports"]:
        print(f"- report: {path}")
    for path in outputs["insights"]:
        print(f"- insight: {path}")


if __name__ == "__main__":
    main()

