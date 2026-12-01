# Bulk import

- Started with **Import** on the Readings tab. Readings only.
- One reading per line: date and value, separated by tab, semicolon or spaces.
- Dates as `YYYY-MM-DD` or `DD.MM.YYYY`. Comma and dot accepted as decimal separator.
- **Check** shows all faulty lines with line numbers, or a preview with count, first and last date.
- Nothing is saved before confirmation.
- Exact duplicates (same date and value) are skipped. Same date with a different value is an error.
- All or nothing, saved in one step through `readings/import`.
- A toast reports the result.
