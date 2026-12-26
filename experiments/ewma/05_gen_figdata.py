#!/usr/bin/env python3
"""Координаты графиков отчёта о верификации EWMA (``docs/reports``).

Генерирует макросы ``docs/reports/ewma_macros.tex``:

* OC-кривые ``ARL(δ)`` для EWMA-SN и EWMA-SR (normal, t, Laplace);
* сходимость марковской цепи по ``ν`` для двух вариантов табл. 4.4;
* ``ARL_OOC`` в зависимости от ``λ`` при подобранном ``L``;
* скалярные контрольные значения (ARL, SDRL, перцентили примера 4.13).

Источник: Chakraborti & Graham (2019), §4.2.3, стр. 208–218;
примеры 4.11–4.15, стр. 240–252.

Запуск из корня репозитория:
    poetry run python experiments/ewma/05_gen_figdata.py \
        > docs/reports/ewma_macros.tex
"""

from __future__ import annotations

import sys

import numpy as np

sys.path.insert(0, "src")

from nonparametric_charts.utils.run_length import (  # noqa: E402
    ewma_sign_run_length,
)
from nonparametric_charts.utils.run_length_design import (  # noqa: E402
    design_ewma_lambda_L,
    ewma_oc_curve,
)

DELTAS = np.round(np.arange(0.0, 3.01, 0.25), 2)
NU_VALUES = np.array([21, 51, 101, 251, 501])
LAMBDAS = (0.05, 0.10, 0.20, 0.30)


def coordinates(x, y) -> str:
    """Координаты для pgfplots: ``(x,y) (x,y) ...``."""
    return ' '.join(f'({a:.4f},{b:.6f})' for a, b in zip(x, y))


def define(name: str, x, y) -> None:
    print(f'\\def\\{name}{{{coordinates(x, y)}}}')


def main() -> int:
    print('% Сгенерировано experiments/ewma/05_gen_figdata.py.')
    print('% Не редактировать вручную: пересобрать командой make ewma.')
    print()

    print('% --- OC-кривые: EWMA-SN, n=1, λ=0.10, L=2.667 ---')
    for distribution in ('normal', 't', 'laplace'):
        frame = ewma_oc_curve(
            1, 0.10, 2.667, DELTAS, statistic='SN',
            distribution=distribution, nu=201,
        )
        define(f'ocSN{distribution.capitalize()}', DELTAS,
               frame['arl'].to_numpy())
    print()

    print('% --- OC-кривые: EWMA-SR, n=10, λ=0.10, L=2.794 ---')
    for distribution in ('normal', 't', 'laplace'):
        frame = ewma_oc_curve(
            10, 0.10, 2.794, DELTAS, statistic='SR',
            distribution=distribution, nu=201,
        )
        define(f'ocSR{distribution.capitalize()}', DELTAS,
               frame['arl'].to_numpy())
    print()

    print('% --- Сходимость по ν: n=1, λ=0.05, L=2.472 ---')
    low = np.array([
        ewma_sign_run_length(1, lam=0.05, L=2.472, nu=int(nu)).arl
        for nu in NU_VALUES
    ])
    define('ewmaNuLow', NU_VALUES, low)
    print('% --- Сходимость по ν: n=1, λ=0.10, L=2.588 ---')
    mid = np.array([
        ewma_sign_run_length(1, lam=0.10, L=2.588, nu=int(nu)).arl
        for nu in NU_VALUES
    ])
    define('ewmaNuMid', NU_VALUES, mid)
    print()

    print('% --- ARL_OOC(λ): EWMA-SN, n=1, δ=0.5,1.0,1.5 ---')
    sn = design_ewma_lambda_L(
        1, 500.0, (0.5, 1.0, 1.5), statistic='SN', sided='two',
        lambdas=LAMBDAS, nu=101, tol=5e-3,
    )
    define('ewmaLambdaSN', [row['lam'] for row in sn.table],
           [row['arl_ooc'] for row in sn.table])
    print('% --- ARL_OOC(λ): EWMA-SR, n=10, δ=1.0 ---')
    sr = design_ewma_lambda_L(
        10, 500.0, 1.0, statistic='SR', sided='two',
        lambdas=(0.05, 0.10, 0.20), nu=101, tol=5e-3, method='exact',
    )
    define('ewmaLambdaSR', [row['lam'] for row in sr.table],
           [row['arl_ooc'] for row in sr.table])
    print()

    print('% --- Контрольные значения примера 4.13 ---')
    example = ewma_sign_run_length(1, lam=0.05, L=2.0, nu=9)
    print(rf'\def\ewmaArlExample{{{example.arl:.2f}}}')
    print(rf'\def\ewmaSdrlExample{{{example.sdrl:.2f}}}')
    print(rf'\def\ewmaMrlExample{{{example.mrl:.0f}}}')
    tags = {
        0.05: 'Five', 0.25: 'TwentyFive', 0.5: 'Fifty',
        0.75: 'SeventyFive', 0.95: 'NinetyFive',
    }
    for level, tag in tags.items():
        print(rf'\def\ewmaPct{tag}{{{example.percentiles[level]}}}')
    print(rf'\def\ewmaUclExample{{{example.ucl:.3f}}}')
    print(rf'\def\ewmaLclExample{{{example.lcl:.3f}}}')
    print()

    print('% --- Выбор (λ, L) ---')
    print(rf'\def\ewmaDesignSnLambda{{{sn.lam:g}}}')
    print(rf'\def\ewmaDesignSnL{{{sn.L:.4f}}}')
    print(rf'\def\ewmaDesignSnArlIC{{{sn.arl_ic:.2f}}}')
    print(rf'\def\ewmaDesignSnArlOOC{{{sn.arl_ooc:.2f}}}')
    print(rf'\def\ewmaDesignSrLambda{{{sr.lam:g}}}')
    print(rf'\def\ewmaDesignSrL{{{sr.L:.4f}}}')
    print(rf'\def\ewmaDesignSrArlIC{{{sr.arl_ic:.2f}}}')
    print(rf'\def\ewmaDesignSrArlOOC{{{sr.arl_ooc:.2f}}}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
