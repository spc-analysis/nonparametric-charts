#!/usr/bin/env python3
"""Стоимость марковского расчёта RL EWMA.

Показывает, как время полного расчёта (матрица ``Q`` + решение системы +
развёртка PMF) растёт с числом подынтервалов ``ν`` и размером подгруппы
``n``. Расчёт PMF усечён по медиане: ``ARL`` от усечения не зависит.

Источник: Chakraborti & Graham (2019), §4.2.3.3.1, стр. 210–212;
Note 4.3, стр. 213–214.

Запуск из корня репозитория:
    poetry run python experiments/ewma/04_performance.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, "src")

from nonparametric_charts.utils.run_length import (  # noqa: E402
    ewma_sign_run_length,
    ewma_signed_rank_run_length,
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
REPEATS = 2


def timed(call, repeats: int = REPEATS) -> tuple[float, float]:
    """Минимальное время вызова и достигнутая ARL."""
    best = None
    arl = float('nan')
    for _ in range(repeats):
        start = time.perf_counter()
        result = call()
        elapsed = time.perf_counter() - start
        arl = result.arl
        if best is None or elapsed < best:
            best = elapsed
    assert best is not None
    return best, arl


def main() -> int:
    print('Стоимость марковского расчёта RL EWMA')
    print('Источник: Chakraborti & Graham (2019), §4.2.3.3, стр. 210–214')

    rows = []
    header = f"{'карта':>8} {'n':>3} {'ν':>5} {'время, с':>10} {'ARL':>12}"
    print('\n' + header)
    print('-' * len(header))

    for nu in NU_VALUES:
        elapsed, arl = timed(lambda nu=nu: ewma_sign_run_length(
            1, lam=0.10, L=2.667, nu=nu, max_quantile=0.5,
        ))
        rows.append(('SN', 1, nu, elapsed, arl))
        print(f"{'SN':>8} {1:3d} {nu:5d} {elapsed:10.4f} {arl:12.3f}")

    for nu in (21, 51, 101, 251):
        elapsed, arl = timed(lambda nu=nu: ewma_signed_rank_run_length(
            10, lam=0.10, L=2.794, nu=nu, max_quantile=0.5,
        ))
        rows.append(('SR', 10, nu, elapsed, arl))
        print(f"{'SR':>8} {10:3d} {nu:5d} {elapsed:10.4f} {arl:12.3f}")

    import matplotlib.pyplot as plt

    apply_minimal_latex_style()
    figure, ax = plt.subplots(figsize=(8.0, 4.8))
    for index, (statistic, n) in enumerate((('SN', 1), ('SR', 10))):
        subset = [row for row in rows if row[0] == statistic and row[1] == n]
        if not subset:
            continue
        nu = [row[2] for row in subset]
        seconds = [row[3] for row in subset]
        color = ACCENT if index == 0 else PALETTE[1]
        ax.plot(nu, seconds, color=color, linewidth=1.2,
                marker='o', markersize=3.5, label=f'{statistic}, n = {n}')
    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.set_xlabel(r'$\nu$ (' + math_text('число подынтервалов') + ')')
    ax.set_ylabel(math_text('время, с'))
    ax.set_title('EWMA: стоимость марковского расчёта', color=INK)
    ax.legend(fontsize=9, frameon=False)
    despine(ax)
    figure.tight_layout()

    RESULTS.mkdir(parents=True, exist_ok=True)
    path = RESULTS / 'ewma_performance.png'
    figure.savefig(path, dpi=200)
    plt.close(figure)
    print(f'\nГрафик сохранён: {path.relative_to(ROOT)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
