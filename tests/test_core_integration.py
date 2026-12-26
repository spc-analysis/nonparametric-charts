"""Связка непараметрических карт с общим движком длин серий.

Тесты вынесены из ``spc-core``: сам движок проверяется там, здесь — что
карты берут из него параметры (``n``, ``k``, ``h``) и методы подбора.

Сверка с первоисточником: Chakraborti & Graham (2019)
- пример 4.8 (CUSUM-SN, ``n = 5, k = 1, h = 4``) — стр. 233–235;
- пример 4.10 (CUSUM-SR, ``n = 4, k = 2, h = 6``) — стр. 238–240;
- пример 4.4 (порог ``a`` карты SR при ``n = 4``) — стр. 198–200.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from nonparametric_charts.charts.cusum_chart import CusumSignChart
from nonparametric_charts.charts.cusum_chart import (
    CusumSignedRankChart,
)
from nonparametric_charts.charts.shewhart_chart import SignChart
from nonparametric_charts.charts.shewhart_chart import SignedRankChart
from spc_core.run_length_design import design_sign_h, design_sign_kh
from spc_core.shewhart_design import design_signed_rank_a


def _frame(rows: list[list[float]], n: int) -> pd.DataFrame:
    """DataFrame подгрупп с колонками ``x1..xn``."""
    return pd.DataFrame(rows, columns=[f"x{i}" for i in range(1, n + 1)])


# --------------------------------------------------------------------------- #
#  Длины серий от параметров карты
# --------------------------------------------------------------------------- #

def test_sign_chart_run_length_uses_chart_parameters() -> None:
    """``CusumSignChart.run_length`` берёт ``n``, ``k``, ``h`` из карты."""
    rows = [[1.0, 1.0, 1.0, 1.0, -1.0]] * 5
    chart = CusumSignChart(
        _frame(rows, 5), sample_size=5, target_value=0.0, k=1.0, h=4.0,
    )
    result = chart.run_length(sided="upper")
    assert result.arl == pytest.approx(16.615, abs=1e-3)


def test_signed_rank_chart_run_length_uses_chart_parameters() -> None:
    """``CusumSignedRankChart.run_length`` берёт ``n``, ``k``, ``h`` из карты."""
    rows = [[1.0, 2.0, 3.0, 4.0]] * 5
    chart = CusumSignedRankChart(
        _frame(rows, 4), sample_size=4, target_value=0.0, k=2.0, h=6.0,
    )
    result = chart.run_length(sided="upper")
    assert result.arl == pytest.approx(6.8085, abs=1e-3)


# --------------------------------------------------------------------------- #
#  Подбор параметров методами карт
# --------------------------------------------------------------------------- #

def test_chart_design_h_uses_chart_parameters() -> None:
    """``design_h()`` карты воспроизводит её собственные ``(n, k)``."""
    rows = [[1.0, 1.0, 1.0, 1.0, -1.0]] * 5
    sign_chart = CusumSignChart(
        _frame(rows, 5), sample_size=5, target_value=0.0, k=1.0, h=4.0,
    )
    assert sign_chart.design_h(16.62, sided="upper").h == pytest.approx(4.0)

    rows = [[1.0, 2.0, 3.0, 4.0]] * 5
    rank_chart = CusumSignedRankChart(
        _frame(rows, 4), sample_size=4, target_value=0.0, k=2.0, h=6.0,
    )
    assert rank_chart.design_h(6.809, sided="upper").h == pytest.approx(6.0)


def test_chart_design_kh_uses_chart_size() -> None:
    """``design_kh()`` карты использует её ``sample_size`` и статистику."""
    rows = [[1.0, 1.0, 1.0, 1.0, -1.0]] * 5
    sign_chart = CusumSignChart(
        _frame(rows, 5), sample_size=5, target_value=0.0, k=1.0, h=4.0,
    )
    sign_result = sign_chart.design_kh(500, 1.0)
    assert sign_result.n == 5
    assert sign_result.statistic == "SN"

    rows = [[1.0, 2.0, 3.0, 4.0]] * 5
    rank_chart = CusumSignedRankChart(
        _frame(rows, 4), sample_size=4, target_value=0.0, k=2.0, h=6.0,
    )
    rank_result = rank_chart.design_kh(500, 1.0)
    assert rank_result.n == 4
    assert rank_result.statistic == "SR"


def test_shewhart_signed_rank_matches_chart_class() -> None:
    """Подбор ``a`` совпадает с константой класса ``SignedRankChart``."""
    n = 20
    chart = SignedRankChart(pd.DataFrame(np.zeros((3, n))), n)
    chart.calculate_limits()
    assert design_signed_rank_a(n, chart.far0).a == chart.control_limits["a_value"]


# --------------------------------------------------------------------------- #
#  Геометрическое распределение длины серии у карты Шухарта
# --------------------------------------------------------------------------- #

def _sign_chart() -> SignChart:
    rng = np.random.default_rng(2026)
    data = pd.DataFrame(rng.normal(size=(30, 10)))
    chart = SignChart(data, sample_size=10, target_value=0.0)
    chart.calculate_limits()
    return chart


def test_sign_chart_run_length_is_geometric() -> None:
    """Для карты Шухарта длина серии геометрическая, ``ARL = 1/FAR``."""
    import math

    chart = _sign_chart()
    result = chart.run_length()
    far = chart.control_limits["FAR"]
    assert result.method == "geometric"
    assert result.arl == pytest.approx(1.0 / far)
    assert result.p == pytest.approx(far)
    # MRL книги — ln 0.5 / ln(1 − FAR) (стр. 47).
    assert result.mrl == pytest.approx(math.log(0.5) / math.log(1.0 - far))


def test_sign_chart_fap_and_oc_curve() -> None:
    chart = _sign_chart()
    far = chart.control_limits["FAR"]
    assert chart.false_alarm_probability(25) == pytest.approx(
        1.0 - (1.0 - far) ** 25
    )
    frame = chart.oc_curve([0.0, 1.0, 2.0])
    assert frame["signal"].iloc[0] == pytest.approx(far, rel=1e-6)
    assert frame["signal"].is_monotonic_increasing


def test_signed_rank_chart_run_length_and_oc_curve() -> None:
    rng = np.random.default_rng(7)
    data = pd.DataFrame(rng.normal(size=(20, 4)))
    chart = SignedRankChart(data, sample_size=4, target_value=0.0)
    chart.calculate_limits()

    result = chart.run_length(l=3.0)
    assert result.ats == pytest.approx(3.0 * result.arl)

    frame = chart.oc_curve([0.0, 1.0], method="exact")
    assert frame["signal"].iloc[0] == pytest.approx(
        chart.control_limits["FAR"], rel=1e-6
    )
    assert frame["signal"].iloc[1] > frame["signal"].iloc[0]


# --------------------------------------------------------------------------- #
#  Визуализация длины серии методами карт
# --------------------------------------------------------------------------- #

def test_cusum_sign_plot_run_length_method() -> None:
    """Метод карты использует её текущие ``k`` и ``h`` (пример 4.6)."""
    chart = CusumSignChart(
        _frame([[-1.0], [1.0], [-1.0]], 1),
        sample_size=1, target_value=0.0, k=0.5, h=3.0,
    )
    fig, ax = chart.plot_run_length()

    assert len(fig.axes) == 2
    assert f"{chart.run_length().arl:.2f}" in ax.get_title()


def test_cusum_signed_rank_plot_run_length_method() -> None:
    """Метод карты CUSUM-SR (пример 4.9: n=4, k=3, h=8)."""
    rows = [[1.0, -1.0, 2.0, -2.0]] * 3
    chart = CusumSignedRankChart(
        _frame(rows, 4), sample_size=4, target_value=0.0, k=3.0, h=8.0,
    )
    fig, ax = chart.plot_run_length()

    assert len(fig.axes) == 2
    assert f"{chart.run_length().arl:.2f}" in ax.get_title()


def test_design_helpers_are_reached_through_core() -> None:
    """Методы подбора доступны и напрямую из ``spc_core``."""
    assert design_sign_h(10, 500, 6, sided="two").h > 0
    assert design_sign_kh(10, 500, 1.0).n == 10
