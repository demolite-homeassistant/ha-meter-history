# Meter History

A Home Assistant integration for meters you read by hand. It keeps the full reading history, handles meter swaps, converts gas from m³ to kWh, calculates costs and writes long-term statistics for the Energy dashboard.

## Features

- Gas and water meters with optional meter number
- Readings by date, with add, edit, delete and bulk import
- Meter swaps that keep the consumption total running
- Gas factors (calorific value and z-number) with a "valid from" history
- Prices with plan name, unit price and a monthly or yearly base fee, each with a "valid from" history
- External statistics for volume, energy and cost, usable in the Energy dashboard
- One "Latest reading" sensor and device per meter
- Year comparison chart with one line per year
- Key figures: last month, rolling 12 months, year forecast and cost split
- Admin-only sidebar panel, no external dependencies

## Requirements

- Home Assistant 2026.11 or newer
- An admin user to open the panel

## Installation

### HACS

1. Open **HACS**, open the menu at the top right and choose **Custom repositories**.
2. Add `https://github.com/demolite-homeassistant/ha-meter-history` with type **Integration**.
3. Search for **Meter History** in HACS and download it.
4. Restart Home Assistant.
5. Go to **Settings → Devices & services → Add integration** and add **Meter History**.
6. Open **Meter History** in the sidebar.

HACS shows new versions as updates. After an update, restart Home Assistant and reload the browser.

### Manual

1. Copy `custom_components/meter_history` into `/config/custom_components/` on your Home Assistant. The Samba share add-on is the easiest way.
2. Restart Home Assistant and continue with step 5 above.

To update, replace the folder, restart Home Assistant and reload the browser.

## Usage

### Meters

Create meters on the start page. The type is fixed after creation. Name, meter number and the costs setting can be changed later. Deleting a meter also deletes its statistics, sensor and device.

### Readings and meter swaps

Each meter allows one entry per date. A reading must not be lower than the previous value. A meter swap records the final reading of the old meter and the start reading of the new meter, so later readings may start lower. Edits and deletes that would break this order are rejected.

Values allow up to three decimals. Comma and dot are both accepted as decimal separator.

### Bulk import

**Import** on the Readings tab accepts one reading per line: a date followed by a value, separated by a tab, a semicolon or spaces. Dates are accepted as `YYYY-MM-DD` or `DD.MM.YYYY`. This matches columns copied from a spreadsheet.

**Check** lists every faulty line with its line number, or shows a preview with the number of readings and the date range. Nothing is imported until you confirm. Readings that already exist with the same date and value are skipped. The import is all or nothing.

### Gas factors

Gas meters convert m³ to kWh with: kWh = m³ × z-number × calorific value. Each factor applies from its "valid from" date until the next one.

### Prices

Prices apply when **Calculate costs** is on for the meter. Each price entry has a plan name, a "valid from" date, a unit price and a base fee. Gas prices are entered in ct/kWh, water prices in currency per m³. The base fee can be monthly or yearly. A yearly fee is booked as one twelfth per month. The currency follows the Home Assistant settings.

## How values are calculated

- The first entry of a meter is the starting point and books no consumption.
- Consumption between two entries is booked at 00:00 local time on the date of the later entry.
- Energy and costs use the factor and price valid on that date. Consumption before the first factor or price has m³ only. The panel shows a warning for this.
- The base fee is booked on each first of a month, from the first month that has both a reading and a price, up to the latest entry.
- Every change rebuilds the statistics of the meter completely.

## Energy dashboard

Each meter writes these statistics:

| Statistic | Unit | Available |
|---|---|---|
| `<meter name> volume` | m³ | always |
| `<meter name> energy` | kWh | gas meters |
| `<meter name> cost` | currency | when costs are on |

Set them up under **Settings → Dashboards → Energy**:

- **Gas:** add a gas source, choose the energy or volume statistic, and choose **Use an entity tracking the total costs** with the cost statistic.
- **Water:** add a water source, choose the volume statistic and, if costs are on, the cost statistic.

Do not use the price options of the Energy dashboard, as the cost statistic already contains unit costs and base fees.

## Year comparison

The meter page shows one line per year from January to December, with a switch between m³, kWh and cost. Each period between two readings is split by days across the months it covers, so a reading on the first of a month counts for the month before. This split only affects the chart, not the statistics.

Click a year in the legend to hide or show it. The selection is remembered per meter in the browser. **Show table** lists all monthly values.

## Key figures

The details card shows key figures for the metric selected in the year comparison:

- **Last month:** the latest month fully covered by readings, compared to the month before and to the same month last year.
- **Last 12 months:** total up to the last month, compared to the 12 months before.
- **Forecast:** expected total for the current year. Complete months use their actual values, the rest follows a seasonal curve fitted to the last three years. Cost forecasts use the latest price. Needs at least 12 complete months.
- **Cost split** (cost only): base fee, usage cost and effective price per kWh or m³ of the last month.

Figures without enough data show a dash.

## Sensor

Each meter has a device with a **Latest reading** sensor. It shows the current meter value in m³, with the reading date and meter number as attributes. The sensor has no state class, because the integration writes its own statistics.

## Data storage

All meters and entries are stored in `/config/.storage/meter_history`. Home Assistant backups include this file.

## Removal

Delete all meters in the panel to remove their statistics, then remove the integration under **Settings → Devices & services** and delete the `meter_history` folder.

## Development

The calculation logic in `custom_components/meter_history/core` has no Home Assistant imports and is tested with the standard library. The panel modules are tested with the Node.js test runner. No packages are installed.

```sh
python3 -m unittest discover -s tests -t .
node --test "tests/frontend/*.test.mjs"
```

## License

MIT, see [LICENSE](LICENSE).
