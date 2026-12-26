"""Тесты кода: EWMA-карты по знакам и знаковым рангам (§ 4.2.3).

Проверяются инварианты API ``EwmaSignChart``/``EwmaSignedRankChart``:
рекурсия ``Z_t = λS_t + (1−λ)Z_{t−1}``, стационарные и точные границы,
правило сигнала, односторонние версии и подбор ``L``. Числа сверены с
примерами 4.11, 4.12 и 4.14 книги Chakraborti & Graham (2019),
§ 4.3.3, стр. 240–250.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from nonparametric_charts.charts.ewma_chart import (
    EwmaChart,
    EwmaSignChart,
    EwmaSignedRankChart,
)
from spc_core.run_length import EwmaRunLengthResult

# Пример 4.11 (табл. 4.15): 30 индивидуальных наблюдений и книжные Z_t.
DATA_4_11 = [
    9.45, 7.99, 9.29, 11.66, 12.16, 10.18, 8.04, 11.46, 9.20, 10.34,
    9.03, 11.47, 10.51, 9.40, 10.08, 9.37, 10.62, 10.31, 8.52, 10.84,
    10.90, 9.33, 12.29, 11.50, 10.60, 11.08, 10.38, 11.62, 11.31, 10.52,
]
Z_4_11 = [
    -0.100, -0.190, -0.271, -0.144, -0.030, 0.073, -0.034, 0.069,
    -0.037, 0.066, -0.040, 0.064, 0.157, 0.042, 0.137, 0.024,
    0.121, 0.209, 0.088, 0.179, 0.261, 0.135, 0.222, 0.300,
    0.370, 0.433, 0.489, 0.540, 0.586, 0.628,
]

# Пример 4.12 (табл. 4.16): 15 подгрупп n = 10 и книжные Z_t.
DATA_4_12 = [
    [-0.30, -1.28, 0.24, 1.28, 1.20, 1.73, -2.18, -0.23, 1.10, -1.09],
    [-0.69, -1.69, -1.85, -0.98, -0.77, -2.12, -0.57, -0.40, 0.13, -0.37],
    [-0.33, -0.37, 1.34, -0.09, -0.19, -0.51, 1.97, 0.87, 2.38, -0.65],
    [1.66, -1.61, 0.54, 0.90, 1.92, -0.08, -0.52, 0.68, -0.38, 0.76],
    [-1.44, -0.85, -1.52, -0.36, -0.03, 0.03, -0.32, 2.19, -1.74, -0.74],
    [-2.58, 1.45, -1.28, -0.65, 0.76, 0.47, 0.87, 0.60, -1.37, -1.12],
    [0.69, 0.32, -0.94, -0.24, 0.13, 0.56, 0.14, -0.91, 1.88, 0.49],
    [0.07, 0.83, 0.86, -0.64, -0.92, 1.11, -1.20, -1.56, 0.71, 0.64],
    [2.21, 1.44, 1.30, 0.11, 0.00, 0.45, -0.03, -1.05, -1.77, 0.83],
    [0.44, 0.62, 0.21, -1.03, 1.24, -0.31, -0.84, -0.82, -0.43, -0.45],
    [-0.52, 0.85, 0.51, -0.61, 1.30, -1.76, 0.55, -0.12, 0.04, -0.65],
    [-0.55, 0.85, 0.80, 0.46, 0.69, 1.63, 0.30, 0.59, 1.85, -0.34],
    [1.04, 0.14, 1.14, -0.15, -0.78, 1.08, -0.58, 0.53, 0.55, -0.32],
    [-0.44, -1.37, 1.99, -0.57, 0.09, -0.23, 2.84, 1.25, 0.88, 1.33],
    [0.19, 0.54, -0.25, -1.22, 1.27, -0.29, -1.31, 0.76, 0.78, 0.43],
]
Z_4_12 = [
    0.000, -0.400, -0.480, -0.356, -0.638, -0.606, -0.376, -0.257,
    -0.094, -0.190, -0.180, 0.129, 0.222, 0.311, 0.396,
]

# Пример 4.14 (табл. 4.17): 20 подгрупп n = 4 и книжные Z_t.
DATA_4_14 = [
    [-0.39, 0.03, 0.25, 0.30],
    [-0.61, -1.32, -2.84, -0.07],
    [2.04, 0.40, 0.54, 1.12],
    [-0.51, -1.63, 0.28, -0.96],
    [-0.20, -0.01, -0.21, 0.82],
    [2.03, 0.70, -1.21, -0.26],
    [0.64, 1.48, 0.91, 1.23],
    [0.19, -2.74, -0.85, 1.25],
    [-0.51, -1.77, -1.69, 0.24],
    [-0.84, -0.71, -0.82, 0.19],
    [0.29, 0.47, 0.04, 0.39],
    [0.38, 2.18, 1.24, -0.80],
    [-0.86, 0.61, -0.70, -1.13],
    [-0.31, 1.09, -0.43, 0.69],
    [0.42, 1.35, -0.51, -1.80],
    [0.39, -0.65, 1.57, -0.60],
    [1.31, -0.59, -0.21, 0.22],
    [0.64, 0.27, 0.26, 0.08],
    [-0.33, -0.49, 0.38, -1.54],
    [-0.48, -0.54, 1.73, -1.00],
]
Z_4_14 = [
    0.300, -1.245, 0.442, -0.825, -1.001, -0.551, 1.032, 0.577,
    -0.709, -1.803, -0.033, 0.872, -0.459, 0.210, -0.121, -0.103,
    0.212, 1.681, 0.528, 0.149,
]


def _frame(rows, n: int) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=[f"x{i}" for i in range(1, n + 1)])


# --------------------------------------------------------------------------- #
#  Рекурсия Z_t и книжные таблицы
# --------------------------------------------------------------------------- #

def test_ewma_sn_individual_example_4_11() -> None:
    """Таблица 4.15: SN_t и Z_t для 30 индивидуальных наблюдений."""
    chart = EwmaSignChart(_frame([[value] for value in DATA_4_11], 1),
                          sample_size=1, target_value=10.0, lam=0.10, L=2.820)
    limits = chart.calculate_limits()

    assert chart.subgroups["statistic"].tolist() == (
        [-1, -1, -1, 1, 1, 1, -1, 1, -1, 1,
         -1, 1, 1, -1, 1, -1, 1, 1, -1, 1,
         1, -1, 1, 1, 1, 1, 1, 1, 1, 1]
    )
    got_z = [round(float(value), 3) for value in chart.subgroups["z"]]
    assert got_z == Z_4_11
    assert limits["UCL"] == pytest.approx(0.646952, abs=1e-6)
    assert limits["LCL"] == pytest.approx(-0.646952, abs=1e-6)
    assert chart.violations == []


def test_ewma_sn_subgrouped_example_4_12() -> None:
    """Таблица 4.16: SN_t и Z_t для 15 подгрупп n = 10."""
    chart = EwmaSignChart(_frame(DATA_4_12, 10), sample_size=10,
                          target_value=0.0, lam=0.05, L=2.612)
    limits = chart.calculate_limits()

    assert chart.subgroups["statistic"].tolist() == (
        [0, -8, -2, 2, -6, 0, 4, 2, 3, -2, 0, 6, 2, 2, 2]
    )
    got_z = [round(float(value), 3) for value in chart.subgroups["z"]]
    assert got_z == Z_4_12
    # ур. 4.17: ±L·sqrt(λn/(2−λ))
    expected = 2.612 * np.sqrt(0.05 * 10 / (2 - 0.05))
    assert limits["UCL"] == pytest.approx(expected)
    assert chart.violations == []


def test_ewma_sr_example_4_14() -> None:
    """Таблица 4.17: SR_t и Z_t; границы по ур. 4.22."""
    chart = EwmaSignedRankChart(_frame(DATA_4_14, 4), sample_size=4,
                                target_value=0.0, lam=0.15, L=2.25)
    limits = chart.calculate_limits()

    assert chart.subgroups["statistic"].tolist() == (
        [2, -10, 10, -8, -2, 2, 10, -2, -8, -8,
         10, 6, -8, 4, -2, 0, 2, 10, -6, -2]
    )
    got_z = [round(float(value), 3) for value in chart.subgroups["z"]]
    assert got_z == Z_4_14
    assert limits["sigma"] == pytest.approx(np.sqrt(30.0))
    assert limits["UCL"] == pytest.approx(
        2.25 * np.sqrt(30.0) * np.sqrt(0.15 / 1.85)
    )
    assert chart.violations == []


# --------------------------------------------------------------------------- #
#  Границы: стационарные и точные
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("n", [1, 5, 10])
def test_steady_limits_formula(n: int) -> None:
    """SN: UCL = L·sqrt(λn/(2−λ)) (ур. 4.15/4.17)."""
    chart = EwmaSignChart(_frame([[0.1] * n], n), sample_size=n,
                          target_value=0.0, lam=0.2, L=3.0)
    limits = chart.calculate_limits()
    assert limits["UCL"] == pytest.approx(3.0 * np.sqrt(0.2 * n / 1.8))
    assert limits["UCL_t"] == pytest.approx(
        np.full(1, limits["UCL"])
    )


def test_exact_limits_tend_to_steady() -> None:
    """Точные границы (ур. 4.16) растут к стационарным."""
    chart = EwmaSignChart(_frame([[0.1]] * 60, 1), sample_size=1,
                          target_value=0.0, lam=0.1, L=2.7,
                          limits="exact")
    limits = chart.calculate_limits()
    exact = limits["UCL_t"]
    steady = 2.7 * np.sqrt(0.1 / 1.9)

    assert exact[0] == pytest.approx(
        2.7 * np.sqrt(0.1 / 1.9 * (1 - 0.9 ** 2))
    )
    assert exact[0] < exact[10] < exact[-1]
    assert exact[-1] == pytest.approx(steady, rel=1e-4)
    assert limits["LCL_t"] == pytest.approx(-exact)


# --------------------------------------------------------------------------- #
#  Правило сигнала и односторонние карты
# --------------------------------------------------------------------------- #

def test_two_sided_signal_detected() -> None:
    """Серия из +1 при малом L выводит Z_t за верхнюю границу."""
    rows = [[1.0]] * 20
    chart = EwmaSignChart(pd.DataFrame(rows, columns=["x1"]), 1,
                          target_value=0.0, lam=0.2, L=2.0)
    chart.calculate_limits()

    assert chart.violations
    assert chart.violations[0]["side"] == "upper"
    assert chart.violations[0]["subgroup"] >= 3


def test_one_sided_upper_and_lower_are_reflections() -> None:
    """Верхняя карта на данных X равна нижней на −X."""
    rows = [[1.0], [-1.0]] * 5
    upper = EwmaSignChart(_frame(rows, 1), 1, target_value=0.0,
                          lam=0.3, L=2.0, sided="upper")
    lower = EwmaSignChart(_frame([[-value] for value in (1.0, -1.0) * 5], 1),
                          1, target_value=0.0, lam=0.3, L=2.0, sided="lower")
    upper.calculate_limits()
    lower.calculate_limits()
    assert upper.subgroups["z"].tolist() == pytest.approx(
        [-value for value in lower.subgroups["z"]]
    )
    assert np.all(np.asarray(upper.subgroups["z"]) >= 0)
    assert np.all(np.asarray(lower.subgroups["z"]) <= 0)


def test_sr_signal_detected() -> None:
    """EWMA-SR сигнализирует на серии однонаправленных подгрупп."""
    rows = [[1.0, 2.0, 3.0, 4.0]] * 15
    chart = EwmaSignedRankChart(_frame(rows, 4), 4, target_value=0.0,
                                lam=0.3, L=2.0)
    chart.calculate_limits()
    assert chart.violations
    assert chart.violations[0]["side"] == "upper"


# --------------------------------------------------------------------------- #
#  API, подбор и RL
# --------------------------------------------------------------------------- #

def test_default_target_is_median() -> None:
    """Без target_value берётся медиана всех наблюдений."""
    chart = EwmaSignChart(_frame([[1.0], [3.0], [5.0]], 1), 1)
    assert chart.target_value == 3.0


def test_control_limits_payload() -> None:
    """Ключи control_limits и сводка."""
    chart = EwmaSignChart(_frame([[1.0], [-1.0]], 1), 1,
                          target_value=0.0, lam=0.1, L=2.7)
    limits = chart.calculate_limits()
    for key in ("CL", "UCL", "LCL", "UCL_t", "LCL_t", "lam", "L",
                "sigma", "target_value", "n", "limits", "sided"):
        assert key in limits
    summary = chart.get_summary()
    assert summary["chart_type"] == "EWMA-SN"
    assert summary["lam"] == 0.1
    assert summary["total_subgroups"] == 2


def test_run_length_returns_ewma_result() -> None:
    """Обёртка run_length возвращает EwmaRunLengthResult."""
    chart = EwmaSignChart(_frame([[1.0]], 1), 1, target_value=0.0,
                          lam=0.1, L=2.7)
    chart.calculate_limits()
    result = chart.run_length(nu=51)
    assert isinstance(result, EwmaRunLengthResult)
    assert result.lam == 0.1
    assert result.metadata["statistic"] == "SN"
    assert result.arl > 1


def test_design_L_near_nominal() -> None:
    """Подбор L для n = 1, λ = 0.1: около книжного 2.667 (ARL 500)."""
    chart = EwmaSignChart(_frame([[1.0]], 1), 1, target_value=0.0, lam=0.1)
    design = chart.design_L(500.0, nu=101, tol=1e-2)
    assert design.L == pytest.approx(2.667, abs=0.06)
    assert design.relative_error <= 0.02


def test_oc_curve_monotone() -> None:
    """OC-кривая: при сдвиге ARL меньше, чем в IC."""
    chart = EwmaSignChart(_frame([[1.0]], 1), 1, target_value=0.0,
                          lam=0.1, L=2.7)
    frame = chart.oc_curve([0.0, 1.0], nu=51)
    assert list(frame.columns) == ["delta", "arl", "sdrl", "mrl", "rejections"]
    assert frame["arl"].iloc[1] < frame["arl"].iloc[0]


def test_plot_returns_axes(tmp_path) -> None:
    """plot возвращает фигуру/оси и сохраняет файл."""
    chart = EwmaSignChart(_frame([[1.0], [-1.0], [1.0]], 1), 1,
                          target_value=0.0, lam=0.2, L=2.0)
    path = tmp_path / "ewma.png"
    fig, ax = chart.plot(save_path=str(path))
    assert fig is not None and ax is not None
    assert path.exists()


# --------------------------------------------------------------------------- #
#  Валидация
# --------------------------------------------------------------------------- #

def test_invalid_parameters() -> None:
    """Некорректные λ, L, limits, sided и n для SR."""
    frame = _frame([[1.0]], 1)
    with pytest.raises(ValueError):
        EwmaSignChart(frame, 1, lam=0.0)
    with pytest.raises(ValueError):
        EwmaSignChart(frame, 1, lam=1.5)
    with pytest.raises(ValueError):
        EwmaSignChart(frame, 1, L=0.0)
    with pytest.raises(ValueError):
        EwmaSignChart(frame, 1, limits="bad")
    with pytest.raises(ValueError):
        EwmaSignChart(frame, 1, sided="bad")
    with pytest.raises(ValueError):
        EwmaSignedRankChart(frame, 1)


def test_base_class_requires_statistic() -> None:
    """База EWMA не умеет считать статистику сама."""
    chart = EwmaChart(_frame([[1.0]], 1), 1)
    with pytest.raises(NotImplementedError):
        chart._statistic(np.array([1.0]))
