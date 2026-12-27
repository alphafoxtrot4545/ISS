"""Small text-formatting helpers shared by the engine."""
from __future__ import annotations

YEAR_COLUMNS = ["Year", "Start Cr", "Budget", "Spent", "Adj (cards, income)", "End Cr", "Launches Allowed",
                "Launches Made", "Parts Bought", "Modules Assembled", "Station Stage"]
_YEAR_WIDTHS = [4, 8, 6, 5, 19, 6, 16, 13, 12, 24, 13]
_ASSEMBLED_COLUMN = YEAR_COLUMNS.index("Modules Assembled")


def tenths(x):
    """Credits are kept to one decimal place, as a whole number where possible (5, not 5.0)."""
    x = round(x, 1)
    return int(x) if x == int(x) else x


def money(x):
    return "${:,.1f}M".format(x)


def risk_label(points):
    if points <= 0:
        return "None"
    if points < 15:
        return "Low"
    if points < 35:
        return "Moderate"
    return "High"


def _year_row_values(r):
    return [r["year"], r["start"], r["budget"], r["spent"], r["adj"], r["end"], r["allowed"], r["made"],
            r["parts"], ", ".join(r["assembled"]) or "-", r["stage"]]


def format_year_table(rows):
    header = " ".join(c[:w].ljust(w) for c, w in zip(YEAR_COLUMNS, _YEAR_WIDTHS))
    out = [header, "-" * len(header)]
    for r in rows:
        cells = []
        for i, (value, width) in enumerate(zip(_year_row_values(r), _YEAR_WIDTHS)):
            text = str(value)
            if i == _ASSEMBLED_COLUMN:      # the only column that can overflow
                text = text[:width]
            cells.append(text.ljust(width))
        out.append(" ".join(cells))
    return "\n".join(out)
