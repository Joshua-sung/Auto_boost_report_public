"""Executable, anonymized demo of the production report workflow.

The public version keeps the operational rules that are useful in a portfolio
while replacing every customer, product, credential, and external API call
with deterministic sample data or a local mock.
"""

from __future__ import annotations

import csv
import html
import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Iterable


DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@dataclass(frozen=True)
class DemoPaths:
    raw: Path
    master: Path
    contacts: Path
    out_dir: Path


@dataclass(frozen=True)
class Contact:
    client_id: str
    store_name: str
    display_name: str
    enabled: bool
    current_round: int
    auto_increment: bool


@dataclass(frozen=True)
class ReportUnit:
    client_id: str
    store_name: str
    display_name: str
    report_group: str
    round_number: int
    rows: list[dict[str, object]]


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
    return sorted(column for column in rows[0] if DATE_RE.match(column))


def normalize_mid(value: str | None) -> str:
    return re.sub(r"\D", "", value or "")


def parse_rank(value: object) -> int | None:
    text = str(value or "").strip().replace(",", "")
    if not text:
        return None
    try:
        rank = int(float(text))
    except ValueError:
        return None
    if rank <= 0 or rank >= 1001:
        return None
    return rank


def parse_date(value: object) -> date | None:
    text = str(value or "").strip()
    if not text:
        return None
    try:
        return date.fromisoformat(text[:10])
    except ValueError:
        return None


def parse_bool(value: object, default: bool = False) -> bool:
    text = str(value or "").strip().casefold()
    if not text:
        return default
    return text in {"y", "yes", "true", "1", "active"}


def parse_round(value: object) -> int:
    match = re.search(r"\d+", str(value or ""))
    return int(match.group()) if match else 0


def load_master(master_path: Path) -> dict[str, dict[str, str]]:
    mid_index: dict[str, dict[str, str]] = {}
    for row in read_csv(master_path):
        mids = [normalize_mid(row.get("Current_MID"))]
        mids.extend(normalize_mid(value) for value in re.split(r"[;,]", row.get("Past_MIDs", "")))
        for mid in mids:
            if mid:
                mid_index[mid] = row
    return mid_index


def load_contacts(contacts_path: Path) -> dict[str, Contact]:
    contacts: dict[str, Contact] = {}
    for row in read_csv(contacts_path):
        client_id = row.get("Client_ID", "").strip()
        if not client_id:
            continue
        contacts[client_id] = Contact(
            client_id=client_id,
            store_name=row.get("스토어명", "").strip(),
            display_name=(row.get("메일표기명") or row.get("스토어명") or "").strip(),
            enabled=parse_bool(row.get("사용여부")),
            current_round=parse_round(row.get("현재회차")),
            auto_increment=parse_bool(row.get("회차자동증가"), default=True),
        )
    return contacts


def keyword_match_score(row_keyword: str, master_keyword: str) -> int:
    row_key = (row_keyword or "").strip().casefold()
    master_key = (master_keyword or "").strip().casefold()
    if not row_key or not master_key:
        return 0
    if row_key == master_key:
        return 100
    if row_key in master_key or master_key in row_key:
        return 70
    return 0


def choose_main_keyword_row(rows: list[dict[str, str]], master_row: dict[str, str]) -> dict[str, str]:
    master_keyword = master_row.get("Keyword", "")
    return max(rows, key=lambda row: keyword_match_score(row.get("Keyword", ""), master_keyword))


def rank_values(row: dict[str, object], dates: list[str]) -> list[int | None]:
    return [parse_rank(row.get(column)) for column in dates]


def observed_rank(value: object) -> int | str | None:
    text = str(value or "").strip().replace(",", "")
    if not text:
        return None
    try:
        rank = int(float(text))
    except ValueError:
        return None
    if rank <= 0 or rank >= 1001:
        return "Out"
    return rank


def retention_summary(top_1_days: int, top_5_days: int, top_10_days: int) -> str:
    candidates: list[tuple[str, int]] = []
    if top_1_days >= 2:
        candidates.append(("1위 유지", top_1_days))
    if top_5_days >= 3:
        candidates.append(("5위권 유지", top_5_days))
    if top_10_days >= 10:
        candidates.append(("10위권 유지", top_10_days))

    selected: list[tuple[str, int]] = []
    for label, days in candidates:
        if not selected or days >= selected[-1][1] * 2:
            selected.append((label, days))
    if not selected and top_10_days > 0:
        selected.append(("10위권 유지", top_10_days))
    return " / ".join(f"{label} {days}일" for label, days in selected)


def representative_retention(top_1_days: int, top_5_days: int, top_10_days: int) -> str:
    if top_1_days >= 2:
        return f"1위 유지 {top_1_days}일"
    if top_5_days >= 3:
        return f"5위권 유지 {top_5_days}일"
    if top_10_days >= 10:
        return f"10위권 유지 {top_10_days}일"
    if top_10_days > 0:
        return f"10위권 유지 {top_10_days}일"
    return ""


def summarize_rank(row: dict[str, object], dates: list[str]) -> dict[str, object]:
    ranks = rank_values(row, dates)
    valid = [rank for rank in ranks if rank is not None]
    start_rank = next((rank for column in dates if (rank := observed_rank(row.get(column))) is not None), None)
    current_rank = next(
        (rank for column in reversed(dates) if (rank := observed_rank(row.get(column))) is not None),
        None,
    )
    best_rank = min(valid) if valid else None
    top_1_days = sum(rank == 1 for rank in ranks)
    top_5_days = sum(rank is not None and rank <= 5 for rank in ranks)
    top_10_days = sum(rank is not None and rank <= 10 for rank in ranks)
    return {
        "Start_Rank": start_rank or "Out",
        "Best_Rank": best_rank or "Out",
        "Current_Rank": current_rank or "Out",
        "Top_1_Days": top_1_days,
        "Top_5_Days": top_5_days,
        "Top_10_Days": top_10_days,
        "Retention_Label": representative_retention(top_1_days, top_5_days, top_10_days),
        "Retention_Summary": retention_summary(top_1_days, top_5_days, top_10_days),
    }


def sort_key(row: dict[str, object]) -> tuple[str, int, str]:
    match = re.search(r"(\d+)", str(row.get("EDBoost_ID", "")))
    return (
        str(row.get("Store", "")),
        int(match.group(1)) if match else 999999,
        str(row.get("Keyword", "")),
    )


def master_metadata(master_row: dict[str, str]) -> dict[str, object]:
    return {
        "EDBoost_ID": master_row.get("EDBoost_ID", ""),
        "Client_ID": master_row.get("Client_ID", ""),
        "Status": master_row.get("Status", "Unknown"),
        "Master_Keyword": master_row.get("Keyword", ""),
        "Report_Group": master_row.get("Report_Group", ""),
        "Round_Override": parse_round(master_row.get("Round_Override")),
        "Service_Start": master_row.get("Service_Start", ""),
        "Service_End": master_row.get("Service_End", ""),
        "Automation_Target": master_row.get("Automation_Target", "Y") or "Y",
    }


def build_processed_rows(raw_rows: list[dict[str, str]], master_index: dict[str, dict[str, str]]) -> list[dict[str, object]]:
    processed: list[dict[str, object]] = []
    for row in raw_rows:
        mid = normalize_mid(row.get("MID"))
        master_row = master_index.get(mid, {})
        enriched: dict[str, object] = dict(row)
        enriched["MID"] = mid
        enriched.update(master_metadata(master_row))
        if not master_row:
            enriched["EDBoost_ID"] = "UNMATCHED"
        processed.append(enriched)
    return sorted(processed, key=sort_key)


def clip_before_service_start(row: dict[str, object], dates: list[str], service_start: str) -> None:
    start = parse_date(service_start)
    if not start:
        return
    for column in dates:
        current = parse_date(column)
        if current and current < start:
            row[column] = ""


def best_rank_value(values: Iterable[object]) -> str:
    ranks: list[int] = []
    for value in values:
        text = str(value or "").strip().replace(",", "")
        if not text:
            continue
        try:
            rank = int(float(text))
        except ValueError:
            continue
        if rank > 0:
            ranks.append(rank)
    if not ranks:
        return ""
    visible = [rank for rank in ranks if rank < 1001]
    return str(min(visible or ranks))


def build_report_ready_rows(
    raw_rows: list[dict[str, str]],
    master_index: dict[str, dict[str, str]],
    dates: list[str],
) -> list[dict[str, object]]:
    by_product: dict[str, dict[str, list[dict[str, str]]]] = defaultdict(lambda: defaultdict(list))
    masters: dict[str, dict[str, str]] = {}
    for row in raw_rows:
        mid = normalize_mid(row.get("MID"))
        master_row = master_index.get(mid)
        if not master_row:
            continue
        product_id = master_row.get("EDBoost_ID", "").strip()
        if not product_id:
            continue
        by_product[product_id][mid].append(row)
        masters[product_id] = master_row

    report_rows: list[dict[str, object]] = []
    for product_id, rows_by_mid in by_product.items():
        master_row = masters[product_id]
        if master_row.get("Status", "").strip().casefold() != "active":
            continue
        if not parse_bool(master_row.get("Automation_Target", "Y"), default=True):
            continue

        selected_by_mid = {
            mid: choose_main_keyword_row(rows, master_row) for mid, rows in rows_by_mid.items()
        }
        current_mid = normalize_mid(master_row.get("Current_MID"))
        selected_mid = current_mid if current_mid in selected_by_mid else next(iter(selected_by_mid))
        selected = selected_by_mid[selected_mid]
        report_row: dict[str, object] = {
            **master_metadata(master_row),
            "Store": master_row.get("Store") or selected.get("Store", ""),
            "Keyword": master_row.get("Keyword") or selected.get("Keyword", ""),
            "MID": selected_mid,
            "ProductName": master_row.get("ProductName") or selected.get("ProductName", ""),
        }
        report_row.update(
            {
                column: best_rank_value(row.get(column, "") for row in selected_by_mid.values())
                for column in dates
            }
        )
        clip_before_service_start(report_row, dates, str(report_row.get("Service_Start", "")))
        report_row.update(summarize_rank(report_row, dates))
        report_rows.append(report_row)
    return sorted(report_rows, key=sort_key)


def build_report_units(
    report_rows: list[dict[str, object]],
    contacts: dict[str, Contact],
    selected_product_ids: set[str] | None = None,
) -> list[ReportUnit]:
    buckets: dict[tuple[str, str, int], list[dict[str, object]]] = defaultdict(list)
    for row in report_rows:
        product_id = str(row.get("EDBoost_ID", ""))
        if selected_product_ids is not None and product_id not in selected_product_ids:
            continue
        client_id = str(row.get("Client_ID", ""))
        contact = contacts.get(client_id)
        if not contact or not contact.enabled:
            continue
        override = parse_round(row.get("Round_Override"))
        default_round = contact.current_round + 1 if contact.auto_increment else max(contact.current_round, 1)
        round_number = override or default_round
        report_group = str(row.get("Report_Group", "")).strip()
        buckets[(client_id, report_group, round_number)].append(row)

    units: list[ReportUnit] = []
    for (client_id, report_group, round_number), rows in buckets.items():
        contact = contacts[client_id]
        units.append(
            ReportUnit(
                client_id=client_id,
                store_name=contact.store_name,
                display_name=contact.display_name,
                report_group=report_group,
                round_number=round_number,
                rows=sorted(rows, key=sort_key),
            )
        )
    return sorted(units, key=lambda unit: (unit.display_name, unit.report_group, unit.round_number))


def safe_filename(value: str) -> str:
    return re.sub(r"[^0-9A-Za-z가-힣_-]+", "_", value).strip("_") or "report"


def remove_generated_files(directory: Path, pattern: str) -> None:
    if not directory.exists():
        return
    for path in directory.glob(pattern):
        if path.is_file():
            path.unlink()


def svg_chart(row: dict[str, object], dates: list[str]) -> str:
    width, height = 720, 220
    left, top, right, bottom = 48, 20, 18, 32
    plot_width = width - left - right
    plot_height = height - top - bottom
    points: list[tuple[float, float]] = []
    for index, column in enumerate(dates):
        raw = str(row.get(column, "")).strip()
        if not raw:
            continue
        rank = parse_rank(raw)
        display_rank = rank if rank is not None else 55
        x = left + (plot_width * index / max(len(dates) - 1, 1))
        y = top + ((display_rank - 1) / 54) * plot_height
        points.append((x, y))

    grid = []
    for rank in (1, 10, 20, 30, 40, 50):
        y = top + ((rank - 1) / 54) * plot_height
        grid.append(
            f'<line x1="{left}" y1="{y:.1f}" x2="{width-right}" y2="{y:.1f}" stroke="#dbe5ea" />'
            f'<text x="{left-10}" y="{y+4:.1f}" text-anchor="end" fill="#64748b" font-size="11">{rank}위</text>'
        )
    polyline = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="#0f766e" />' for x, y in points)
    labels = "".join(
        f'<text x="{left + (plot_width * index / max(len(dates) - 1, 1)):.1f}" y="{height-8}" '
        f'text-anchor="middle" fill="#64748b" font-size="10">{column[5:]}</text>'
        for index, column in enumerate(dates)
    )
    return (
        f'<svg class="rank-chart" viewBox="0 0 {width} {height}" role="img" aria-label="순위 추이">'
        + "".join(grid)
        + (f'<polyline points="{polyline}" fill="none" stroke="#0f766e" stroke-width="3" />' if points else "")
        + dots
        + labels
        + "</svg>"
    )


def rank_label(value: object) -> str:
    text = str(value or "").strip()
    return "순위권 밖" if not text or text == "Out" else f"{text}위"


def render_product_card(row: dict[str, object], dates: list[str]) -> str:
    retention = str(row.get("Retention_Label", "")) or "10위권 진입 전"
    return f"""<article class="card">
  <div class="card-head">
    <div><span class="eyebrow">{html.escape(str(row.get('EDBoost_ID', '')))}</span>
      <h2>{html.escape(str(row.get('ProductName', '')))}</h2></div>
    <span class="current">현재 {html.escape(rank_label(row.get('Current_Rank')))}</span>
  </div>
  <p class="keyword">검색 키워드 <strong>{html.escape(str(row.get('Keyword', '')))}</strong></p>
  <div class="metrics">
    <span>시작 <strong>{html.escape(rank_label(row.get('Start_Rank')))}</strong></span>
    <span>최고 <strong>{html.escape(rank_label(row.get('Best_Rank')))}</strong></span>
    <span><strong>{html.escape(retention)}</strong></span>
  </div>
  {svg_chart(row, dates)}
</article>"""


def create_html_reports(units: list[ReportUnit], dates: list[str], reports_dir: Path) -> list[Path]:
    reports_dir.mkdir(parents=True, exist_ok=True)
    output_paths: list[Path] = []
    for unit in units:
        cards = "\n".join(render_product_card(row, dates) for row in unit.rows)
        group_label = f" · {html.escape(unit.report_group)}" if unit.report_group else ""
        html_doc = f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(unit.display_name)} {unit.round_number}차 리포트</title>
  <style>
    :root {{ --ink:#17324d; --teal:#0f766e; --paper:#f4f7f6; --line:#dbe5ea; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; background:var(--paper); color:var(--ink); font-family:"Malgun Gothic",sans-serif; }}
    main {{ width:min(920px,94vw); margin:36px auto; }}
    .hero {{ padding:34px; color:white; background:linear-gradient(135deg,#17324d,#0f766e); border-radius:22px; }}
    .hero h1 {{ margin:8px 0; font-size:34px; }} .hero p {{ margin:0; opacity:.82; }}
    .card {{ margin-top:20px; padding:24px; background:white; border:1px solid var(--line); border-radius:18px; box-shadow:0 10px 30px #17324d12; }}
    .card-head {{ display:flex; justify-content:space-between; gap:20px; align-items:flex-start; }}
    .card h2 {{ margin:6px 0 0; font-size:20px; }} .eyebrow {{ color:var(--teal); font-size:12px; font-weight:700; }}
    .current {{ padding:8px 12px; color:var(--teal); background:#dff7ef; border-radius:999px; font-weight:700; white-space:nowrap; }}
    .keyword {{ color:#64748b; }} .metrics {{ display:flex; flex-wrap:wrap; gap:10px; margin:18px 0; }}
    .metrics span {{ padding:10px 12px; background:#f1f5f9; border-radius:10px; }} .rank-chart {{ width:100%; height:auto; }}
  </style>
</head>
<body><main>
  <section class="hero"><span>CHANNELING BOOSTER · PUBLIC DEMO</span>
    <h1>{html.escape(unit.display_name)}{group_label}</h1>
    <p>{dates[0]} ~ {dates[-1]} · {unit.round_number}차 · 익명 샘플 데이터</p>
  </section>
  {cards}
</main></body></html>"""
        stem_parts = [unit.display_name, unit.report_group, f"{unit.round_number}차"]
        path = reports_dir / f"{safe_filename('_'.join(part for part in stem_parts if part))}_report_demo.html"
        path.write_text(html_doc, encoding="utf-8")
        output_paths.append(path)
    return output_paths


def create_mock_insights(units: list[ReportUnit], insights_dir: Path) -> list[Path]:
    insights_dir.mkdir(parents=True, exist_ok=True)
    output_paths: list[Path] = []
    for unit in units:
        summary_lines = []
        for index, row in enumerate(unit.rows, start=1):
            retention = row.get("Retention_Summary") or "10위권 진입 전"
            summary_lines.append(
                f"{index}. {row.get('ProductName')} - 최고 {rank_label(row.get('Best_Rank'))}, "
                f"현재 {rank_label(row.get('Current_Rank'))}, {retention}"
            )
        body = (
            "[SUMMARY]\n"
            f"{unit.display_name} {unit.report_group or '기본'} 그룹의 {unit.round_number}차 대상 상품 "
            f"{len(unit.rows)}개를 분석했습니다.\n"
            + "\n".join(summary_lines)
            + "\n\n[INTERPRETATION]\n"
            + "상위권 진입 이력과 유지 일수를 기준으로 노출 구조의 안정성을 판단합니다. "
            + "이 문서는 실제 AI 호출 없이 생성된 공개용 mock 인사이트입니다.\n\n"
            + "[DIRECTION]\n"
            + "상위권 상품은 유지력을 확인하고, 변동 구간 상품은 재진입 흐름을 우선 점검합니다.\n\n"
            + "[CLOSING]\n"
            + "추가 분석이 필요하신 경우 언제든지 말씀 부탁드립니다.\n"
        )
        stem_parts = [unit.display_name, unit.report_group, f"{unit.round_number}차"]
        path = insights_dir / f"{safe_filename('_'.join(part for part in stem_parts if part))}_insight_demo.txt"
        path.write_text(body, encoding="utf-8")
        output_paths.append(path)
    return output_paths


def run_demo(paths: DemoPaths, selected_product_ids: set[str] | None = None) -> dict[str, object]:
    raw_rows = read_csv(paths.raw)
    master_index = load_master(paths.master)
    contacts = load_contacts(paths.contacts)
    dates = date_columns(raw_rows)
    if not dates:
        raise ValueError("The raw sample must contain YYYY-MM-DD rank columns.")

    processed_rows = build_processed_rows(raw_rows, master_index)
    report_rows = build_report_ready_rows(raw_rows, master_index, dates)
    units = build_report_units(report_rows, contacts, selected_product_ids)

    processed_fields = [
        "EDBoost_ID", "Client_ID", "Status", "Automation_Target", "Report_Group", "Round_Override",
        "Service_Start", "Service_End", "Store", "Keyword", "Master_Keyword", "MID", "ProductName", *dates,
    ]
    report_fields = [
        "EDBoost_ID", "Client_ID", "Store", "Report_Group", "Round_Override", "Automation_Target",
        "ProductName", "Keyword", "MID", *dates, "Start_Rank", "Best_Rank", "Current_Rank",
        "Top_1_Days", "Top_5_Days", "Top_10_Days", "Retention_Label", "Retention_Summary",
        "Status", "Service_Start", "Service_End",
    ]
    processed_path = paths.out_dir / "processed" / "processed_demo.csv"
    report_ready_path = paths.out_dir / "processed" / "report_ready_demo.csv"
    write_csv(processed_path, processed_rows, processed_fields)
    write_csv(report_ready_path, report_rows, report_fields)

    reports_dir = paths.out_dir / "reports"
    insights_dir = paths.out_dir / "insights"
    remove_generated_files(reports_dir, "*_report_demo.html")
    remove_generated_files(insights_dir, "*_insight_demo.txt")
    html_paths = create_html_reports(units, dates, reports_dir)
    insight_paths = create_mock_insights(units, insights_dir)
    return {
        "processed": processed_path,
        "report_ready": report_ready_path,
        "reports": html_paths,
        "insights": insight_paths,
        "report_units": units,
        "available_products": [
            (str(row.get("EDBoost_ID", "")), str(row.get("ProductName", ""))) for row in report_rows
        ],
    }
