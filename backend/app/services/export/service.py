import io
import re
from datetime import datetime, timezone

import pandas as pd

from app.models import Lead

COLUMNS = [
    ("Business name", "name"), ("Category", "category"), ("Phone", "phone"), ("Address", "address"),
    ("Website", "website"), ("Google Maps URL", "maps_url"), ("Rating", "rating"),
    ("Status", "status"), ("Verified", "verified"), ("Source", "provider"), ("Date collected", "collected_at"),
    ("AI quality score (AI estimate)", "ai_score"), ("AI summary (AI-generated)", "ai_summary"),
]
_PHONE_OK = re.compile(r"\+[\d\s().-]+")


def safe_cell(value):
    """Stop spreadsheet apps from running text like '=HYPERLINK(...)' as a formula."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r") \
            and not _PHONE_OK.fullmatch(value):
        return "'" + value
    return value


def to_frame(leads: list[Lead]) -> pd.DataFrame:
    rows = []
    for lead in leads:
        row = {}
        for header, attr in COLUMNS:
            value = getattr(lead, attr)
            if attr == "collected_at":
                value = value.astimezone(timezone.utc).strftime("%Y-%m-%d")
            elif attr == "verified":
                value = "Yes" if value else "No"
            row[header] = safe_cell(value)
        rows.append(row)
    return pd.DataFrame(rows, columns=[h for h, _ in COLUMNS], dtype=object)


def to_csv_bytes(leads: list[Lead]) -> bytes:
    return to_frame(leads).to_csv(index=False).encode("utf-8-sig")  # BOM so Excel reads UTF-8


def to_xlsx_bytes(leads: list[Lead]) -> bytes:
    df = to_frame(leads)
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Leads")
        sheet = writer.sheets["Leads"]
        for i, col in enumerate(df.columns, start=1):
            width = max([len(str(col))] + [len(str(v)) for v in df[col]]) + 2
            sheet.column_dimensions[sheet.cell(row=1, column=i).column_letter].width = min(width, 50)
    return buffer.getvalue()


def make_filename(fmt: str) -> str:
    return f"maplead-leads-{datetime.now(timezone.utc):%Y%m%d-%H%M%S}.{fmt}"
