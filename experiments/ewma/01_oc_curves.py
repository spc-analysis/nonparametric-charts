#!/usr/bin/env python3
"""OC-кривые EWMA-SN и EWMA-SR: ``ARL(δ)`` для разных распределений.

Считает ``ARL`` по сетке сдвигов ``δ`` для распределений normal, ``t``,
Laplace, logistic, uniform (для SR — симметричные), а также gamma
(только SN: знаковая карта не требует симметрии). Строит две панели:

* EWMA-SN, ``n = 1``, ``λ = 0.1``, ``L = 2.667`` (номинал ``ARL_IC = 500``;
  ср. пример 4.13 и табл. 4.4 книги);
* EWMA-SR, ``n = 10``, ``λ = 0.1``, ``L = 2.794`` (номинал 500).

Источник: Chakraborti & Graham (2019), §4.2.3, стр. 208–218;
примеры 4.11–4.15, стр. 240–252. При ``δ = 0`` ARL не зависит от
распределения.

Запуск из корня репозитория:
    poetry run python experiments/ewma/01_oc_curves.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "src")

from nonparametric_charts.utils.run_length_design import ewma_oc_curve  # noqa: E402
from nonparametric_charts.utils.plot_style import (  # noqa: E402
    ACCENT,
    INK,
    PALETTE,
    apply_minimal_latex_style,
    despine,
    math_text,
)

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results" / "experiments"

DELTAS = np.round(np.arange(0.0, 3.01, 0.25), 2)
SN_DISTRIBUTIONS = ('normal', 't', 'laplace', 'logistic', 'uniform', 'gamma')
SR_DISTRIBUTIONS = ('normal', 't', 'laplace', 'logistic', 'uniform')

SN_DESIGN = dict(n=1, lam=0.10, L=2.667)
SR_DESIGN = dict(n=10, lam=0.10, L=2.794)


def compute(design: dict, statistic: str,
            distributions: tuple[str, ...]) -> dict[str, np.ndarray]:
    """Кривые ``ARL(δ)`` для набора распределений."""
    curves = {}
    for distribution in distributions:
        frame = ewma_oc_curve(
            design['n'], design['lam'], design['L'], DELTAS,
            statistic=statistic, sided='two', distribution=distribution,
            nu=201,
        )
        curves[distribution] = frame['arl'].to_numpy()
    return curves


def print_table(curves: dict[str, np.ndarray], label: str) -> None:
    """Напечатать таблицу ``ARL(δ)``."""
    print(f'\n{label}')
    header = 'delta  ' + '  '.join(f'{name:>9}' for name in curves)
    print(header)
    print('-' * len(header))
    for index, delta in enumerate(DELTAS):
        values = '  '.join(f'{curve[index]:9.3f}' for curve in curves.values())
        print(f'{delta:5.2f}  {values}')


def main() -> int:
    print('OC-кривые EWMA: ARL(δ)')
    print('Источник: Chakraborti & Graham (2019), §4.2.3, стр. 208–218')

    sn_curves = compute(SN_DESIGN, 'SN', SN_DISTRIBUTIONS)
    print_table(
        sn_curves,
        "EWMA-SN: n=1, λ=0.10, L=2.667 (ARL_IC ≈ 500)",
    )

    sr_curves = compute(SR_DESIGN, 'SR', SR_DISTRIBUTIONS)
    print_table(
        sr_curves,
        "EWMA-SR: n=10, λ=0.10, L=2.794 (ARL_IC ≈ 500)",
    )

    ic_values = [curve[0] for curve in sn_curves.values()]
    print(
        '\nIC-проверка: ARL(0) по SN = '
        f'{ic_values[0]:.6f}; разброс по распределениям = '
        f'{max(ic_values) - min(ic_values):.1e}'
    )

    import matplotlib.pyplot as plt

    apply_minimal_latex_style()
    figure, axes = plt.subplots(1, 2, figsize=(12, 4.8), sharey=True)

    for ax, curves, title in (
        (axes[0], sn_curves, 'EWMA-SN'),
        (axes[1], sr_curves, 'EWMA-SR'),
    ):
        for index, (name, curve) in enumerate(curves.items()):
            color = ACCENT if index == 0 else PALETTE[index % len(PALETTE)]
            ax.plot(
                DELTAS, curve, color=color, linewidth=1.1,
                marker='o', markersize=2.5, label=name,
            )
        ax.set_yscale('log')
        ax.set_xlabel(
            r'$\delta$ (' + math_text('сдвиг в единицах') + r' $\sigma$)'
        )
        ax.set_title(title, color=INK)
        ax.axhline(1.0, color=INK, linewidth=0.8, linestyle=':')
        despine(ax)
        ax.legend(fontsize=8, frameon=False, ncol=2)

    axes[0].set_ylabel(r'$\mathrm{ARL}(\delta)$')
    figure.tight_layout()

    RESULTS.mkdir(parents=True, exist_ok=True)
    path = RESULTS / 'ewma_oc_curves.png'
    figure.savefig(path, dpi=200)
    plt.close(figure)
    print(f'\nГрафик сохранён: {path.relative_to(ROOT)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
