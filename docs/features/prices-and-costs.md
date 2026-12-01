# Prices and costs

- Prices tab, always visible. With costs off it shows a hint and prices are ignored.
- Entry: plan name (required), valid from, unit price, base fee, base fee period month or year.
- Gas unit price is entered and shown in ct/kWh, water in currency per m³. Stored in currency with 5 decimals.
- Base fee has 2 decimals. Currency follows the HA settings.
- One entry per valid from date. Each entry is valid until the next one, no end date.
- An interval uses the price valid on its later reading date. Gas is priced per kWh, water per m³.
- Intervals before the first price, or gas intervals without kWh, have no cost. The tab shows a warning.

## Base fee

- Booked on each 1st of a month.
- Starts on the first 1st of a month on or after both the first reading and the first price valid from.
- Booked up to the latest entry.
- A yearly fee is booked as one twelfth per month.
