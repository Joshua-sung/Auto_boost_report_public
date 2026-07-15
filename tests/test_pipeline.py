from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from boost_public.pipeline import (  # noqa: E402
    DemoPaths,
    build_processed_rows,
    build_report_ready_rows,
    build_report_units,
    date_columns,
    load_contacts,
    load_master,
    read_csv,
    representative_retention,
    retention_summary,
    run_demo,
)


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.raw_path = ROOT / "sample_data" / "raw" / "vendor_rank_sample.csv"
        cls.master_path = ROOT / "sample_data" / "master" / "master_table_sample.csv"
        cls.contacts_path = ROOT / "sample_data" / "config" / "client_contacts_sample.csv"
        cls.raw_rows = read_csv(cls.raw_path)
        cls.dates = date_columns(cls.raw_rows)
        cls.master = load_master(cls.master_path)

    def test_processed_preserves_duplicate_keyword_rows(self) -> None:
        processed = build_processed_rows(self.raw_rows, self.master)
        product_rows = [row for row in processed if row["EDBoost_ID"] == "EDBoost_00001"]
        self.assertEqual(2, len(product_rows))
        self.assertEqual({"tokyo tour", "tokyo package"}, {row["Keyword"] for row in product_rows})
        legacy_rows = [row for row in processed if row["EDBoost_ID"] == "EDBoost_00002"]
        self.assertEqual({"89999999998", "90000000002"}, {row["MID"] for row in legacy_rows})

    def test_report_ready_applies_latest_operational_rules(self) -> None:
        rows = build_report_ready_rows(self.raw_rows, self.master, self.dates)
        by_id = {row["EDBoost_ID"]: row for row in rows}

        self.assertEqual({"EDBoost_00001", "EDBoost_00002", "EDBoost_00004"}, set(by_id))
        self.assertEqual("tokyo tour", by_id["EDBoost_00001"]["Keyword"])
        self.assertEqual("", by_id["EDBoost_00001"]["2026-04-01"])
        self.assertEqual("90000000002", by_id["EDBoost_00002"]["MID"])
        self.assertEqual("9", by_id["EDBoost_00002"]["2026-04-03"])
        self.assertEqual("5", by_id["EDBoost_00002"]["2026-04-05"])
        self.assertEqual("Out", by_id["EDBoost_00002"]["Start_Rank"])

    def test_report_units_support_groups_rounds_and_product_selection(self) -> None:
        rows = build_report_ready_rows(self.raw_rows, self.master, self.dates)
        contacts = load_contacts(self.contacts_path)
        units = build_report_units(rows, contacts)
        keys = {(unit.client_id, unit.report_group, unit.round_number) for unit in units}

        self.assertEqual(
            {("CLIENT_A", "Core", 4), ("CLIENT_A", "Expansion", 2), ("CLIENT_B", "Golf", 6)},
            keys,
        )
        selected = build_report_units(rows, contacts, {"EDBoost_00004"})
        self.assertEqual(1, len(selected))
        self.assertEqual("Expansion", selected[0].report_group)

    def test_retention_rules_match_customer_facing_logic(self) -> None:
        self.assertEqual("1위 유지 3일 / 5위권 유지 9일", retention_summary(3, 9, 15))
        self.assertEqual("10위권 유지 2일", retention_summary(0, 1, 2))
        self.assertEqual("1위 유지 3일", representative_retention(3, 9, 15))

    def test_demo_generates_grouped_outputs_and_matches_sample(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            outputs = run_demo(
                DemoPaths(
                    raw=self.raw_path,
                    master=self.master_path,
                    contacts=self.contacts_path,
                    out_dir=Path(temp_dir),
                )
            )
            self.assertEqual(3, len(outputs["reports"]))
            self.assertEqual(3, len(outputs["insights"]))
            self.assertTrue(all(path.exists() for path in outputs["reports"]))
            sample = read_csv(ROOT / "sample_data" / "processed" / "report_ready_sample.csv")
            generated = read_csv(outputs["report_ready"])
            self.assertEqual(sample, generated)


if __name__ == "__main__":
    unittest.main()
