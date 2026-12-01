"""Seasonal curve with one yearly sine wave, fitted with least squares."""

from __future__ import annotations

import math
from dataclasses import dataclass

_MONTHS = 12
_MIN_POINTS = 12
_SINGULAR = 1e-9


@dataclass(frozen=True, slots=True)
class SeasonalCurve:
    offset: float
    cosine: float
    sine: float

    def value(self, month: int) -> float:
        """
        Return the fitted value for a calendar month, never below 0.
        """
        cos_term, sin_term = _harmonics(month)
        return max(0.0, self.offset + self.cosine * cos_term + self.sine * sin_term)


def fit_seasonal_curve(points: list[tuple[int, float]]) -> SeasonalCurve | None:
    """
    Fit a seasonal curve to calendar month and value pairs.
    Return None with fewer than twelve points or when the points do not define a curve.
    """
    if len(points) < _MIN_POINTS:
        return None
    rows = [(1.0, *_harmonics(month)) for month, _ in points]
    normal_matrix = [[sum(row[i] * row[j] for row in rows) for j in range(3)] for i in range(3)]
    normal_vector = [sum(row[i] * value for row, (_, value) in zip(rows, points)) for i in range(3)]
    solution = _solve(normal_matrix, normal_vector)
    return SeasonalCurve(*solution) if solution else None


def _harmonics(month: int) -> tuple[float, float]:
    """
    Return cosine and sine of the angle at the middle of a calendar month.
    """
    angle = 2 * math.pi * (month - 0.5) / _MONTHS
    return math.cos(angle), math.sin(angle)


def _solve(matrix: list[list[float]], vector: list[float]) -> list[float] | None:
    """
    Solve a linear equation system with Gaussian elimination, or return None when it is singular.
    """
    size = len(vector)
    rows = [[*matrix[i], vector[i]] for i in range(size)]
    for column in range(size):
        pivot = max(range(column, size), key=lambda row: abs(rows[row][column]))
        if abs(rows[pivot][column]) < _SINGULAR:
            return None
        rows[column], rows[pivot] = rows[pivot], rows[column]
        for row in range(size):
            if row != column:
                factor = rows[row][column] / rows[column][column]
                rows[row] = [value - factor * pivot_value for value, pivot_value in zip(rows[row], rows[column])]
    return [rows[i][size] / rows[i][i] for i in range(size)]
