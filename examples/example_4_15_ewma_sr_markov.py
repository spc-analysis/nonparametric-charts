"""Пример 4.15 — EWMA-SR: матрица переходов марковской цепи.

Источник
--------
Chakraborti, S. and Graham, M.A. (2019). *Nonparametric Statistical
Process Control*. John Wiley & Sons.
Раздел 4.3.3, пример 4.15, стр. 251–252, рисунок 4.21.

Что показывает пример
---------------------
EWMA-SR для n = 6 с параметрами λ = 0.1, L = 3 и ν = 9 подынтервалами.
Стационарные границы ±6.565 (ур. 4.22, стр. 215). В книге приведена
матрица переходов ``M = (1/64)·[целые числа]`` (стр. 252); здесь она
сверяется поэлементно, включая вероятности поглощения из крайних
состояний (5/64).
"""

from __future__ import annotations

import numpy as np

from _common import ExampleReport
from nonparametric_charts.utils.run_length import ewma_signed_rank_run_length

# Матрица Q из книги (стр. 252): 9×9 в порядке состояний −4…4.
Q_BOOK_COUNTS = np.array([
    [32, 24, 3, 0, 0, 0, 0, 0, 0],
    [7, 30, 25, 2, 0, 0, 0, 0, 0],
    [0, 10, 32, 20, 2, 0, 0, 0, 0],
    [0, 0, 14, 32, 17, 1, 0, 0, 0],
    [0, 0, 0, 14, 36, 14, 0, 0, 0],
    [0, 0, 0, 1, 17, 32, 14, 0, 0],
    [0, 0, 0, 0, 2, 20, 32, 10, 0],
    [0, 0, 0, 0, 0, 2, 25, 30, 7],
    [0, 0, 0, 0, 0, 0, 3, 24, 32],
], dtype=int)

# Вероятности поглощения из крайних состояний (строка −4 и строка 4).
ABSORB_BOOK = [5, 5]


def main() -> int:
    rep = ExampleReport(
        "4.15",
        "EWMA-SR: матрица переходов марковской цепи",
        "Chakraborti & Graham (2019), § 4.3.3, пример 4.15, "
        "стр. 251–252, рис. 4.21",
    )
    rep.start()

    result = ewma_signed_rank_run_length(6, lam=0.1, L=3.0, nu=9)

    rep.section("Параметры карты (книга, стр. 251)")
    rep.check("λ", result.lam, 0.1)
    rep.check("L", result.metadata["L"], 3.0)
    rep.check("UCL", result.ucl, 6.565, approx=True, tol=1e-3)
    rep.check("LCL", result.lcl, -6.565, approx=True, tol=1e-3)
    rep.check("ν", result.nu, 9)

    rep.section("Матрица Q (книга, стр. 252)")
    matrix = np.asarray(result.transition_matrix)
    order = np.argsort(result.states)          # порядок −4…4, как в книге
    counts = np.round(matrix[np.ix_(order, order)] * 64).astype(int)
    rep.check("(1/64)·Q", counts.tolist(), Q_BOOK_COUNTS.tolist())

    absorb = np.round((1.0 - matrix.sum(axis=1))[order] * 64).astype(int)
    rep.check("вероятности поглощения", [int(absorb[0]), int(absorb[-1])],
              ABSORB_BOOK)

    rep.section("Середины состояний (рис. 4.21, стр. 251)")
    midpoints = [round(float(value), 3) for value in result.states[order]]
    rep.check("середины", midpoints,
              [-5.836, -4.377, -2.918, -1.459, 0.0,
               1.459, 2.918, 4.377, 5.836])

    rep.section("Характеристики RL (наша реализация)")
    rep.line(f"ARL_IC = {result.arl:.2f}, SDRL_IC = {result.sdrl:.2f}, "
             f"MRL_IC = {result.mrl} (книга ARL не приводит).")

    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
