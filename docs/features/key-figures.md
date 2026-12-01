# Key figures

Comparison figures for a meter, shown in the details card on the meter page.

## Display

- Tiles inside the details card, next to the meter details. On narrow screens they wrap to the next row.
- Figures follow the metric switch of the year comparison chart (m³, kWh or cost).
- Tiles: last month (with change vs previous month and vs same month last year), last 12 months, forecast.
- Each tile shows the value of the selected metric and the change in percent against its comparison period.
- The forecast year is the current year of the browser.
- Percentages are neutral text without colour.
- A figure without enough data shows "–".
- Changes are shown with sign and 1 decimal. No percentage when the comparison value is missing or 0.

## Complete months

- Monthly values use the pro rata split of the year comparison.
- A month is complete when the first entry is on or before its 1st and an entry exists on or after the 1st of the next month.
- For kWh and cost, a month is only complete when every interval touching it has a kWh or cost value.
- The last complete month is the latest month fully covered by entries. It is the same for all metrics. When a metric has no value for it, that metric shows "–".

## Figures

### Last month vs previous month

- Value of the last complete month.
- Percent change against the month before it.

### Last month vs last year

- Value of the last complete month.
- Percent change against the same month one year earlier.

### Rolling 12 months

- Sum of the 12 months ending with the last complete month.
- Percent change against the 12 months before.
- All 12 months must be complete, otherwise "–".

### Year forecast

- Forecast total for the current calendar year.
- Complete months of the current year use their actual values.
- All other months use a fitted seasonal curve.
- Percent change against last year's total, only when all 12 months of last year are complete.

### Cost split

- Only shown when the metric switch is set to cost.
- For the last complete month: base fee, usage cost, and effective price.
- Effective price is the total cost including base fee divided by the kWh (gas) or m³ (water) of that month.

## Seasonal curve fit

- Fitted on the average use per day of each complete month in the last 36 months up to the last complete month.
- Model: per day use = a + b × cos(θ) + c × sin(θ), with θ = 2π × (month − 0.5) / 12.
- Fitted with least squares. No trend term.
- Needs at least 12 complete months in the window, otherwise no forecast.
- Forecast month value = fitted per day use × days in month. Negative fitted values count as 0.
- m³ and kWh forecasts fit their own quantity.
- Cost forecast fits the priced quantity (kWh for gas, m³ for water) and prices it with the current tariff: unit price and monthly base fee of the latest price entry.

## Data

- Calculated in a pure core module from the meter, for all available metrics.
- Calculated with the local date of Home Assistant.
- Returned by `meters/list` as `key_figures`:
  - `last_month`: `YYYY-MM` or null
  - `metrics`: per metric `vs_previous_month`, `vs_last_year`, `rolling_year`, `forecast`, each {`value`, `change_percent`}, and `cost_split` {`base_fee`, `usage`, `effective_price`} or null
- No sensors.
