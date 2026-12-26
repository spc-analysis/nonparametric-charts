#!/usr/bin/env python3
"""Совместный подбор ``(λ, L)`` EWMA-карт.

Для каждого ``λ`` из сетки ``L`` подбирается под номинальную ``ARL_IC``,
затем считается ``ARL`` при целевом сдвиге ``δ``. Выбирается вариант с
минимальной ``ARL_OOC`` при выполненном ограничении на ``ARL_IC``.

Источник: Chakraborti & Graham (2019), §3.2.3 (выбор параметров),
§4.2.3.1/4.2.3.4, стр. 208–216.

Запуск из корня репозитория:
    poetry run python experiments/ewma/03_design_lambda_L.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "src")

from nonparametric_charts.utils.run_length_design import (  # noqa: E402
    design_ewma_lambda_L,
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

LAMBDAS = (0.05, 0.10, 0.20, 0.30)
TARGET_ARL = 500.0
DELTAS = (0.5, 1.0, 1.5)


def print_result(title: str, result) -> None:
    print(f'\n{title}')
    print(f"  выбрано: λ = {result.lam:g}, L = {result.L:.4f}")
    print(f"  ARL_IC = {result.arl_ic:.2f} (номинал {result.target_arl:g})")
    print(f"  ARL_OOC(δ = {result.delta:g}) = {result.arl_ooc:.2f}")
    header = f"{'λ':>6} {'L':>9} {'ARL_IC':>10} {'ARL_OOC':>10}"
    print('  ' + header)
    print('  ' + '-' * len(header))
    for row in result.table:
        mark = f"  ({row['note']})" if row.get('note') else ''
        print(f"  {row['lam']:6.2f} {row['L']:9.4f} "
              f"{row['arl_ic']:10.2f} {row['arl_ooc']:10.2f}{mark}")


def main() -> int:
    print('Совместный подбор (λ, L) для EWMA')
    print('Источник: Chakraborti & Graham (2019), §3.2.3; §4.2.3')

    sn = design_ewma_lambda_L(
        1, TARGET_ARL, DELTAS, statistic='SN', sided='two',
        lambdas=LAMBDAS, nu=101, tol=5e-3,
    )
    print_result('EWMA-SN, n = 1, сдвиги δ = 0.5, 1.0, 1.5', sn)

    sr = design_ewma_lambda_L(
        10, TARGET_ARL, 1.0, statistic='SR', sided='two',
        lambdas=(0.05, 0.10, 0.20), nu=101, tol=5e-3,
        ooc_method='exact',
    )
    print_result('EWMA-SR, n = 10, сдвиг δ = 1.0', sr)

    import matplotlib.pyplot as plt

    apply_minimal_latex_style()
    figure, axes = plt.subplots(1, 2, figsize=(11.5, 4.6))

    for ax, result, title in (
        (axes[0], sn, 'EWMA-SN, n = 1'),
        (axes[1], sr, 'EWMA-SR, n = 10'),
    ):
        rows = list(result.table)
        lam = [row['lam'] for row in rows]
        ooc = [row['arl_ooc'] for row in rows]
        ic = [row['arl_ic'] for row in rows]
        ax.plot(lam, ooc, color=ACCENT, linewidth=1.2, marker='o',
                markersize=3.5, label=r'$\mathrm{ARL}_{OOC}$')
        ax.plot(lam, ic, color=PALETTE[2], linewidth=1.0, marker='s',
                markersize=3.0, linestyle='--',
                label=r'$\mathrm{ARL}_{IC}$')
        ax.axhline(TARGET_ARL, color=INK, linewidth=0.8, linestyle=':')
        ax.axvline(result.lam, color=PALETTE[3], linewidth=0.9,
                   linestyle='-.', label=math_text('выбор'))
        ax.set_xlabel(r'$\lambda$')
        ax.set_ylabel(r'$\mathrm{ARL}$')
        ax.set_title(title, color=INK)
        ax.legend(fontsize=8, frameon=False)
        despine(ax)

    figure.tight_layout()
    RESULTS.mkdir(parents=True, exist_ok=True)
    path = RESULTS / 'ewma_lambda_L_design.png'
    figure.savefig(path, dpi=200)
    plt.close(figure)
    print(f'\nГрафик сохранён: {path.relative_to(ROOT)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
