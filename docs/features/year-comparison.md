# Year comparison chart

- Card below the details card on the meter page.
- One line per year, January to December, with legend. Gaps for months without data.
- Metric switch: m³, kWh (gas only), cost (costs on only). Falls back to m³ when the chosen metric is not available.
- Each interval is split pro rata by days across the months it covers. This only affects the panel, not the statistics.
- Cost per month includes the base fee booked in that month.
- Hover shows year, month and value.
- Year colour is year modulo 8 from the validated palette.
- Clicking a legend year hides or shows it. Hidden years are stored per meter in the browser. The axis rescales to visible years.
- **Show table** lists all monthly values.
- Data comes from `meters/list` as `monthly` {metric: {year: [12 values]}}.
