"""Пример 4.13 — EWMA-SN: длина серии марковской цепью.

Источник
--------
Chakraborti, S. and Graham, M.A. (2019). *Nonparametric Statistical
Process Control*. John Wiley & Sons.
Раздел 4.3.3, пример 4.13, стр. 245–248, рисунок 4.19.

Что показывает пример
---------------------
EWMA-SN по индивидуальным данным (n = 1) с параметрами λ = 0.05, L = 2 и
ν = 9 подынтервалами между границами. Стационарные границы
±L·sqrt(λ/(2−λ)) = ±0.320 (ур. 4.15, стр. 209); интервал делится на девять
подынтервалов (рис. 4.19, стр. 246).

Марковская цепь даёт ARL_IC = 25.00, SDRL_IC = 20.00 и перцентили
5/25/50/75/95 = 5, 11, 19, 33, 65 (стр. 248) — эти значения и проверяются.
"""

from __future__ import annotations

import numpy as np

from _common import ROOT, ExampleReport, plot_run_length
from nonparametric_charts.utils.run_length import ewma_sign_run_length

# Книжные характеристики RL (стр. 248).
ARL_BOOK = 25.00
SDRL_BOOK = 20.00
PERCENTILES_BOOK = {0.05: 5, 0.25: 11, 0.5: 19, 0.75: 33, 0.95: 65}


def main() -> int:
    rep = ExampleReport(
        "4.13",
        "EWMA-SN: распределение длины серии (марковская цепь)",
        "Chakraborti & Graham (2019), § 4.3.3, пример 4.13, "
        "стр. 245–248, рис. 4.19",
    )
    rep.start()

    result = ewma_sign_run_length(1, lam=0.05, L=2.0, nu=9)

    rep.section("Параметры карты (книга, стр. 245)")
    rep.check("λ", result.lam, 0.05)
    rep.check("L", result.metadata["L"], 2.0)
    rep.check("UCL", result.ucl, 0.320, approx=True, tol=1e-3)
    rep.check("LCL", result.lcl, -0.320, approx=True, tol=1e-3)
    rep.check("ν", result.nu, 9)

    rep.section("Характеристики RL (книга, стр. 248)")
    rep.check("ARL_IC", result.arl, ARL_BOOK, approx=True, tol=1e-2)
    rep.check("SDRL_IC", result.sdrl, SDRL_BOOK, approx=True, tol=1e-2)
    for level, expected in PERCENTILES_BOOK.items():
        rep.check(f"перцентиль {int(level * 100)}%", result.percentiles[level],
                  expected)

    rep.section("Матрица переходов (ν = 9)")
    matrix = np.asarray(result.transition_matrix)
    rep.check("размер Q", matrix.shape, (9, 9))
    row_absorb = 1.0 - matrix.sum(axis=1)
    top = int(np.argmax(result.states))
    bottom = int(np.argmin(result.states))
    rep.check("поглощение из крайних состояний",
              [round(float(row_absorb[top]), 6),
               round(float(row_absorb[bottom]), 6)],
              [0.5, 0.5])
    rep.line("Середины состояний: "
             + ", ".join(f"{value:.3f}" for value in result.states) + ".")

    path = rep.results_dir() / "example_4_13_ewma_sn_markov.png"
    rep.section("График распределения RL")
    plot_run_length(result, path, "EWMA-SN: распределение длины серии "
                                  r"($\lambda=0.05$, $L=2$, $\nu=9$)")
    rep.line(f"сохранён: {path.relative_to(ROOT)}")

    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
