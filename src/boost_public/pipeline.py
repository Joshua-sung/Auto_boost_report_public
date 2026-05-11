"""Executable public demo of the report automation pipeline.

This module intentionally uses only anonymized sample data and the Python
standard library. It keeps the core ideas from the production workflow:

- match external vendor rows to an internal stable product id
- preserve duplicate keyword rows in the review file
- choose the master keyword for the final report-ready file
- compute ranking summary metrics
- generate simple per-store HTML reports and insight drafts
"""

from __future__ import annotations

import csv
import html
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@dataclass(frozen=True)
class DemoPaths:
    raw: Path
    master: Path
    contacts: Path
    out_dir: Path


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: Iterable[dict[str, object]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({name: row.get(name, "") for name in fieldnames})


def date_columns(rows: list[dict[str, str]]) -> list[str]:
    if not rows:
        return []
    return [col for col in rows[0].keys() if DATE_RE.match(col)]


def normalize_mid(value: str | None) -> str:
    return re.sub(r"\D", "", value or "")


def parse_rank(value: str | None) -> int | None:
    if value is None:
        return None
    text = str(value).strip().replace(",", "")
    if not text:
        return None
    try:
        rank = int(float(text))
    except ValueError:
        return None
    if rank <= 0 or rank >= 1001:
        return None
    return rank


def load_master(master_path: Path) -> dict[str, dict[str, str]]:
    master_rows = read_csv(master_path)
    mid_index: dict[str, dict[str, str]] = {}
    for row in master_rows:
        current_mid = normalize_mid(row.get("Current_MID"))
        if current_mid:
            mid_index[current_mid] = row
        for past_mid in re.split(r"[;,]", row.get("Past_MIDs", "")):
            past_mid = normalize_mid(past_mid)
            if past_mid:
                mid_index[past_mid] = row
    return mid_index


def keyword_match_score(row_keyword: str, master_keyword: str) -> int:
    row_key = (row_keyword or "").strip().lower()
    master_key = (master_keyword or "").strip().lower()
    if not row_key or not master_key:
        return 0
    if row_key == master_key:
        return 100
    if row_key in master_key or master_key in row_key:
        return 70
    return 0


def choose_main_keyword_row(rows: list[dict[str, str]], master_row: dict[str, str] | None) -> dict[str, str]:
    if not master_row:
        return rows[0]
    master_keyword = master_row.get("Keyword", "")
    return max(rows, key=lambda row: keyword_match_score(row.get("Keyword", ""), master_keyword))


def ranks_for(row: dict[str, str], dates: list[str]) -> list[int | None]:
    return [parse_rank(row.get(date)) for date in dates]


def summarize_rank(row: dict[str, str], dates: list[str]) -> dict[str, object]:
    ranks = ranks_for(row, dates)
    valid = [rank for rank in ranks if rank is not None]
    start_rank = next((rank for rank in ranks if rank is not None), None)
    current_rank = next((rank for rank in reversed(ranks) if rank is not None), None)
    best_rank = min(valid) if valid else None
    top_1_days = sum(1 for rank in ranks if rank == 1)
    top_5_days = sum(1 for rank in ranks if rank is not None and rank <= 5)
    top_10_days = sum(1 for rank in ranks if rank is not None and rank <= 10)
    return {
        "Start_Rank": start_rank or "Out",
        "Best_Rank": best_rank or "Out",
        "Current_Rank": current_rank or "Out",
        "Top_1_Days": top_1_days,
        "Top_5_Days": top_5_days,
        "Top_10_Days": top_10_days,
        "Retention_Label": representative_retention(top_1_days, top_5_days, top_10_days),
    }


def representative_retention(top_1_days: int, top_5_days: int, top_10_days: int) -> str:
    """Pick the customer-facing retention metric.

    The production workflow uses the same principle: show the highest meaningful
    achievement first, then fall back to any top-10 exposure if no threshold is met.
    """

    if top_1_days >= 2:
        return f"1위 유지 {top_1_days}일"
    if top_5_days >= 3:
        return f"5위권 유지 {top_5_days}일"
    if top_10_days >= 10:
        return f"10위권 유지 {top_10_days}일"
    if top_10_days > 0:
        return f"10위권 유지 {top_10_days}일"
    return ""


def sort_key(row: dict[str, object]) -> tuple[str, int, str]:
    store = str(row.get("Store", ""))
    edboost_id = str(row.get("EDBoost_ID", ""))
    match = re.search(r"(\d+)", edboost_id)
    edboost_num = int(match.group(1)) if match else 999999
    keyword = str(row.get("Keyword", ""))
    return store, edboost_num, keyword


def build_processed_rows(raw_rows: list[dict[str, str]], master_index: dict[str, dict[str, str]]) -> list[dict[str, object]]:
    processed = []
    for row in raw_rows:
        mid = normalize_mid(row.get("MID"))
        master_row = master_index.get(mid, {})
        enriched = dict(row)
        enriched["MID"] = mid
        enriched["EDBoost_ID"] = master_row.get("EDBoost_ID", "UNMATCHED")
        enriched["Status"] = master_row.get("Status", "Unknown")
        enriched["Master_Keyword"] = master_row.get("Keyword", "")
        processed.append(enriched)
    return sorted(processed, key=sort_key)


def build_report_ready_rows(
    raw_rows: list[dict[str, str]],
    master_index: dict[str, dict[str, str]],
    dates: list[str],
) -> list[dict[str, object]]:
    by_mid: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in raw_rows:
        by_mid[normalize_mid(row.get("MID"))].append(row)

    report_rows = []
    for mid, rows in by_mid.items():
        master_row = master_index.get(mid)
        selected = choose_main_keyword_row(rows, master_row)
        if master_row and master_row.get("Status", "").lower() != "active":
            continue

        summary = summarize_rank(selected, dates)
        report_row: dict[str, object] = {
            "EDBoost_ID": master_row.get("EDBoost_ID", "UNMATCHED") if master_row else "UNMATCHED",
            "Store": selected.get("Store", ""),
            "Keyword": selected.get("Keyword", ""),
            "MID": mid,
            "ProductName": selected.get("ProductName", ""),
            "Status": master_row.get("Status", "Unknown") if master_row else "Unknown",
        }
        report_row.update(summary)
        report_rows.append(report_row)

    return sorted(report_rows, key=sort_key)


def create_html_reports(report_rows: list[dict[str, object]], reports_dir: Path) -> list[Path]:
    reports_dir.mkdir(parents=True, exist_ok=True)
    by_store: dict[str, list[dict[str, object]]] = defaultdict(list)
    for row in report_rows:
        by_store[str(row.get("Store", "Unknown"))].append(row)

    output_paths = []
    for store, rows in by_store.items():
        cards = "\n".join(render_product_card(row) for row in rows)
        html_doc = f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <title>{html.escape(store)} Ranking Report</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 40px; color: #202124; }}
    .hero {{ padding: 28px; background: linear-gradient(135deg, #eaf5ff, #fff7e8); border-radius: 20px; }}
    .card {{ margin-top: 20px; padding: 20px; border: 1px solid #ddd; border-radius: 16px; }}
    .metric {{ display: inline-block; margin-right: 12px; padding: 8px 12px; background: #f1f3f4; border-radius: 999px; }}
    .keyword {{ color: #5f6368; }}
  </style>
</head>
<body>
  <section class="hero">
    <h1>{html.escape(store)} 리포트</h1>
    <p>익명 샘플 데이터로 생성된 공개용 데모 리포트입니다.</p>
  </section>
  {cards}
</body>
</html>
"""
        safe_store = re.sub(r"[^0-9A-Za-z가-힣_-]+", "_", store).strip("_") or "store"
        path = reports_dir / f"{safe_store}_report_demo.html"
        path.write_text(html_doc, encoding="utf-8")
        output_paths.append(path)
    return output_paths


def render_product_card(row: dict[str, object]) -> str:
    product = html.escape(str(row.get("ProductName", "")))
    keyword = html.escape(str(row.get("Keyword", "")))
    retention = html.escape(str(row.get("Retention_Label", "")) or "10위권 진입 전")
    return f"""<article class="card">
  <h2>{product}</h2>
  <p class="keyword">검색 키워드: {keyword}</p>
  <p>
    <span class="metric">시작 순위 {html.escape(str(row.get("Start_Rank", "")))}</span>
    <span class="metric">최고 순위 {html.escape(str(row.get("Best_Rank", "")))}</span>
    <span class="metric">{retention}</span>
    <span class="metric">현재 순위 {html.escape(str(row.get("Current_Rank", "")))}</span>
  </p>
</article>"""


def create_mock_insights(report_rows: list[dict[str, object]], contacts_path: Path, insights_dir: Path) -> list[Path]:
    contacts = read_csv(contacts_path)
    contacts_by_store = {row.get("스토어명", ""): row for row in contacts if row.get("사용여부", "N").upper() == "Y"}
    insights_dir.mkdir(parents=True, exist_ok=True)

    by_store: dict[str, list[dict[str, object]]] = defaultdict(list)
    for row in report_rows:
        by_store[str(row.get("Store", ""))].append(row)

    output_paths = []
    for store, rows in by_store.items():
        contact = contacts_by_store.get(store, {})
        display_name = contact.get("메일표기명", store)
        summary_lines = []
        for idx, row in enumerate(rows, start=1):
            summary_lines.append(
                f"{idx}. {row.get('ProductName')} - 최고 {row.get('Best_Rank')}위, "
                f"현재 {row.get('Current_Rank')}위, {row.get('Retention_Label') or '10위권 진입 전'}"
            )

        body = (
            f"[SUMMARY]\n"
            f"{display_name}의 샘플 리포트 대상 상품 {len(rows)}개를 분석했습니다.\n"
            + "\n".join(summary_lines)
            + "\n\n[INTERPRETATION]\n"
            + "상위권 진입 이력과 유지 일수를 기준으로 노출 구조의 안정성을 판단합니다. "
            + "이 문서는 실제 AI 호출 없이 생성된 공개용 mock 인사이트입니다.\n\n"
            + "[DIRECTION]\n"
            + "상위권 상품은 유지력 확인을, 변동 구간 상품은 재진입 흐름 확인을 우선합니다.\n\n"
            + "[CLOSING]\n"
            + "추가 분석이 필요하신 경우 언제든지 말씀 부탁드립니다.\n"
        )
        safe_store = re.sub(r"[^0-9A-Za-z가-힣_-]+", "_", store).strip("_") or "store"
        path = insights_dir / f"{safe_store}_insight_demo.txt"
        path.write_text(body, encoding="utf-8")
        output_paths.append(path)
    return output_paths


def run_demo(paths: DemoPaths) -> dict[str, list[Path] | Path]:
    raw_rows = read_csv(paths.raw)
    master_index = load_master(paths.master)
    dates = date_columns(raw_rows)

    processed_rows = build_processed_rows(raw_rows, master_index)
    report_rows = build_report_ready_rows(raw_rows, master_index, dates)

    processed_fields = [
        "EDBoost_ID",
        "Status",
        "Store",
        "Keyword",
        "Master_Keyword",
        "MID",
        "ProductName",
        *dates,
    ]
    report_fields = [
        "EDBoost_ID",
        "Store",
        "Keyword",
        "MID",
        "ProductName",
        "Start_Rank",
        "Best_Rank",
        "Current_Rank",
        "Top_1_Days",
        "Top_5_Days",
        "Top_10_Days",
        "Retention_Label",
        "Status",
    ]

    processed_path = paths.out_dir / "processed" / "processed_demo.csv"
    report_ready_path = paths.out_dir / "processed" / "report_ready_demo.csv"
    write_csv(processed_path, processed_rows, processed_fields)
    write_csv(report_ready_path, report_rows, report_fields)

    html_paths = create_html_reports(report_rows, paths.out_dir / "reports")
    insight_paths = create_mock_insights(report_rows, paths.contacts, paths.out_dir / "insights")

    return {
        "processed": processed_path,
        "report_ready": report_ready_path,
        "reports": html_paths,
        "insights": insight_paths,
    }
