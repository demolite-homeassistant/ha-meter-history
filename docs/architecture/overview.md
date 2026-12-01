# Architecture

## Layers

Repository <-> Service <-> UI, with Home Assistant glue around the pure core.

| Layer | Location | Role |
|---|---|---|
| Core models | `core/models.py` | Meter, Reading, MeterSwap, GasFactor, PriceEntry, BaseFee. Serialise to and from dicts. |
| Repository | `core/repository.py` (Protocol), `store.py` (`MeterStore`) | Holds all meters and persists them in `/config/.storage/meter_history`. Calls `on_saved` after each save. |
| Services | `core/meter_service.py`, `core/tariff_service.py`, `core/service_base.py` | Validate and apply changes to meters, readings, swaps, gas factors and prices. |
| Calculation | `core/consumption.py`, `core/statistics_engine.py`, `core/monthly.py`, `core/key_figures.py`, `core/seasonal_fit.py` | Pure calculations from a meter: intervals, base fees, statistic points, monthly values, key figures, seasonal forecast. |
| HA glue | `__init__.py`, `runtime.py`, `websocket_api.py`, `statistics_writer.py`, `sensor.py`, `panel.py` | Wires services into HA, exposes the websocket API, writes statistics, provides sensors and the panel. |
| UI | `frontend/*.js` | Plain JS web component panel, ES modules, no dependencies. |

## Rules

- `core/` has no Home Assistant imports.
- All persistence goes through the repository.
- Every save triggers a full rebuild of the statistics of all meters and a sensor refresh.
- `meters/list` returns meters with derived data (latest value, monthly values, key figures) so the panel only renders.
- No packages from npm or PyPI.

## Frontend modules

| Module | Role |
|---|---|
| `meter-history-panel.js` | Panel element, state, event handling |
| `api.js` | Websocket calls |
| `views.js` | Start page and meter detail rendering |
| `tabs.js` | Tabs and shared entry table |
| `entries.js` | Entry kinds with fields and payloads |
| `dialogs.js` | Form and confirm dialogs |
| `import.js` | Bulk import parser |
| `chart.js` | Year comparison chart |
| `key-figures.js` | Key figure tiles |
| `metrics.js` | Metric units and decimals |
| `preferences.js` | Browser stored preferences |
| `html.js` | Escaping and formatting |
| `styles.js` | Panel CSS with HA theme variables |

The static path contains the version, so bump `VERSION` on every frontend change.

## Testing

- Core: stdlib `unittest`, `python3 -m unittest discover -s tests -t .`
- Frontend: Node test runner, `node --test "tests/frontend/*.test.mjs"`
- HA glue is tested live on Home Assistant.
