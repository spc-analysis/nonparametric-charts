"""Пример 4.11 — EWMA-карта по знакам (EWMA-SN) для индивидуальных измерений.

Источник
--------
Chakraborti, S. and Graham, M.A. (2019). *Nonparametric Statistical
Process Control*. John Wiley & Sons.
Раздел 4.3.3, пример 4.11, стр. 240–243, рисунок 4.17, таблица 4.15.

Что показывает пример
---------------------
Те же 30 индивидуальных наблюдений, что и в примере 4.6 (таблица 4.8):
первые 20 — из N(μ₀ = 10, σ₀ = 1), последние 10 — из N(μ₁ = 11, σ₀ = 1).
Целевая медиана μ₀ = 10 (случай K).

EWMA-SN с параметрами λ = 0.10 и L = 2.820. Стационарные границы
±L·sqrt(λ/(2−λ)) = ±0.647 (ур. 4.15, стр. 209). Ни одна статистика Z_t
не выходит за границы, поэтому карта не сигнализирует; но с наблюдения 22
виден восходящий тренд, и на последнем наблюдении Z_30 = 0.628 близко
к UCL = 0.647. Для сравнения CUSUM-SN на этих данных сигнализирует на
t = 28 (пример 4.6).
"""

from __future__ import annotations

import pandas as pd

from _common import ROOT, ExampleReport
from nonparametric_charts.charts.ewma_chart import EwmaSignChart

# Таблица 4.5, столбец (a): 30 индивидуальных наблюдений (как в примере 4.1).
DATA = [
    9.45, 7.99, 9.29, 11.66, 12.16, 10.18, 8.04, 11.46, 9.20, 10.34,
    9.03, 11.47, 10.51, 9.40, 10.08, 9.37, 10.62, 10.31, 8.52, 10.84,
    10.90, 9.33, 12.29, 11.50, 10.60, 11.08, 10.38, 11.62, 11.31, 10.52,
]

# Таблица 4.15, столбец (a): книжные значения SN_t.
SN_BOOK = [
    -1, -1, -1, 1, 1, 1, -1, 1, -1, 1,
    -1, 1, 1, -1, 1, -1, 1, 1, -1, 1,
    1, -1, 1, 1, 1, 1, 1, 1, 1, 1,
]

# Таблица 4.15, столбец (b): книжные значения Z_t.
Z_BOOK = [
    -0.100, -0.190, -0.271, -0.144, -0.030, 0.073, -0.034, 0.069,
    -0.037, 0.066, -0.040, 0.064, 0.157, 0.042, 0.137, 0.024,
    0.121, 0.209, 0.088, 0.179, 0.261, 0.135, 0.222, 0.300,
    0.370, 0.433, 0.489, 0.540, 0.586, 0.628,
]


def main() -> int:
    rep = ExampleReport(
        "4.11",
        "EWMA-карта по знакам, индивидуальные измерения",
        "Chakraborti & Graham (2019), § 4.3.3, пример 4.11, "
        "стр. 240–243, рис. 4.17, табл. 4.15",
    )
    rep.start()

    chart = EwmaSignChart(
        pd.DataFrame({"x1": DATA}),
        sample_size=1,
        target_value=10.0,
        lam=0.10,
        L=2.820,
    )
    limits = chart.calculate_limits()

    rep.section("Параметры карты (книга, стр. 240–241)")
    rep.check("μ₀", limits["target_value"], 10.0)
    rep.check("λ", limits["lam"], 0.10)
    rep.check("L", limits["L"], 2.820)
    rep.check("UCL = L·sqrt(λ/(2−λ))", limits["UCL"], 0.647,
              approx=True, tol=1e-3)
    rep.check("LCL = −UCL", limits["LCL"], -0.647,
              approx=True, tol=1e-3)

    rep.section("Значения SN_t (табл. 4.15, столбец a)")
    rep.check("SN_t", chart.subgroups["statistic"].astype(int).tolist(),
              SN_BOOK)

    rep.section("Статистики Z_t (табл. 4.15, столбец b)")
    got_z = [round(float(value), 3) for value in chart.subgroups["z"]]
    rep.check("Z_t", got_z, Z_BOOK)

    rep.section("Сигналы (рис. 4.17, стр. 243)")
    rep.check("число сигналов", len(chart.violations), 0)
    rep.line(
        f"Z_30 = {chart.subgroups['z'].iloc[-1]:.3f} при UCL = "
        f"{limits['UCL']:.3f} — карта почти сигнализирует, но остаётся в IC."
    )

    path = rep.results_dir() / "example_4_11_ewma_sn_individual.png"
    rep.section("График")
    chart.plot(save_path=str(path))
    rep.line(f"сохранён: {path.relative_to(ROOT)}")

    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
