"""
Общая логика перевода сдвига для методов ``design_*`` карт.

Задача модуля — свести входные параметры подбора к единому плану:

- ``μ₀`` **всегда** берётся из карты (``chart.target_value``), а не из
  аргументов подбора;
- пользователь задаёт **ровно один** сдвиг: либо ``delta`` в единицах σ,
  либо ``target_value`` (это ``μ₁`` — новое положение процесса);
- ``σ`` оценивается по данным карты, если не задана явно;
- ``p₀ = P(X ≥ μ₀)`` считается по данным карты; при ``μ₀`` вне медианы
  знаковая статистика смещена, и это надо передать в движок.

Соответствие определений: ``δ = (μ₁ − μ₀)/σ`` (Chakraborti & Graham, 2019,
§ 2.1.15, стр. 59–60).
"""

from __future__ import annotations

import warnings
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal

import numpy as np
import pandas as pd

from nonparametric_charts.utils.scales import (
    SigmaMethod,
    estimate_p0,
    estimate_process_sigma,
)

__all__ = [
    'ShiftPlan',
    'plan_shift',
    'chart_p0',
    'as_sequence',
    'scale_kwargs',
    'validate_direction',
    'ic_only_cusum_result',
    'ic_only_ewma_result',
]

ShiftMode = Literal['delta', 'mu1', 'ic']


@dataclass(frozen=True)
class ShiftPlan:
    """План подбора: ``μ₀``, ``σ`` и сдвиги в единицах σ.

    ``sigma = None`` означает, что σ оценить не удалось (например, данные
    вырождены) — тогда отчёт на реальной шкале недоступен, но подбор по
    ``δ`` остаётся возможным.
    """

    mu0: float
    sigma: float | None
    deltas: tuple[float, ...]
    ic_only: bool = False


def as_sequence(value: Any) -> tuple[Any, ...]:
    """Привести скаляр или последовательность к кортежу."""
    if value is None:
        return ()
    if np.isscalar(value) or isinstance(value, str):
        return (value,)
    return tuple(value)


def _all_close(values: Sequence[float], target: float) -> bool:
    return all(bool(np.isclose(float(value), float(target))) for value in values)


def _resolve_sigma(
    data: pd.DataFrame,
    sample_size: int,
    sigma: float | None,
    sigma_method: SigmaMethod,
) -> float | None:
    """СКО процесса: явное значение, иначе оценка по данным (или ``None``)."""
    if sigma is not None:
        value = float(sigma)
        if not np.isfinite(value) or value <= 0:
            raise ValueError(f'СКО σ должно быть > 0, получено {sigma}')
        return value
    try:
        return estimate_process_sigma(data, sample_size, method=sigma_method)
    except ValueError:
        # Данные вырождены (например, пробная карта из нулей): σ оценить
        # нельзя. Подбор по δ остаётся возможным, реальная шкала — нет.
        return None


def _degenerate(data: pd.DataFrame, sample_size: int) -> bool:
    """Данные без разброса (пробная карта из констант) — оценки не годятся."""
    try:
        frame = data.iloc[:, :sample_size]
        values = frame.to_numpy(dtype=float).ravel()
    except (ValueError, TypeError):
        return False
    values = values[np.isfinite(values)]
    if values.size < 2:
        return True
    return bool(float(values.max() - values.min()) <= 0.0)


def plan_shift(
    data: pd.DataFrame,
    sample_size: int,
    mu0: float,
    *,
    delta: Any = None,
    target_value: Any = None,
    sigma: float | None = None,
    sigma_method: SigmaMethod = 'pooled',
) -> ShiftPlan:
    """
    Свести входы подбора к плану ``(μ₀, σ, δ)``.

    Правила:

    - задан только ``delta`` — используется как есть;
    - задан только ``target_value`` (``μ₁``) и он **не** равен ``μ₀`` —
      ``δ = (μ₁ − μ₀)/σ``;
    - ``target_value`` совпадает с ``μ₀`` — предупреждение и режим
      «только IC» (``ic_only=True``): сдвиг не задан, подбирается лишь
      параметр под номинальную ``ARL_IC``;
    - заданы оба, и ``target_value`` совпадает с ``μ₀`` — предупреждение,
      ``target_value`` игнорируется, используется ``delta``;
    - заданы оба и они разные — ``ValueError`` (два разных сдвига);
    - не задано ничего — ``ValueError``.

    Parameters
    ----------
    data : pandas.DataFrame
        Данные карты (для оценки ``σ``, если она не задана).
    sample_size : int
        Размер подгруппы.
    mu0 : float
        Целевое значение карты.
    delta : float or sequence of float, optional
        Сдвиг в единицах σ.
    target_value : float or sequence of float, optional
        Сдвинутое положение ``μ₁`` на реальной шкале.
    sigma : float, optional
        СКО процесса; ``None`` — оценка по данным карты.
    sigma_method : {'pooled', 'overall', 'robust'}, default='pooled'
        Способ оценки ``σ``.

    Returns
    -------
    ShiftPlan
        ``μ₀``, ``σ``, сдвиги и признак режима «только IC».
    """
    has_delta = delta is not None
    has_target = target_value is not None

    if not has_delta and not has_target:
        raise ValueError(
            'Нужен сдвиг: delta (в единицах σ) или target_value (μ₁)'
        )

    delta_values = as_sequence(delta)
    target_values = as_sequence(target_value)

    if has_delta and has_target:
        if not _all_close(target_values, mu0):
            raise ValueError(
                'Задайте либо delta, либо target_value: это два разных '
                'сдвига. Если target_value — это μ₀ карты, уберите его.'
            )
        warnings.warn(
            'target_value совпадает с μ₀ карты: target_value игнорируется, '
            'используется delta',
            UserWarning,
            stacklevel=3,
        )
        target_values = ()

    if target_values and _all_close(target_values, mu0):
        warnings.warn(
            'target_value совпадает с μ₀ карты: сдвиг δ = 0. '
            'Будет подобран только параметр под номинальную ARL_IC; '
            'ARL_OOC не определена.',
            UserWarning,
            stacklevel=3,
        )
        return ShiftPlan(
            mu0=float(mu0),
            sigma=_resolve_sigma(data, sample_size, sigma, sigma_method),
            deltas=(0.0,),
            ic_only=True,
        )

    resolved_sigma = _resolve_sigma(data, sample_size, sigma, sigma_method)

    if target_values:
        if resolved_sigma is None:
            raise ValueError(
                'Для сдвига, заданного через target_value (μ₁), нужна σ: '
                'не удалось оценить её по данным карты. Задайте sigma явно '
                'или используйте delta в единицах σ.'
            )
        deltas = tuple(
            (float(value) - float(mu0)) / resolved_sigma
            for value in target_values
        )
    else:
        deltas = tuple(float(value) for value in delta_values)

    if not deltas:
        raise ValueError('Пустой список сдвигов')
    if any(value == 0 for value in deltas):
        raise ValueError(
            'Целевой сдвиг δ должен быть ≠ 0: в IC E[Z] = 0'
        )

    return ShiftPlan(
        mu0=float(mu0),
        sigma=resolved_sigma,
        deltas=deltas,
        ic_only=False,
    )


def chart_p0(
    data: pd.DataFrame,
    sample_size: int,
    mu0: float,
    statistic: str,
    *,
    tolerance: float = 1e-9,
    shift: float = 0.0,
) -> float | None:
    """
    ``p₀ = P(X > μ₀ + shift)`` для движка подбора.

    Возвращает ``None``, когда ``p₀ ≈ 0.5`` (штатный режим: ``μ₀`` —
    медиана), чтобы не менять точные книжные значения. Иначе — оценку по
    данным карты.

    ``shift`` — сдвиг порога в единицах данных (``shift·s`` для карты со
    сдвинутым целевым значением ``μ₀``).

    Для ``SR`` при ``p₀ ≠ 0.5`` выдаётся предупреждение: нулевое
    распределение знаковых рангов предполагает симметрию относительно
    ``μ₀`` (§ 4.2.1.2, стр. 196–197), и при смещённом ``μ₀`` оно уже не
    свободно от распределения.
    """
    try:
        p0 = estimate_p0(data, sample_size, mu0, shift=shift)
    except ValueError:
        # Нет данных (пробная карта) — считаем μ₀ медианой.
        return None
    if _degenerate(data, sample_size):
        # Пробная карта из констант (например, нули для получения ``n``):
        # оценка ``p₀`` по ней не несёт информации о процессе. Считаем
        # μ₀ медианой, иначе движок получит вырожденное ``p₀ ≈ 0``.
        return None
    if abs(p0 - 0.5) <= tolerance:
        return None
    if statistic.upper() == 'SR':
        warnings.warn(
            f'p₀ = {p0:.4f} ≠ 0.5: μ₀ не является медианой данных, а '
            'нулевое распределение SR предполагает симметрию относительно '
            'μ₀. Подбор SR будет приближённым — проверьте целевое значение.',
            UserWarning,
            stacklevel=3,
        )
        return None
    return float(p0)


#: Ключи ``kwargs``, которые понимает ``design_cusum_h``.
_CUSUM_H_KEYS = (
    'max_candidates', 'ic_rule', 'design_method', 'n_rep', 'seed', 'arl_tol',
)
#: Ключи ``kwargs``, которые понимает ``design_ewma_l``.
_EWMA_L_KEYS = (
    'nu', 'tol', 'design_method', 'n_rep', 'seed', 'arl_tol', 'max_refine',
)


def _pick(kwargs: dict[str, Any], keys: Sequence[str]) -> dict[str, Any]:
    """Оставить только известные ключи."""
    return {key: kwargs[key] for key in keys if key in kwargs}


def scale_kwargs(plan: ShiftPlan) -> dict[str, float]:
    """Аргументы отчёта на реальной шкале: ``target_value`` и ``sigma``.

    Движок принимает их только вместе, поэтому при неоценённой σ (``None``)
    словарь пуст: подбор идёт по δ, а ``μ = μ₀ + δ·σ`` не строится.
    """
    if plan.sigma is None:
        return {}
    return {'target_value': float(plan.mu0), 'sigma': float(plan.sigma)}


def validate_direction(plan: ShiftPlan, sided: str) -> None:
    """Проверить, что сдвиг направлен в сторону, которую ловит карта.

    Для ``sided='upper'`` нужен ``δ > 0``, для ``'lower'`` — ``δ < 0``;
    иначе карта смотрит не в ту сторону и подбор бессмыслен. Для ``'two'``
    годится любой знак.
    """
    if plan.ic_only or sided == 'two':
        return
    if sided not in {'upper', 'lower'}:
        raise ValueError(
            "sided должен быть 'two', 'upper' или 'lower', "
            f'получено {sided!r}'
        )
    wrong = [
        value for value in plan.deltas
        if (sided == 'upper' and value < 0) or (sided == 'lower' and value > 0)
    ]
    if wrong:
        raise ValueError(
            f"Односторонняя карта sided={sided!r} не обнаружит сдвиг "
            f"δ = {wrong[0]:g}: знак сдвига противоположен направлению "
            f"карты. Для sided='upper' нужен δ > 0, для 'lower' — δ < 0."
        )


def ic_only_cusum_result(
    chart: Any,
    target_arl: float,
    plan: ShiftPlan,
    statistic: str,
    sided: str,
    p0: float | None,
    kwargs: dict[str, Any],
):
    """
    Режим «сдвиг не задан»: подобрать только ``h`` под ``ARL_IC``.

    ``k`` берётся текущим у карты, ``ARL_OOC`` не определена (``NaN``).
    """
    import pandas as pd
    from spc_rl_design.run_length import (
        sign_step_distribution,
        signed_rank_step_distribution,
    )
    from spc_rl_design.run_length_design import DesignKHResult, design_cusum_h

    if statistic.upper() == 'SN':
        values, probabilities = sign_step_distribution(
            chart.sample_size,
            0.5 if p0 is None else float(p0),
        )
    else:
        values, probabilities = signed_rank_step_distribution(chart.sample_size)

    # Если μ₀ вне медианы, в IC есть дрейф E[Z₀] ≠ 0. Текущее k карты
    # может оказаться ниже него — тогда карта нестационарна и ARL_IC
    # номинала недостижима. Поднимаем k ровно на дрейф, сохраняя его
    # «референсный запас» над уровнем IC.
    drift = float(np.dot(np.asarray(values, dtype=float), probabilities))
    level = abs(drift) if sided == 'two' else (
        drift if sided == 'upper' else -drift
    )
    k_used = float(chart.k)
    drift_note = ''
    if k_used <= level + 1e-12:
        k_used = level + float(chart.k)
        drift_note = (
            f'; k поднято с {chart.k:g} до {k_used:g} на дрейф IC '
            f'E[Z₀] = {drift:g} (μ₀ вне медианы)'
        )

    design = design_cusum_h(
        values, probabilities, float(target_arl), k_used,
        sided=sided, statistic=statistic, n=chart.sample_size,
        **_pick(kwargs, _CUSUM_H_KEYS),
    )
    table = pd.DataFrame([{
        'k': k_used,
        'h': float(design.h),
        'arl_ic': float(design.arl),
        'arl_ooc': float('nan'),
        'relative_error_ic': float(design.relative_error),
        'feasible': bool(design.relative_error <= 0.10),
    }])
    note = (
        'сдвиг не задан (target_value = μ₀): подобран только h под '
        'номинальную ARL_IC при текущем k; ARL_OOC не определена'
    )
    if design.note:
        note = f'{note}; {design.note}'
    note = f'{note}{drift_note}'
    return DesignKHResult(
        k=k_used,
        h=float(design.h),
        arl_ic=float(design.arl),
        arl_ooc=float('nan'),
        target_arl=float(target_arl),
        deltas=(0.0,),
        statistic=statistic,
        sided=sided,
        distribution='normal',
        n=chart.sample_size,
        n_k=1,
        n_evaluated=int(design.n_evaluated),
        ooc_by_delta={0.0: float('nan')},
        table=table,
        note=note,
        method=design.method,
        engine=design.engine,
        target_value=None if plan.sigma is None else float(plan.mu0),
        sigma=None if plan.sigma is None else float(plan.sigma),
    )


def ic_only_ewma_result(
    chart: Any,
    target_arl: float,
    plan: ShiftPlan,
    statistic: str,
    sided: str,
    p0: float | None,
    kwargs: dict[str, Any],
):
    """
    Режим «сдвиг не задан»: подобрать только ``L`` под ``ARL_IC``.

    ``λ`` берётся текущим у карты, ``ARL_OOC`` не определена (``NaN``).
    """
    from spc_rl_design.run_length import (
        sign_step_distribution,
        signed_rank_step_distribution,
    )
    from spc_rl_design.run_length_design import (
        EwmaDesignLambdaResult,
        _ewma_center,
        _ewma_sigma,
        design_ewma_l,
    )

    n = chart.sample_size
    probability = 0.5 if p0 is None else float(p0)
    if statistic.upper() == 'SN':
        values, probabilities = sign_step_distribution(n, probability)
        stat_sigma = _ewma_sigma('SN', n, probability)
        center = _ewma_center('SN', n, probability)
    else:
        values, probabilities = signed_rank_step_distribution(n)
        stat_sigma = _ewma_sigma('SR', n)
        center = 0.0

    design = design_ewma_l(
        values, probabilities, float(chart.lam), float(target_arl),
        sigma=stat_sigma, sided=sided, statistic=statistic, n=n,
        p=probability, center=center,
        **_pick(kwargs, _EWMA_L_KEYS),
    )
    note = (
        'сдвиг не задан (target_value = μ₀): подобран только L под '
        'номинальную ARL_IC при текущем λ; ARL_OOC не определена'
    )
    if design.note:
        note = f'{note}; {design.note}'
    return EwmaDesignLambdaResult(
        lam=float(chart.lam),
        L=float(design.L),
        arl_ic=float(design.arl),
        arl_ooc=float('nan'),
        target_arl=float(target_arl),
        delta=0.0,
        sided=sided,
        statistic=statistic,
        n=n,
        nu=int(design.nu),
        table=({
            'lam': float(chart.lam),
            'L': float(design.L),
            'arl_ic': float(design.arl),
            'arl_ooc': float('nan'),
            'feasible': bool(design.relative_error <= 0.10),
            'nu': int(design.nu),
            'note': design.note,
        },),
        note=note,
        method=design.method,
        engine=design.engine,
        target_value=None if plan.sigma is None else float(plan.mu0),
        sigma=None if plan.sigma is None else float(plan.sigma),
        ooc_by_delta={0.0: float('nan')},
    )
