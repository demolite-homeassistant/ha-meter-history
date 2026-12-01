# Readings and meter swaps

## Readings

- One entry per meter per date, readings and swaps combined.
- Date only, booked at 00:00 local time.
- Values are >= 0 with up to 3 decimals. Comma and dot are accepted.
- A reading must not be lower than the previous value unless a swap lies between them.
- Add, edit and delete are possible. Changes that break later entries are rejected.

## Meter swaps

- A swap has a date, the final value of the old meter and the start value of the new meter.
- Consumption continues across the swap. The new meter may start at any value, including 0.

## Panel

- The Readings tab shows readings and swaps in one table, newest first. Swaps carry a badge.
- Add and edit use a dialog that shows server errors. Delete asks for confirmation.

## Calculation

- The first entry is the baseline and books no consumption.
- Consumption between two entries is a jump booked on the later date, without interpolation.
