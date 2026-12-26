"""
Карты Шухарта по знакам (Sign Chart) и знаковым рангам (Signed-Rank Chart).

Непараметрические контрольные карты для контроля центра процесса (медианы
или любого параметра положения) без предположений о виде распределения.

Теория (Chakraborti & Graham, 2019, § 4.2.1.1–4.2.1.2, стр. 189–202)
---------------------------------------------------------------------
Знаковая карта (Sign Chart, § 4.2.1.1, стр. 189–196):

    SN_i = n_i⁺ − n_i⁻ = Σ_{j=1}^{n} φ(X_ij − μ₀) = 2T_i − n,

где ``n_i⁺`` — число наблюдений > μ₀, ``n_i⁻`` — число наблюдений < μ₀,
``T_i ~ BIN(n, 0.5)`` в IC.

Знаково-ранговая карта (Signed-Rank Chart, § 4.2.1.2, стр. 196–202)
для медианы симметричного непрерывного распределения:

    SR_i = Σ_{j=1}^{n} φ(X_ij − μ₀) · R_ij = 2T_n⁺ − n(n+1)/2,

где ``R_ij`` — ранги абсолютных отклонений ``|X_ij − μ₀|`` внутри
подгруппы.

Контрольные границы обеих карт:

    LCL = −a,  CL = 0,  UCL = +a

Правило сигнала: процесс OOC, если ``|S_i| ≥ a``.

Длина серии в Case K:

    N ~ GEO(FAR),  ARL = 1/FAR,  MRL = ⌈ln(0.5) / ln(1−FAR)⌉

Три подхода к расчёту константы a:
---------------------------------
1. **Точный (консервативный)** (по книге, стр. 191/198), id `exact`:
   наименьшее достижимое ``a`` (той же чётности, что и ``n``/``S``)
   с ``P(S ≥ a) ≤ FAR₀/2``; гарантирует ``FAR ≤ FAR₀``. При недостижимости
   ``a = n`` (SN) или ``a = S`` (SR).

2. **Нормальная аппроксимация** (id `normal`):
   наименьшее достижимое значение (той же чётности), не меньше
   ``z_{1−FAR₀/2} · SD(S)``, где ``SD(SN) = sqrt(n)``,
   ``SD(SR) = sqrt(n(n+1)(2n+1)/6)`` (ср. npSPC::Limits_asymptotical).

3. **«Ближайший»** (id `nearest`, обучение / сравнение):
   ``a = argmin_a |P(|S| ≥ a) − α|``; достигнутый FAR может превышать α.
"""

from __future__ import annotations

from typing import Callable, Dict, List, Optional, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from scipy import stats
from scipy.special import comb
from spc_core.base import BaseControlChart
from spc_core.foundations import (
    RunLengthDistribution,
    false_alarm_probability,
    geometric_run_length,
    oc_curve,
)
from spc_core.statistics import sign_counts, signed_rank_details
from spc_core.style import (
    ACCENT,
    ALERT,
    DATA_MARKER_SIZE,
    INK,
    PALETTE,
    SIGNAL_MARKER_SIZE,
    ZONE_FILL,
    ZONE_LINE,
    annotate_values,
    data_legend,
    hline,
    math_text,
)
from spc_rl_design.run_length import sign_step_distribution
from spc_rl_design.run_length_design import (
    signed_rank_step_distribution_shift,
)

from nonparametric_charts.utils.scales import estimate_p0

from ._common import ApproachType, calculate_median, normalize_approach
from ._design_shift import chart_p0

__all__ = ['ShewhartChart', 'SignChart', 'SignedRankChart']

APPROACH_LABELS = {
    'exact': 'Точный (консервативный, FAR₀)',
    'normal': 'Нормальная аппроксимация',
    'nearest': 'Ближайший (α)',
}

APPROACH_PLOT_LABELS = {
    'exact': 'точный (консервативный)',
    'normal': 'нормальная аппроксимация',
    'nearest': 'ближайший',
}


class ShewhartChart(BaseControlChart):
    """Общая база непараметрических карт Шухарта (SN/SR).

    Наследник задаёт ``statistic_name`` (``'SN'``/``'SR'``), ключ столбца
    статистики ``_statistic_key``, функции ``_statistic_for_row``,
    ``_max_statistic``, ``_normal_sd``, ``_p_ge_a``, ``_p_abs_ge_a`` и
    различия подписей графика.
    """

    statistic_name: str = 'SN'
    _statistic_key: str = 'sn'
    _chart_title: str = 'Sign'
    _plot_title_prefix: str = 'Знаковая карта Шухарта'
    _plot_stat_label: str = '$SN_i$'
    _plot_stat_ylabel: str = r'$SN_t = n^{+} - n^{-}$'
    _plot_value_fmt: str = '{:.1f}'
    _comparison_n_max: int = 30

    APPROACH_LABELS = APPROACH_LABELS
    APPROACH_PLOT_LABELS = APPROACH_PLOT_LABELS

    def __init__(
        self,
        data: pd.DataFrame,
        sample_size: int,
        target_value: Optional[float] = None,
        approach: ApproachType = 'exact',
        far0: float = 0.0027,
        alpha: float = 0.05,
        a_value: Optional[int] = None,
        shift: float = 0.0,
        sigma: Optional[float] = None,
    ):
        super().__init__(data, sample_size)
        self.chart_type = self._chart_title
        self.color = ACCENT
        self.approach = normalize_approach(approach)
        self.far0 = far0
        self.alpha = alpha
        self.significance_level = alpha
        self.a_value = a_value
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
        self.comparison_table: Optional[pd.DataFrame] = None

    def _shift_label(self) -> str:
        """Подпись сдвига в заголовке: ``сдвиг = +1.5 s``."""
        if self.shift == 0.0:
            return ''
        return math_text('сдвиг =') + f' {self.shift:+g} s'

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
    #  Вспомогательные расчёты
    # ------------------------------------------------------------------ #

    def _calculate_median(self) -> float:
        """Медиана всех наблюдений как целевое значение."""
        return calculate_median(self.data, self.sample_size)

    def _p_for_shift(self, sigma: Optional[float] = None) -> float:
        """Оценка ``p = P(X > μ₀ + shift·s)`` по эмпирической ФР данных.

        При ``shift = 0`` и ``μ₀`` — медиане возвращает ``0.5`` без
        обращения к данным, сохраняя книжные значения. Если ``μ₀`` вне
        медианы, возвращается оценка ``p₀`` по данным.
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

    def _sign_shift_bounds(self, p: float) -> tuple[int, int, float]:
        """Границы ``SN = 2T − n`` по ``Bin(n, p)``: ближайшая FAR к ``far0``.

        Возвращает ``(LCL, UCL, FAR)``; ``CL = n(2p − 1)``.
        """
        n = self.sample_size
        alpha = self.far0
        pmf = stats.binom.pmf(np.arange(n + 1), n, p)
        best: tuple[int, int, float] | None = None
        best_key: tuple[float, int] | None = None
        for lower_q in range(n + 1):
            for upper_q in range(lower_q + 1, n + 1):
                far = float(pmf[: lower_q + 1].sum() + pmf[upper_q:].sum())
                key = (abs(far - alpha), upper_q - lower_q)
                if best_key is None or key < best_key:
                    best_key = key
                    best = (
                        2 * lower_q - n,
                        2 * upper_q - n,
                        min(far, 1.0),
                    )
        if best is None:
            return -n, n, 1.0
        return best

    def _statistic_for_row(self, row: pd.Series) -> Dict:  # pragma: no cover
        raise NotImplementedError

    @staticmethod
    def _max_statistic(n: int) -> int:  # pragma: no cover
        raise NotImplementedError

    @staticmethod
    def _normal_sd(n: int) -> float:  # pragma: no cover
        raise NotImplementedError

    # ------------------------------------------------------------------ #
    #  Расчёт константы a — три подхода
    # ------------------------------------------------------------------ #

    @classmethod
    def _calc_a_exact(
        cls, n: int, far0: float, dist_func: Optional[Callable] = None,
    ) -> Tuple[int, float]:
        """Точный (консервативный) подход: наименьшее достижимое a."""
        p_ge_a = dist_func if dist_func is not None else cls._p_ge_a
        max_a = cls._max_statistic(n)
        target = far0 / 2
        start = 1 if max_a % 2 == 1 else 2
        for a in range(start, max_a + 1, 2):
            p = p_ge_a(n, a)
            if p <= target:
                return a, 2.0 * p
        return max_a, 2.0 * p_ge_a(n, max_a)

    @classmethod
    def _calc_a_nearest(
        cls, n: int, alpha: float,
        abs_dist_func: Optional[Callable] = None,
    ) -> Tuple[int, float]:
        """Ближайший к α подход: ``argmin_a |P(|S| ≥ a) − α|``."""
        p_abs = abs_dist_func if abs_dist_func is not None else cls._p_abs_ge_a
        max_a = cls._max_statistic(n)
        best_a, best_p, best_diff = 1, 1.0, float('inf')
        for a in range(1, max_a + 1):
            p = p_abs(n, a)
            diff = abs(p - alpha)
            if diff < best_diff:
                best_diff, best_a, best_p = diff, a, p
        return best_a, best_p

    @classmethod
    def _calc_a_normal(
        cls, n: int, far0: float, dist_func: Optional[Callable] = None,
    ) -> Tuple[int, float]:
        """Нормальная аппроксимация: ``ceil(z·SD)`` с подъёмом до чётности."""
        p_ge_a = dist_func if dist_func is not None else cls._p_ge_a
        max_a = cls._max_statistic(n)
        z = stats.norm.ppf(1.0 - far0 / 2.0)
        a0 = int(np.ceil(z * cls._normal_sd(n)))
        a = a0 if a0 % 2 == max_a % 2 else a0 + 1
        a = min(max(a, 1), max_a)
        return a, 2.0 * p_ge_a(n, a)

    def _calculate_a_value(self) -> int:
        """Расчёт a согласно выбранному подходу."""
        n = self.sample_size
        if self.approach == 'exact':
            a, _ = self._calc_a_exact(n, self.far0, self._p_ge_a)
        elif self.approach == 'nearest':
            a, _ = self._calc_a_nearest(n, self.alpha, self._p_abs_ge_a)
        elif self.approach == 'normal':
            a, _ = self._calc_a_normal(n, self.far0, self._p_ge_a)
        else:
            raise ValueError(f"Неизвестный подход: {self.approach}")
        return max(int(a), 1)

    def compare_approaches(self) -> pd.DataFrame:
        """Сравнение трёх подходов к расчёту a для текущего n."""
        n = self.sample_size
        rows = []
        for approach, label in self.APPROACH_LABELS.items():
            if approach == 'exact':
                a, far = self._calc_a_exact(n, self.far0, self._p_ge_a)
                desc = (
                    f'P(|{self.statistic_name}| ≥ a) ≤ FAR₀, '
                    f'FAR₀ = {self.far0}'
                )
            elif approach == 'normal':
                a, far = self._calc_a_normal(n, self.far0, self._p_ge_a)
                desc = (
                    f'ceil(z_{{1−FAR₀/2}}·SD({self.statistic_name})), '
                    f'FAR₀ = {self.far0}'
                )
            elif approach == 'nearest':
                a, far = self._calc_a_nearest(
                    n, self.alpha, self._p_abs_ge_a,
                )
                desc = (
                    f'|P(|{self.statistic_name}| ≥ a) − α| → min, '
                    f'α = {self.alpha}'
                )
            else:
                continue

            arl = 1.0 / far if far > 0 else np.inf
            mrl = (
                int(np.ceil(np.log(0.5) / np.log(1 - far)))
                if 0 < far < 1 else np.nan
            )
            rows.append({
                'approach': approach,
                'label': label,
                'a': int(a),
                'FAR': far,
                'ARL_IC': arl,
                'MRL_IC': mrl,
                'description': desc,
            })
        return pd.DataFrame(rows)

    # ------------------------------------------------------------------ #
    #  Основной расчёт
    # ------------------------------------------------------------------ #

    def calculate_limits(
        self,
        a_value: Optional[int] = None,
        approach: Optional[ApproachType] = None,
        shift: Optional[float] = None,
        sigma: Optional[float] = None,
    ) -> Dict:
        """Расчёт контрольных границ и статистик по подгруппам.

        При ``shift ≠ 0`` (только для ``SignChart``) границы строятся по
        квантилям ``Bin(n, p)`` с ``p = P(X > μ₀ + shift·s)``.
        """
        if approach is not None:
            self.approach = normalize_approach(approach)
        if shift is not None:
            if float(shift) != 0.0 and self.statistic_name != 'SN':
                raise ValueError(
                    'Сдвиг целевого значения поддерживается только для '
                    f'статистики SN, получено {self.statistic_name}'
                )
            self.shift = float(shift)
        if sigma is not None:
            if not np.isfinite(float(sigma)) or float(sigma) <= 0:
                raise ValueError(
                    f'СКО σ должно быть > 0, получено {sigma}'
                )
            self.sigma = float(sigma)
        if self.shift != 0.0 and self.sigma is None:
            raise ValueError(
                'Для сдвига shift ≠ 0 нужно явно задать СКО процесса sigma (s)'
            )

        subgroup_data = self.data.iloc[:, :self.sample_size]
        results = []
        for idx in range(len(subgroup_data)):
            result = self._statistic_for_row(subgroup_data.iloc[idx])
            result['subgroup'] = idx + 1
            results.append(result)
        self.subgroups = pd.DataFrame(results)

        n = self.sample_size
        max_a = self._max_statistic(n)

        p = self._p_for_shift()
        if p != 0.5 and self.statistic_name == 'SN':
            lcl, ucl, far = self._sign_shift_bounds(p)
            center = n * (2.0 * p - 1.0)
            a = max(abs(lcl), abs(ucl))
            arl = 1.0 / far if far > 0 else np.inf
            mrl = (
                int(np.ceil(np.log(0.5) / np.log(1 - far)))
                if 0 < far < 1 else np.nan
            )
            self.control_limits = {
                'CL': center,
                'UCL': ucl,
                'LCL': lcl,
                'a_value': a,
                'p': p,
                'target_value': self.target_value,
                'n': n,
                'approach': self.approach,
                'far0': self.far0,
                'alpha': self.alpha,
                'FAR': far,
                'ARL_IC': arl,
                'MRL_IC': mrl,
                'shift': self.shift,
                'sigma': self.sigma,
            }
            self.comparison_table = self.compare_approaches()
            self._find_violations()
            return self.control_limits

        if a_value is not None:
            self.a_value = int(a_value)
        elif self.a_value is None:
            self.a_value = self._calculate_a_value()

        a = self.a_value
        far = self._p_abs_ge_a(n, a)
        arl = 1.0 / far if far > 0 else np.inf
        mrl = (
            int(np.ceil(np.log(0.5) / np.log(1 - far)))
            if 0 < far < 1 else np.nan
        )

        self.control_limits = {
            'CL': 0,
            'UCL': a,
            'LCL': -a,
            'a_value': a,
            'p': p,
            'target_value': self.target_value,
            'n': n,
            'approach': self.approach,
            'far0': self.far0,
            'alpha': self.alpha,
            'FAR': far,
            'ARL_IC': arl,
            'MRL_IC': mrl,
            'shift': self.shift,
            'sigma': self.sigma,
        }
        if self.statistic_name == 'SR':
            self.control_limits['SR_max'] = max_a

        self.comparison_table = self.compare_approaches()
        self._find_violations()
        return self.control_limits

    def _find_violations(self):
        """Поиск нарушений по правилу сигнала ``S ≥ UCL`` или ``S ≤ LCL``."""
        self.violations = []
        if self.subgroups is None or self.control_limits is None:
            return

        ucl = self.control_limits['UCL']
        lcl = self.control_limits['LCL']
        key = self._statistic_key
        for _, row in self.subgroups.iterrows():
            value = row[key]
            if value >= ucl or value <= lcl:
                self.violations.append({
                    'subgroup': int(row['subgroup']),
                    'value': (
                        int(value) if self.statistic_name == 'SN'
                        else float(value)
                    ),
                    'rule': f'{self.statistic_name} ≥ {ucl} или ≤ {lcl}',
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
        show_zones: bool = False,
        fill_zones: bool = False,
        value_offset: Tuple[float, float] = (0, 4.0),
    ) -> Tuple[plt.Figure, plt.Axes]:
        """Построение карты Шухарта."""
        if self.control_limits is None:
            self.calculate_limits()

        fig, ax = plt.subplots(figsize=figsize)

        x = self.subgroups['subgroup'].values
        y = self.subgroups[self._statistic_key].values
        ucl = float(self.control_limits['UCL'])
        lcl = float(self.control_limits['LCL'])
        center = float(self.control_limits['CL'])
        a = max(abs(ucl - center), abs(center - lcl))

        zone_alpha = 0.5 if fill_zones else 0.0
        if show_zones and a >= 3:
            z1, z2 = a / 3, 2 * a / 3
            if fill_zones:
                for lo, hi in (
                    (center + z2, center + a), (center - a, center - z2),
                    (center + z1, center + z2), (center - z2, center - z1),
                    (center - z1, center + z1),
                ):
                    ax.axhspan(lo, hi, color=ZONE_FILL, alpha=zone_alpha,
                               zorder=0)
            for level in (
                center + z1, center + z2, center - z1, center - z2,
            ):
                ax.axhline(y=level, color=ZONE_LINE, linestyle=':',
                           linewidth=1.0, zorder=1)
            x_right = x.max() + 0.4
            for level, label in (
                ((center + z2 + center + a) / 2,
                 math_text('Зона A') + r' ($2\sigma\ldots3\sigma$)'),
                ((center + z1 + center + z2) / 2,
                 math_text('Зона B') + r' ($1\sigma\ldots2\sigma$)'),
                (center + 0.5 * z1,
                 math_text('Зона C') + r' ($0\ldots1\sigma$)'),
                ((center - z1 + center - z2) / 2,
                 math_text('Зона B') + r' ($1\sigma\ldots2\sigma$)'),
                ((center - z2 + center - a) / 2,
                 math_text('Зона A') + r' ($2\sigma\ldots3\sigma$)'),
            ):
                ax.text(x_right, level, label, color=INK, fontsize=9,
                        va='center', ha='left')

        is_violation = (y >= ucl) | (y <= lcl)
        ax.plot(x, y, '-o', color=self.color, linewidth=1.2,
                markersize=DATA_MARKER_SIZE, zorder=3,
                label=self._plot_stat_label)
        if is_violation.any():
            ax.scatter(
                x[is_violation], y[is_violation],
                s=SIGNAL_MARKER_SIZE, color=ALERT, zorder=4,
                label=f'{math_text("Нарушения")} ({is_violation.sum()})',
            )

        if self.control_limits.get('p', 0.5) != 0.5:
            hline(ax, center, "center",
                  label=rf'$\mathrm{{CL}} = {center:.2f}$')
            hline(ax, ucl, "limit", label=rf'$\mathrm{{UCL}} = {ucl:.0f}$')
            hline(ax, lcl, "limit", label=rf'$\mathrm{{LCL}} = {lcl:.0f}$')
        else:
            hline(ax, 0, "center", label=r'$\mathrm{CL} = 0$')
            hline(ax, a, "limit", label=rf'$\mathrm{{UCL}} = +{a}$')
            hline(ax, -a, "limit", label=rf'$\mathrm{{LCL}} = -{a}$')

        if show_values:
            annotate_values(ax, x, y, offset=value_offset,
                            fmt=self._plot_value_fmt)

        ax.set_xlabel(r'$t$ (' + math_text('номер подгруппы') + ')')
        ax.set_ylabel(self._plot_stat_ylabel)
        ax.set_xticks(x)

        right_pad = 3.2 if (show_zones and a >= 3) else 0.5
        ax.set_xlim(x.min() - 0.5, x.max() + right_pad)

        y_low = min(float(y.min()), lcl)
        y_high = max(float(y.max()), ucl)
        span = max(y_high - y_low, 1.0)
        ax.set_ylim(y_low - 0.05 * span, y_high + 0.25 * span)

        approach_label = self.APPROACH_PLOT_LABELS.get(
            self.approach, self.approach)
        if title is None:
            title = (math_text(self._plot_title_prefix) + ' — '
                     rf'$n={self.sample_size}$, $a={a}$, '
                     + math_text('подход:') + ' ' + math_text(approach_label))
            shift_label = self._shift_label()
            if shift_label:
                title += ', ' + shift_label
        ax.set_title(title)

        info_lines = [
            rf"$\mu_0 = {self.target_value:.4f}$    "
            rf"$n = {self.sample_size}$, $m = {len(self.subgroups)}$",
            self._plot_info_extra(a),
            rf"$\mathrm{{FAR}} = {self.control_limits['FAR']:.4f}$   "
            rf"$\mathrm{{ARL}} = {self.control_limits['ARL_IC']:.1f}$   "
            rf"$\mathrm{{MRL}} = {self.control_limits['MRL_IC']}$",
        ]
        if self.shift != 0.0:
            info_lines.insert(1, self._shift_info_line())
        data_legend(ax, info_lines)

        handles, labels = ax.get_legend_handles_labels()
        if show_zones and a >= 3:
            zone_handles = [
                Line2D([0], [0], color=ZONE_LINE, linestyle=':',
                       linewidth=1.5,
                       label=math_text('Границы зон') + r' $\mathrm{A/B}$'),
            ]
            handles = handles + zone_handles
            labels = labels + [h.get_label() for h in zone_handles]

        ax.legend(handles, labels, loc='best',
                  fontsize=8, ncol=2, labelspacing=0.25,
                  handlelength=1.4, handletextpad=0.4,
                  borderpad=0.3, borderaxespad=0.4, columnspacing=1.0)
        ax.grid(alpha=0.25, linestyle=':')

        plt.tight_layout()
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f'График сохранён: {save_path}')
        return fig, ax

    def _plot_info_extra(self, a: int) -> str:
        return rf"$a = {a}$   ($\sigma = a/3$)"

    def plot_comparison(self, n_range=None, figsize=(14, 9)):
        """Сравнение трёх подходов к расчёту a на диапазоне n."""
        if n_range is None:
            n_range = np.arange(2, self._comparison_n_max + 1)
        n_range = np.asarray(n_range)

        cons_a, cons_far = [], []
        near_a, near_far = [], []
        sym_a, sym_far = [], []

        for n in n_range:
            a_c, f_c = self._calc_a_exact(n, self.far0, self._p_ge_a)
            a_n, f_n = self._calc_a_nearest(n, self.alpha, self._p_abs_ge_a)
            a_s, f_s = self._calc_a_normal(n, self.far0, self._p_ge_a)
            cons_a.append(a_c)
            cons_far.append(f_c)
            near_a.append(a_n)
            near_far.append(f_n)
            sym_a.append(a_s)
            sym_far.append(f_s)

        fig, axes = plt.subplots(1, 2, figsize=figsize)
        colors = (PALETTE[0], PALETTE[3], PALETTE[2])

        axes[0].plot(n_range, cons_a, 'o-', color=colors[0],
                     label=rf'Точный ($FAR_0 = {self.far0}$)')
        axes[0].plot(n_range, near_a, 's--', color=colors[1],
                     label=rf'Ближайший ($\alpha = {self.alpha}$)')
        axes[0].plot(n_range, sym_a, '^:', color=colors[2],
                     label='Нормальная аппроксимация')
        axes[0].set_xlabel('n (размер подгруппы)')
        axes[0].set_ylabel('Константа a')
        axes[0].set_title('Значения a для трёх подходов')
        axes[0].legend()
        axes[0].grid(alpha=0.3)

        axes[1].plot(n_range, cons_far, 'o-', color=colors[0],
                     label='Точный')
        axes[1].plot(n_range, near_far, 's--', color=colors[1],
                     label='Ближайший')
        axes[1].plot(n_range, sym_far, '^:', color=colors[2],
                     label='Нормальная аппроксимация')
        axes[1].axhline(self.far0, color=colors[0], linestyle=':', alpha=0.6,
                        label=rf'$FAR_0 = {self.far0}$')
        axes[1].axhline(self.alpha, color=colors[1], linestyle=':', alpha=0.6,
                        label=rf'$\alpha = {self.alpha}$')
        axes[1].set_xlabel('n (размер подгруппы)')
        axes[1].set_ylabel('Достигнутый FAR')
        axes[1].set_title('Достигнутые FAR')
        axes[1].set_yscale('log')
        axes[1].legend()
        axes[1].grid(alpha=0.3, which='both')

        plt.tight_layout()
        return fig, axes

    # ------------------------------------------------------------------ #
    #  Аналитические результаты
    # ------------------------------------------------------------------ #

    def get_summary(self) -> Dict:
        """Сводная информация о карте."""
        if self.control_limits is None:
            self.calculate_limits()
        summary = {
            'chart_type': self._chart_title,
            'approach': self.approach,
            'target_value': self.target_value,
            'n': self.sample_size,
            'a': self.control_limits['a_value'],
            'UCL': self.control_limits['UCL'],
            'LCL': self.control_limits['LCL'],
            'CL': self.control_limits['CL'],
            'p': self.control_limits.get('p', 0.5),
            'shift': self.shift,
            'sigma': self.sigma,
            'FAR': self.control_limits['FAR'],
            'ARL_IC': self.control_limits['ARL_IC'],
            'MRL_IC': self.control_limits['MRL_IC'],
            'total_subgroups': len(self.subgroups),
            'total_violations': len(self.violations),
            f'mean_{self._statistic_key}': float(
                self.subgroups[self._statistic_key].mean()
            ),
            'violations': self.violations,
        }
        if self.statistic_name == 'SR':
            summary['SR_max'] = self.control_limits['SR_max']
        return summary

    # ------------------------------------------------------------------ #
    #  Показатели эффективности (гл. 2 книги, § 2.1.12)
    # ------------------------------------------------------------------ #

    def run_length(self, *, l: Optional[float] = None) -> RunLengthDistribution:  # noqa: E741
        """Точное распределение длины серии карты в случае K."""
        if self.control_limits is None:
            self.calculate_limits()
        far = float(self.control_limits['FAR'])
        return geometric_run_length(far, n=self.sample_size, l=l)

    def false_alarm_probability(self, subgroups: int) -> float:
        """FAP — вероятность хотя бы одной ложной тревоги за m подгрупп."""
        if self.control_limits is None:
            self.calculate_limits()
        return false_alarm_probability(
            float(self.control_limits['FAR']), subgroups
        )

    def _oc_curve(self, deltas, signal_func, method: str = 'auto',
                  n_sim: int = 200_000, seed: Optional[int] = None):
        if self.control_limits is None:
            self.calculate_limits()
        a = float(self.control_limits['a_value'])

        def signal(delta: float) -> float:
            values, probabilities = signal_func(float(delta))
            return float(probabilities[np.abs(values) >= a].sum())

        return oc_curve(signal, deltas, distribution='normal', method=method)

    def design_a(
        self,
        target_far: Optional[float] = None,
        *,
        design_method: str = 'classic',
        n_rep: int = 200_000,
        seed: Optional[int] = None,
    ):
        """Подобрать границу a выбранным способом."""
        far = self.far0 if target_far is None else target_far
        return self._design_a(self.sample_size, far,
                              design_method=design_method,
                              n_rep=n_rep, seed=seed)

    def _design_a(self, n: int, far: float, *, design_method: str,
                  n_rep: int, seed: Optional[int]):  # pragma: no cover
        raise NotImplementedError


class SignChart(ShewhartChart):
    """
    Карта знаковых сумм (Shewhart Sign Chart).

    Непараметрическая карта для контроля центра процесса.

    Parameters
    ----------
    data : pd.DataFrame
        Данные (m подгрупп × n наблюдений).
    sample_size : int
        Размер подгруппы n.
    target_value : float, optional
        Целевое значение μ₀. Если None — медиана всех данных.
    approach : {'exact', 'nearest', 'normal'}, default='exact'
        Подход к расчёту константы a. Устаревшие синонимы
        {'conservative', 'symmetric'} принимаются с предупреждением.
    far0 : float, default=0.0027
        Номинальный FAR для точного и нормального подходов.
    alpha : float, default=0.05
        Уровень значимости для «ближайшего» подхода.
    a_value : int, optional
        Явно заданное значение a. Если задано — подходы игнорируются.
    """

    statistic_name = 'SN'
    _statistic_key = 'sn'
    _chart_title = 'Sign'
    _plot_title_prefix = 'Знаковая карта Шухарта'
    _plot_stat_label = '$SN_i$'
    _plot_stat_ylabel = r'$SN_t = n^{+} - n^{-}$'
    _plot_value_fmt = '{:.1f}'
    _comparison_n_max = 30

    # ------------------------------------------------------------------ #
    #  Вспомогательные расчёты
    # ------------------------------------------------------------------ #

    def _calculate_signs_for_row(self, row: pd.Series) -> Dict:
        """Расчёт статистик знаков для одной подгруппы."""
        values = row.dropna().values
        if len(values) == 0:
            return {'positive': 0, 'negative': 0, 'zero': 0, 'sn': 0}

        positive, negative, zero = sign_counts(values, self._sign_threshold())

        return {
            'positive': positive,
            'negative': negative,
            'zero': zero,
            'sn': positive - negative,
        }

    def _statistic_for_row(self, row: pd.Series) -> Dict:
        return self._calculate_signs_for_row(row)

    @staticmethod
    def _max_statistic(n: int) -> int:
        return n

    @staticmethod
    def _normal_sd(n: int) -> float:
        return float(np.sqrt(n))

    @staticmethod
    def _p_sn_ge_a(n: int, a: int) -> float:
        """P(SN ≥ a) в IC-состоянии."""
        if a > n:
            return 0.0
        if a <= -n:
            return 1.0
        t_threshold = int(np.ceil((n + a) / 2))
        if t_threshold > n:
            return 0.0
        if t_threshold < 0:
            return 1.0
        return float(
            np.sum([comb(n, m) * (0.5 ** n) for m in range(t_threshold, n + 1)])
        )

    @classmethod
    def _p_abs_sn_ge_a(cls, n: int, a: int) -> float:
        """P(|SN| ≥ a) в IC-состоянии. По симметрии: 2·P(SN ≥ a)."""
        if a <= 0:
            return 1.0
        return min(2.0 * cls._p_sn_ge_a(n, a), 1.0)

    _p_ge_a = _p_sn_ge_a
    _p_abs_ge_a = _p_abs_sn_ge_a

    # ------------------------------------------------------------------ #
    #  Аналитические результаты
    # ------------------------------------------------------------------ #

    def calculate_sign_test(self) -> Dict:
        """Знаковый тест для проверки гипотезы о медиане."""
        if self.subgroups is None:
            self.calculate_limits()

        total_positive = int(self.subgroups['positive'].sum())
        total_negative = int(self.subgroups['negative'].sum())
        total = total_positive + total_negative

        if total > 0:
            k = min(total_positive, total_negative)
            p_value = 2 * stats.binom.cdf(k, total, 0.5)
            z_stat = (total_positive - total_negative) / np.sqrt(total)
        else:
            p_value = 1.0
            z_stat = 0.0

        return {
            'total_positive': total_positive,
            'total_negative': total_negative,
            'total': total,
            'p_value': float(min(p_value, 1.0)),
            'z_statistic': float(z_stat),
            'target_value': self.target_value,
            'significant': p_value < self.significance_level,
        }

    def get_sn_table(self) -> pd.DataFrame:
        """Таблица со значениями SN по подгруппам."""
        if self.subgroups is None:
            self.calculate_limits()
        return self.subgroups.copy()

    def get_sign_matrix(self) -> pd.DataFrame:
        """Матрица знаков (1, −1, 0)."""
        if self.subgroups is None:
            self.calculate_limits()
        sign_matrix = []
        threshold = self._sign_threshold()
        for idx in range(len(self.data)):
            row = self.data.iloc[idx, :self.sample_size].dropna()
            signs = np.where(row.values > threshold, 1,
                             np.where(row.values < threshold, -1, 0))
            sign_matrix.append(signs)
        columns = [f'x{i+1}' for i in range(self.sample_size)]
        df_signs = pd.DataFrame(sign_matrix, columns=columns)
        df_signs.insert(0, 'subgroup', range(1, len(df_signs) + 1))
        return df_signs

    # ------------------------------------------------------------------ #
    #  Показатели эффективности (гл. 2 книги, § 2.1.12)
    # ------------------------------------------------------------------ #

    def oc_curve(self, deltas) -> pd.DataFrame:
        """
        OC-кривая карты Шухарта: ``β(δ) = P(нет сигнала | сдвиг δ)``.

        Сдвиг моделируется вероятностью ``p = P(X ≥ μ₀)`` при распределении
        положения-масштаба: ``p = Φ(δ)`` для нормального распределения
        (``δ`` — в единицах σ). Вероятность сигнала
        ``P(SN ≥ UCL) + P(SN ≤ LCL)`` точная, биномиальная.

        References
        ----------
        § 2.1.13, стр. 50–51 (определение OC); § 4.2.1.1, стр. 189–190
        (``SN = 2T − n``, ``T ~ BIN(n, p)``).
        """
        if self.control_limits is None:
            self.calculate_limits()
        ucl = float(self.control_limits['UCL'])
        lcl = float(self.control_limits['LCL'])
        n = self.sample_size
        p0 = self._p_for_shift()
        threshold_z = (
            0.0 if p0 == 0.5 else float(stats.norm.ppf(1.0 - p0))
        )

        def signal(delta: float) -> float:
            p = float(stats.norm.sf(threshold_z - delta))
            values, probabilities = sign_step_distribution(n, p)
            return float(
                probabilities[(values >= ucl) | (values <= lcl)].sum()
            )

        from spc_core.foundations import oc_curve as _oc_curve
        return _oc_curve(signal, deltas, distribution='normal', method='exact')

    def _design_a(self, n: int, far: float, *, design_method: str,
                  n_rep: int, seed: Optional[int]):
        from spc_rl_design.shewhart_design import design_sign_a

        p0 = self._p_for_shift()
        if p0 == 0.5:
            shift_scale = 0.0
            if self.shift != 0.0 and self.sigma is not None:
                shift_scale = self.shift * self.sigma
            p0 = chart_p0(
                self.data, self.sample_size, self.target_value, 'SN',
                shift=shift_scale,
            )
        return design_sign_a(
            n, far,
            design_method=design_method, n_rep=n_rep, seed=seed, p0=p0,
        )


class SignedRankChart(ShewhartChart):
    """
    Карта знако-ранговых сумм (Shewhart Signed-Rank Chart).

    Непараметрическая карта для контроля медианы симметричного
    непрерывного распределения.

    Parameters
    ----------
    data : pd.DataFrame
        Данные (m подгрупп × n наблюдений).
    sample_size : int
        Размер подгруппы n (> 1).
    target_value : float, optional
        Целевое значение μ₀. Если None — медиана всех данных.
    approach : {'exact', 'nearest', 'normal'}, default='exact'
        Подход к расчёту константы a. Устаревшие синонимы
        {'conservative', 'symmetric'} принимаются с предупреждением.
    far0 : float, default=0.0027
        Номинальный FAR для точного и нормального подходов.
    alpha : float, default=0.05
        Уровень значимости для «ближайшего» подхода.
    a_value : int, optional
        Явно заданное значение a. Если задано — подходы игнорируются.
    """

    statistic_name = 'SR'
    _statistic_key = 'sr'
    _chart_title = 'SignedRank'
    _plot_title_prefix = 'Знако-ранговая карта Шухарта'
    _plot_stat_label = '$SR_i$'
    _plot_stat_ylabel = (
        r'$SR_t = \sum_j \mathrm{sign}(X_{tj}-\mu_0)\,R_{tj}$'
    )
    _plot_value_fmt = '{:.1f}'
    _comparison_n_max = 20
    _sr_dist_cache: Dict[int, Dict[int, float]] = {}

    def __init__(self, *args, **kwargs):
        sample_size = args[1] if len(args) > 1 else kwargs.get('sample_size')
        if sample_size is not None and sample_size < 2:
            raise ValueError(
                "Знако-ранговая карта требует n ≥ 2 "
                "(ранжирование внутри подгруппы невозможно при n = 1)."
            )
        super().__init__(*args, **kwargs)

    # ------------------------------------------------------------------ #
    #  Вспомогательные расчёты
    # ------------------------------------------------------------------ #

    def _calculate_sr_for_row(self, row: pd.Series) -> Dict:
        """
        Расчёт знако-ранговой статистики SR_i для одной подгруппы.

        Делегирует общий расчёт в ``spc_core.statistics.signed_rank_details``
        (см. там шаги и ссылку на книгу), чтобы не дублировать логику между
        ``SignedRankChart`` и ``CusumSignedRankChart``.
        """
        return signed_rank_details(row.dropna().values, self.target_value)

    def _statistic_for_row(self, row: pd.Series) -> Dict:
        return self._calculate_sr_for_row(row)

    @classmethod
    def _sr_distribution(cls, n: int) -> Dict[int, float]:
        """
        Точное распределение SR в IC для подгруппы размера n.

        SR = Σ_{j=1}^{n} s_j · j,  где s_j ∈ {−1, +1} равновероятно.
        Распределение строится динамическим программированием (свёрткой):
        на каждом ранге j текущее распределение сумм сдвигается на ±j.
        Сложность O(n·S), S = n(n+1)/2, — это эквивалент перебора всех
        2^n знаковых наборов, но без явного перечисления (перебор при
        n ≳ 20 практически неосуществим).

        Возвращает словарь {значение_SR: вероятность}.
        """
        if n in cls._sr_dist_cache:
            return cls._sr_dist_cache[n]

        # dp[t] = вероятность получить сумму t (сдвиг на S для неотрицательности)
        dp = {0: 1.0}
        for j in range(1, n + 1):
            new_dp: Dict[int, float] = {}
            for total, prob in dp.items():
                new_dp[total + j] = new_dp.get(total + j, 0.0) + 0.5 * prob
                new_dp[total - j] = new_dp.get(total - j, 0.0) + 0.5 * prob
            dp = new_dp
        cls._sr_dist_cache[n] = dp
        return dp

    @classmethod
    def _p_sr_ge_a(cls, n: int, a: int) -> float:
        """P(SR ≥ a) в IC."""
        dist = cls._sr_distribution(n)
        return float(sum(p for v, p in dist.items() if v >= a))

    def _p_sr_le_a(self, n: int, a: int) -> float:
        """P(SR ≤ −a) в IC. По симметрии = P(SR ≥ a)."""
        return self._p_sr_ge_a(n, a)

    @classmethod
    def _p_abs_sr_ge_a(cls, n: int, a: int) -> float:
        """P(|SR| ≥ a) в IC = 2·P(SR ≥ a) (симметрия распределения)."""
        if a <= 0:
            return 1.0
        return min(2.0 * cls._p_sr_ge_a(n, a), 1.0)

    _p_ge_a = _p_sr_ge_a
    _p_abs_ge_a = _p_abs_sr_ge_a

    @staticmethod
    def _max_statistic(n: int) -> int:
        return n * (n + 1) // 2

    @staticmethod
    def _normal_sd(n: int) -> float:
        return float(np.sqrt(n * (n + 1) * (2 * n + 1) / 6.0))

    def _plot_info_extra(self, a: int) -> str:
        S = self.control_limits['SR_max']
        return rf"$a = {a}$   ($\sigma = a/3$, $\max|SR| = {S}$)"

    # ------------------------------------------------------------------ #
    #  Аналитические результаты
    # ------------------------------------------------------------------ #

    def calculate_signed_rank_test(self) -> Dict:
        """
        Знаково-ранговый тест Уилкоксона для проверки гипотезы
        о медиане μ₀ по всем наблюдениям.
        """
        if self.subgroups is None:
            self.calculate_limits()

        all_values = self.data.iloc[:, :self.sample_size].values.flatten()
        all_values = all_values[~np.isnan(all_values)]
        deviations = all_values - self.target_value
        nonzero = deviations[deviations != 0]

        if len(nonzero) < 2:
            return {
                'n_total': len(nonzero),
                'T_plus': 0.0,
                'SR_total': 0.0,
                'p_value': 1.0,
                'z_statistic': 0.0,
                'target_value': self.target_value,
                'significant': False,
            }

        ranks = stats.rankdata(np.abs(nonzero), method='average')
        signs = np.sign(nonzero)
        T_plus = float(np.sum(ranks[signs > 0]))
        SR_total = float(np.sum(signs * ranks))

        n_tot = len(nonzero)
        mu_T = n_tot * (n_tot + 1) / 4
        sd_T = np.sqrt(n_tot * (n_tot + 1) * (2 * n_tot + 1) / 24)

        if sd_T > 0:
            z_stat = (T_plus - mu_T) / sd_T
            p_value = 2 * (1 - stats.norm.cdf(abs(z_stat)))
        else:
            z_stat, p_value = 0.0, 1.0

        return {
            'n_total': n_tot,
            'T_plus': T_plus,
            'SR_total': SR_total,
            'p_value': float(min(p_value, 1.0)),
            'z_statistic': float(z_stat),
            'target_value': self.target_value,
            'significant': p_value < self.significance_level,
        }

    def get_sr_table(self) -> pd.DataFrame:
        """Таблица со значениями SR по подгруппам."""
        if self.subgroups is None:
            self.calculate_limits()
        return self.subgroups.copy()

    def get_signed_rank_matrix(self) -> pd.DataFrame:
        """Матрица знаковых рангов (φ(X−μ₀)·rank(|X−μ₀|))."""
        if self.subgroups is None:
            self.calculate_limits()
        rows = []
        for idx in range(len(self.data)):
            row = self.data.iloc[idx, :self.sample_size].dropna().values
            dev = row - self.target_value
            mask = dev != 0
            dev_nz = dev[mask]
            if len(dev_nz) == 0:
                rows.append(np.zeros(self.sample_size, dtype=int))
                continue
            ranks = stats.rankdata(np.abs(dev_nz), method='average')
            signed = np.sign(dev_nz) * ranks
            # Возвращаем выровненный по исходной длине вектор
            out = np.zeros(len(row), dtype=float)
            out[mask] = signed
            # Дополняем нулями, если n_used < sample_size
            if len(out) < self.sample_size:
                out = np.concatenate(
                    [out, np.zeros(self.sample_size - len(out))]
                )
            rows.append(out)
        columns = [f'x{i+1}' for i in range(self.sample_size)]
        df = pd.DataFrame(rows, columns=columns)
        df.insert(0, 'subgroup', range(1, len(df) + 1))
        return df

    # ------------------------------------------------------------------ #
    #  Показатели эффективности (гл. 2 книги, § 2.1.12)
    # ------------------------------------------------------------------ #

    def oc_curve(
        self,
        deltas,
        *,
        method: str = 'auto',
        n_sim: int = 200_000,
        seed: Optional[int] = None,
    ) -> pd.DataFrame:
        """
        OC-кривая карты знаковых рангов: ``β(δ) = P(нет сигнала | δ)``.

        Распределение ``SR`` при сдвиге ``δ`` берётся точной квадратурой
        (``n ≤ 20``) или Монте-Карло — см.
        :func:`spc_rl_design.run_length_design.signed_rank_step_distribution_shift`.
        Вероятность сигнала ``P(|SR| ≥ a)`` — сумма вероятностей хвостов.

        References
        ----------
        § 2.1.13, стр. 50–51 (OC-кривые); § 4.2.1.2, стр. 196–199.
        """
        if self.control_limits is None:
            self.calculate_limits()
        a = float(self.control_limits['a_value'])
        n = self.sample_size

        def signal(delta: float) -> float:
            values, probabilities = signed_rank_step_distribution_shift(
                n, float(delta), 'normal',
                method=method, n_sim=n_sim, seed=seed,
            )
            return float(probabilities[np.abs(values) >= a].sum())

        from spc_core.foundations import oc_curve as _oc_curve
        return _oc_curve(
            signal, deltas, distribution='normal', method=method,
        )

    def _design_a(self, n: int, far: float, *, design_method: str,
                  n_rep: int, seed: Optional[int]):
        from spc_rl_design.shewhart_design import design_signed_rank_a

        return design_signed_rank_a(
            n, far,
            design_method=design_method, n_rep=n_rep, seed=seed,
        )
