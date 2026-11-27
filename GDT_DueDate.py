import re

from gdo.date.GDT_Date import GDT_Date


class GDT_DueDate(GDT_Date):
    """HACK (Khedr 2026-11-27): a GDT_Date that keeps a bare 'YYYY-MM-DD'.
    Core GDT_Timestamp.milliseconds() only accepts values with a time, so a plain GDT_Date
    param or column is always empty. Remove this class once the core fix is in (reported to gizmore)."""

    def milliseconds(self, val: str | None) -> str:
        val = (val or '').strip()
        if re.fullmatch(r'\d{4}-\d{2}-\d{2}', val):
            return val
        return super().milliseconds(val)
