"""Пример 2.3 — контрольные границы с неравными хвостами.

Источник
--------
Chakraborti, S. and Graham, M.A. (2019). *Nonparametric Statistical
Process Control*. John Wiley & Sons.
§ 2.1.16 «Вероятностные границы», стр. 60–62; пример 2.3, стр. 61.

Что показывает пример
---------------------
Для нормальной статистики задаются неравные хвосты ``α_L = 0.0015`` и
``α_U = 0.0005``, так что ``FAR = α_L + α_U = 0.002``. Из уравнений
``P(Z ≤ −z_{α_L}) = α_L`` и ``P(Z ≥ z_{α_U}) = α_U`` получаются
``z_{0.0015} = 2.97`` и ``z_{0.0005} = 3.29``:

``UCL = μ_T + 3.29σ_T``, ``LCL = μ_T − 2.97σ_T``.

Такой набор границ нужен, когда восходящий сдвиг опаснее нисходящего:
верхняя граница дальше от CL, а нижняя ближе.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np

from _common import ROOT, ExampleReport
from nonparametric_charts.utils.plot_style import apply_minimal_latex_style
from nonparametric_charts.utils.spc_foundations import (
    false_alarm_rate,
    oc_curve_normal,
    probability_limits,
)

ALPHA_L = 0.0015
ALPHA_U = 0.0005


def main() -> int:
    rep = ExampleReport(
        "2.3",
        "Контрольные границы с неравными хвостами",
        "Chakraborti & Graham (2019), § 2.1.16, стр. 60–62; "
        "пример 2.3, стр. 61",
    )
    rep.start()

    rep.section("Номинальные хвосты (стр. 61)")
    rep.check("α_L", ALPHA_L, 0.0015)
    rep.check("α_U", ALPHA_U, 0.0005)
    rep.check("FAR = α_L + α_U", ALPHA_L + ALPHA_U, 0.002, approx=True)

    limits = probability_limits(
        0.0, 1.0, far_lower=ALPHA_L, far_upper=ALPHA_U
    )
    rep.section("Константы для нанесения на карту: z_{α_L}, z_{α_U}")
    rep.check("z_{0.0015} (нижняя граница)", round(limits.k_lower, 2), 2.97,
              approx=True, tol=1e-2)
    rep.check("z_{0.0005} (верхняя граница)", round(limits.k_upper, 2), 3.29,
              approx=True, tol=1e-2)
    rep.line(str(limits))

    rep.section("Проверка достигнутой FAR")
    far = false_alarm_rate(limits.cl, limits)
    rep.check("FAR (расчёт по нормальному распределению)", round(far, 6),
              0.002, approx=True, tol=1e-6)
    rep.line(
        "LCL ближе к CL, чем UCL: такой выбор оправдан, когда опасен "
        "именно восходящий сдвиг (стр. 61)."
    )

    # --- график: хвосты и OC-кривая -------------------------------- #
    apply_minimal_latex_style()
    fig, axes = plt.subplots(1, 2, figsize=(10.0, 3.8))

    ax = axes[0]
    grid = np.linspace(-4.2, 4.6, 800)
    density = np.exp(-grid ** 2 / 2) / np.sqrt(2 * np.pi)
    ax.plot(grid, density, color='black', linewidth=1.0)
    for bound, sign in ((limits.lcl, -1), (limits.ucl, 1)):
        ax.axvline(bound, color='#C0392B', linewidth=1.0)
        mask = grid <= bound if sign < 0 else grid >= bound
        ax.fill_between(grid, 0, density, where=mask, color='#C0392B',
                        alpha=0.25, linewidth=0)
    ax.set_xlabel(r'$Z$')
    ax.set_ylabel(r'плотность $N(0,1)$')
    ax.text(limits.lcl - 0.25, 0.06, r'$\alpha_L$', ha='right', fontsize=8)
    ax.text(limits.ucl + 0.25, 0.02, r'$\alpha_U$', ha='left', fontsize=8)

    ax = axes[1]
    deltas = np.linspace(0.0, 4.0, 161)
    curve = oc_curve_normal(limits, deltas)
    ax.plot(curve['delta'], curve['beta'], color='black', linewidth=1.0,
            label=r'$\beta(\delta)$')
    ax.plot(curve['delta'], curve['ald'], color='0.5', linestyle='--',
            linewidth=0.9, label=r'$1/P(\text{сигнал})$')
    ax.set_yscale('log')
    ax.set_xlabel(r'сдвиг $\delta$ (в единицах $\sigma$)')
    ax.set_ylabel('вероятность / среднее число')
    ax.legend(loc='upper right', fontsize=7, frameon=False)

    path = rep.results_dir() / "example_2_3_unequal_tails.png"
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    rep.section("График")
    rep.line(f"сохранён: {path.relative_to(ROOT)}")

    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
