"""Интеграция карт ``nonparametric_charts`` с пакетом ``spc_rl_design``.

Сами движки (марковская цепь, Монте-Карло) и слой подбора тестируются в
репозитории ``spc-rl-design``. Здесь проверяется только стык:

- методы карт ``run_length``, ``design_h``, ``design_kh`` передают
  параметры карты (``sample_size``, ``target_value``, ``k``, ``h``) в
  движок;
- подбор ``a`` совпадает с константой класса ``SignedRankChart``;
- исторические пути импорта ``nonparametric_charts.utils.*`` отдают те же
  объекты, что и ``spc_rl_design``.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from spc_rl_design import design_signed_rank_a

from nonparametric_charts.charts.cusum_chart import CusumSignChart
from nonparametric_charts.charts.cusum_chart import (
    CusumSignedRankChart,
)


def _frame(rows: list[list[float]], n: int) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=[f'x{i}' for i in range(1, n + 1)])


# --------------------------------------------------------------------------- #
#  Методы карт передают свои параметры в движок
# --------------------------------------------------------------------------- #

def test_sign_chart_run_length_uses_chart_parameters() -> None:
    """``CusumSignChart.run_length`` берёт ``n``, ``k``, ``h`` из карты."""
    rows = [[1.0, 1.0, 1.0, 1.0, -1.0]] * 5
    chart = CusumSignChart(
        _frame(rows, 5), sample_size=5, target_value=0.0, k=1.0, h=4.0,
    )
    result = chart.run_length(sided='upper')
    assert result.arl == pytest.approx(16.615, abs=1e-3)


def test_signed_rank_chart_run_length_uses_chart_parameters() -> None:
    """``CusumSignedRankChart.run_length`` берёт ``n``, ``k``, ``h`` из карты."""
    rows = [[1.0, 2.0, 3.0, 4.0]] * 5
    chart = CusumSignedRankChart(
        _frame(rows, 4), sample_size=4, target_value=0.0, k=2.0, h=6.0,
    )
    result = chart.run_length(sided='upper')
    assert result.arl == pytest.approx(6.8085, abs=1e-3)


def test_chart_design_h_uses_chart_parameters() -> None:
    """``design_h()`` у карт подбирает ``h`` при своих ``n`` и ``k``."""
    rows = [[1.0, 1.0, 1.0, 1.0, -1.0]] * 5
    sign_chart = CusumSignChart(
        _frame(rows, 5), sample_size=5, target_value=0.0, k=1.0, h=4.0,
    )
    sign_result = sign_chart.design_h(16.62, sided='upper')
    assert sign_result.h == pytest.approx(4.0)

    rows = [[1.0, 2.0, 3.0, 4.0]] * 5
    rank_chart = CusumSignedRankChart(
        _frame(rows, 4), sample_size=4, target_value=0.0, k=2.0, h=6.0,
    )
    rank_result = rank_chart.design_h(6.809, sided='upper')
    assert rank_result.h == pytest.approx(6.0)


def test_chart_design_kh_uses_chart_size() -> None:
    """Метод ``design_kh()`` у карт использует ``sample_size`` карты."""
    rows = [[1.0, 1.0, 1.0, 1.0, -1.0]] * 5
    sign_chart = CusumSignChart(
        _frame(rows, 5), sample_size=5, target_value=0.0, k=1.0, h=4.0,
    )
    sign_result = sign_chart.design_kh(500, 1.0)
    assert sign_result.n == 5
    assert sign_result.statistic == 'SN'

    rows = [[1.0, 2.0, 3.0, 4.0]] * 5
    rank_chart = CusumSignedRankChart(
        _frame(rows, 4), sample_size=4, target_value=0.0, k=2.0, h=6.0,
    )
    rank_result = rank_chart.design_kh(500, 1.0)
    assert rank_result.n == 4
    assert rank_result.statistic == 'SR'


def test_shewhart_signed_rank_matches_chart_class() -> None:
    """Подбор ``a`` совпадает с константой класса ``SignedRankChart``."""
    from nonparametric_charts.charts.shewhart_chart import SignedRankChart

    n = 20
    data = pd.DataFrame(np.zeros((3, n)))
    chart = SignedRankChart(data, n)
    chart.calculate_limits()
    assert design_signed_rank_a(n, chart.far0).a == chart.control_limits['a_value']


# --------------------------------------------------------------------------- #
#  Исторические пути импорта
# --------------------------------------------------------------------------- #

def test_utils_run_length_reexports_new_package() -> None:
    """``nonparametric_charts.utils.run_length`` — тот же модуль движка."""
    from spc_rl_design import run_length as new

    from nonparametric_charts.utils import run_length as old

    assert old.cusum_run_length is new.cusum_run_length
    assert old.RunLengthResult is new.RunLengthResult
    assert old._cusum_arl is new._cusum_arl


def test_utils_run_length_design_reexports_new_package() -> None:
    """``nonparametric_charts.utils.run_length_design`` — тот же модуль."""
    from spc_rl_design import run_length_design as new

    from nonparametric_charts.utils import run_length_design as old

    assert old.design_h is new.design_h
    assert old.design_kh is new.design_kh
    assert old.design_ewma_L is new.design_ewma_L
    assert old._lattice_step is new._lattice_step


def test_utils_shewhart_and_design_reexports() -> None:
    """Псевдонимы ``shewhart_design`` и ``design_methods`` тоже работают."""
    from spc_rl_design import design as new_design
    from spc_rl_design import shewhart_design as new_shewhart

    from nonparametric_charts.utils import design_methods as old_design
    from nonparametric_charts.utils import shewhart_design as old_shewhart

    assert old_design.DESIGN_METHODS == new_design.DESIGN_METHODS
    assert old_shewhart.design_sign_a is new_shewhart.design_sign_a


# --------------------------------------------------------------------------- #
#  μ₀ из карты, сдвиг как μ₁ или δ
# --------------------------------------------------------------------------- #

def test_chart_design_kh_mu0_from_chart() -> None:
    """``design_kh`` берёт μ₀ из карты и переводит ``target_value`` в δ."""
    rng = np.random.default_rng(7)
    data = pd.DataFrame(rng.normal(10.0, 2.0, (20, 5)))
    chart = CusumSignChart(data, 5)
    mu0 = chart.target_value

    result = chart.design_kh(500, delta=1.0)
    assert result.target_value == pytest.approx(mu0)
    assert result.deltas == pytest.approx((1.0,))

    sigma = result.sigma
    by_mu1 = chart.design_kh(500, target_value=mu0 + sigma)
    assert by_mu1.deltas == pytest.approx((1.0,))
    assert (by_mu1.k, by_mu1.h) == (result.k, result.h)


def test_chart_design_kh_target_equal_mu0_warns() -> None:
    """``target_value == μ₀`` — предупреждение и подбор только ``h``."""
    # μ₀ = 0 — медиана данных (2 плюса, 2 минуса, 1 ноль): p₀ = 0.5,
    # дрейфа в IC нет, k карты сохраняется.
    rows = [[1.0, 1.0, -1.0, -1.0, 0.0]] * 5
    chart = CusumSignChart(
        _frame(rows, 5), sample_size=5, target_value=0.0, k=1.0, h=4.0,
    )
    with pytest.warns(UserWarning, match='совпадает с μ₀'):
        result = chart.design_kh(500, target_value=0.0)
    assert result.k == pytest.approx(chart.k)
    assert result.deltas == (0.0,)
    assert np.isnan(result.arl_ooc)
    assert 'сдвиг не задан' in result.note


def test_chart_design_kh_ic_only_raises_k_above_drift() -> None:
    """Если μ₀ вне медианы, k поднимается над дрейфом ``E[Z₀]``."""
    rows = [[1.0, 1.0, 1.0, 1.0, -1.0]] * 5  # p₀ = 0.8, E[Z₀] = 3
    chart = CusumSignChart(
        _frame(rows, 5), sample_size=5, target_value=0.0, k=1.0, h=4.0,
    )
    with pytest.warns(UserWarning, match='совпадает с μ₀'):
        result = chart.design_kh(500, target_value=0.0)
    assert result.k == pytest.approx(chart.k + 3.0)
    assert 'дрейф IC' in result.note
    assert np.isnan(result.arl_ooc)


def test_chart_design_kh_delta_and_target_equal_mu0_uses_delta() -> None:
    """Если заданы ``delta`` и ``target_value == μ₀`` — используется ``delta``."""
    rows = [[1.0, 1.0, 1.0, 1.0, -1.0]] * 5
    chart = CusumSignChart(
        _frame(rows, 5), sample_size=5, target_value=0.0, k=1.0, h=4.0,
    )
    with pytest.warns(UserWarning, match='игнорируется'):
        result = chart.design_kh(500, delta=1.0, target_value=0.0)
    assert result.deltas == pytest.approx((1.0,))


def test_chart_design_kh_two_shifts_raise() -> None:
    """Разные ``delta`` и ``target_value`` — ошибка."""
    rows = [[1.0, 1.0, 1.0, 1.0, -1.0]] * 5
    chart = CusumSignChart(
        _frame(rows, 5), sample_size=5, target_value=0.0, k=1.0, h=4.0,
    )
    with pytest.raises(ValueError, match='два разных'):
        chart.design_kh(500, delta=1.0, target_value=2.0)


def test_chart_design_lambda_L_mu1() -> None:
    """EWMA: ``target_value`` (μ₁) переводится в δ, μ₀ — из карты."""
    from nonparametric_charts.charts.ewma_chart import EwmaSignChart

    rng = np.random.default_rng(11)
    data = pd.DataFrame(rng.normal(10.0, 2.0, (20, 5)))
    chart = EwmaSignChart(data, 5, lam=0.1)
    mu0 = chart.target_value

    result = chart.design_lambda_L(500, delta=1.0)
    by_mu1 = chart.design_lambda_L(500, target_value=mu0 + result.sigma)
    assert (by_mu1.lam, by_mu1.L) == (result.lam, result.L)
    assert by_mu1.delta == pytest.approx(1.0)
    assert by_mu1.ooc_target == pytest.approx(mu0 + result.sigma)


def test_chart_design_lambda_L_target_equal_mu0_warns() -> None:
    """EWMA: ``target_value == μ₀`` — предупреждение и подбор только ``L``."""
    from nonparametric_charts.charts.ewma_chart import EwmaSignChart

    rows = [[1.0, 1.0, 1.0, 1.0, -1.0]] * 5
    chart = EwmaSignChart(
        _frame(rows, 5), sample_size=5, target_value=0.0, lam=0.1,
    )
    with pytest.warns(UserWarning, match='совпадает с μ₀'):
        result = chart.design_lambda_L(500, target_value=0.0)
    assert result.lam == pytest.approx(chart.lam)
    assert result.delta == 0.0
    assert np.isnan(result.arl_ooc)


def test_estimate_process_sigma_and_p0() -> None:
    """Оценки σ и ``p₀`` по данным карты."""
    from nonparametric_charts.utils.scales import (
        estimate_p0,
        estimate_process_sigma,
    )

    data = pd.DataFrame([[1.0, 2.0], [3.0, 4.0]])
    assert estimate_process_sigma(data, 2, method='overall') == pytest.approx(
        np.std([1.0, 2.0, 3.0, 4.0], ddof=1)
    )
    assert estimate_p0(data, 2, 2.5) == pytest.approx(0.5)


def test_chart_p0_none_for_degenerate_probe_data() -> None:
    """Пробная карта из констант не даёт информации о ``p₀``."""
    from nonparametric_charts.charts._design_shift import chart_p0

    probe = pd.DataFrame(np.zeros((1, 5)))
    assert chart_p0(probe, 5, 0.0, 'SN') is None
    assert chart_p0(probe, 5, 10.0, 'SN') is None


def test_chart_design_kh_apply_in_ic_only_mode() -> None:
    """В режиме «только IC» ``apply=True`` записывает найденный ``h``."""
    rows = [[1.0, 1.0, -1.0, -1.0, 0.0]] * 5
    chart = CusumSignChart(
        _frame(rows, 5), sample_size=5, target_value=0.0, k=1.0, h=4.0,
    )
    with pytest.warns(UserWarning, match='совпадает с μ₀'):
        result = chart.design_kh(500, target_value=0.0, apply=True)
    assert chart.k == pytest.approx(result.k)
    assert chart.h == pytest.approx(result.h)
    assert chart.h != pytest.approx(4.0)


def test_chart_design_kh_one_sided_direction_is_validated() -> None:
    """Верхняя карта с отрицательным δ — ошибка направления, нижняя — работает."""
    rng = np.random.default_rng(13)
    data = pd.DataFrame(rng.normal(10.0, 2.0, (30, 5)))
    chart = CusumSignChart(data, 5)

    with pytest.raises(ValueError, match='не обнаружит сдвиг'):
        chart.design_kh(370, -1.0, sided='upper')

    lower = chart.design_kh(370, -1.0, sided='lower')
    upper = chart.design_kh(370, 1.0, sided='upper')
    assert (lower.k, lower.h) == (upper.k, upper.h)

