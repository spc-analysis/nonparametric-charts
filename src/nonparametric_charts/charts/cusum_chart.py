"""
CUSUM-карты по знакам (CUSUM-SN) и знаковым рангам (CUSUM-SR).

Непараметрические контрольные карты с памятью для контроля медианы (или
любого параметра положения) процесса. В отличие от карты Шухарта,
накапливают статистику подгруппы во времени, поэтому эффективнее для
обнаружения малых устойчивых сдвигов.

Теория (Chakraborti & Graham, 2019, § 4.2.2.1, стр. 202–203, и
§ 4.2.2.4, стр. 205–206):
----------------------------------------------------------------------
Знаковая статистика подгруппы:

    SN_t = 2 T_t − n,   T_t = n_t⁺ ~ BIN(n, 0.5) в IC

Знаково-ранговая статистика подгруппы (требуется симметрия):

    SR_t = Σ_{j=1}^{n} sign(X_{tj} − μ₀) · R_{tj}
         = 2 T_n⁺ − n(n+1)/2

Верхняя односторонняя кумулятивная сумма (ур. 4.7/4.10):

    S_t⁺ = max(0, S_{t−1}⁺ + S_t − k),   S_0⁺ = 0,
    сигнал при первом t, где S_t⁺ ≥ h.

Нижняя односторонняя кумулятивная сумма (ур. 4.8/4.11):

    S_t⁻ = min(0, S_{t−1}⁻ + S_t + k),   S_0⁻ = 0,
    сигнал при первом t, где S_t⁻ ≤ −h.

Двусторонняя карта сигнализирует при срабатывании любой из сторон.
Здесь ``k > 0`` — референсное значение, ``h > 0`` — интервал решения
(параметры карты; выбор ``(h, k)`` — § 3.2.2, стр. 67).

.. note::
   Печатная формула ур. 4.11 (стр. 206) для CUSUM-SR содержит ``− k``
   в нижней ветви — это **опечатка книги**: рабочий пример 4.9 (стр. 237)
   и параллель с ур. 4.8 (CUSUM-SN) требуют ``+ k``. Реализация
   использует ``+ k``.

Счётчики ``N⁺``/``N⁻`` — число последовательных периодов с ненулевой
статистикой; оценка точки сдвига — ``t − N`` (стр. 231/237).

Длина серии считается марковской цепью (ур. 4.9/4.12, стр. 203/206;
ур. 3.22–3.24, стр. 112) и моделированием (§ 4.2.2.3, стр. 203–205);
см. :mod:`spc_rl_design.run_length`.
"""

from __future__ import annotations

import inspect
from typing import Dict, List, Optional, Tuple

import matplotlib.pyplot as plt
import pandas as pd

from spc_core.base import BaseControlChart
from spc_core.plotting import plot_run_length as _plot_run_length
from spc_core.statistics import sign_counts, sign_statistic, signed_rank_details
from spc_core.style import (
    ACCENT,
    ALERT,
    DATA_MARKER_SIZE,
    PALETTE,
    SIGNAL_MARKER_SIZE,
    annotate_values,
    data_legend,
    hline,
    math_text,
)
from spc_rl_design.run_length import (
    cusum_sign_run_length,
    cusum_signed_rank_run_length,
)
from spc_rl_design.run_length_design import (
    design_sign_h,
    design_sign_kh,
    design_signed_rank_h,
    design_signed_rank_kh,
)

from ._common import calculate_median
from ._design_shift import (
    chart_p0,
    ic_only_cusum_result,
    plan_shift,
    scale_kwargs,
    validate_direction,
)

__all__ = ['CusumChart', 'CusumSignChart', 'CusumSignedRankChart']


def _call_run_length(func, n, k, h, **kwargs):
    """Вызвать движок RL, передав только поддерживаемые им аргументы.

    Версии ``spc_rl_design`` различаются набором параметров (например,
    ``p`` для знаковой карты); карта сохраняет свой публичный API.
    """
    params = inspect.signature(func).parameters
    accepted = {key: value for key, value in kwargs.items() if key in params}
    return func(n, k, h, **accepted)


class CusumChart(BaseControlChart):
    """Общая база непараметрических CUSUM-карт (SN/SR).

    Наследник задаёт ``chart_type``, ``statistic_name`` (``'SN'``/``'SR'``),
    ключи столбцов ``_stat_key``/``_plus_key``/``_minus_key``, книжные
    умолчания ``default_k``/``default_h``, движковые функции
    ``_run_length_engine``/``_design_h_engine``/``_design_kh_engine`` и
    различия подписей графика.
    """

    statistic_name: str = 'SN'
    _stat_key: str = 'sn'
    _plus_key: str = 'sn_plus'
    _minus_key: str = 'sn_minus'
    _plot_symbol: str = 'SN'
    _plot_title: str = 'CUSUM-карта по знакам'
    _value_fmt: str = '{:.1f}'
    _chart_type: str = 'CUSUM-SN'

    #: Книжное умолчание референсного значения.
    default_k: float = 0.5
    #: Книжное умолчание интервала решения.
    default_h: float = 3.0

    def __init__(
        self,
        data: pd.DataFrame,
        sample_size: int,
        target_value: Optional[float] = None,
        k: Optional[float] = None,
        h: Optional[float] = None,
    ):
        super().__init__(data, sample_size)
        self.chart_type = self._chart_type
        self.color = ACCENT

        k_value = self.default_k if k is None else k
        h_value = self.default_h if h is None else h
        if k_value <= 0:
            raise ValueError(
                f"Референсное значение k должно быть > 0, получено {k_value}"
            )
        if h_value <= 0:
            raise ValueError(
                f"Интервал решения h должен быть > 0, получено {h_value}"
            )
        self.k = float(k_value)
        self.h = float(h_value)

        if target_value is None:
            self.target_value = self._calculate_median()
        else:
            self.target_value = float(target_value)

        self.subgroups: Optional[pd.DataFrame] = None
        self.control_limits: Optional[Dict] = None
        self.violations: List[Dict] = []

    # ------------------------------------------------------------------ #
    #  Вспомогательные расчёты
    # ------------------------------------------------------------------ #

    def _calculate_median(self) -> float:
        """Медиана всех наблюдений как целевое значение."""
        return calculate_median(self.data, self.sample_size)

    def _subgroup_stats(self, values) -> Dict:  # pragma: no cover
        """Статистика одной подгруппы (переопределяется наследником)."""
        raise NotImplementedError

    def _extra_limits(self) -> Dict:
        """Дополнительные поля ``control_limits`` (например, ``SR_max``)."""
        return {}

    def _extra_summary(self) -> Dict:
        """Дополнительные поля сводки."""
        return {}

    # ------------------------------------------------------------------ #
    #  Основной расчёт
    # ------------------------------------------------------------------ #

    def calculate_limits(
        self,
        k: Optional[float] = None,
        h: Optional[float] = None,
    ) -> Dict:
        """
        Расчёт кумулятивных сумм по подгруппам и параметров карты.

        Parameters
        ----------
        k : float, optional
            Переопределить референсное значение.
        h : float, optional
            Переопределить интервал решения.

        Returns
        -------
        dict
            ``CL``, ``UCL``, ``LCL``, ``k``, ``h``, ``target_value``, ``n``.
        """
        if k is not None:
            if k <= 0:
                raise ValueError(
                    f"Референсное значение k должно быть > 0, получено {k}"
                )
            self.k = float(k)
        if h is not None:
            if h <= 0:
                raise ValueError(
                    f"Интервал решения h должно быть > 0, получено {h}"
                )
            self.h = float(h)

        subgroup_data = self.data.iloc[:, :self.sample_size]
        results: List[Dict] = []

        plus = 0.0
        minus = 0.0
        nplus = 0
        nminus = 0

        for idx in range(len(subgroup_data)):
            values = subgroup_data.iloc[idx].dropna().values
            stats = self._subgroup_stats(values)
            stat = stats[self._stat_key]

            # Верхняя ветвь (ур. 4.7/4.10)
            plus = max(0.0, plus + stat - self.k)
            nplus = nplus + 1 if plus > 0 else 0

            # Нижняя ветвь (ур. 4.8/4.11)
            minus = min(0.0, minus + stat + self.k)
            nminus = nminus + 1 if minus < 0 else 0

            row = {'subgroup': idx + 1}
            row.update(stats)
            row.update({
                self._plus_key: plus,
                self._minus_key: minus,
                'nplus': nplus,
                'nminus': nminus,
            })
            results.append(row)

        self.subgroups = pd.DataFrame(results)

        self.control_limits = {
            'CL': 0.0,
            'UCL': self.h,
            'LCL': -self.h,
            'k': self.k,
            'h': self.h,
            'target_value': self.target_value,
            'n': self.sample_size,
        }
        self.control_limits.update(self._extra_limits())

        self._find_violations()
        return self.control_limits

    def _find_violations(self):
        """
        Поиск первого сигнала на каждой стороне.

        Верх: ``S_t⁺ ≥ h``; низ: ``S_t⁻ ≤ −h`` (ур. 4.7–4.8 / 4.10–4.11).
        Книга сообщает именно первое срабатывание.
        """
        self.violations = []
        if self.subgroups is None or self.control_limits is None:
            return

        h = self.control_limits['h']
        sym = self.statistic_name

        upper = self.subgroups[self.subgroups[self._plus_key] >= h]
        if len(upper) > 0:
            row = upper.iloc[0]
            self.violations.append({
                'subgroup': int(row['subgroup']),
                'side': 'upper',
                'value': float(row[self._plus_key]),
                'counter': int(row['nplus']),
                'rule': f'{sym}⁺ ≥ h = {h}',
            })

        lower = self.subgroups[self.subgroups[self._minus_key] <= -h]
        if len(lower) > 0:
            row = lower.iloc[0]
            self.violations.append({
                'subgroup': int(row['subgroup']),
                'side': 'lower',
                'value': float(row[self._minus_key]),
                'counter': int(row['nminus']),
                'rule': f'{sym}⁻ ≤ −h = −{h}',
            })

        self.violations.sort(key=lambda v: v['subgroup'])

    # ------------------------------------------------------------------ #
    #  Визуализация
    # ------------------------------------------------------------------ #

    def plot(
        self,
        figsize: Tuple[int, int] = (13, 7),
        save_path: Optional[str] = None,
        title: Optional[str] = None,
        show_values: bool = True,
        value_offset: Tuple[float, float] = (0, 4.0),
    ) -> Tuple[plt.Figure, plt.Axes]:
        """Построение CUSUM-карты (обе односторонние ветви и границы ±h)."""
        if self.control_limits is None:
            self.calculate_limits()

        fig, ax = plt.subplots(figsize=figsize)

        x = self.subgroups['subgroup'].values
        yp = self.subgroups[self._plus_key].values
        ym = self.subgroups[self._minus_key].values
        h = self.control_limits['h']
        sym = self._plot_symbol

        lower_color = PALETTE[5]
        ax.plot(x, yp, '-o', color=self.color, linewidth=1.2,
                markersize=DATA_MARKER_SIZE, label=f'${sym}_t^{{+}}$', zorder=3)
        ax.plot(x, ym, '-o', color=lower_color, linewidth=1.2,
                markersize=DATA_MARKER_SIZE, label=f'${sym}_t^{{-}}$', zorder=3)

        sig_upper = [(v['subgroup'], v['value']) for v in self.violations
                     if v['side'] == 'upper']
        sig_lower = [(v['subgroup'], v['value']) for v in self.violations
                     if v['side'] == 'lower']
        if sig_upper:
            sx, sy = zip(*sig_upper)
            ax.scatter(sx, sy, s=SIGNAL_MARKER_SIZE, color=ALERT, zorder=4,
                       label=f'{math_text("Сигнал")} ({len(self.violations)})')
        if sig_lower:
            sx, sy = zip(*sig_lower)
            ax.scatter(sx, sy, s=SIGNAL_MARKER_SIZE, color=ALERT, zorder=4)

        hline(ax, 0, "center", label=r'$\mathrm{CL} = 0$')
        hline(ax, h, "limit", label=rf'$h = {h:g}$')
        hline(ax, -h, "limit", label=rf'$-h = -{h:g}$')

        if show_values:
            eps = 1e-9
            annotate_values(ax, x, yp, side="above", offset=value_offset,
                            fmt=self._value_fmt)
            annotate_values(ax, x, ym, side="below", offset=value_offset,
                            fmt=self._value_fmt,
                            mask=[yl < -eps or (yl <= eps and yu > eps)
                                  for yu, yl in zip(yp, ym)])

        ax.set_xlabel(r'$t$ (' + math_text('номер подгруппы') + ')')
        ax.set_ylabel(rf'${sym}_t^{{\pm}}$')
        ax.set_xticks(x)
        ax.set_xlim(x.min() - 0.5, x.max() + 0.5)

        y_low = min(float(ym.min()), -h)
        y_high = max(float(yp.max()), h)
        span = max(y_high - y_low, 1.0)
        ax.set_ylim(y_low - 0.05 * span, y_high + 0.25 * span)

        if title is None:
            title = (math_text(self._plot_title) + ' — '
                     rf'$n={self.sample_size}$, $k={self.k:g}$, $h={self.h:g}$')
        ax.set_title(title)

        info_lines = [
            rf"$\mu_0 = {self.target_value:.4f}$    "
            rf"$n = {self.sample_size}$, $m = {len(self.subgroups)}$",
            rf"$k = {self.k:g}$   $h = {self.h:g}$",
            math_text('сигналов:') + f' ${len(self.violations)}$',
        ]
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

    # ------------------------------------------------------------------ #
    #  Сводка
    # ------------------------------------------------------------------ #

    def get_summary(self) -> Dict:
        """Сводная информация о карте."""
        if self.control_limits is None:
            self.calculate_limits()

        first = self.violations[0] if self.violations else None
        summary = {
            'chart_type': self.chart_type,
            'target_value': self.target_value,
            'n': self.sample_size,
            'k': self.control_limits['k'],
            'h': self.control_limits['h'],
            'UCL': self.control_limits['UCL'],
            'LCL': self.control_limits['LCL'],
            'CL': self.control_limits['CL'],
            'total_subgroups': len(self.subgroups),
            'total_violations': len(self.violations),
            'first_signal': first,
            'violations': self.violations,
        }
        summary.update(self._extra_summary())
        return summary

    # ------------------------------------------------------------------ #
    #  Длина серии (RL)
    # ------------------------------------------------------------------ #

    def run_length(  # pragma: no cover
        self, sided: str = 'two', *, max_quantile: float = 0.9999,
    ):
        raise NotImplementedError

    def plot_run_length(
        self,
        sided: str = 'two',
        *,
        max_quantile: float = 0.9999,
        figsize: Tuple[float, float] = (10.0, 5.5),
        title: Optional[str] = None,
        max_t: Optional[int] = None,
        save_path: Optional[str] = None,
    ) -> Tuple[plt.Figure, plt.Axes]:
        """График распределения длины серии CUSUM-карты (PMF и CDF)."""
        result = self.run_length(sided=sided, max_quantile=max_quantile)
        return _plot_run_length(
            result, figsize=figsize, title=title, max_t=max_t,
            save_path=save_path,
        )

    def design_h(
        self,
        target_arl: float,
        sided: str = 'two',
        *,
        max_candidates: int = 5_000,
        design_method: str = 'classic',
        n_rep: int = 20_000,
        seed=None,
    ):
        """Подобрать ``h`` под номинальную ``ARL`` в IC."""
        p0 = chart_p0(
            self.data, self.sample_size, self.target_value,
            self.statistic_name,
        )
        kwargs = {
            'sided': sided, 'max_candidates': max_candidates,
            'design_method': design_method, 'n_rep': n_rep, 'seed': seed,
        }
        if self.statistic_name == 'SN' and p0 is not None:
            kwargs['p0'] = p0
        return self._design_h_engine(
            self.sample_size, target_arl, self.k, **kwargs,
        )

    def _design_h_engine(self, *args, **kwargs):  # pragma: no cover
        raise NotImplementedError

    def design_kh(
        self,
        target_arl: float,
        delta=None,
        sided: str = 'two',
        *,
        target_value=None,
        sigma: Optional[float] = None,
        sigma_method: str = 'pooled',
        distribution: str = 'normal',
        apply: bool = False,
        **kwargs,
    ):
        """Совместный подбор ``(k, h)`` под целевой сдвиг и номинальный ``ARL``."""
        plan = plan_shift(
            self.data, self.sample_size, self.target_value,
            delta=delta, target_value=target_value,
            sigma=sigma, sigma_method=sigma_method,
        )
        validate_direction(plan, sided)
        p0 = chart_p0(
            self.data, self.sample_size, plan.mu0, self.statistic_name,
        )
        if plan.ic_only:
            result = ic_only_cusum_result(
                self, target_arl, plan, self.statistic_name, sided, p0, kwargs,
            )
        else:
            result = self._design_kh_engine(
                target_arl, plan, sided, p0, distribution, kwargs,
            )
        if apply:
            self.k = float(result.k)
            self.h = float(result.h)
            self.calculate_limits()
        return result

    def _design_kh_engine(
        self, target_arl: float, plan, sided: str, p0: float,
        distribution: str, kwargs: dict,
    ):  # pragma: no cover
        raise NotImplementedError


class CusumSignChart(CusumChart):
    """
    CUSUM-карта по знакам (CUSUM-SN), § 4.2.2.1, стр. 202–203.

    Непараметрическая карта с памятью для контроля центра процесса
    (медианы или любого параметра положения).

    Parameters
    ----------
    data : pd.DataFrame
        Данные (m подгрупп × n наблюдений); строка — подгруппа.
    sample_size : int
        Размер подгруппы n.
    target_value : float, optional
        Целевое значение μ₀. Если None — медиана всех данных.
    k : float or None, default=None
        Референсное значение (> 0). ``None`` — книжное умолчание
        (:attr:`default_k`, пример 4.6, стр. 229); корректный выбор — § 3.2.2.
    h : float or None, default=None
        Интервал решения (> 0). ``None`` — книжное умолчание
        (:attr:`default_h`); подбор под номинальный ARL_IC — отдельная задача.

    Attributes
    ----------
    subgroups : pd.DataFrame
        Статистики по подгруппам: ``sn``, ``sn_plus``, ``sn_minus``,
        ``nplus``, ``nminus``.
    control_limits : dict
        ``CL = 0``, ``UCL = +h``, ``LCL = −h``, плюс ``k``, ``h``.
    violations : list of dict
        Первые сигналы (по одному на сторону).
    """

    statistic_name = 'SN'
    _stat_key = 'sn'
    _plus_key = 'sn_plus'
    _minus_key = 'sn_minus'
    _plot_symbol = 'SN'
    _plot_title = 'CUSUM-карта по знакам'
    _chart_type = 'CUSUM-SN'
    _value_fmt = '{:.1f}'

    #: Книжное умолчание референсного значения (пример 4.6, стр. 229).
    default_k: float = 0.5
    #: Книжное умолчание интервала решения (пример 4.6, стр. 229).
    default_h: float = 3.0

    def _subgroup_stats(self, values) -> Dict:
        if len(values) == 0:
            positive = negative = zero = sn = 0
        else:
            positive, negative, zero = sign_counts(values, self.target_value)
            sn = sign_statistic(values, self.target_value)
        return {
            'positive': positive,
            'negative': negative,
            'zero': zero,
            'sn': sn,
        }

    def run_length(
        self,
        sided: str = 'two',
        *,
        p: Optional[float] = None,
        max_quantile: float = 0.9999,
    ):
        """
        Распределение длины серии CUSUM-SN (марковский метод).

        Parameters
        ----------
        sided : {'upper', 'lower', 'two'}, default='two'
            Тип карты.
        p : float, optional
            ``P(X > μ₀)``; по умолчанию — оценка по данным карты
            (``0.5``, если ``μ₀`` — медиана).
        max_quantile : float, default=0.9999
            Уровень усечения хвоста PMF.

        Returns
        -------
        RunLengthResult
            ``ARL``, ``SDRL``, ``MRL``, перцентили, PMF/CDF.

        Notes
        -----
        Ур. 4.9 (стр. 203), ур. 3.22–3.24 (стр. 112). Используются
        текущие ``k`` и ``h`` карты (после ``calculate_limits`` — их
        актуальные значения).
        """
        probability = (
            chart_p0(self.data, self.sample_size, self.target_value, 'SN')
            if p is None else float(p)
        )
        if probability is None:
            probability = 0.5
        return _call_run_length(
            cusum_sign_run_length,
            self.sample_size, self.k, self.h,
            sided=sided, p=probability, max_quantile=max_quantile,
        )

    def _design_h_engine(self, *args, **kwargs):
        return design_sign_h(*args, **kwargs)

    def _design_kh_engine(self, target_arl, plan, sided, p0, distribution, kwargs):
        return design_sign_kh(
            self.sample_size, target_arl, plan.deltas,
            sided=sided, distribution=distribution,
            p0=p0, **scale_kwargs(plan), **kwargs,
        )


class CusumSignedRankChart(CusumChart):
    """
    CUSUM-карта по знаковым рангам (CUSUM-SR), § 4.2.2.4, стр. 205–206.

    Непараметрическая карта с памятью для контроля центра симметричного
    непрерывного распределения (медианы).

    Parameters
    ----------
    data : pd.DataFrame
        Данные (m подгрупп × n наблюдений); строка — подгруппа.
    sample_size : int
        Размер подгруппы n (≥ 2).
    target_value : float, optional
        Целевое значение μ₀. Если None — медиана всех данных.
    k : float or None, default=None
        Референсное значение (> 0). Значение по умолчанию — как в примере 4.9
        (стр. 236); корректный выбор см. § 3.2.2.
    h : float or None, default=None
        Интервал решения (> 0). Значение по умолчанию — как в примере 4.9
        (стр. 236); подбор под номинальный ARL_IC — отдельная задача.

    Attributes
    ----------
    subgroups : pd.DataFrame
        Статистики по подгруппам: ``sr``, ``sr_plus``, ``sr_minus``,
        ``nplus``, ``nminus``.
    control_limits : dict
        ``CL = 0``, ``UCL = +h``, ``LCL = −h``, плюс ``k``, ``h``.
    violations : list of dict
        Первые сигналы (по одному на сторону).
    """

    statistic_name = 'SR'
    _stat_key = 'sr'
    _plus_key = 'sr_plus'
    _minus_key = 'sr_minus'
    _plot_symbol = 'SR'
    _plot_title = 'CUSUM-карта по знаковым рангам'
    _chart_type = 'CUSUM-SR'
    _value_fmt = '{:.0f}'

    #: Книжное умолчание референсного значения (пример 4.9).
    default_k: float = 3.0
    #: Книжное умолчание интервала решения (пример 4.9).
    default_h: float = 8.0

    def __init__(
        self,
        data: pd.DataFrame,
        sample_size: int,
        target_value: Optional[float] = None,
        k: Optional[float] = None,
        h: Optional[float] = None,
    ):
        if sample_size < 2:
            raise ValueError(
                "Знако-ранговая карта требует n ≥ 2 "
                "(ранжирование внутри подгруппы невозможно при n = 1)."
            )
        super().__init__(
            data, sample_size, target_value=target_value, k=k, h=h,
        )

    def _subgroup_stats(self, values) -> Dict:
        details = signed_rank_details(values, self.target_value)
        return {
            'sr': details['sr'],
            'positive': details['positive'],
            'negative': details['negative'],
            'zero': details['zero'],
            'T_plus': details['T_plus'],
        }

    def _extra_limits(self) -> Dict:
        return {'SR_max': self.sample_size * (self.sample_size + 1) // 2}

    def _extra_summary(self) -> Dict:
        return {'SR_max': self.control_limits['SR_max']}

    def run_length(
        self,
        sided: str = 'two',
        *,
        max_quantile: float = 0.9999,
    ):
        """
        Распределение длины серии CUSUM-SR (марковский метод, IC).

        Parameters
        ----------
        sided : {'upper', 'lower', 'two'}, default='two'
            Тип карты.
        max_quantile : float, default=0.9999
            Уровень усечения хвоста PMF.

        Returns
        -------
        RunLengthResult
            ``ARL``, ``SDRL``, ``MRL``, перцентили, PMF/CDF.

        Notes
        -----
        Ур. 4.12 (стр. 206), ур. 3.22–3.24 (стр. 112). Используются
        текущие ``k`` и ``h`` карты (после ``calculate_limits`` — их
        актуальные значения).
        """
        return _call_run_length(
            cusum_signed_rank_run_length,
            self.sample_size, self.k, self.h,
            sided=sided, max_quantile=max_quantile,
        )

    def _design_h_engine(self, *args, **kwargs):
        return design_signed_rank_h(*args, **kwargs)

    def _design_kh_engine(self, target_arl, plan, sided, p0, distribution, kwargs):
        return design_signed_rank_kh(
            self.sample_size, target_arl, plan.deltas,
            sided=sided, distribution=distribution,
            **scale_kwargs(plan), **kwargs,
        )
