"""Пример 2.4 — односторонняя верхняя контрольная граница.

Источник
--------
Chakraborti, S. and Graham, M.A. (2019). *Nonparametric Statistical
Process Control*. John Wiley & Sons.
§ 2.1.16 «Вероятностные границы», стр. 61–62; пример 2.4, стр. 62.

Что показывает пример
---------------------
Отслеживается только восходящий сдвиг среднего нормального процесса.
Номинальная ``FAR = 0.0025`` делится целиком в верхний хвост:
``α_L = 0``, ``α_U = 0.0025``. Из ``P(Z ≥ z_{0.0025}) = 0.0025`` получается
``z_{0.0025} = 2.81`` (99.75-й процентиль), и карта имеет только ``UCL``:

``UCL = μ_T + 2.81σ_T``, ``LCL`` отсутствует.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np

from _common import ROOT, ExampleReport
from nonparametric_charts.utils.plot_style import apply_minimal_latex_style
from nonparametric_charts.utils.spc_foundations import (
    false_alarm_rate,
    k_sigma_limits,
    oc_curve_normal,
    probability_limits,
)

FAR = 0.0025


def main() -> int:
    rep = ExampleReport(
        "2.4",
        "Односторонняя верхняя граница",
        "Chakraborti & Graham (2019), § 2.1.16, стр. 61–62; "
        "пример 2.4, стр. 62",
    )
    rep.start()

    rep.section("Номинальная FAR и деление хвостов (стр. 62)")
    rep.check("α_U", FAR, 0.0025)
    limits = probability_limits(0.0, 1.0, far_lower=0.0, far_upper=FAR)
    rep.check("α_L", limits.far_lower, 0.0)
    rep.check("граница только верхняя", limits.sided, 'upper')
    rep.check("LCL отсутствует", limits.lcl is None, True)

    rep.section("Константа нанесения на карту: z_{0.0025}")
    rep.check("z_{0.0025}", round(limits.k_upper, 2), 2.81, approx=True,
              tol=1e-2)
    rep.check("UCL = μ_T + 2.81σ_T", round(limits.ucl, 2), 2.81, approx=True,
              tol=1e-2)
    rep.line(str(limits))

    rep.section("Проверка достигнутой FAR")
    far = false_alarm_rate(limits.cl, limits)
    rep.check("FAR = P(Z > UCL)", round(far, 6), FAR, approx=True, tol=1e-6)

    rep.line(
        "99.75-й процентиль: при односторонней карте вся вероятность "
        "ложной тревоги уходит в верхний хвост."
    )

    # --- график: хвост и вероятность сигнала ------------------------ #
    apply_minimal_latex_style()
    fig, axes = plt.subplots(1, 2, figsize=(10.0, 3.8))

    ax = axes[0]
    grid = np.linspace(-4.2, 4.6, 800)
    density = np.exp(-grid ** 2 / 2) / np.sqrt(2 * np.pi)
    ax.plot(grid, density, color='black', linewidth=1.0)
    ax.axvline(limits.ucl, color='#C0392B', linewidth=1.0)
    ax.fill_between(grid, 0, density, where=grid >= limits.ucl,
                    color='#C0392B', alpha=0.25, linewidth=0)
    ax.set_xlabel(r'$Z$')
    ax.set_ylabel(r'плотность $N(0,1)$')
    ax.text(limits.ucl + 0.2, 0.03, r'$\alpha_U$', ha='left', fontsize=8)

    ax = axes[1]
    deltas = np.linspace(0.0, 4.0, 161)
    curve = oc_curve_normal(limits, deltas)
    curve_3sigma = oc_curve_normal(k_sigma_limits(0.0, 1.0), deltas)
    ax.plot(curve['signal'], color='black', linewidth=1.0,
            label=r'$UCL=\mu_T+2.81\sigma_T$')
    ax.plot(curve_3sigma['delta'], curve_3sigma['signal'], color='#C0392B',
            linewidth=1.0, label=r'$UCL=\mu_T+3\sigma_T$')
    ax.set_xlabel(r'сдвиг $\delta$ (в единицах $\sigma$)')
    ax.set_ylabel(r'$P(\text{сигнал} \mid \delta)$')
    ax.legend(loc='lower right', fontsize=7, frameon=False)

    path = rep.results_dir() / "example_2_4_one_sided_upper.png"
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    rep.section("График")
    rep.line(f"сохранён: {path.relative_to(ROOT)}")

    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
