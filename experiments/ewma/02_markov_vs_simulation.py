#!/usr/bin/env python3
"""Сходимость марковской цепи EWMA по числу подынтервалов ``ν``.

Воспроизводит табл. 4.4 книги (стр. 213–214): при фиксированных ``λ`` и
``L`` марковская ``ARL`` сходится к результату симуляции с ростом ``ν``.
Дополнительно сравнивает марковский расчёт с Монте-Карло (100 000 серий).

Источник: Chakraborti & Graham (2019), §4.2.3.3, стр. 210–214;
Note 4.3, стр. 213–214.

Запуск из корня репозитория:
    poetry run python experiments/ewma/02_markov_vs_simulation.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "src")

from nonparametric_charts.utils.run_length import (  # noqa: E402
    ewma_sign_run_length,
    simulate_ewma_sign_run_length,
)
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

NU_VALUES = (21, 51, 101, 251, 501, 1001)
CASES = (
    ('lambda=0.05, L=2.472', 0.05, 2.472, 369.49),
    ('lambda=0.10, L=2.588', 0.10, 2.588, 373.80),
)


def main() -> int:
    print('Сходимость марковской цепи EWMA-SN по ν')
    print('Источник: Chakraborti & Graham (2019), табл. 4.4, стр. 214')

    curves = {}
    header = f"{'ν':>6}" + ''.join(f'{label:>22}' for label, *_ in CASES)
    print('\n' + header)
    print('-' * len(header))

    for nu in NU_VALUES:
        row = f'{nu:6d}'
        for label, lam, L, _ in CASES:
            result = ewma_sign_run_length(1, lam=lam, L=L, nu=nu)
            curves.setdefault(label, []).append(result.arl)
            row += f'{result.arl:22.4f}'
        print(row)

    print('\nКонтрольные значения книги (ν = 1001):')
    for label, lam, L, expected in CASES:
        got = curves[label][-1]
        print(f'  {label}: получено {got:.4f}, книга {expected:.2f}, '
              f'отклонение {abs(got - expected) / expected:.2%}')

    print('\nСимуляция Монте-Карло (100 000 серий):')
    simulated = {}
    for label, lam, L, _ in CASES:
        result = simulate_ewma_sign_run_length(
            1, lam=lam, L=L, n_rep=100_000, seed=20261109,
        )
        simulated[label] = result.arl
        print(f'  {label}: ARL = {result.arl:.3f} '
              f'(SE = {result.metadata["standard_error_arl"]:.3f})')

    import matplotlib.pyplot as plt

    apply_minimal_latex_style()
    figure, ax = plt.subplots(figsize=(8.5, 5.0))
    colors = (ACCENT, PALETTE[1])
    for (label, *_), color in zip(CASES, colors):
        ax.plot(NU_VALUES, curves[label], color=color, linewidth=1.2,
                marker='o', markersize=3.5, label=label)
        ax.axhline(simulated[label], color=color, linewidth=0.8,
                   linestyle='--', alpha=0.7)
    ax.set_xscale('log')
    ax.set_xlabel(r'$\nu$ (' + math_text('число подынтервалов') + ')')
    ax.set_ylabel(r'$\mathrm{ARL}_{IC}$')
    ax.set_title('EWMA-SN: сходимость марковской цепи', color=INK)
    ax.legend(fontsize=9, frameon=False)
    despine(ax)
    figure.tight_layout()

    RESULTS.mkdir(parents=True, exist_ok=True)
    path = RESULTS / 'ewma_markov_convergence.png'
    figure.savefig(path, dpi=200)
    plt.close(figure)
    print(f'\nГрафик сохранён: {path.relative_to(ROOT)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
