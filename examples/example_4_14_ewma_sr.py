"""Пример 4.14 — EWMA-карта по знаковым рангам (EWMA-SR).

Источник
--------
Chakraborti, S. and Graham, M.A. (2019). *Nonparametric Statistical
Process Control*. John Wiley & Sons.
Раздел 4.3.3, пример 4.14, стр. 248–250, рисунок 4.20, таблица 4.17.

Что показывает пример
---------------------
Те же 20 подгрупп n = 4, что и в примерах 4.9/4.4 (таблица 4.7a); целевая
медиана μ₀ = 0 (случай K). EWMA-SR с параметрами λ = 0.15 и L = 2.25.

Статистики Z_t из таблицы 4.17 воспроизводятся точно. Карта не
сигнализирует, хотя на t = 10 почти выходит за LCL (Z_10 = −1.803).

⚠️ Опечатка книги (стр. 249–250)
---------------------------------
Для границ напечатано
``LCL = −2.25·sqrt(4(4+1)(2×5+1)/24)·sqrt(0.15/(2−0.15)) = −1.94``.
Это расходится с уравнением 4.22 (стр. 215):
``σ_SR = sqrt(n(n+1)(2n+1)/6)``, и при ``n = 4`` даёт
``sqrt(4·5·9/6) = sqrt(30)``, а не ``sqrt(4·5·11/24)``. По уравнению 4.22
``UCL = 3·…`` при ``n = 6`` в примере 4.15 воспроизводится точно, поэтому
здесь исправляем арифметику: ``UCL = 3.51``. Скрипт проверяет и книжную
арифметику (1.94), и исправленное значение (3.51).
"""

from __future__ import annotations

from math import sqrt

import pandas as pd

from _common import ROOT, ExampleReport
from nonparametric_charts.charts.ewma_chart import EwmaSignedRankChart

# Таблица 4.7a(a): 20 подгрупп по n = 4.
DATA = [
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

# Таблица 4.17, столбец (a): книжные значения SR_t.
SR_BOOK = [2, -10, 10, -8, -2, 2, 10, -2, -8, -8,
           10, 6, -8, 4, -2, 0, 2, 10, -6, -2]

# Таблица 4.17, столбец (b): книжные значения Z_t.
Z_BOOK = [
    0.300, -1.245, 0.442, -0.825, -1.001, -0.551, 1.032, 0.577,
    -0.709, -1.803, -0.033, 0.872, -0.459, 0.210, -0.121, -0.103,
    0.212, 1.681, 0.528, 0.149,
]

LAMBDA = 0.15
L = 2.25


def main() -> int:
    rep = ExampleReport(
        "4.14",
        "EWMA-карта по знаковым рангам",
        "Chakraborti & Graham (2019), § 4.3.3, пример 4.14, "
        "стр. 248–250, рис. 4.20, табл. 4.17",
    )
    rep.start()

    chart = EwmaSignedRankChart(
        pd.DataFrame(DATA, columns=["x1", "x2", "x3", "x4"]),
        sample_size=4,
        target_value=0.0,
        lam=LAMBDA,
        L=L,
    )
    limits = chart.calculate_limits()

    rep.section("Параметры карты (книга, стр. 248–249)")
    rep.check("μ₀", limits["target_value"], 0.0)
    rep.check("λ", limits["lam"], LAMBDA)
    rep.check("L", limits["L"], L)
    rep.check("σ_SR = sqrt(n(n+1)(2n+1)/6)", limits["sigma"], sqrt(30.0),
              approx=True)
    rep.check("UCL по ур. 4.22", limits["UCL"], 3.51,
              approx=True, tol=1e-2)

    rep.section("Значения SR_t (табл. 4.17, столбец a)")
    rep.check("SR_t", chart.subgroups["statistic"].astype(int).tolist(),
              SR_BOOK)

    rep.section("Статистики Z_t (табл. 4.17, столбец b)")
    got_z = [round(float(value), 3) for value in chart.subgroups["z"]]
    rep.check("Z_t", got_z, Z_BOOK)

    rep.section("Опечатка книги в границах (стр. 249–250)")
    book_arithmetic = L * sqrt(4 * 5 * 11 / 24.0) * sqrt(0.15 / (2.0 - 0.15))
    rep.check("книжная арифметика −1.94", book_arithmetic, 1.94,
              approx=True, tol=1e-2)
    rep.line(
        "В книге напечатано sqrt(4(4+1)(2×5+1)/24); по ур. 4.22 должно быть "
        "sqrt(n(n+1)(2n+1)/6) = sqrt(4·5·9/6) = sqrt(30). "
        f"Исправленный предел: {limits['UCL']:.3f} вместо 1.94."
    )

    rep.section("Сигналы (рис. 4.20, стр. 250)")
    rep.check("число сигналов", len(chart.violations), 0)
    rep.line(
        f"Z_10 = {chart.subgroups['z'].iloc[9]:.3f} — карта почти "
        f"сигнализирует, но остаётся в IC (как и в книге)."
    )

    path = rep.results_dir() / "example_4_14_ewma_sr.png"
    rep.section("График")
    chart.plot(save_path=str(path))
    rep.line(f"сохранён: {path.relative_to(ROOT)}")

    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
