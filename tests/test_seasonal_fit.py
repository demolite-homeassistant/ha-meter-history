"""Behaviour tests for the seasonal curve fit."""

from __future__ import annotations

import unittest

from core.seasonal_fit import fit_seasonal_curve


class SeasonalFitTests(unittest.TestCase):
    def test_constant_values_give_a_flat_curve(self) -> None:
        curve = fit_seasonal_curve([(month, 3.0) for month in range(1, 13)])

        for month in range(1, 13):
            self.assertAlmostEqual(3.0, curve.value(month))

    def test_fewer_than_twelve_points_give_no_curve(self) -> None:
        self.assertIsNone(fit_seasonal_curve([(month, 3.0) for month in range(1, 12)]))

    def test_points_of_a_single_month_give_no_curve(self) -> None:
        self.assertIsNone(fit_seasonal_curve([(1, float(value)) for value in range(12)]))

    def test_fitted_value_is_never_negative(self) -> None:
        points = [(month, 10.0 if month in (1, 2, 12) else 0.0) for month in range(1, 13)]

        curve = fit_seasonal_curve(points)

        self.assertEqual(0.0, min(curve.value(month) for month in range(1, 13)))


if __name__ == "__main__":
    unittest.main()
