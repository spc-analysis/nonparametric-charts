#!/usr/bin/env python3
"""Быстрый старт подбора ``(k, h)`` для CUSUM-карт.

Скрипт отвечает на вопрос «с чего начать», когда для CUSUM-карты по
подгруппам размера ``n`` нужно выбрать референсное значение ``k`` и интервал
решения ``h``. Он не заменяет примеры книги и отчёты: это удобная обёртка над
движком подбора, в которой можно быстро перебрать варианты и увидеть, на чём
основан выбор.

Что делает скрипт:

1. Находит пару ``(k, h)`` совместным подбором под номинальный ``ARL_IC`` и
   целевой сдвиг ``δ`` (:func:`design_kh`) — по правилу книги: ``k``
   выбирается первым, ``h`` — под номинал, критерий — минимум ``ARL_OOC``.
2. Печатает полную сетку кандидатов ``k`` с найденными ``h``, достигнутым
   ``ARL_IC``, отклонением от номинала и ``ARL_OOC``.
3. Печатает ``h``, найденный при фиксированном ``k`` (книжное правило выбора
   ``h`` отдельно от ``k``).
4. Сверяет точный ``ARL`` выбранной пары тремя способами: марковская цепь,
   приближение Сигмунда, приближение Вальда.
5. Строит два графика: ``ARL_IC(h)`` при выбранном ``k`` (кривая на решётке
   узлов движка и номинал) и OC-кривую ``ARL(δ)`` для выбранной пары.
6. По флагу ``--csv`` строит карту на своих данных с найденными ``(k, h)``.

Отчёт на реальной шкале (μ₀ карты и σ процесса)
-----------------------------------------------
Сдвиг задаётся только в единицах ``σ``: ``δ = (μ₁ − μ₀)/σ``
(§ 2.1.15, стр. 59–60). Дополнительно можно указать ``--center`` (``μ₀`` —
целевое значение карты) и ``--sigma`` (``σ`` процесса); тогда отчёт
пересчитывается на шкалу данных: ``μ = μ₀ + δ·σ``, и видно, при каком
значении процесса достигается найденная ``ARL_OOC``. На сам подбор ``(k, h)``
эти параметры не влияют.

Вход — размер подгруппы ``n`` (не данные). Выход — пара ``(k, h)``, её
характеристики, таблица кандидатов и графики.

Источник: Chakraborti & Graham (2019):

- § 4.2.2, стр. 202–208 — CUSUM по знакам (ур. 4.7–4.9) и по знаковым рангам
  (ур. 4.10–4.12); ``ARL`` — марковская цепь, § 4.2.2.3, стр. 203–205;
- § 3.2.2, стр. 67–72 — правило выбора: ``k`` первым, затем ``h`` под
  номинальный ``ARL_IC``; «оптимальной считается пара с минимальным
  ``ARL_OOC``»;
- § 4.3.2, стр. 232–238 — порядок подбора и числовые примеры;
- § 2.1.15, стр. 59–60 — размер сдвига ``δ`` в единицах ``σ``.

Готовой таблицы ``(k, h)`` для ``n = 10`` (Amin, Reynolds & Bakir, 1995,
табл. 5) в книге нет — на неё дана только ссылка (стр. 232), поэтому пара
вычисляется движком. ``k = frac · E[Z_δ]`` — непараметрический аналог
книжного правила ``k = δ/2`` (§ 3.2.2, стр. 71), а не формула книги.

Запуск из корня репозитория (или из любого каталога)::

    poetry run python experiments/cusum/07_quickstart_design.py
    poetry run python experiments/cusum/07_quickstart_design.py --n 5 --arl 370 --delta 1
    poetry run python experiments/cusum/07_quickstart_design.py \\
        --statistic sr --n 10 --arl 500 --delta 1.5 --csv data/data.csv
    poetry run python experiments/cusum/07_quickstart_design.py \\
        --statistic sr --n 5 --delta 1 --center 0.32 --sigma 0.5
    poetry run python experiments/cusum/07_quickstart_design.py --help

Ограничение движка: ``design_kh`` принимает только ``δ > 0``. Отрицательный
сдвиг ловится нижней ветвью двусторонней карты — задавайте ``δ > 0`` и
``--sided two``. ``δ = 0`` и ``δ < 0`` отклоняются с кодом 2.

Важно про ``--sided lower``: движок подбирает ``h`` под номинальную ``ARL``
верхней ветви, то есть по положительному дрейфу ``E[Z_δ] > k``. При
``--sided lower`` та же ``ARL`` относится к нижней ветви, и если ``E[Z_δ] > k``,
нижняя ветвь при таком ``δ`` сигнала не ждёт — ``ARL_OOC`` уходит в
астрономические числа, и критерий «минимум ``ARL_OOC``» теряет смысл. Поэтому
``--sided lower`` для подбора пары не рекомендуется: стройте двустороннюю
карту (``--sided two``), а нижнюю ветвь она ловит сама.

Артефакты прогона — в ``results/experiments/cusum/quickstart_<stat>_n<n>_arl<номинал>/``:
``console.log``, ``grid.csv``, ``summary.txt``, ``figures/``.
"""

from __future__ import annotations

import argparse
import math
import sys
import time
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from nonparametric_charts.utils import (  # noqa: E402
    ALERT,
    CENTER,
    DESIGN_METHODS,
    INK,
    PALETTE,
    apply_minimal_latex_style,
    cached_arl,
    compare_arl_methods,
    cusum_oc_curve,
    design_h,
    design_kh,
    despine,
    estimate_cusum_arl,
    math_text,
    sign_step_distribution,
    signed_rank_step_distribution,
)
from spc_core.run_length_design import _lattice_step  # noqa: E402

RESULTS = ROOT / "results" / "experiments" / "cusum"
STATISTIC_TITLES = {"SN": "CUSUM-SN", "SR": "CUSUM-SR"}
SIDED_TITLES = {
    "two": "двусторонняя",
    "upper": "односторонняя (вверх)",
    "lower": "односторонняя (вниз)",
}


def _display_path(path: Path) -> str:
    """Путь для отчёта: относительный от корня, если он внутри репозитория."""
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


class Tee:
    """Дублировать вывод в консоль и в файл."""

    def __init__(self, *streams):
        self.streams = streams

    def write(self, data: str) -> int:
        for stream in self.streams:
            stream.write(data)
        return len(data)

    def flush(self) -> None:
        for stream in self.streams:
            stream.flush()


def build_parser() -> argparse.ArgumentParser:
    """Разбор аргументов командной строки."""
    parser = argparse.ArgumentParser(
        prog="07_quickstart_design.py",
        description=(
            "Быстрый старт подбора (k, h) для CUSUM-SN/CUSUM-SR по размеру "
            "подгруппы n: совместный подбор под номинальный ARL_IC и целевой "
            "сдвиг δ в единицах σ, таблица кандидатов, сверка ARL и графики; "
            "по --center/--sigma — отчёт на реальной шкале."
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--statistic", choices=["sn", "sr"], default="sn",
        help="статистика карты: sn — знаки, sr — знаковые ранги",
    )
    parser.add_argument(
        "--n", type=int, default=10,
        help="размер подгруппы (для sr требуется n ≥ 2)",
    )
    parser.add_argument(
        "--arl", type=float, default=500.0,
        help="номинальная ARL_IC (обычно 370 или 500)",
    )
    parser.add_argument(
        "--delta", type=float, nargs="+", default=[1.0],
        help="целевой сдвиг δ в единицах σ; несколько значений — минимакс",
    )
    parser.add_argument(
        "--center", type=float, default=None,
        help="целевое значение карты μ₀ на реальной шкале; с --sigma даёт "
             "отчёт μ = μ₀ + δ·σ, без него — μ₀ для карты на данных (--csv)",
    )
    parser.add_argument(
        "--sigma", type=float, default=None,
        help="СКО процесса σ на реальной шкале (> 0); требует --center, "
             "вместе дают отчёт μ = μ₀ + δ·σ",
    )
    parser.add_argument(
        "--sided", choices=["two", "upper", "lower"], default="two",
        help="тип карты",
    )
    parser.add_argument(
        "--distribution", default="normal",
        help="распределение процесса при сдвиге (normal, ...)",
    )
    parser.add_argument(
        "--design-method", choices=list(DESIGN_METHODS), default="classic",
        help="способ подбора: classic и markov — точная цепь, "
             "monte_carlo — симуляция",
    )
    parser.add_argument(
        "--ic-rule", choices=["nearest", "conservative"], default="nearest",
        help="правило достижения номинала: nearest — ближайший узел "
             "(умолчание проекта), conservative — ARL_IC ≤ номинала",
    )
    parser.add_argument(
        "--k-fractions", type=float, nargs="+", default=None,
        help="доли E[Z_δ] для сетки k (по умолчанию — набор движка)",
    )
    parser.add_argument(
        "--k-values", type=float, nargs="+", default=None,
        help="явная сетка k (перебивает --k-fractions)",
    )
    parser.add_argument(
        "--tol", type=float, default=0.10,
        help="допуск по относительному отклонению ARL_IC от номинала",
    )
    parser.add_argument(
        "--n-rep", type=int, default=20_000,
        help="число серий Монте-Карло на точку (для monte_carlo)",
    )
    parser.add_argument(
        "--seed", type=int, default=20261207,
        help="зерно генератора (фиксируется для воспроизводимости)",
    )
    parser.add_argument(
        "--csv", type=Path, default=None,
        help="CSV с подгруппами: построить карту на этих данных "
             "с найденными (k, h)",
    )
    parser.add_argument(
        "--output", type=Path, default=None,
        help="каталог для артефактов (по умолчанию — "
             "results/experiments/cusum/quickstart_<stat>_n<n>_arl<номинал>)",
    )
    parser.add_argument(
        "--no-figures", action="store_true",
        help="не строить графики (быстрее)",
    )
    return parser


def ic_distribution(n: int, statistic: str):
    """Распределение статистики подгруппы в IC (``p = 0.5``)."""
    if statistic == "SN":
        return sign_step_distribution(n, 0.5)
    return signed_rank_step_distribution(n)


def resolve_shifts(args: argparse.Namespace) -> tuple[tuple[float, ...], str]:
    """Привести целевой сдвиг к единицам ``σ``.

    Сдвиг задаётся только флагом ``--delta`` в единицах ``σ``
    (``δ = (μ₁ − μ₀)/σ``, § 2.1.15, стр. 59–60). ``--center`` и ``--sigma``
    на сдвиг не влияют — это параметры отчёта на реальной шкале.

    Returns
    -------
    tuple[tuple of float, str]
        Сдвиги в единицах ``σ`` и пояснение «откуда взялись» (для отчёта).
    """
    deltas = tuple(float(value) for value in args.delta)
    return deltas, "задан сдвигом δ в единицах σ"


def print_header(args: argparse.Namespace, deltas: tuple[float, ...],
                 source: str) -> None:
    """Шапка отчёта: что именно подбирается."""
    delta_text = ", ".join(f"{value:g}" for value in deltas) or "—"
    print("Быстрый старт подбора (k, h) CUSUM")
    print("Источник: Chakraborti & Graham (2019), §3.2.2, стр. 67–72; "
          "§4.2.2, стр. 202–208; §4.3.2, стр. 232–238")
    print(
        f"Карта: {STATISTIC_TITLES[args.statistic]}, {SIDED_TITLES[args.sided]}; "
        f"n = {args.n}; номинал ARL_IC = {args.arl:g}; δ = {delta_text}; "
        f"распределение = {args.distribution}; сдвиг {source}"
    )
    if args.center is not None and args.sigma is not None:
        print(
            f"Реальная шкала: μ₀ = {args.center:g}; σ = {args.sigma:g} "
            f"(μ = μ₀ + δ·σ; § 2.1.15, стр. 59–60)"
        )
    print(
        f"Способ подбора: {args.design_method}; правило h: {args.ic_rule}; "
        f"допуск ARL_IC: {args.tol:.0%}; seed = {args.seed}"
    )


def print_grid(result) -> None:
    """Полная сетка кандидатов ``k`` с найденными ``h``."""
    header = (
        f'{"k":>7}  {"h":>7}  {"ARL_IC":>10}  {"откл.":>7}  '
        f'{"ARL_OOC":>10}  {"годится":>8}'
    )
    print("\nСетка кандидатов k (h подобран под номинал):")
    print(header)
    print("-" * len(header))
    for row in result.table.itertuples(index=False):
        h_text = f"{row.h:7.2f}" if np.isfinite(row.h) else "      —"
        arl_text = f"{row.arl_ic:10.2f}" if np.isfinite(row.arl_ic) else "         —"
        ooc_text = (
            f"{row.arl_ooc:10.2f}" if np.isfinite(row.arl_ooc) else "         —"
        )
        error = (
            f"{row.relative_error_ic:6.1%}"
            if np.isfinite(row.relative_error_ic) else "     —"
        )
        mark = "да" if row.feasible else "нет"
        chosen = " ←" if np.isclose(row.k, result.k) else ""
        print(f"{row.k:7.2f}  {h_text}  {arl_text}  {error}  {ooc_text}  "
              f"{mark:>8}{chosen}")


def print_choice(result, args: argparse.Namespace | None = None) -> None:
    """Выбранная пара и её характеристики."""
    print("\nВыбрано:")
    print(
        f"  k = {result.k:g}, h = {result.h:g}  "
        f"(ARL_IC = {result.arl_ic:.2f}, отклонение {result.relative_error_ic:.1%})"
    )
    if len(result.ooc_by_delta) == 1:
        (delta, arl), = result.ooc_by_delta.items()
        print(f"  ARL_OOC при δ = {delta:g}: {arl:.2f}")
    else:
        print("  ARL_OOC по сдвигам (критерий — максимум):")
        for delta, arl in sorted(result.ooc_by_delta.items()):
            print(f"    δ = {delta:g}: {arl:.2f}")
        print(f"  максимум (ARL_OOC): {result.arl_ooc:.2f}")
    if args is not None and args.center is not None and args.sigma is not None:
        deltas = ", ".join(f"{value:g}" for value in result.deltas)
        print(
            f"  Реальная шкала μ₀ = {args.center:g}, σ = {args.sigma:g} → "
            f"μ = {args.center:g} + δ·{args.sigma:g}, δ = {deltas}"
        )
    if result.note:
        print(f"  Примечание: {result.note}")


def print_fixed_k_h(args: argparse.Namespace, result) -> None:
    """Книжное правило ``h`` при выбранном ``k`` — отдельно от сетки."""
    values, probabilities = ic_distribution(args.n, args.statistic)
    design = design_h(
        values, probabilities, args.arl, result.k,
        sided=args.sided, statistic=args.statistic, n=args.n,
        ic_rule=args.ic_rule, design_method=args.design_method,
        n_rep=args.n_rep, seed=args.seed,
    )
    print(
        f"\nh при фиксированном k = {result.k:g} (книжное правило отдельно "
        f"от подбора k): h = {design.h:g}, ARL_IC = {design.arl:.2f}"
    )
    if design.note:
        print(f"  Примечание: {design.note}")


def print_arl_check(args: argparse.Namespace, result) -> None:
    """Сверка ``ARL`` выбранной пары разными методами."""
    values, probabilities = ic_distribution(args.n, args.statistic)
    # ``compare_arl_methods`` берёт ARL марковской цепи, поэтому для
    # односторонней карты ему нужен направленный шаг: нижняя ветвь — это
    # верхняя с отражённой статистикой (``Z → −Z``).
    if args.sided == "lower":
        values, probabilities = -np.asarray(values, dtype=float), probabilities
    table = compare_arl_methods(
        values, probabilities, result.k, result.h, sided=args.sided,
    )
    labels = {
        "markov": "марковская цепь (точная)",
        "siegmund": "приближение Сигмунда",
        "wald_1_over_far": "приближение Вальда (1/FAR)",
    }
    print("\nARL_IC выбранной пары по методам:")
    for row in table.itertuples(index=False):
        label = labels.get(row.method, row.method)
        if row.method == "markov":
            print(f"  {label:<26} {row.arl:10.2f}")
        elif not np.isfinite(row.arl):
            print(f"  {label:<26} {'—':>10}  (не применимо)")
        else:
            print(
                f"  {label:<26} {row.arl:10.2f}  "
                f"(ошибка {row.relative_error:+.1%})"
            )
    print(
        "  Приближения справочные: Сигмунд требует дрейфа E[Z] > k, "
        "Вальд игнорирует память карты; «—» — приближение неприменимо "
        "или ARL не конечна."
    )


def print_real_scale_table(args: argparse.Namespace, result) -> None:
    """Значение процесса ``μ = μ₀ + δ·σ`` ↔ ``δ`` ↔ ``ARL_OOC``.

    Пересчёт ``μ = μ₀ + δ·σ`` обратный к ``δ = (μ₁ − μ₀)/σ``
    (§ 2.1.15, стр. 59–60). Печатается, когда заданы ``--center`` и
    ``--sigma``: тогда видно, при каком значении процесса карта даёт
    найденную ``ARL_OOC``.
    """
    if args.center is None or args.sigma is None:
        return
    print(
        f"\nРеальная шкала (μ₀ = {args.center:g}, σ = {args.sigma:g}):"
    )
    print(f'  {"μ":>12}  {"δ":>8}  {"ARL":>12}')
    for delta, arl in sorted(result.ooc_by_delta.items()):
        value = args.center + delta * args.sigma
        print(f"  {value:12.4f}  {delta:8.3f}  {arl:12.2f}")


def plot_quickstart(args: argparse.Namespace, result, folder: Path) -> list[Path]:
    """Два графика: ``ARL_IC(h)`` и OC-кривая выбранной пары."""
    import matplotlib.pyplot as plt

    apply_minimal_latex_style()
    figures: list[Path] = []
    chart_title = STATISTIC_TITLES[args.statistic]
    deltas = ", ".join(f"{value:g}" for value in result.deltas)
    simulation = result.engine == "simulation"

    # 1. ARL_IC(h) при выбранном k — кривая и номинал.
    # Для точного движка берём ARL из кэша: design_h ищет ближайший к
    # номиналу узел, а для кривой нужно значение при конкретном h.
    values, probabilities = ic_distribution(args.n, args.statistic)

    def arl_at(h: float) -> float:
        """ARL при конкретном ``h`` тем же движком, что и подбор."""
        if simulation:
            return estimate_cusum_arl(
                values, probabilities, result.k, h,
                sided=args.sided, engine="simulation",
                n_rep=args.n_rep, seed=args.seed,
            ).arl
        return cached_arl(values, probabilities, result.k, h,
                          sided=args.sided)

    # Сетка h — те же узлы, на которых ищет движок подбора (шаг — общий
    # делитель приращений Z_t − k, для SN/SR это 2). Брать «красивые» шаги
    # 1.0 нельзя: при чётном k узлы 1, 3, 5, … лежат между истинными
    # состояниями цепи, и ARL на них занижена — кривая обрывается раньше,
    # чем достигает номинала.
    h_step = float(_lattice_step(values, result.k))
    h_values: list[float] = []
    h = h_step
    while len(h_values) < 60:
        h_values.append(h)
        arl = arl_at(h)
        h += h_step
        if np.isfinite(arl) and arl > 3.0 * args.arl:
            break
    grid_h = np.asarray(h_values)
    arl_values = np.asarray([arl_at(h) for h in grid_h], dtype=float)
    chosen_h = arl_at(result.h)

    figure, ax = plt.subplots(figsize=(10, 5))
    ax.plot(grid_h, arl_values, color=INK, linewidth=1.2, marker="o",
            markersize=4, label=r'$\mathrm{ARL}_{IC}(h)$')
    ax.axhline(args.arl, color=ALERT, linestyle="--", linewidth=1.0,
               label=r'номинал $\mathrm{ARL}_{IC}=' + f'{args.arl:g}' + r'$')
    ax.axvline(result.h, color=CENTER, linestyle=":", linewidth=1.0,
               label=rf'выбрано $h={result.h:g}$')
    ax.plot([result.h], [chosen_h], marker="o", markersize=6,
            markerfacecolor="none", markeredgecolor=ALERT,
            markeredgewidth=1.0, linestyle="none", label=None)
    ax.set_yscale("log")
    ax.set_xlabel(r'$h$ (' + math_text("интервал решения") + ')')
    ax.set_ylabel(r'$\mathrm{ARL}_{IC}$')
    ax.set_title(
        chart_title + f', $n={args.n}$, $k={result.k:g}$: '
        + math_text("номинал на решётке") 
    )
    despine(ax)
    ax.legend(frameon=False, fontsize=8)
    path = folder / "arl_ic_vs_h.png"
    figure.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(figure)
    figures.append(path)

    # 2. OC-кривая выбранной пары.
    # Точки считаются той же развёрткой, что и в подборе (``oc_curve``),
    # чтобы IC-значение совпадало с достигнутой ``ARL_IC``.
    span = max(2.0, max(abs(value) for value in result.deltas) + 0.5)
    grid = [round(-span + 0.5 * index, 2)
            for index in range(int(round(2 * span / 0.5)) + 1)]
    curve = cusum_oc_curve(
        args.n, result.k, result.h, grid,
        statistic=args.statistic, sided=args.sided,
        distribution=args.distribution, seed=args.seed,
    )
    ic_curve = float(curve.loc[np.isclose(curve["delta"], 0.0), "arl"].iloc[0])
    ic_exact = arl_at(result.h)

    figure, ax = plt.subplots(figsize=(10, 5))
    ax.plot(curve["delta"], curve["arl"], color=PALETTE[0], linewidth=1.2,
            marker="o", markersize=4, label=r'$\mathrm{ARL}(\delta)$')
    for delta in result.deltas:
        ax.axvline(delta, color=CENTER, linestyle=":", linewidth=1.0)
    ax.set_yscale("log")
    ax.set_xlabel(r'$\delta$ (' + math_text("сдвиг в единицах") + r' $\sigma$)')
    ax.set_ylabel(r'$\mathrm{ARL}$')
    ax.set_title(
        chart_title + f', $n={args.n}$, $k={result.k:g}$, $h={result.h:g}$; '
        + math_text("цель") + f' $\\delta={deltas}$'
    )
    despine(ax)
    ax.legend(frameon=False, fontsize=8)
    path = folder / "oc_curve.png"
    figure.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(figure)
    figures.append(path)

    print(f"\nOC-кривая: ARL в точке δ = 0 = {ic_curve:.2f}")
    print(
        f"  марковский ARL при том же (k, h) = {ic_exact:.2f}; "
        f"расхождение {abs(ic_curve - ic_exact) / ic_exact:.1%} — "
        "округляется центрирование OOC-распределения в oc_curve"
    )

    # 3. Дополнительный график на реальной шкале: μ = μ₀ + δ·σ.
    if args.center is not None and args.sigma is not None:
        figures.append(
            plot_oc_real_scale(args, result, curve, folder)
        )
    return figures


def plot_oc_real_scale(
    args: argparse.Namespace, result, curve, folder: Path,
) -> Path:
    """OC-кривая на реальной шкале: ``ARL`` против значения процесса ``μ``."""
    import matplotlib.pyplot as plt

    values = args.center + curve["delta"].to_numpy() * args.sigma
    targets = [args.center + delta * args.sigma for delta in result.deltas]

    figure, ax = plt.subplots(figsize=(10, 5))
    ax.plot(values, curve["arl"], color=PALETTE[0], linewidth=1.2,
            marker="o", markersize=4, label=r'$\mathrm{ARL}(\mu)$')
    for value, delta in zip(targets, result.deltas):
        ax.axvline(value, color=CENTER, linestyle=":", linewidth=1.0)
        ax.annotate(
            f"$\\delta={delta:g}$", xy=(value, args.arl), fontsize=8,
            color=INK, ha="left", va="bottom",
            xytext=(4, 0), textcoords="offset points",
        )
    ax.set_yscale("log")
    ax.set_xlabel(r'$\mu$ (' + math_text("значение процесса") + ')')
    ax.set_ylabel(r'$\mathrm{ARL}$')
    ax.set_title(
        STATISTIC_TITLES[args.statistic]
        + f', $n={args.n}$, $k={result.k:g}$, $h={result.h:g}$; '
        + math_text("реальная шкала") + f', $\\mu_0={args.center:g}$, '
        + f'$\\sigma={args.sigma:g}$'
    )
    despine(ax)
    ax.legend(frameon=False, fontsize=8)
    path = folder / "oc_curve_real_scale.png"
    figure.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(figure)
    return path


def plot_on_data(args: argparse.Namespace, result, folder: Path) -> Path:
    """Карта на своих данных с найденными ``(k, h)``.

    Загрузка — как в ноутбуках проекта: :class:`DataLoader` читает CSV,
    :class:`DataPreprocessor` убирает служебный столбец индекса. Если в
    данных больше ``n`` столбцов, берутся последние ``n``.

    ``μ₀`` берётся из ``--center``, если задан; иначе — медиана данных
    (поведение класса по умолчанию). ``σ``, если задано, пересчитывает
    найденные сдвиги в значения процесса: ``μ = μ₀ + δ·σ``.
    """
    from nonparametric_charts.charts import (
        CusumSignChart,
        CusumSignedRankChart,
    )
    from nonparametric_charts.utils import DataLoader, DataPreprocessor

    raw = DataLoader(str(args.csv)).load()
    data, _ = DataPreprocessor(raw).get_data_for_chart()
    data = data.iloc[:, -args.n:]
    chart_class = (
        CusumSignChart if args.statistic == "SN"
        else CusumSignedRankChart
    )
    chart = chart_class(
        data, sample_size=args.n, k=result.k, h=result.h,
        target_value=args.center,
    )
    chart.calculate_limits()

    summary = chart.get_summary()
    print("\nКарта на данных " + str(args.csv) + ":")
    print(f"  m = {summary['total_subgroups']} подгрупп, "
          f"μ₀ = {summary['target_value']:.4f}"
          + ("" if args.center is not None else " (медиана данных)"))
    print(f"  сигналов: {summary['total_violations']}")
    first = summary.get("first_signal")
    if first:
        print(f"  первый сигнал: {first}")
    else:
        print("  сигналов нет")
    if args.sigma is not None and args.center is not None:
        for delta in result.deltas:
            print(
                f"  значение процесса μ = "
                f"{args.center + delta * args.sigma:.4f} при δ = {delta:g}"
            )

    path = folder / "chart_on_data.png"
    # Печать пути — в ``main``: иначе строка дублируется с итогом ``plot()``.
    chart.plot(save_path=str(path))
    return path


def design_pair(
    n: int,
    target_arl: float,
    delta: float | tuple[float, ...],
    *,
    statistic: str = "SN",
    target_value: float | None = None,
    sigma: float | None = None,
    **kwargs,
):
    """Подобрать ``(k, h)`` под номинал ``ARL_IC`` и сдвиг ``δ``.

    Тонкая обёртка над :func:`design_kh` из ``spc_core``: чтобы «быстрый
    старт» можно было повторить из своего скрипта одной функцией. Правило
    подбора — книжное: ``k`` первым, ``h`` под номинал, критерий — минимум
    ``ARL_OOC`` (§ 3.2.2, стр. 67–72).

    Сдвиг задаётся только ``delta`` в единицах ``σ``: ``δ = (μ₁ − μ₀)/σ``
    (§ 2.1.15, стр. 59–60). ``target_value`` (``μ₀`` карты) и ``sigma``
    (``σ`` процесса) задаются вместе и служат только для отчёта на реальной
    шкале ``μ = μ₀ + δ·σ``.

    Parameters
    ----------
    n : int
        Размер подгруппы.
    target_arl : float
        Номинальная ``ARL_IC`` (обычно 370 или 500).
    delta : float or tuple of float
        Целевой сдвиг (сдвиги) в единицах σ; ``δ ≠ 0``.
    statistic : {'SN', 'SR'}, default='SN'
        Статистика карты.
    target_value, sigma : float, optional
        Целевое значение карты ``μ₀`` и СКО ``σ`` на реальной шкале —
        только для отчёта; на подбор ``(k, h)`` не влияют.
    **kwargs
        Параметры :func:`design_kh` (``sided``, ``ic_rule``,
        ``design_method``, ``seed`` и т. д.).

    Returns
    -------
    DesignKHResult
        Пара ``(k, h)``, достигнутая ``ARL_IC``, ``ARL_OOC`` и сетка.

    Examples
    --------
    >>> result = design_pair(10, 500.0, 1.0, statistic='SN')
    >>> result.k, result.h  # doctest: +SKIP
    (3.0, 9.0)
    """
    return design_kh(
        n, target_arl, delta, statistic=statistic.upper(),
        target_value=target_value, sigma=sigma, **kwargs,
    )


def validate_args(args: argparse.Namespace) -> int | None:
    """Проверить сочетания аргументов; вернуть код ошибки или ``None``."""
    if args.n < 1 or (args.statistic == "sr" and args.n < 2):
        print("Ошибка: для SR требуется n ≥ 2, для SN — n ≥ 1",
              file=sys.stderr)
        return 2
    if args.sigma is not None and args.sigma <= 0:
        print("Ошибка: --sigma должно быть > 0", file=sys.stderr)
        return 2
    if args.sigma is not None and args.center is None:
        print(
            "Ошибка: --sigma (σ) требует --center (μ₀) — без целевого "
            "значения карты реальную шкалу μ = μ₀ + δ·σ не построить.",
            file=sys.stderr,
        )
        return 2
    if any(value == 0 for value in args.delta):
        print("Ошибка: δ = 0 недопустим (в IC среднее приращение равно нулю)",
              file=sys.stderr)
        return 2
    if args.sided == "upper" and any(value < 0 for value in args.delta):
        print(
            "Ошибка: односторонняя карта «вверх» ловит положительный сдвиг; "
            "для сдвига вниз стройте двустороннюю карту (--sided two).",
            file=sys.stderr,
        )
        return 2
    if any(value < 0 for value in args.delta):
        print(
            "Ошибка: движок подбора принимает только δ > 0. Отрицательный "
            "сдвиг ловится нижней ветвью двусторонней карты: задайте "
            "положительное δ и --sided two.",
            file=sys.stderr,
        )
        return 2
    if args.sided == "lower":
        print(
            "Предупреждение: --sided lower подбирает h по верхней ветви "
            "движка; при E[Z_δ] > k нижняя ветвь не ждёт сигнала и ARL_OOC "
            "уходит в астрономические числа. Для практики — --sided two.",
            file=sys.stderr,
        )
    return None


def main(argv: list[str] | None = None) -> int:
    """Точка входа: подбор, отчёт, артефакты."""
    args = build_parser().parse_args(argv)
    error = validate_args(args)
    if error is not None:
        return error

    args.statistic = args.statistic.upper()
    try:
        deltas, source = resolve_shifts(args)
    except ValueError as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 2
    if deltas:
        if any(value == 0 for value in deltas):
            print(
                "Ошибка: δ = 0 недопустим (в IC среднее приращение равно "
                "нулю).",
                file=sys.stderr,
            )
            return 2
        if args.sided == "upper" and any(value < 0 for value in deltas):
            print(
                "Ошибка: отрицательный δ — это сдвиг вниз; стройте "
                "двустороннюю карту (--sided two).",
                file=sys.stderr,
            )
            return 2
        if any(value < 0 for value in deltas):
            print(
                "Ошибка: движок подбора принимает только δ > 0. "
                "Отрицательный сдвиг ловится нижней ветвью двусторонней "
                "карты: --sided two.",
                file=sys.stderr,
            )
            return 2

    folder = args.output or RESULTS / (
        f"quickstart_{args.statistic.lower()}_n{args.n}_arl{args.arl:g}"
    )
    folder.mkdir(parents=True, exist_ok=True)
    figures_dir = folder / "figures"
    figures_dir.mkdir(exist_ok=True)

    started = time.perf_counter()
    kwargs = {
        "statistic": args.statistic,
        "sided": args.sided,
        "distribution": args.distribution,
        "tol": args.tol,
        "ic_rule": args.ic_rule,
        "design_method": args.design_method,
        "seed": args.seed,
        "n_rep": args.n_rep,
    }
    if args.sigma is not None:
        kwargs["target_value"] = args.center
        kwargs["sigma"] = args.sigma
    if args.k_values is not None:
        kwargs["k_values"] = args.k_values
    elif args.k_fractions is not None:
        kwargs["k_fractions"] = tuple(args.k_fractions)

    log_path = folder / "console.log"
    with log_path.open("w", encoding="utf-8") as log, \
            redirect_stdout(Tee(sys.stdout, log)):
        print_header(args, deltas, source)
        result = design_kh(args.n, args.arl, deltas, **kwargs)
        args.deltas = result.deltas
        print_grid(result)
        print_choice(result, args)
        print_fixed_k_h(args, result)
        print_arl_check(args, result)
        print_real_scale_table(args, result)

        if not args.no_figures:
            figures = plot_quickstart(args, result, figures_dir)
            for path in figures:
                print(f"График сохранён: {_display_path(path)}")

        if args.csv is not None:
            plot_on_data(args, result, figures_dir)

        elapsed = time.perf_counter() - started
        print(f"\nВремя подбора: {elapsed:.2f} с")

        result.table.to_csv(folder / "grid.csv", index=False,
                            float_format="%.6g")
        with (folder / "summary.txt").open("w", encoding="utf-8") as handle:
            for key, value in result.summary().items():
                handle.write(f"{key}: {value}\n")

    print(f"\nАртефакты: {_display_path(folder)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
