"""
Оценки масштаба и положения процесса для подбора параметров карт.

Модуль нужен, чтобы методы ``design_*`` карт могли:

- взять целевое значение ``μ₀`` **из самой карты** (по умолчанию —
  медиана данных, см. ``BaseControlChart``/``_calculate_median``);
- оценить СКО процесса ``σ`` по тем же данным, по которым строится карта,
  и перевести заданный пользователем сдвиг ``μ₁`` в единицы σ:
  ``δ = (μ₁ − μ₀)/σ`` (§ 2.1.15, стр. 59–60);
- оценить ``p₀ = P(X ≥ μ₀)`` в IC, если ``μ₀`` задано вне медианы:
  тогда знаковая статистика смещена (``E[SN] ≠ 0``) и подбор ``h``/``k``
  должен это учитывать.

Источник определений: Chakraborti & Graham (2019), § 2.1.15, стр. 59–60
(размер сдвига), § 4.2.1.1, стр. 189–190 (знаковая статистика).
"""

from __future__ import annotations

from typing import Literal

import numpy as np
import pandas as pd

__all__ = [
    'SIGMA_METHODS',
    'estimate_process_sigma',
    'estimate_p0',
    'shift_to_delta',
]

#: Способы оценки СКО процесса.
SIGMA_METHODS = ('pooled', 'overall', 'robust')

SigmaMethod = Literal['pooled', 'overall', 'robust']


def _subgroups(
    data: pd.DataFrame,
    sample_size: int,
) -> list[np.ndarray]:
    """Непустые подгруппы данных (``NaN`` отброшены)."""
    frame = data.iloc[:, :sample_size]
    rows: list[np.ndarray] = []
    for index in range(len(frame)):
        values = frame.iloc[index].dropna().values
        if len(values):
            rows.append(np.asarray(values, dtype=float))
    return rows


def estimate_process_sigma(
    data: pd.DataFrame,
    sample_size: int,
    *,
    method: SigmaMethod = 'pooled',
) -> float:
    """
    Оценить СКО процесса ``σ`` по данным карты.

    Parameters
    ----------
    data : pandas.DataFrame
        Данные (``m`` подгрупп × ``n`` наблюдений); строка — подгруппа.
    sample_size : int
        Размер подгруппы ``n``.
    method : {'pooled', 'overall', 'robust'}, default='pooled'
        Способ оценки:

        - ``pooled`` — пулированное внутригрупповое СКО

              s_p = sqrt( Σ_i (n_i − 1)·s_i² / Σ_i (n_i − 1) ),

          которое не раздувается межгрупповыми сдвигами (Phase I);
        - ``overall`` — обычное СКО всех наблюдений;
        - ``robust`` — робастная оценка по MAD:
          ``1.4826·median(|x − median(x)|)`` (устойчива к выбросам).

    Returns
    -------
    float
        Оценка ``σ > 0``.

    Raises
    ------
    ValueError
        Если данных нет, ``method`` неизвестен или оценка не положительна.
    """
    if method not in SIGMA_METHODS:
        raise ValueError(
            f'method должен быть одним из {SIGMA_METHODS}, получено {method!r}'
        )

    rows = _subgroups(data, sample_size)
    if not rows:
        raise ValueError('Нет данных для оценки σ')

    if method == 'overall':
        values = np.concatenate(rows)
        sigma = float(np.std(values, ddof=1)) if values.size > 1 else 0.0
    elif method == 'robust':
        values = np.concatenate(rows)
        center = float(np.median(values))
        mad = float(np.median(np.abs(values - center)))
        sigma = 1.4826 * mad
    else:
        numerator = 0.0
        denominator = 0.0
        for values in rows:
            if values.size < 2:
                continue
            numerator += float(np.sum((values - values.mean()) ** 2))
            denominator += float(values.size - 1)
        sigma = float(np.sqrt(numerator / denominator)) if denominator > 0 else 0.0

    if not np.isfinite(sigma) or sigma <= 0:
        raise ValueError(
            f'Не удалось оценить σ > 0 способом {method!r}: '
            f'получено {sigma!r}; задайте sigma явно'
        )
    return sigma


def estimate_p0(
    data: pd.DataFrame,
    sample_size: int,
    target_value: float,
    *,
    shift: float = 0.0,
) -> float:
    """
    Оценить ``p₀ = P(X > μ₀ + shift) + ½·P(X = μ₀ + shift)`` по данным карты.

    Нули (``X = μ₀ + shift``) делятся пополам, чтобы оценка была
    согласована со знаковой статистикой ``SN = n⁺ − n⁻`` (нуль даёт
    вклад ``0``):

        p₀ = (n⁺ + n⁰/2) / N.

    Для непрерывных данных и ``μ₀`` — медианы при ``shift = 0`` это даёт
    ``p₀ ≈ 0.5``. Сдвиг ``shift`` задаётся в единицах данных (например,
    ``shift·s``) и смещает порог: оценивается ``P(X > μ₀ + shift)``.

    Parameters
    ----------
    data : pandas.DataFrame
        Данные (``m`` подгрупп × ``n`` наблюдений).
    sample_size : int
        Размер подгруппы ``n``.
    target_value : float
        Целевое значение ``μ₀``.
    shift : float, default=0.0
        Сдвиг порога в единицах данных.

    Returns
    -------
    float
        Оценка ``p₀`` в ``(0, 1)``.
    """
    rows = _subgroups(data, sample_size)
    if not rows:
        raise ValueError('Нет данных для оценки p₀')
    values = np.concatenate(rows)
    from spc_core.statistics import empirical_p0

    p0 = empirical_p0(values, target_value, shift=shift)
    # Крайние значения ломают биномиальную модель; поджимаем в открытый
    # интервал, чтобы sign_step_distribution не падал.
    return float(min(max(p0, 1e-12), 1.0 - 1e-12))


def shift_to_delta(
    mu0: float,
    sigma: float,
    *,
    delta: float | None = None,
    mu1: float | None = None,
) -> float:
    """
    Перевести сдвиг в единицы σ: ``δ = (μ₁ − μ₀)/σ``.

    Задаётся ровно один из аргументов ``delta``/``mu1``.

    Parameters
    ----------
    mu0 : float
        Целевое значение карты ``μ₀``.
    sigma : float
        СКО процесса ``σ > 0``.
    delta : float, optional
        Сдвиг в единицах σ.
    mu1 : float, optional
        Сдвинутое положение процесса на реальной шкале.

    Returns
    -------
    float
        Сдвиг ``δ``.

    Raises
    ------
    ValueError
        Если заданы оба аргумента или ни одного, ``σ ≤ 0`` или
        ``μ₁ = μ₀``.
    """
    if delta is not None and mu1 is not None:
        raise ValueError('Задайте либо delta, либо target_value, но не оба сразу')
    if delta is None and mu1 is None:
        raise ValueError('Нужен delta или target_value (μ₁)')
    if not np.isfinite(sigma) or sigma <= 0:
        raise ValueError(f'СКО σ должно быть > 0, получено {sigma}')
    if delta is not None:
        return float(delta)
    value = (float(mu1) - float(mu0)) / float(sigma)
    if abs(value) <= 1e-15:
        raise ValueError(
            f'target_value совпадает с μ₀ = {mu0}: сдвиг δ = 0'
        )
    return float(value)
