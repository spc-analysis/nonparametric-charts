"""
EWMA-карты по знакам (EWMA-SN) и знаковым рангам (EWMA-SR).

Непараметрические контрольные карты с памятью для контроля параметра
положения (медианы). Накапливают статистику подгруппы экспоненциально
взвешенно, поэтому эффективнее карт Шухарта при малых и средних сдвигах.

Теория (Chakraborti & Graham, 2019, § 4.2.3, стр. 208–218)
----------------------------------------------------------
Статистика для нанесения на карту:

    Z_t = λ·S_t + (1 − λ)·Z_{t−1},   Z_0 = 0,   0 < λ ≤ 1,

где ``S_t = SN_t`` (ур. 4.13, стр. 208) или ``S_t = SR_t``
(ур. 4.20, стр. 214).

Точные границы на шаге ``t``:

    UCL_t = L·σ_S·sqrt(λ/(2−λ)·(1 − (1−λ)^{2t})),
    LCL_t = −UCL_t,   CL = 0

(ур. 4.14/4.16/4.21, стр. 208–215), стационарные (``t → ∞``):

    UCL = L·σ_S·sqrt(λ/(2−λ)),   LCL = −UCL

(ур. 4.15/4.17/4.22, стр. 209–215). Здесь ``σ_SN = sqrt(n)``,
``σ_SR = sqrt(n(n+1)(2n+1)/6)``.

Сигнал: ``Z_t ≥ UCL`` или ``Z_t ≤ LCL`` (стр. 209/215). Односторонние
версии: ``Z_t⁺ = max(0, λS_t + (1−λ)Z_{t−1}⁺)`` и
``Z_t⁻ = min(0, λS_t + (1−λ)Z_{t−1}⁻)`` (стр. 209/216).

Длина серии считается марковской цепью с равномерной сеткой состояний
(§ 4.2.3.3.1/§ 4.2.3.6.1, стр. 210–217) и моделированием
(§ 4.2.3.3.2, стр. 212–213); см. :mod:`spc_rl_design.run_length`.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from spc_core.base import BaseControlChart
from spc_core.plotting import plot_run_length as _plot_run_length
from spc_core.statistics import (
    sign_counts,
    sign_statistic,
    signed_rank_statistic,
)
from spc_core.style import (
    ACCENT,
    ALERT,
    DATA_MARKER_SIZE,
    LIMIT,
    SIGNAL_MARKER_SIZE,
    annotate_values,
    data_legend,
    hline,
    math_text,
)
from spc_rl_design.run_length import (
    ewma_sign_run_length,
    ewma_signed_rank_run_length,
)
from spc_rl_design.run_length_design import (
    design_ewma_L,
    design_ewma_lambda_L,
    ewma_oc_curve,
)

from nonparametric_charts.charts._design_shift import (
    chart_p0,
    ic_only_ewma_result,
    plan_shift,
    scale_kwargs,
    validate_direction,
)
from nonparametric_charts.utils.scales import estimate_p0

from ._common import calculate_median

__all__ = ['EwmaChart', 'EwmaSignChart', 'EwmaSignedRankChart']


class EwmaChart(BaseControlChart):
    """
    Общая база EWMA-карт по знакам и знаковым рангам.

    Parameters
    ----------
    data : pandas.DataFrame
        Данные (m подгрупп × n наблюдений); строка — подгруппа.
    sample_size : int
        Размер подгруппы ``n``.
    target_value : float, optional
        Целевое значение ``μ₀``. Если ``None`` — медиана всех данных.
    lam : float, default=0.1
        Вес ``λ ∈ (0, 1]``. Книга рекомендует ``0.05`` для малых сдвигов,
        ``0.10`` для средних, ``0.20`` для больших (§ 3.2.3, стр. 215).
    L : float, default=2.7
        Множитель границ; подбирается под номинальную ``ARL_IC``
        (см. :meth:`design_L`).
    limits : {'steady', 'exact'}, default='steady'
        Стационарные границы (ур. 4.15/4.17/4.22) или точные,
        зависящие от ``t`` (ур. 4.14/4.16/4.21).
    sided : {'two', 'upper', 'lower'}, default='two'
        Двусторонняя или односторонняя карта.
    shift : float, default=0.0
        Сдвиг целевого значения в единицах ``σ`` процесса:
        ``μ₀ = медиана + shift·σ``. При ``shift ≠ 0`` нужно явно задать
        ``sigma``; для EWMA-SN это смещает порог знаков, центр ``CL`` и
        ширину границ по эмпирической ``p = P(X > μ₀)``.
    sigma : float, optional
        СКО процесса ``σ`` (``> 0``); требуется при ``shift ≠ 0`` и
        используется в подписи сдвига.

    Attributes
    ----------
    subgroups : pandas.DataFrame
        Столбцы ``subgroup``, ``statistic`` (``SN``/``SR``), ``z``,
        ``ucl``, ``lcl``.
    control_limits : dict
        ``CL``, ``UCL``, ``LCL`` (скалярные границы на последнем шаге),
        ``UCL_t``/``LCL_t`` (массивы), ``lam``, ``L``, ``sigma``,
        ``target_value``, ``n``, ``limits``, ``sided``.
    violations : list of dict
        Точки выхода за границы (``subgroup``, ``side``, ``value``,
        ``rule``).
    """

    #: Имя статистики подгруппы (``'SN'`` или ``'SR'``).
    statistic_name: str = 'SN'

    def __init__(
        self,
        data: pd.DataFrame,
        sample_size: int,
        target_value: Optional[float] = None,
        lam: float = 0.1,
        L: float = 2.7,
        limits: str = 'steady',
        sided: str = 'two',
        shift: float = 0.0,
        sigma: Optional[float] = None,
    ):
        super().__init__(data, sample_size)
        self.chart_type = f'EWMA-{self.statistic_name}'
        self.color = ACCENT

        if not 0.0 < lam <= 1.0:
            raise ValueError(f'Вес λ должен быть в (0, 1], получено {lam}')
        if L <= 0:
            raise ValueError(f'Множитель L должен быть > 0, получено {L}')
        if limits not in {'steady', 'exact'}:
            raise ValueError(
                "limits должен быть 'steady' или 'exact', "
                f'получено {limits!r}'
            )
        if sided not in {'two', 'upper', 'lower'}:
            raise ValueError(
                "sided должен быть 'two', 'upper' или 'lower', "
                f'получено {sided!r}'
            )
        self.lam = float(lam)
        self.L = float(L)
        self.limits = limits
        self.sided = sided
        self.shift = float(shift)
        if self.shift != 0.0 and self.statistic_name != 'SN':
            raise ValueError(
                'Сдвиг целевого значения поддерживается только для '
                f'статистики SN, получено {self.statistic_name}'
            )
        if sigma is not None:
            if not np.isfinite(float(sigma)) or float(sigma) <= 0:
                raise ValueError(
                    f'СКО σ должно быть > 0, получено {sigma}'
                )
            sigma = float(sigma)
        if self.shift != 0.0 and sigma is None:
            raise ValueError(
                'Для сдвига shift ≠ 0 нужно явно задать СКО процесса sigma (s)'
            )
        self.sigma = sigma

        if target_value is None:
            self.target_value = self._calculate_median()
        else:
            self.target_value = float(target_value)

        self.subgroups: Optional[pd.DataFrame] = None
        self.control_limits: Optional[Dict] = None
        self.violations: List[Dict] = []

    # ------------------------------------------------------------------ #
    #  Абстрактные части статистики
    # ------------------------------------------------------------------ #

    def _calculate_median(self) -> float:
        """Медиана всех наблюдений как целевое значение."""
        return calculate_median(self.data, self.sample_size)

    def _statistic(self, values: np.ndarray) -> float:
        """Статистика подгруппы ``S_t`` (``SN`` или ``SR``)."""
        raise NotImplementedError

    def _sigma(self) -> float:
        """СКО статистики подгруппы в IC."""
        raise NotImplementedError

    # ------------------------------------------------------------------ #
    #  Сдвиг целевого значения
    # ------------------------------------------------------------------ #

    def _shift_label(self) -> str:
        """Подпись сдвига в заголовке: ``сдвиг = +1.5 s``."""
        if self.shift == 0.0:
            return ''
        return math_text('сдвиг =') + f' {self.shift:+g} s'

    def _p_for_shift(self, sigma: Optional[float] = None) -> float:
        """``p = P(X > μ₀ + shift·s)`` по эмпирической ФР данных.

        При ``shift = 0`` и ``μ₀`` — медиане возвращает ``0.5`` без
        обращения к данным, сохраняя книжные значения. Если ``μ₀`` вне
        медианы, возвращается оценка ``p₀`` по данным. Для ``SR`` сдвиг не
        поддерживается: возвращается ``0.5``.
        """
        if self.statistic_name != 'SN':
            return 0.5
        if self.shift == 0.0:
            p0 = chart_p0(
                self.data, self.sample_size, self.target_value, 'SN',
            )
            return 0.5 if p0 is None else float(p0)
        scale = self.sigma if sigma is None else float(sigma)
        if scale is None:
            raise ValueError(
                'Для сдвига shift ≠ 0 нужно явно задать СКО процесса sigma (s)'
            )
        return float(
            estimate_p0(
                self.data, self.sample_size, self.target_value,
                shift=self.shift * scale,
            )
        )

    def _statistic_sigma(self, p: float) -> float:
        """СКО статистики подгруппы с учётом ``p`` для EWMA-SN."""
        if self.statistic_name == 'SN':
            return float(2.0 * np.sqrt(self.sample_size * p * (1.0 - p)))
        return float(self._sigma())

    def _center_for_shift(self, p: float) -> float:
        """Центр границ ``CL``: ``n(2p − 1)`` для EWMA-SN, ``0`` для SR."""
        if self.statistic_name == 'SN':
            return float(self.sample_size * (2.0 * p - 1.0))
        return 0.0

    def _sign_threshold(self) -> float:
        """Порог знаковой статистики: ``μ₀ + shift·s`` (для SN)."""
        if self.shift == 0.0:
            return self.target_value
        if self.sigma is None:
            raise ValueError(
                'Для сдвига shift ≠ 0 нужно явно задать СКО процесса sigma (s)'
            )
        return self.target_value + self.shift * self.sigma

    def _shift_info_line(self) -> str:
        """Строка info с эффективным порогом и ``p`` при сдвиге."""
        threshold = self._sign_threshold()
        p = self.control_limits.get('p', 0.5) if self.control_limits else 0.5
        return (
            rf"$\mu_0 + shift\cdot s = {threshold:.4f}$, "
            rf"$p = {p:.4f}$"
        )

    # ------------------------------------------------------------------ #
    #  Основной расчёт
    # ------------------------------------------------------------------ #

    def _exact_limits(self, L: float, sigma: float, count: int) -> np.ndarray:
        """Точные границы на шагах ``t = 1…count`` (ур. 4.14/4.16/4.21)."""
        t = np.arange(1, count + 1, dtype=float)
        factor = self.lam / (2.0 - self.lam)
        return L * sigma * np.sqrt(factor * (1.0 - (1.0 - self.lam) ** (2.0 * t)))

    def calculate_limits(
        self,
        lam: Optional[float] = None,
        L: Optional[float] = None,
        limits: Optional[str] = None,
        sided: Optional[str] = None,
    ) -> Dict:
        """
        Расчёт статистик ``Z_t`` и контрольных границ.

        Parameters
        ----------
        lam, L : float, optional
            Переопределить вес и множитель границ.
        limits : {'steady', 'exact'}, optional
            Переопределить тип границ.
        sided : {'two', 'upper', 'lower'}, optional
            Переопределить тип карты.

        Returns
        -------
        dict
            ``CL``, ``UCL``, ``LCL``, ``UCL_t``, ``LCL_t``, ``lam``, ``L``,
            ``sigma``, ``target_value``, ``n``, ``limits``, ``sided``.
        """
        if lam is not None:
            if not 0.0 < lam <= 1.0:
                raise ValueError(f'Вес λ должен быть в (0, 1], получено {lam}')
            self.lam = float(lam)
        if L is not None:
            if L <= 0:
                raise ValueError(f'Множитель L должен быть > 0, получено {L}')
            self.L = float(L)
        if limits is not None:
            if limits not in {'steady', 'exact'}:
                raise ValueError(
                    "limits должен быть 'steady' или 'exact', "
                    f'получено {limits!r}'
                )
            self.limits = limits
        if sided is not None:
            if sided not in {'two', 'upper', 'lower'}:
                raise ValueError(
                    "sided должен быть 'two', 'upper' или 'lower', "
                    f'получено {sided!r}'
                )
            self.sided = sided

        subgroup_data = self.data.iloc[:, :self.sample_size]
        count = len(subgroup_data)
        p = self._p_for_shift()
        sigma = self._statistic_sigma(p)
        center = self._center_for_shift(p)

        results: List[Dict] = []
        z = center
        for idx in range(count):
            values = subgroup_data.iloc[idx].dropna().values
            statistic = self._statistic(values) if len(values) else 0.0
            update = self.lam * statistic + (1.0 - self.lam) * z
            if self.sided == 'upper':
                z = max(center, update)
            elif self.sided == 'lower':
                z = min(center, update)
            else:
                z = update
            results.append({
                'subgroup': idx + 1,
                'statistic': statistic,
                'z': z,
            })

        if self.limits == 'steady':
            half_width = self.L * sigma * np.sqrt(self.lam / (2.0 - self.lam))
            ucl_t = center + np.full(count, half_width, dtype=float)
            lcl_t = (
                center - np.full(count, half_width, dtype=float)
                if self.sided == 'two' else np.full(count, np.nan)
            )
        else:
            half_width_t = self._exact_limits(self.L, sigma, count)
            ucl_t = center + half_width_t
            lcl_t = (
                center - half_width_t
                if self.sided == 'two' else np.full(count, np.nan)
            )

        frame = pd.DataFrame(results)
        frame['ucl'] = ucl_t
        frame['lcl'] = lcl_t
        self.subgroups = frame

        self.control_limits = {
            'CL': float(center),
            'UCL': float(ucl_t[-1]) if count else float('nan'),
            'LCL': float(lcl_t[-1]) if count and self.sided == 'two' else float('nan'),
            'UCL_t': ucl_t,
            'LCL_t': lcl_t,
            'lam': self.lam,
            'L': self.L,
            'sigma': float(sigma),
            'p': float(p),
            'target_value': self.target_value,
            'n': self.sample_size,
            'limits': self.limits,
            'sided': self.sided,
            'shift': self.shift,
            'process_sigma': self.sigma,
        }
        self._find_violations()
        return self.control_limits

    def _find_violations(self):
        """
        Точки выхода за границы: ``Z_t ≥ UCL_t`` или ``Z_t ≤ LCL_t``.

        Правило сигнала — § 4.2.3.1/§ 4.2.3.4, стр. 209/215.
        """
        self.violations = []
        if self.subgroups is None:
            return

        for _, row in self.subgroups.iterrows():
            value = float(row['z'])
            if self.sided in {'two', 'upper'} and value >= row['ucl']:
                self.violations.append({
                    'subgroup': int(row['subgroup']),
                    'side': 'upper',
                    'value': value,
                    'rule': f'Z ≥ UCL = {row["ucl"]:.4g}',
                })
            if self.sided in {'two', 'lower'} and value <= row['lcl']:
                self.violations.append({
                    'subgroup': int(row['subgroup']),
                    'side': 'lower',
                    'value': value,
                    'rule': f'Z ≤ LCL = {row["lcl"]:.4g}',
                })

    # ------------------------------------------------------------------ #
    #  Визуализация
    # ------------------------------------------------------------------ #

    def plot(
        self,
        figsize: Tuple[int, int] = (13, 7),
        save_path: Optional[str] = None,
        title: Optional[str] = None,
        show_values: bool = True,
        value_offset: Tuple[float, float] = (0, 0.02),
    ) -> Tuple[plt.Figure, plt.Axes]:
        """Построение EWMA-карты: ``Z_t``, границы и сигналы."""
        if self.control_limits is None:
            self.calculate_limits()

        fig, ax = plt.subplots(figsize=figsize)
        x = self.subgroups['subgroup'].values
        y = self.subgroups['z'].values
        center = float(self.control_limits['CL'])

        ax.plot(x, y, '-o', color=self.color, linewidth=1.2,
                markersize=DATA_MARKER_SIZE,
                label=rf'$Z_t$ ({self.statistic_name})', zorder=3)

        if self.violations:
            sx = [v['subgroup'] for v in self.violations]
            sy = [v['value'] for v in self.violations]
            ax.scatter(sx, sy, s=SIGNAL_MARKER_SIZE, color=ALERT, zorder=4,
                       label=(math_text('сигнал') + f' ({len(self.violations)})'))

        if self.limits == 'steady':
            ucl = float(self.control_limits['UCL'])
            lcl = float(self.control_limits['LCL'])
            hline(ax, center, 'center', label=rf'$\mathrm{{CL}} = {center:.3f}$')
            hline(ax, ucl, 'limit', label=rf'$\mathrm{{UCL}} = {ucl:.3f}$')
            if self.sided == 'two':
                hline(ax, lcl, 'limit', label=rf'$\mathrm{{LCL}} = {lcl:.3f}$')
        else:
            ax.step(x, self.subgroups['ucl'].values, where='mid',
                    color=LIMIT, linewidth=0.9, linestyle='--',
                    label=r'$\mathrm{UCL}_t$', zorder=2)
            if self.sided == 'two':
                ax.step(x, self.subgroups['lcl'].values, where='mid',
                        color=LIMIT, linewidth=0.9, linestyle='--',
                        label=r'$\mathrm{LCL}_t$', zorder=2)
            hline(ax, center, 'center', label=rf'$\mathrm{{CL}} = {center:.3f}$')

        if show_values:
            annotate_values(ax, x, y, side='above', offset=value_offset,
                            fmt='{:.3f}')

        ax.set_xlabel(r'$t$ (' + math_text('номер подгруппы') + ')')
        ax.set_ylabel(r'$Z_t$')
        ax.set_xticks(x)
        ax.set_xlim(x.min() - 0.5, x.max() + 0.5)

        finite = y[np.isfinite(y)]
        limits = [float(self.control_limits['UCL'])]
        if self.sided == 'two':
            limits.append(float(self.control_limits['LCL']))
        low = min(float(finite.min()) if finite.size else 0.0, min(limits))
        high = max(float(finite.max()) if finite.size else 0.0, max(limits))
        span = max(high - low, 1.0)
        ax.set_ylim(low - 0.10 * span, high + 0.25 * span)

        if title is None:
            title = (math_text(f'EWMA-карта по {self._statistic_title()}') +
                     ' — ' +
                     rf'$n={self.sample_size}$, $\lambda={self.lam:g}$, '
                     rf'$L={self.L:g}$')
            shift_label = self._shift_label()
            if shift_label:
                title += ', ' + shift_label
        ax.set_title(title)

        info_lines = [
            rf"$\mu_0 = {self.target_value:.4f}$    "
            rf"$n = {self.sample_size}$, $m = {len(self.subgroups)}$",
            rf"$\lambda = {self.lam:g}$, $L = {self.L:g}$",
            math_text('сигналов:') + f' ${len(self.violations)}$',
        ]
        if self.shift != 0.0:
            info_lines.insert(1, self._shift_info_line())
        data_legend(ax, info_lines)

        ax.legend(loc='best', fontsize=8, ncol=2, labelspacing=0.25,
                  handlelength=1.4, handletextpad=0.4,
                  borderpad=0.3, borderaxespad=0.4, columnspacing=1.0)
        ax.grid(alpha=0.25, linestyle=':')

        plt.tight_layout()
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f'График сохранён: {save_path}')
        return fig, ax

    def _statistic_title(self) -> str:
        """Название статистики для подписи графика."""
        return 'знакам' if self.statistic_name == 'SN' else 'знаковым рангам'

    # ------------------------------------------------------------------ #
    #  Сводка
    # ------------------------------------------------------------------ #

    def get_summary(self) -> Dict:
        """Сводная информация о карте."""
        if self.control_limits is None:
            self.calculate_limits()

        return {
            'chart_type': self.chart_type,
            'target_value': self.target_value,
            'n': self.sample_size,
            'lam': self.lam,
            'L': self.L,
            'sigma': self.control_limits['sigma'],
            'p': self.control_limits.get('p', 0.5),
            'shift': self.shift,
            'process_sigma': self.sigma,
            'limits': self.limits,
            'sided': self.sided,
            'UCL': self.control_limits['UCL'],
            'LCL': self.control_limits['LCL'],
            'CL': self.control_limits['CL'],
            'total_subgroups': len(self.subgroups),
            'total_violations': len(self.violations),
            'first_signal': self.violations[0] if self.violations else None,
            'violations': self.violations,
        }

    # ------------------------------------------------------------------ #
    #  Длина серии
    # ------------------------------------------------------------------ #

    def run_length(
        self,
        *,
        p: Optional[float] = None,
        nu: int = 101,
        sided: Optional[str] = None,
        ucl: Optional[float] = None,
        max_quantile: float = 0.9999,
    ):
        """
        Распределение длины серии EWMA (марковская цепь).

        Parameters
        ----------
        p : float, optional
            ``P(X > μ₀)`` для EWMA-SN; по умолчанию — ``p``, соответствующее
            сдвигу карты (``0.5`` при ``shift = 0``).
        nu : int, default=101
            Число подынтервалов (Note 4.3, стр. 213).
        sided : {'two', 'upper', 'lower'}, optional
            По умолчанию — текущий тип карты.
        ucl : float, optional
            Явно задать ``UCL`` (иначе — стационарная формула).
        max_quantile : float, default=0.9999
            Усечение хвоста PMF.

        Returns
        -------
        EwmaRunLengthResult
            ``ARL``, ``SDRL``, ``MRL``, перцентили, PMF/CDF.

        Notes
        -----
        Используются **стационарные** границы (книга делает так же в MC и
        симуляции, стр. 213). Ур. 4.18–4.19/4.23–4.24.
        """
        if self.control_limits is None:
            self.calculate_limits()
        side = sided or self.sided
        probability = self._p_for_shift() if p is None else float(p)
        if self.statistic_name == 'SN':
            return ewma_sign_run_length(
                self.sample_size, self.lam, self.L,
                sided=side, p=probability, nu=nu, ucl=ucl,
                max_quantile=max_quantile,
            )
        return ewma_signed_rank_run_length(
            self.sample_size, self.lam, self.L,
            sided=side, nu=nu, ucl=ucl,
            max_quantile=max_quantile,
        )

    def plot_run_length(
        self,
        *,
        p: Optional[float] = None,
        nu: int = 101,
        sided: Optional[str] = None,
        ucl: Optional[float] = None,
        max_quantile: float = 0.9999,
        figsize: Tuple[float, float] = (10.0, 5.5),
        title: Optional[str] = None,
        max_t: Optional[int] = None,
        save_path: Optional[str] = None,
    ) -> Tuple[plt.Figure, plt.Axes]:
        """График распределения длины серии EWMA (PMF и CDF)."""
        result = self.run_length(
            p=p, nu=nu, sided=sided, ucl=ucl,
            max_quantile=max_quantile,
        )
        return _plot_run_length(
            result, figsize=figsize, title=title, max_t=max_t,
            save_path=save_path,
        )

    # ------------------------------------------------------------------ #
    #  Подбор параметров
    # ------------------------------------------------------------------ #

    def design_L(
        self,
        target_arl: float,
        *,
        sided: Optional[str] = None,
        p: Optional[float] = None,
        nu: int = 101,
        tol: float = 1e-3,
        design_method: str = 'classic',
        n_rep: int = 20_000,
        seed: Optional[int] = None,
    ):
        """
        Подобрать ``L`` под номинальную ``ARL_IC`` при текущем ``λ``.

        Parameters
        ----------
        target_arl : float
            Номинальная ``ARL_IC``.
        sided : {'upper', 'lower', 'two'}, optional
            Тип карты (по умолчанию — текущий у карты).
        p : float, optional
            ``P(X > μ₀)`` в IC (для ``SN``); по умолчанию — ``p`` карты с
            учётом сдвига.
        nu : int, default=101
            Число подынтервалов марковской цепи.
        tol : float, default=1e-3
            Допуск подбора.
        design_method : {'classic', 'markov', 'monte_carlo'}, default='classic'
            Способ оценки ``ARL`` при подборе.
        n_rep : int, default=20000
            Число серий Монте-Карло.
        seed : int, optional
            Зерно генератора.

        Returns
        -------
        EwmaDesignResult
            Найденный ``L`` и достигнутая ``ARL``.

        Notes
        -----
        Книга: сначала выбирают ``λ``, затем ``L`` под желаемую ``ARL_IC``
        (§ 3.2.3; § 4.2.3.4, стр. 215).
        """
        side = sided or self.sided
        probability = self._p_for_shift() if p is None else float(p)
        if self.statistic_name == 'SN':
            from spc_rl_design.run_length import (
                sign_step_distribution,
            )
            values, probabilities = sign_step_distribution(
                self.sample_size, probability,
            )
            sigma = self._statistic_sigma(probability)
            center = self._center_for_shift(probability)
        else:
            from spc_rl_design.run_length import (
                signed_rank_step_distribution,
            )
            values, probabilities = signed_rank_step_distribution(self.sample_size)
            sigma = float(self._sigma())
            center = 0.0
        return design_ewma_L(
            values, probabilities, self.lam, target_arl,
            sigma=sigma, sided=side, nu=nu, tol=tol,
            statistic=self.statistic_name, n=self.sample_size,
            p=probability, center=center,
            design_method=design_method, n_rep=n_rep, seed=seed,
        )

    def design_lambda_L(
        self,
        target_arl: float,
        delta=None,
        *,
        target_value=None,
        sigma: Optional[float] = None,
        sigma_method: str = 'pooled',
        apply: bool = False,
        **kwargs,
    ):
        """Совместный подбор ``(λ, L)``; см. :func:`design_ewma_lambda_L`.

        ``μ₀`` **всегда** берётся из карты (``self.target_value``). Сдвиг
        задаётся **ровно одним** способом: ``delta`` в единицах σ либо
        ``target_value`` (``μ₁``) на реальной шкале, тогда
        ``δ = (μ₁ − μ₀)/σ``.

        Parameters
        ----------
        target_arl : float
            Номинальная ``ARL_IC``.
        delta : float or sequence of float, optional
            Целевой сдвиг (сдвиги) в единицах σ.
        target_value : float or sequence of float, optional
            Сдвинутое положение ``μ₁``; совпадение с ``μ₀`` — предупреждение
            и подбор только ``L`` под ``ARL_IC``.
        sigma : float, optional
            СКО процесса; ``None`` — оценка по данным карты.
        sigma_method : {'pooled', 'overall', 'robust'}, default='pooled'
            Способ оценки σ, если она не задана.
        apply : bool, default=False
            Записать найденные ``λ`` и ``L`` в карту и пересчитать границы.
        **kwargs
            Параметры ``design_ewma_lambda_L`` (``lambdas``, ``nu``,
            ``design_method`` и т. д.). ``design_method`` выбирает движок
            оценки ``ARL``.
        """
        mu0_effective = self.target_value
        if self.shift != 0.0:
            if self.sigma is None:
                raise ValueError(
                    'Для сдвига shift ≠ 0 нужно явно задать СКО процесса '
                    'sigma (s)'
                )
            mu0_effective = self.target_value + self.shift * self.sigma
        plan = plan_shift(
            self.data, self.sample_size, mu0_effective,
            delta=delta, target_value=target_value,
            sigma=sigma, sigma_method=sigma_method,
        )
        validate_direction(plan, self.sided)
        p0 = chart_p0(
            self.data, self.sample_size, plan.mu0, self.statistic_name,
        )
        if plan.ic_only:
            result = ic_only_ewma_result(
                self, target_arl, plan, self.statistic_name, self.sided,
                p0, kwargs,
            )
        else:
            result = design_ewma_lambda_L(
                self.sample_size, target_arl, plan.deltas,
                statistic=self.statistic_name, sided=self.sided,
                p0=p0, **scale_kwargs(plan), **kwargs,
            )
        if apply:
            self.lam = float(result.lam)
            self.L = float(result.L)
            self.calculate_limits()
        return result

    def oc_curve(self, deltas, **kwargs) -> pd.DataFrame:
        """OC-кривая EWMA: ``ARL(δ)``; см. :func:`ewma_oc_curve`."""
        if self.control_limits is None:
            self.calculate_limits()
        probability = kwargs.pop('p0', None)
        if probability is None:
            probability = self._p_for_shift()
        return ewma_oc_curve(
            self.sample_size, self.lam, self.L, deltas,
            statistic=self.statistic_name, sided=self.sided,
            p0=probability, **kwargs,
        )


class EwmaSignChart(EwmaChart):
    """
    EWMA-карта по знакам (EWMA-SN), § 4.2.3.1, стр. 208–210.

    ``S_t = SN_t = 2T_t − n``; в IC ``SN_t`` имеет нулевое среднее и
    ``Var(SN_t) = n``, поэтому ``σ_SN = sqrt(n)``.
    """

    statistic_name = 'SN'

    def _statistic(self, values: np.ndarray) -> float:
        return float(sign_statistic(values, self._sign_threshold()))

    def _sigma(self) -> float:
        return float(np.sqrt(self.sample_size))

    def sign_details(self) -> pd.DataFrame:
        """Число положительных/отрицательных/нулевых отклонений по подгруппам."""
        if self.subgroups is None:
            self.calculate_limits()
        threshold = self._sign_threshold()
        rows = []
        for idx in range(len(self.data.iloc[:, :self.sample_size])):
            values = self.data.iloc[idx, :self.sample_size].dropna().values
            positive, negative, zero = sign_counts(values, threshold)
            rows.append({
                'subgroup': idx + 1,
                'positive': positive,
                'negative': negative,
                'zero': zero,
            })
        return pd.DataFrame(rows)


class EwmaSignedRankChart(EwmaChart):
    """
    EWMA-карта по знаковым рангам (EWMA-SR), § 4.2.3.4, стр. 214–216.

    ``S_t = SR_t = Σ_j sign(X_tj − μ₀)·R_tj``;
    ``σ_SR = sqrt(n(n+1)(2n+1)/6)``. Требуется симметрия распределения.
    """

    statistic_name = 'SR'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.sample_size < 2:
            raise ValueError(
                'Знаково-ранговая EWMA-карта требует n ≥ 2, '
                f'получено {self.sample_size}'
            )

    def _statistic(self, values: np.ndarray) -> float:
        return float(signed_rank_statistic(values, self.target_value))

    def _sigma(self) -> float:
        n = self.sample_size
        return float(np.sqrt(n * (n + 1) * (2 * n + 1) / 6.0))
