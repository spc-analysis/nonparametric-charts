"""Общие помощники непараметрических карт.

Вынесены из парных классов (SN/SR), чтобы не дублировать приведение
идентификаторов подхода и расчёт медианы целевого значения.
"""

from __future__ import annotations

import warnings
from typing import Literal

import numpy as np
import pandas as pd

ApproachType = Literal['exact', 'nearest', 'normal']

# Устаревшие идентификаторы подходов (обратная совместимость).
APPROACH_ALIASES = {
    'conservative': 'exact',
    'symmetric': 'normal',
}


def normalize_approach(approach: str) -> str:
    """Приводит устаревший идентификатор подхода к актуальному."""
    new = APPROACH_ALIASES.get(approach)
    if new is not None:
        warnings.warn(
            f"approach={approach!r} устарел, используйте {new!r}",
            DeprecationWarning, stacklevel=2,
        )
        return new
    return approach


def calculate_median(data: pd.DataFrame, sample_size: int) -> float:
    """Медиана всех наблюдений как целевое значение."""
    all_values = data.iloc[:, :sample_size].values.flatten()
    all_values = all_values[~np.isnan(all_values)]
    return float(np.median(all_values)) if len(all_values) > 0 else 0.0
