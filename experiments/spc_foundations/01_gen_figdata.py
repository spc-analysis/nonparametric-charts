"""Генератор макросов графиков отчёта `docs/reports/spc_foundations.tex`.

Считает координаты кривых модулем `utils/spc_foundations.py` и печатает
LaTeX-макросы в формате `pgfplots` (`\\def\\имя{(x,y) (x,y) ...}`).

Запуск из корня репозитория::

    .venv/bin/python experiments/spc_foundations/01_gen_figdata.py > docs/reports/spc_foundations_macros.tex

или через Makefile::

    make -C docs/reports foundations
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / 'src') not in sys.path:
    sys.path.insert(0, str(ROOT / 'src'))

import numpy as np  # noqa: E402
from scipy import stats  # noqa: E402

from nonparametric_charts.utils.spc_foundations import (  # noqa: E402
    FAR_INDUSTRY,
    false_alarm_probability,
    geometric_run_length,
    k_sigma_limits,
    oc_curve_normal,
    probability_limits,
)

THREE_SIGMA = k_sigma_limits(0.0, 1.0, k=3.0)
EXAMPLE_2_3 = probability_limits(0.0, 1.0, far_lower=0.0015, far_upper=0.0005)
EXAMPLE_2_4 = probability_limits(0.0, 1.0, far_lower=0.0, far_upper=0.0025)

DELTAS = np.linspace(0.0, 4.0, 81)


def _points(xs, ys) -> str:
    return ' '.join(f'({float(x):.4f},{float(y):.6f})' for x, y in zip(xs, ys))


def _emit(name: str, xs, ys, comment: str) -> None:
    print(f'% {comment}')
    print(f'\\def\\{name}{{{_points(xs, ys)}}}')


def main() -> int:
    print('% Автоматически сгенерировано experiments/spc_foundations/'
          '01_gen_figdata.py — не редактировать вручную.')
    print()

    # 1. Геометрическое распределение длины серии в IC (стр. 47).
    rl = geometric_run_length(FAR_INDUSTRY)
    cdf_upper = float(rl.survival(0))  # 1.0
    levels = [0.05, 0.25, 0.37, 0.5, 0.63, 0.75, 0.95]
    print(f'\\def\\rlIcar{{{rl.arl:.2f}}}')
    print(f'\\def\\rlIcmrl{{{rl.mrl:.2f}}}')
    print(f'\\def\\rlIcsdrl{{{rl.sdrl:.2f}}}')
    print(f'\\def\\rlIcpfifty{{{rl.percentile(0.5)}}}')
    print(f'\\def\\rlIcten{{{rl.percentile(0.10)}}}')
    print(f'\\def\\rlIcninety{{{rl.percentile(0.90)}}}')
    print(f'\\def\\rlIcPninetyfive{{{rl.percentile(0.95)}}}')
    print(f'\\def\\rlIcP63{{{rl.percentile(0.63)}}}')
    print()

    # cdf для графика: плотная сетка по t из pmf.
    t = np.arange(1, len(rl.pmf) + 1)
    step = max(1, len(t) // 200)
    _emit('rlIcCdf', t[::step], rl.cdf[::step], 'cdf N ~ GEO(1/370), t до 0.9999')
    pmf_x = t[::step]
    pmf_y = rl.pmf[::step] / rl.pmf.max()  # нормировка для общей оси с cdf
    _emit('rlIcPmfScaled', pmf_x, pmf_y,
          'P(N=t), нормирована к максимуму 1')
    rl_book = geometric_run_length(0.0027)
    print(f'\\def\\rlBookmrl{{{rl_book.mrl:.2f}}}')
    print()

    # 2. ARL и MRL как функции сдвига для 3-сигма границ.
    ars = [1.0 / float(oc_curve_normal(THREE_SIGMA, [d])['signal'].iloc[0])
           for d in DELTAS]
    mrls = [geometric_run_length(1.0 / a).mrl for a in ars]
    _emit('arlNormal', DELTAS, ars, 'ARL(delta) для k=3')
    _emit('mrlNormal', DELTAS, mrls, 'MRL(delta) для k=3')
    print()

    # 3. FAP от числа подгрупп m.
    ms = np.arange(1, 301)
    fap = [false_alarm_probability(FAR_INDUSTRY, int(m)) for m in ms]
    _emit('fapCurve', ms, fap, 'FAP(m) при FAR = 1/370')
    m5 = next(int(m) for m, f in zip(ms, fap) if f >= 0.05)
    print(f'\\def\\fapMfive{{{m5}}}')
    print(f'\\def\\fapMtwentyfive{{{false_alarm_probability(FAR_INDUSTRY, 25):.4f}}}')
    print()

    # 4. Пример 2.3: хвосты неравных границ.
    z = np.linspace(-4.5, 4.8, 201)
    density = stats.norm.pdf(z)
    _emit('tailDensity', z, density, 'плотность N(0,1) на [-4.5, 4.8]')
    zl = np.linspace(-4.5, EXAMPLE_2_3.lcl, 60)
    zu = np.linspace(EXAMPLE_2_3.ucl, 4.8, 40)
    _emit('tailLower', zl, stats.norm.pdf(zl), 'нижний хвост alpha_L')
    _emit('tailUpper', zu, stats.norm.pdf(zu), 'верхний хвост alpha_U')
    print(f'\\def\\eqZlower{{{EXAMPLE_2_3.lcl:.4f}}}')
    print(f'\\def\\eqZupper{{{EXAMPLE_2_3.ucl:.4f}}}')
    print(f'\\def\\oneZupper{{{EXAMPLE_2_4.ucl:.4f}}}')
    print(f'\\def\\eqKlower{{{EXAMPLE_2_3.k_lower:.4f}}}')
    print(f'\\def\\eqKupper{{{EXAMPLE_2_3.k_upper:.4f}}}')
    print()

    # 5. OC-кривые (пример 2.3 и 2.4) — вероятность сигнала.
    sig_eq = oc_curve_normal(EXAMPLE_2_3, DELTAS)['signal']
    sig_one = oc_curve_normal(EXAMPLE_2_4, DELTAS)['signal']
    sig_three = oc_curve_normal(THREE_SIGMA, DELTAS)['signal']
    _emit('ocUnequal', DELTAS, sig_eq, 'P(сигнал|delta), пример 2.3')
    _emit('ocOneSided', DELTAS, sig_one, 'P(сигнал|delta), пример 2.4')
    _emit('ocThreeSigma', DELTAS, sig_three, 'P(сигнал|delta), k=3')

    # 6. Пример 2.2: средние и переменные границы.
    sizes = [3, 5, 4, 5, 4, 5, 3, 5, 4, 4, 5, 5, 4, 4, 5]
    means = [3.710, 5.708, 5.980, 4.750, 6.730, 3.806, 4.537, 4.098, 6.073,
             6.165, 4.324, 4.676, 7.543, 5.580, 5.414]
    lcl = {3: 1.536, 4: 2.000, 5: 2.317}
    ucl = {3: 8.464, 4: 8.000, 5: 7.683}
    index = np.arange(1, len(sizes) + 1)
    _emit('exMeans', index, means, 'пример 2.2: средние подгрупп')
    _emit('exUcl', index, [ucl[n] for n in sizes], 'пример 2.2: UCL_i')
    _emit('exLcl', index, [lcl[n] for n in sizes], 'пример 2.2: LCL_i')
    z_values = [(m - 5.0) / (2.0 / math.sqrt(n)) for m, n in zip(means, sizes)]
    _emit('exZ', index, z_values, 'пример 2.2: стандартизованные Z_i')
    print()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
