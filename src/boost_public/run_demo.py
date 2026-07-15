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
    parser.add_argument("--raw", type=Path, default=root / "sample_data" / "raw" / "vendor_rank_sample.csv")
    parser.add_argument("--master", type=Path, default=root / "sample_data" / "master" / "master_table_sample.csv")
    parser.add_argument("--contacts", type=Path, default=root / "sample_data" / "config" / "client_contacts_sample.csv")
    parser.add_argument("--out-dir", type=Path, default=root / "sample_data" / "generated")
    parser.add_argument(
        "--select-product",
        action="append",
        default=[],
        metavar="EDBOOST_ID",
        help="Generate reports only for the selected product. Repeat for multiple products.",
    )
    args = parser.parse_args()

    selected_ids = set(args.select_product) if args.select_product else None
    outputs = run_demo(
        DemoPaths(raw=args.raw, master=args.master, contacts=args.contacts, out_dir=args.out_dir),
        selected_product_ids=selected_ids,
    )
    print("Demo pipeline completed.")
    print(f"- processed: {outputs['processed']}")
    print(f"- report_ready: {outputs['report_ready']}")
    for path in outputs["reports"]:
        print(f"- report: {path}")
    for path in outputs["insights"]:
        print(f"- insight: {path}")
    print("- available products:")
    for product_id, product_name in outputs["available_products"]:
        marker = "selected" if selected_ids is None or product_id in selected_ids else "skipped"
        print(f"  - {product_id}: {product_name} ({marker})")


if __name__ == "__main__":
    main()
