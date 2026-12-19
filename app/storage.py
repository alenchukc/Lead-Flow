"""Where processed leads go: a CSV file or a Google Sheet."""

import csv
import logging
from pathlib import Path
from typing import Protocol

log = logging.getLogger(__name__)

COLUMNS = [
    "received_at", "source", "category", "urgency", "name", "email", "phone", "company",
    "budget", "language", "summary", "suggested_reply", "original_message",
]


def neutralize_formula(value) -> str:
    """Stop spreadsheet formula injection: a lead that starts with '=' must stay text."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@") else text


class Storage(Protocol):
    def append(self, row: dict) -> None: ...


class CsvStorage:
    def __init__(self, path: str):
        self.path = Path(path)

    def append(self, row: dict) -> None:
        new_file = not self.path.exists() or self.path.stat().st_size == 0
        # utf-8-sig: the BOM makes Excel open Cyrillic text correctly (written only for a new file)
        with self.path.open("a", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            if new_file:
                writer.writerow(COLUMNS)
            writer.writerow([neutralize_formula(row.get(c)) for c in COLUMNS])


class GoogleSheetsStorage:
    """Appends rows to a Google Sheet shared with a service account."""

    def __init__(self, credentials_file: str, sheet_id: str, worksheet: str):
        import gspread

        client = gspread.service_account(filename=credentials_file)
        spreadsheet = client.open_by_key(sheet_id)
        try:
            self.ws = spreadsheet.worksheet(worksheet)
        except gspread.WorksheetNotFound:
            self.ws = spreadsheet.add_worksheet(title=worksheet, rows=1000, cols=len(COLUMNS))
        if self.ws.row_values(1) != COLUMNS:
            self.ws.insert_row(COLUMNS, index=1)

    def append(self, row: dict) -> None:
        # RAW: values are stored as typed, never parsed as formulas
        values = ["" if row.get(c) is None else str(row.get(c)) for c in COLUMNS]
        self.ws.append_row(values, value_input_option="RAW")
