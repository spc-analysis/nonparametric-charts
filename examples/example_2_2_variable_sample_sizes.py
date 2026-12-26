"""Пример 2.2 — карта X̄ Шухарта при переменных объёмах выборок.

Источник
--------
Chakraborti, S. and Graham, M.A. (2019). *Nonparametric Statistical
Process Control*. John Wiley & Sons.
§ 2.1.14.1–2.1.14.3, стр. 51–59; пример 2.2, стр. 52–59,
таблицы 2.2–2.4.

Что показывает пример
---------------------
15 подгрупп разного объёма (3–5 наблюдений) из нормального процесса с
известными IC-параметрами ``μ₀ = 5``, ``σ₀ = 2``. Сравниваются три подхода
к построению границ:

1. средний объём выборки ``n̄`` и постоянные границы (табл. 2.2);
2. точные переменные границы ``μ₀ ± 3σ₀/√nᵢ`` (табл. 2.3);
3. стандартизованные статистики ``Zᵢ`` и постоянные границы ``±3``
   (табл. 2.4).

Все точки остаются между границами: сигналов нет ни в одном варианте, что
и отмечает книга («нет аномальных паттернов», стр. 59).
"""

from __future__ import annotations

import math

import matplotlib.pyplot as plt
import numpy as np

from _common import ROOT, ExampleReport
from nonparametric_charts.utils.plot_style import apply_minimal_latex_style
from nonparametric_charts.utils.spc_foundations import (
    standardized_limits,
    standardized_statistics,
    variable_sample_limits,
)

MU0 = 5.0
SIGMA0 = 2.0
K = 3.0

# Объёмы подгрупп (столбец (b) табл. 2.2, стр. 54).
SIZES = [3, 5, 4, 5, 4, 5, 3, 5, 4, 4, 5, 5, 4, 4, 5]

# Средние подгрупп (столбец (c) табл. 2.3, стр. 54).
MEANS = [
    3.710, 5.708, 5.980, 4.750, 6.730, 3.806, 4.537, 4.098, 6.073,
    6.165, 4.324, 4.676, 7.543, 5.580, 5.414,
]

# Стандартизованные статистики (столбец (d) табл. 2.4, стр. 57).
Z_BOOK = [
    -1.117, 0.792, 0.980, -0.280, 1.730, -1.335, -0.401, -1.008, 1.073,
    1.165, -0.756, -0.362, 2.543, 0.580, 0.463,
]

# Границы точной карты по объёмам 3, 4, 5 (табл. 2.3, стр. 54).
LCL_BY_N = {3: 1.536, 4: 2.000, 5: 2.317}
UCL_BY_N = {3: 8.464, 4: 8.000, 5: 7.683}

# Книга округляет n̄ = 4.33 до 4 и строит по нему постоянные границы.
N_BOOK = 4


def _signals(values, lcl, ucl) -> list[int]:
    """Номера подгрупп (1-based), вышедших за границы."""
    return [
        i
        for i, (value, low, high) in enumerate(zip(values, lcl, ucl), start=1)
        if value < low or value > high
    ]


def main() -> int:
    rep = ExampleReport(
        "2.2",
        "Карта X̄ при переменных объёмах выборок (n = 3…5)",
        "Chakraborti & Graham (2019), § 2.1.14.1–2.1.14.3, "
        "стр. 51–59; пример 2.2, стр. 52–59, табл. 2.2–2.4",
    )
    rep.start()

    rep.section("Средний объём выборки (стр. 52)")
    rep.check("сумма объёмов", sum(SIZES), 65)
    rep.check("n̄ = 65/15", sum(SIZES) / 15, 4.33, approx=True, tol=1e-2)
    rep.line(
        "Книга округляет n̄ = 4.33 до n̄ = 4 (стр. 52). Реализация по "
        "умолчанию берёт точное среднее, поэтому её границы отличаются от "
        "книжных — это осознанное отличие."
    )

    rep.section("Подход 1: средний объём и постоянные границы (табл. 2.2)")
    book_lcl_avg = MU0 - K * SIGMA0 / math.sqrt(N_BOOK)
    book_ucl_avg = MU0 + K * SIGMA0 / math.sqrt(N_BOOK)
    rep.check("LCL при округлённом n̄ = 4", book_lcl_avg, 2.000, approx=True)
    rep.check("UCL при округлённом n̄ = 4", book_ucl_avg, 8.000, approx=True)

    average = variable_sample_limits(SIZES, MU0, SIGMA0, method='average')
    lcl_avg = float(average['lcl'].iloc[0])
    ucl_avg = float(average['ucl'].iloc[0])
    rep.check('LCL при точном n̄', round(lcl_avg, 3), 2.118, approx=True,
              tol=1e-3)
    rep.check('UCL при точном n̄', round(ucl_avg, 3), 7.882, approx=True,
              tol=1e-3)

    signals_book = _signals(
        MEANS,
        np.full(len(SIZES), book_lcl_avg),
        np.full(len(SIZES), book_ucl_avg),
    )
    signals_avg = _signals(
        MEANS, np.full(len(SIZES), lcl_avg), np.full(len(SIZES), ucl_avg)
    )
    rep.check("сигналы при книжных границах", signals_book, [])
    rep.check("сигналы при точном n̄", signals_avg, [])

    rep.section("Подход 2: точные переменные границы (табл. 2.3)")
    exact = variable_sample_limits(SIZES, MU0, SIGMA0, method='exact')
    rep.check("число строк", len(exact), 15)
    for n in (3, 4, 5):
        rows = exact[exact['n'] == n]
        rep.check(f"LCL для n = {n}", round(float(rows['lcl'].iloc[0]), 3),
                  LCL_BY_N[n], approx=True, tol=1e-3)
        rep.check(f"UCL для n = {n}", round(float(rows['ucl'].iloc[0]), 3),
                  UCL_BY_N[n], approx=True, tol=1e-3)
    signals_exact = _signals(MEANS, exact['lcl'], exact['ucl'])
    rep.check("сигналы (точные границы)", signals_exact, [])

    rep.section("Подход 3: стандартизованные статистики (табл. 2.4)")
    z_values = standardized_statistics(MEANS, SIZES, MU0, SIGMA0)
    for i, (got, expected) in enumerate(zip(z_values, Z_BOOK), start=1):
        rep.check(f"Z{i}", round(float(got), 3), expected, approx=True,
                  tol=2e-3)
    limits = standardized_limits(K)
    rep.check("LCL (стандарт.)", limits.lcl, -3.0)
    rep.check("UCL (стандарт.)", limits.ucl, 3.0)
    signals_z = _signals(
        z_values,
        np.full(len(SIZES), limits.lcl),
        np.full(len(SIZES), limits.ucl),
    )
    rep.check("сигналы (стандартизованные)", signals_z, [])

    rep.section("Сравнение трёх подходов (стр. 59)")
    rep.line(f"средний объём (n̄ = 4):  сигналы {signals_book}")
    rep.line(f"точные границы:         сигналы {signals_exact}")
    rep.line(f"стандартизованные Z:    сигналы {signals_z}")
    rep.line(
        "Ближе всех к границе подгруппа 13 (X̄ = 7.543 при UCL = 8.000): "
        "точные границы удерживают её внутри, стандартизованная карта "
        "даёт Z₁₃ = 2.543 < 3."
    )

    # --- график -------------------------------------------------------- #
    apply_minimal_latex_style()
    fig, axes = plt.subplots(2, 1, figsize=(9.0, 6.6), sharex=True)
    index = np.arange(1, len(SIZES) + 1)

    ax = axes[0]
    ax.plot(index, MEANS, 'o-', color='black', markersize=4, linewidth=0.9,
            label=r'$\bar{X}_i$')
    ax.step(index, exact['ucl'], where='mid', color='#C0392B', linewidth=1.0,
            label=r'точные UCL$_i$')
    ax.step(index, exact['lcl'], where='mid', color='#C0392B', linewidth=1.0,
            label=r'точные LCL$_i$')
    ax.axhline(book_ucl_avg, color='0.45', linestyle='--', linewidth=0.8,
               label=r'средний объём $n=4$')
    ax.axhline(book_lcl_avg, color='0.45', linestyle='--', linewidth=0.8)
    ax.set_ylabel(r'$\bar{X}$')
    ax.set_ylim(min(MEANS) - 0.4, max(MEANS) + 1.8)
    ax.legend(loc='upper left', fontsize=7, frameon=False, ncol=3)

    ax = axes[1]
    ax.plot(index, z_values, 'o-', color='black', markersize=4, linewidth=0.9,
            label=r'$Z_i$')
    ax.axhline(limits.ucl, color='#C0392B', linewidth=1.0,
               label=r'$Z$: $\pm 3$')
    ax.axhline(limits.lcl, color='#C0392B', linewidth=1.0)
    ax.axhline(0.0, color='0.45', linestyle='--', linewidth=0.8)
    ax.set_xlabel('номер подгруппы')
    ax.set_ylabel(r'$Z_i$')
    ax.legend(loc='upper left', fontsize=7, frameon=False)

    path = rep.results_dir() / "example_2_2_variable_sample_sizes.png"
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    rep.section("График")
    rep.line(f"сохранён: {path.relative_to(ROOT)}")

    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
