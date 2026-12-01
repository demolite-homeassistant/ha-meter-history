# Energy statistics

External long-term statistics for the Energy dashboard.

| Statistic id | Name | Unit | Written |
|---|---|---|---|
| `meter_history:<meter_id>_volume` | `<meter> volume` | m³ | always |
| `meter_history:<meter_id>_energy` | `<meter> energy` | kWh | gas meters |
| `meter_history:<meter_id>_cost` | `<meter> cost` | currency | costs on |

- Points are booked at local midnight on the entry date.
- Volume state is the meter value. Energy and cost state is the sum.
- Sums start at 0 at the first entry.
- Cost combines consumption cost and base fees in one statistic.
- All statistics of all meters are cleared and rewritten on every save and at startup.
- Deleting a meter deletes its statistics.
- The Energy dashboard price options must not be used, the cost statistic already has all costs.
