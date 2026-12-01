export const METRICS = {
  volume: { label: "m³", decimals: 1 },
  energy: { label: "kWh", decimals: 0 },
  cost: { label: null, decimals: 2 },
};

/**
 * Return the unit shown for a metric, using the currency for cost.
 */
export function metricUnit(metric, currency) {
  return METRICS[metric].label ?? currency;
}
