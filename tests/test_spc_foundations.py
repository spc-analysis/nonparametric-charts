"""Тесты основ SPC (глава 2 книги Chakraborti & Graham, 2019).

Проверяются:

- k-сигма и вероятностные границы, в том числе примеры 2.3 и 2.4;
- вероятности ошибок I и II рода (табл. 2.1, стр. 39);
- геометрическое распределение длины серии и номиналы ``ARL``/``MRL``
  (стр. 45–47);
- ``FAP``, ``ANSS``, ``ANOS``, ``ATS``, ``I`` (стр. 40–50);
- OC-кривые и правило «``β`` уменьшается с ростом ``δ``» (стр. 50–51);
- переменные объёмы выборки и стандартизация — пример 2.2 (стр. 52–59);
- размер сдвига ``δ`` (стр. 59–60).
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest
from scipy import stats

from spc_core.foundations import (
    ARL_IC_INDUSTRY,
    FAR_INDUSTRY,
    MRL_IC_INDUSTRY,
    ControlLimits,
    chart_performance,
    control_limits,
    effect_size,
    false_alarm_probability,
    false_alarm_rate,
    geometric_run_length,
    k_sigma_limits,
    oc_curve,
    oc_curve_normal,
    probability_limits,
    signal_probability,
    standardized_limits,
    standardized_statistics,
    variable_sample_limits,
)

# Таблица 2.2 (стр. 53): индивидуальные измерения 15 подгрупп с переменными
# объёмами выборки (NaN — отсутствующее измерение).
TABLE_2_2 = [
    [0.46, 2.80, 7.87, np.nan, np.nan],
    [9.68, 5.60, 2.10, 9.14, 2.02],
    [6.18, 4.93, 5.27, 7.54, np.nan],
    [3.94, 5.53, 5.32, 4.33, 4.63],
    [6.43, 7.93, 3.92, 8.64, np.nan],
    [5.81, 0.89, 5.50, 2.85, 3.98],
    [1.96, 6.00, 5.65, np.nan, np.nan],
    [1.37, 1.28, 7.17, 3.74, 6.93],
    [7.94, 4.01, 4.69, 7.65, np.nan],
    [8.33, 5.75, 6.01, 4.57, np.nan],
    [3.59, 1.41, 2.34, 9.71, 4.57],
    [4.11, 7.43, 3.50, 7.64, 0.66],
    [8.77, 5.53, 6.37, 9.50, np.nan],
    [4.97, 6.00, 8.62, 2.73, np.nan],
    [4.81, 3.40, 8.29, 5.20, 5.37],
]
# ВНИМАНИЕ: в табл. 2.2 (стр. 53) для 12-й подгруппы напечатано 7.68, но
# книжное среднее 4.676 требует 7.64 (2·4.676 − 4.11 − 3.50 − 0.66 = 7.64).
# Остальные столбцы (n_i, X̄_i, LCL_i, UCL_i, Z_i) воспроизводятся точно.
SIZES_2_2 = [3, 5, 4, 5, 4, 5, 3, 5, 4, 4, 5, 5, 4, 4, 5]
MEANS_2_2 = [
    3.710, 5.708, 5.980, 4.750, 6.730,
    3.806, 4.537, 4.098, 6.073, 6.165,
    4.324, 4.676, 7.543, 5.580, 5.414,
]
LCL_2_3 = [
    1.536, 2.317, 2.000, 2.317, 2.000,
    2.317, 1.536, 2.317, 2.000, 2.000,
    2.317, 2.317, 2.000, 2.000, 2.317,
]
UCL_2_3 = [
    8.464, 7.683, 8.000, 7.683, 8.000,
    7.683, 8.464, 7.683, 8.000, 8.000,
    7.683, 7.683, 8.000, 8.000, 7.683,
]
Z_2_4 = [
    -1.117, 0.792, 0.980, -0.280, 1.730,
    -1.335, -0.401, -1.008, 1.073, 1.165,
    -0.756, -0.362, 2.543, 0.580, 0.463,
]


# --------------------------------------------------------------------------- #
#  Контрольные границы (§ 2.1.2, § 2.1.16)
# --------------------------------------------------------------------------- #

def test_k_sigma_limits_equation_2_1():
    """Ур. 2.1 (стр. 29): UCL/CL/LCL = μ ± kσ."""
    limits = k_sigma_limits(mu=5.0, sigma=2.0, k=3.0)
    assert limits.cl == 5.0
    assert limits.ucl == pytest.approx(11.0)
    assert limits.lcl == pytest.approx(-1.0)
    assert limits.sided == 'two'


def test_k_sigma_limits_validate_arguments():
    with pytest.raises(ValueError):
        k_sigma_limits(0.0, sigma=0.0)
    with pytest.raises(ValueError):
        k_sigma_limits(0.0, sigma=1.0, k=-1.0)


def test_probability_limits_equal_tails_match_3sigma():
    """Стр. 61: FAR = 0.0027 ⇔ k = 3.0 (99.73 %-ные границы)."""
    limits = probability_limits(0.0, 1.0, far=0.0027)
    # z_{0.99865} = 2.99997: точное значение двусторонней FAR = 0.0027.
    assert limits.k_upper == pytest.approx(3.0, abs=1e-3)
    assert limits.k_lower == pytest.approx(3.0, abs=1e-3)
    assert limits.far == pytest.approx(0.0027)


def test_probability_limits_far_001_matches_258():
    """Стр. 61: для FAR = 0.01 получается k = 2.58."""
    limits = probability_limits(0.0, 1.0, far=0.01)
    assert limits.k_upper == pytest.approx(2.58, abs=0.005)


def test_probability_limits_example_2_3_unequal_tails():
    """Пример 2.3 (стр. 61): α_L = 0.0015, α_U = 0.0005 → 2.97 и 3.29."""
    limits = probability_limits(
        0.0, 1.0, far_lower=0.0015, far_upper=0.0005
    )
    assert limits.far == pytest.approx(0.002)
    assert limits.k_lower == pytest.approx(2.968, abs=5e-4)
    assert limits.k_upper == pytest.approx(3.291, abs=5e-4)
    # LCL ближе к CL, чем UCL (восходящий сдвиг опаснее, стр. 62).
    assert abs(limits.lcl) < limits.ucl


def test_probability_limits_example_2_4_one_sided_upper():
    """Пример 2.4 (стр. 62): α_U = 0.0025 → UCL = μ + 2.81σ, LCL нет."""
    limits = probability_limits(0.0, 1.0, far_lower=0.0, far_upper=0.0025)
    assert limits.lcl is None
    assert limits.ucl == pytest.approx(2.807, abs=1e-3)
    assert limits.sided == 'upper'
    assert limits.far == pytest.approx(0.0025)


def test_probability_limits_one_sided_lower():
    limits = probability_limits(0.0, 1.0, far_lower=0.0025, far_upper=0.0)
    assert limits.ucl is None
    assert limits.sided == 'lower'
    assert limits.lcl == pytest.approx(-2.807, abs=1e-3)


def test_probability_limits_single_tail_defaults_other_tail():
    """Задан только один хвост — второй дополняет то же α."""
    limits = probability_limits(0.0, 1.0, far=0.01, far_upper=0.001)
    assert limits.far_lower == pytest.approx(0.009)
    assert limits.far_upper == pytest.approx(0.001)


def test_probability_limits_skewed_distribution():
    """Стр. 61–62: для асимметричной статистики границы несимметричны.

    ``T ~ χ²(5)``; ``μ_T = 5``, ``σ_T = √10``. Равные хвосты по 0.05
    дают разные расстояния до границ.
    """
    df = 5
    mu, sigma = float(df), math.sqrt(2.0 * df)

    def ppf(q: float) -> float:
        # Квантильная функция исходной статистики T ~ χ²(5).
        return float(stats.chi2.ppf(q, df))

    limits = probability_limits(
        mu, sigma, far=0.10, distribution='custom', ppf=ppf
    )
    assert limits.ucl is not None and limits.lcl is not None
    # Равные хвосты по 0.05 → границы — квантили χ²(0.05) и χ²(0.95).
    assert limits.lcl == pytest.approx(stats.chi2.ppf(0.05, df))
    assert limits.ucl == pytest.approx(stats.chi2.ppf(0.95, df))
    # Расстояния до границ разные: распределение асимметрично
    # (χ²(5) скошено вправо, UCL дальше от CL, чем LCL).
    assert not math.isclose(limits.k_upper, limits.k_lower, rel_tol=1e-3)
    # Достигнутая FAR = хвост выше UCL + хвост ниже LCL.
    far = float(stats.chi2.sf(limits.ucl, df) + stats.chi2.cdf(limits.lcl, df))
    assert abs(far - 0.10) <= 1e-9, f'FAR = {far!r}'


def test_probability_limits_validate_arguments():
    with pytest.raises(ValueError):
        probability_limits(0.0, 1.0, far=0.0)
    with pytest.raises(ValueError):
        probability_limits(0.0, 1.0, far_lower=0.0, far_upper=0.0)
    with pytest.raises(ValueError):
        probability_limits(0.0, 1.0, far_lower=-0.001)
    with pytest.raises(ValueError):
        probability_limits(0.0, 1.0, distribution='custom')
    with pytest.raises(ValueError):
        probability_limits(0.0, 1.0, distribution='poisson')


def test_control_limits_dispatcher():
    a = control_limits(0.0, 1.0, method='k_sigma', k=3.0)
    b = control_limits(0.0, 1.0, method='probability', far=0.0027)
    assert a.ucl == pytest.approx(3.0)
    assert b.ucl == pytest.approx(3.0, abs=1e-3)
    with pytest.raises(ValueError):
        control_limits(0.0, 1.0, method='whatever')


def test_control_limits_far_property_sums_tails():
    limits = ControlLimits(
        cl=0.0, ucl=3.29, lcl=-2.97, k_upper=3.29, k_lower=2.97,
        far_upper=0.0005, far_lower=0.0015,
    )
    assert limits.far == pytest.approx(0.002)
    assert limits.sided == 'two'


# --------------------------------------------------------------------------- #
#  Вероятности ошибок и размер сдвига (§ 2.1.10, § 2.1.15)
# --------------------------------------------------------------------------- #

def test_effect_size_normalizes_by_sigma():
    """Стр. 59–60: δ = |μ₁ − μ₀|/σ₀; у процессов A и B δ одинаков."""
    assert effect_size(11.0, 10.0, 1.0) == pytest.approx(1.0)
    assert effect_size(12.0, 10.0, 2.0) == pytest.approx(1.0)
    assert effect_size(10.0, 10.0, 2.0) == 0.0
    with pytest.raises(ValueError):
        effect_size(1.0, 0.0, 0.0)


def test_false_alarm_rate_matches_far_of_3sigma_chart():
    """3-сигма карта: FAR ≈ 0.0027 (стр. 39)."""
    limits = k_sigma_limits(0.0, 1.0, 3.0)
    assert false_alarm_rate(0.0, limits) == pytest.approx(0.0027, abs=1e-3)


def test_beta_risk_decreases_when_limits_widen():
    """Стр. 39: расширение границ уменьшает FAR и увеличивает β."""
    narrow = k_sigma_limits(0.0, 1.0, 2.0)
    wide = k_sigma_limits(0.0, 1.0, 3.0)
    far_narrow = false_alarm_rate(0.0, narrow)
    far_wide = false_alarm_rate(0.0, wide)
    beta_narrow = false_alarm_rate(1.0, narrow, shifted=True)
    beta_wide = false_alarm_rate(1.0, wide, shifted=True)
    assert far_wide < far_narrow
    assert beta_wide > beta_narrow


def test_beta_risk_closed_form():
    """Правый сдвиг: β = Φ((UCL − μ₁)/σ) — нижняя верхняя вероятность.

    Симметричная 3-сигма карта, ``μ₁ = 1``: β = Φ(2) = 0.9772.
    """
    limits = k_sigma_limits(0.0, 1.0, 3.0)
    assert false_alarm_rate(1.0, limits, shifted=True) == pytest.approx(
        stats.norm.cdf(2.0), abs=1e-3
    )


def test_one_sided_beta_risk():
    """Односторонняя карта: ``β = Φ((UCL − μ₁)/σ)``, ``LCL`` отсутствует."""
    limits = probability_limits(0.0, 1.0, far_lower=0.0, far_upper=0.0025)
    expected = stats.norm.cdf(2.807 - 1.0)
    assert false_alarm_rate(1.0, limits, shifted=True) == pytest.approx(
        expected, abs=1e-3
    )
    # Нижняя ветвь: β = 1 − Φ((LCL − μ₁)/σ).
    lower = probability_limits(0.0, 1.0, far_lower=0.0025, far_upper=0.0)
    expected_lower = 1.0 - stats.norm.cdf(-2.807 - 1.0)
    assert false_alarm_rate(1.0, lower, shifted=True) == pytest.approx(
        expected_lower, abs=1e-3
    )


# --------------------------------------------------------------------------- #
#  Длина серии (§ 2.1.12)
# --------------------------------------------------------------------------- #

def test_geometric_run_length_book_nominals():
    """Стр. 45–47: ARL = 370 → MRL = 256.37; ARL = 500 → MRL = 346.2."""
    rl370 = geometric_run_length(1.0 / 370.0)
    rl_book = geometric_run_length(0.0027)
    rl500 = geometric_run_length(0.002)

    assert rl370.arl == pytest.approx(370.0)
    assert rl_book.mrl == pytest.approx(256.37, abs=0.01)
    assert rl500.mrl == pytest.approx(346.2, abs=0.05)


def test_geometric_run_length_cdf_formula():
    """P(N ≤ t) = 1 − (1 − p)^t (стр. 47)."""
    p = 0.05
    rl = geometric_run_length(p)
    for t in (1, 2, 5, 10):
        assert rl.cdf[t - 1] == pytest.approx(1.0 - (1.0 - p) ** t)
    assert rl.pmf[0] == pytest.approx(p)
    assert rl.pmf.sum(axis=0) == pytest.approx(rl.cdf[-1], abs=1e-9)


def test_geometric_run_length_moments():
    """ARL = 1/p, SDRL = √(1 − p)/p (стр. 40–42, 46)."""
    p = 0.01
    rl = geometric_run_length(p)
    assert rl.arl == pytest.approx(100.0)
    assert rl.sdrl == pytest.approx(math.sqrt(1 - p) / p)


def test_geometric_run_length_percentiles_are_consistent():
    rl = geometric_run_length(0.0027)
    for q, t in rl.percentiles.items():
        assert 1.0 - (1.0 - 0.0027) ** t >= q
        if t > 1:
            assert 1.0 - (1.0 - 0.0027) ** (t - 1) < q


def test_geometric_run_length_extra_performance_measures():
    """ANSS/ANOS/ATS/I (стр. 48–50)."""
    rl = geometric_run_length(0.002, n=5, l=7.0)
    assert rl.anss == pytest.approx(rl.arl)
    assert rl.anos == pytest.approx(5.0 * rl.arl)
    assert rl.ats == pytest.approx(7.0 * rl.arl)
    assert rl.inspected == pytest.approx(5.0 * rl.arl)

    without = geometric_run_length(0.002)
    with pytest.raises(ValueError):
        _ = without.anos
    with pytest.raises(ValueError):
        _ = without.ats


def test_geometric_run_length_validate_arguments():
    with pytest.raises(ValueError):
        geometric_run_length(0.0)
    with pytest.raises(ValueError):
        geometric_run_length(1.5)
    with pytest.raises(ValueError):
        geometric_run_length(0.01, n=0)


def test_false_alarm_probability_phase_one():
    """FAP = 1 − (1 − FAR)^m (стр. 40)."""
    assert false_alarm_probability(0.0027, 1) == pytest.approx(0.0027)
    assert false_alarm_probability(0.0027, 25) == pytest.approx(
        1.0 - (1.0 - 0.0027) ** 25
    )
    # FAP растёт с числом подгрупп.
    assert false_alarm_probability(0.0027, 300) > false_alarm_probability(
        0.0027, 25
    )
    with pytest.raises(ValueError):
        false_alarm_probability(0.0027, 0)


def test_chart_performance_note_2_1():
    """Note 2.1 (стр. 47): при ARL = 500 около 63 % длин серий < ARL."""
    perf = chart_performance(1.0 / 500.0, n=5, l=1.0)
    assert perf['ARL'] == pytest.approx(500.0)
    assert perf['P63'] < 500.0
    assert perf['P63'] / perf['ARL'] > 0.95
    assert perf['MRL'] == pytest.approx(346.2, abs=0.5)
    assert perf['ANOS'] == pytest.approx(2500.0)
    assert perf['I'] == pytest.approx(2500.0)
    assert perf['ATS'] == pytest.approx(500.0)
    for key in ('P5', 'P25', 'P50', 'P75', 'P95'):
        assert key in perf


def test_industry_nominal_constants():
    """Стр. 45–47: отраслевые номиналы."""
    assert FAR_INDUSTRY == pytest.approx(0.0027, abs=1e-5)
    assert ARL_IC_INDUSTRY == pytest.approx(370.0)
    assert MRL_IC_INDUSTRY == pytest.approx(256.12, abs=0.01)


# --------------------------------------------------------------------------- #
#  OC-кривые (§ 2.1.13)
# --------------------------------------------------------------------------- #

def test_oc_curve_normal_starts_at_one_minus_far():
    """β(0) = 1 − FAR; сигнал растёт с δ (стр. 50–51)."""
    frame = oc_curve_normal(k_sigma_limits(0.0, 1.0, 3.0), [0.0, 1.0, 2.0, 3.0])
    assert frame['beta'].iloc[0] == pytest.approx(1.0 - 0.0027, abs=5e-3)
    assert frame['signal'].is_monotonic_increasing
    assert frame['signal'].iloc[-1] == pytest.approx(0.5, abs=0.01)


def test_oc_curve_beta_plus_signal_equals_one():
    frame = oc_curve(lambda d: 1.0 / (1.0 + d), [0.0, 1.0, 2.0])
    assert np.allclose(frame['beta'] + frame['signal'], 1.0)
    assert frame['distribution'].eq('normal').all()


def test_signal_probability_matches_far_at_zero_shift():
    limits = k_sigma_limits(0.0, 1.0, 3.0)
    assert signal_probability(limits, 0.0) == pytest.approx(0.0027, abs=1e-3)


def test_signal_probability_three_sigma_at_one_sigma_shift():
    """Симметричная 3-сигма карта при сдвиге δ = 1 — около 0.023."""
    limits = standardized_limits(3.0)
    value = signal_probability(limits, 1.0)
    expected = stats.norm.sf(3 - 1) + stats.norm.cdf(-3 - 1)
    assert value == pytest.approx(expected)


# --------------------------------------------------------------------------- #
#  Переменные объёмы выборки и стандартизация (пример 2.2)
# --------------------------------------------------------------------------- #

def test_example_2_2_column_b_and_c():
    """Табл. 2.2 (стр. 53): объёмы подгрупп и выборочные средние."""
    means = np.nanmean(np.asarray(TABLE_2_2, dtype=float), axis=1)
    sizes = np.sum(~np.isnan(np.asarray(TABLE_2_2, dtype=float)), axis=1)
    assert sizes.tolist() == SIZES_2_2
    # Средние сходятся с табл. 2.2 до 3 знаков, кроме подгрупп 9 и 13
    # (книга округляет 6.0725 и 7.5425 вверх — эффект «половинки»).
    assert np.allclose(means, MEANS_2_2, atol=1e-2)


def test_example_2_2_variable_limits_table_2_3():
    """Табл. 2.3 (стр. 54): переменные границы μ₀ ± 3σ₀/√n_i."""
    frame = variable_sample_limits(SIZES_2_2, 5.0, 2.0, method='exact')
    assert np.allclose(np.round(frame['lcl'], 3), LCL_2_3)
    assert np.allclose(np.round(frame['ucl'], 3), UCL_2_3)


def test_example_2_2_average_sample_size():
    """Стр. 52–53: n̄ = 4.33 ≈ 4 ⇒ постоянные границы 2 и 8."""
    mean_size = float(np.mean(SIZES_2_2))
    assert mean_size == pytest.approx(4.33, abs=0.01)

    frame = variable_sample_limits(SIZES_2_2, 5.0, 2.0, method='average')
    ucl = frame['ucl'].iloc[0]
    lcl = frame['lcl'].iloc[0]
    # С точным n̄ = 4.33 границы 5 ± 3·2/√4.33 = 7.88 и 2.12; книжные
    # 2 и 8 (стр. 53) — результат округления n̄ ≈ 4.
    assert ucl == pytest.approx(5.0 + 3.0 * 2.0 / math.sqrt(mean_size))
    assert lcl == pytest.approx(5.0 - 3.0 * 2.0 / math.sqrt(mean_size))
    # Границы постоянны для всех подгрупп.
    assert frame['ucl'].nunique() == 1


def test_example_2_2_standardized_statistics_table_2_4():
    """Табл. 2.4 (стр. 57): Z_i = (X̄_i − μ₀)/(σ₀/√n_i)."""
    z = standardized_statistics(MEANS_2_2, SIZES_2_2, 5.0, 2.0)
    assert np.allclose(np.round(z, 3), Z_2_4)


def test_example_2_2_standardized_limits_constant():
    """Стр. 55–59: у стандартизованной карты границы постоянны ±3."""
    limits = standardized_limits(3.0)
    assert limits.lcl == -3.0 and limits.ucl == 3.0 and limits.cl == 0.0

    frame = variable_sample_limits(SIZES_2_2, 5.0, 2.0, method='standardized')
    assert frame['ucl'].nunique() == 1
    assert frame['ucl'].iloc[0] == pytest.approx(3.0)


def test_example_2_2_all_points_inside_limits():
    """Стр. 53–59: все точки примера 2.2 внутри границ."""
    frame = variable_sample_limits(SIZES_2_2, 5.0, 2.0, method='exact')
    means = np.asarray(MEANS_2_2)
    assert np.all(means < frame['ucl'].to_numpy())
    assert np.all(means > frame['lcl'].to_numpy())

    z = standardized_statistics(MEANS_2_2, SIZES_2_2, 5.0, 2.0)
    assert np.all(np.abs(z) <= 3.0)


def test_variable_sample_limits_validation():
    with pytest.raises(ValueError):
        variable_sample_limits([], 0.0, 1.0)
    with pytest.raises(ValueError):
        variable_sample_limits([0, 5], 0.0, 1.0)
    with pytest.raises(ValueError):
        variable_sample_limits([5], 0.0, 1.0, method='median')


def test_standardized_statistics_validation():
    with pytest.raises(ValueError):
        standardized_statistics([1.0, 2.0], [5], 0.0, 1.0)
    with pytest.raises(ValueError):
        standardized_statistics([1.0], [0], 0.0, 1.0)


# --------------------------------------------------------------------------- #
#  Интеграция с картами гл. 4
# --------------------------------------------------------------------------- #

def _sign_chart():
    from nonparametric_charts.charts import SignChart

    rng = np.random.default_rng(2026)
    data = pd.DataFrame(rng.normal(size=(30, 10)))
    chart = SignChart(data, sample_size=10, target_value=0.0)
    chart.calculate_limits()
    return chart


def test_sign_chart_run_length_is_geometric():
    chart = _sign_chart()
    result = chart.run_length()
    assert result.method == 'geometric'
    assert result.arl == pytest.approx(1.0 / chart.control_limits['FAR'])
    assert result.p == pytest.approx(chart.control_limits['FAR'])
    # MRL книги — ln 0.5 / ln(1 − FAR) (стр. 47).
    assert result.mrl == pytest.approx(
        math.log(0.5) / math.log(1.0 - chart.control_limits['FAR'])
    )


def test_sign_chart_fap_and_oc_curve():
    chart = _sign_chart()
    far = chart.control_limits['FAR']
    assert chart.false_alarm_probability(25) == pytest.approx(
        1.0 - (1.0 - far) ** 25
    )
    frame = chart.oc_curve([0.0, 1.0, 2.0])
    assert frame['signal'].iloc[0] == pytest.approx(far, rel=1e-6)
    assert frame['signal'].is_monotonic_increasing


def test_signed_rank_chart_run_length_and_oc_curve():
    from nonparametric_charts.charts import SignedRankChart

    rng = np.random.default_rng(7)
    data = pd.DataFrame(rng.normal(size=(20, 4)))
    chart = SignedRankChart(data, sample_size=4, target_value=0.0)
    chart.calculate_limits()

    result = chart.run_length(l=3.0)
    assert result.ats == pytest.approx(3.0 * result.arl)

    frame = chart.oc_curve([0.0, 1.0], method='exact')
    assert frame['signal'].iloc[0] == pytest.approx(
        chart.control_limits['FAR'], rel=1e-6
    )
    assert frame['signal'].iloc[1] > frame['signal'].iloc[0]
