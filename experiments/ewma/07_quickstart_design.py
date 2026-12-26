#!/usr/bin/env python3
"""Быстрый старт подбора ``(λ, L)`` для EWMA-карт.

Скрипт отвечает на вопрос «с чего начать», когда для EWMA-карты по
подгруппам размера ``n`` нужно выбрать вес ``λ`` и множитель границ ``L``.
Он не заменяет примеры книги и отчёты: это удобная обёртка над движком
подбора, в которой можно быстро перебрать варианты и увидеть, на чём основан
выбор.

Что делает скрипт:

1. Находит пару ``(λ, L)`` совместным подбором под номинальный ``ARL_IC`` и
   целевой сдвиг ``δ`` (:func:`design_ewma_lambda_L`) — по правилу книги:
   ``λ`` из сетки, ``L`` под номинал, критерий — минимум ``ARL_OOC``.
2. Печатает полную сетку ``λ`` с найденными ``L``, достигнутым ``ARL_IC``,
   отклонением от номинала и ``ARL_OOC``.
3. Печатает ``L``, найденный при фиксированном ``λ`` (книжное правило выбора
   ``L`` отдельно от ``λ``).
4. Сверяет ``ARL`` выбранной пары: точная марковская цепь и (если задан
   ``--design-method monte_carlo``) оценка Монте-Карло со стандартной ошибкой.
5. Строит два графика: ``ARL_OOC(λ)`` с ``ARL_IC(λ)`` и линией номинала и
   OC-кривую ``ARL(δ)`` для выбранной пары.
6. По флагу ``--csv`` строит карту на своих данных с найденными ``(λ, L)``.

Отчёт на реальной шкале (μ₀ карты и σ процесса)
-----------------------------------------------
Сдвиг задаётся только в единицах ``σ``: ``δ = (μ₁ − μ₀)/σ``
(§ 2.1.15, стр. 59–60). Дополнительно можно указать ``--center`` (``μ₀`` —
целевое значение карты) и ``--sigma`` (``σ`` процесса); тогда отчёт
пересчитывается на шкалу данных: ``μ = μ₀ + δ·σ``, и видно, при каком
значении процесса достигается найденная ``ARL_OOC``. На сам подбор ``(λ, L)``
эти параметры не влияют.

Вход — размер подгруппы ``n`` (не данные). Выход — пара ``(λ, L)``, её
характеристики, таблица кандидатов и графики.

Источник: Chakraborti & Graham (2019):

- § 4.2.3, стр. 208–218 — EWMA по знакам (ур. 4.14–4.19) и по знаковым
  рангам (ур. 4.21–4.24); стационарные границы — ур. 4.15/4.22,
  Note 4.3, стр. 211; ``ARL`` — марковская цепь, ур. 4.18–4.19;
- § 3.2.3 — правило выбора: ``λ`` первым, затем ``L`` под номинальный
  ``ARL_IC``;
- § 4.2.3.4, стр. 215 — порядок подбора и пример 4.14;
- § 2.1.15, стр. 59–60 — размер сдвига ``δ`` в единицах ``σ``.

Запуск из корня репозитория (или из любого каталога)::

    poetry run python experiments/ewma/07_quickstart_design.py
    poetry run python experiments/ewma/07_quickstart_design.py --n 10 --arl 370 --delta 1
    poetry run python experiments/ewma/07_quickstart_design.py \\
        --statistic sr --n 10 --arl 500 --delta 1.5 --csv data/data.csv
    poetry run python experiments/ewma/07_quickstart_design.py \\
        --statistic sr --n 5 --delta 1 --center 0.32 --sigma 0.5
    poetry run python experiments/ewma/07_quickstart_design.py --help

Ограничение движка: подбор принимает только ``δ ≠ 0``. Сдвиг вниз ловится
нижней ветвью двусторонней карты — задавайте ``δ > 0`` и ``--sided two``.
``δ = 0`` и ``δ < 0`` отклоняются с кодом 2.

Важно про ``--sided lower``: движок подбирает ``L`` под номинальную ``ARL``
верхней ветви, то есть по положительному дрейфу. При ``--sided lower`` та же
``ARL`` относится к нижней ветви, и ``ARL_OOC`` при положительном ``δ``
уходит в астрономические числа — критерий «минимум ``ARL_OOC``» теряет
смысл. Поэтому ``--sided lower`` для подбора пары не рекомендуется: стройте
двустороннюю карту (``--sided two``), а нижнюю ветвь она ловит сама.

Артефакты прогона — в ``results/experiments/ewma/quickstart_<stat>_n<n>_arl<номинал>/``:
``console.log``, ``grid.csv``, ``summary.txt``, ``figures/``.
"""

from __future__ import annotations

import argparse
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
    despine,
    design_ewma_L,
    design_ewma_lambda_L,
    estimate_ewma_arl,
    ewma_arl,
    ewma_oc_curve,
    math_text,
    sign_step_distribution,
    signed_rank_step_distribution,
)

RESULTS = ROOT / "results" / "experiments" / "ewma"
STATISTIC_TITLES = {"SN": "EWMA-SN", "SR": "EWMA-SR"}
# Допуск «годится» на решётке λ — не путать с ``--tol`` (допуск бисекции L).
FEASIBLE_TOL = 0.10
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
            "Быстрый старт подбора (λ, L) для EWMA-SN/EWMA-SR по размеру "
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
        "--n", type=int, default=1,
        help="размер подгруппы (для sr требуется n ≥ 2)",
    )
    parser.add_argument(
        "--arl", type=float, default=500.0,
        help="номинальная ARL_IC (обычно 370 или 500)",
    )
    parser.add_argument(
        "--delta", type=float, nargs="+", default=[1.0],
        help="целевой сдвиг δ в единицах σ; несколько значений — среднее",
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
        "--lambdas", type=float, nargs="+", default=None,
        help="сетка весов λ (по умолчанию — набор движка)",
    )
    parser.add_argument(
        "--nu", type=int, default=101,
        help="число подынтервалов марковской цепи (Note 4.3, стр. 211)",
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
        "--tol", type=float, default=1e-3,
        help="допуск подбора L по относительному отклонению ARL_IC",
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
             "с найденными (λ, L)",
    )
    parser.add_argument(
        "--output", type=Path, default=None,
        help="каталог для артефактов (по умолчанию — "
             "results/experiments/ewma/quickstart_<stat>_n<n>_arl<номинал>)",
    )
    parser.add_argument(
        "--no-figures", action="store_true",
        help="не строить графики (быстрее)",
    )
    return parser


def ic_distribution(n: int, statistic: str):
    """Распределение статистики подгруппы в IC."""
    if statistic == "SN":
        return sign_step_distribution(n)
    return signed_rank_step_distribution(n)


def statistic_sigma(n: int, statistic: str) -> float:
    """СКО статистики подгруппы в IC: ``sqrt(n)`` (SN) или формула SR."""
    if statistic == "SN":
        return float(np.sqrt(n))
    return float(np.sqrt(n * (n + 1) * (2 * n + 1) / 6.0))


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
    lambdas = (
        "набор движка" if args.lambdas is None
        else ", ".join(f"{value:g}" for value in args.lambdas)
    )
    print("Быстрый старт подбора (λ, L) EWMA")
    print("Источник: Chakraborti & Graham (2019), §3.2.3; §4.2.3, "
          "стр. 208–218; §4.2.3.4, стр. 215")
    print(
        f"Карта: {STATISTIC_TITLES[args.statistic]}, {SIDED_TITLES[args.sided]}; "
        f"n = {args.n}; номинал ARL_IC = {args.arl:g}; δ = {delta_text}; "
        f"распределение = {args.distribution}; сдвиг {source}"
    )
    print(f"Сетка λ: {lambdas}; ν = {args.nu}")
    if args.center is not None and args.sigma is not None:
        print(
            f"Реальная шкала: μ₀ = {args.center:g}; σ = {args.sigma:g} "
            f"(μ = μ₀ + δ·σ; § 2.1.15, стр. 59–60)"
        )
    print(
        f"Способ подбора: {args.design_method}; правило L: {args.ic_rule}; "
        f"допуск L: {args.tol:g}; seed = {args.seed}"
    )
    if args.ic_rule == "nearest":
        print(
            f"Правило nearest: λ выбирается по минимуму ARL_OOC, а L — без "
            f"ограничения ARL_IC ≤ номинала (может выйти выше). "
            f"Колонка «годится» — отклонение ARL_IC ≤ {FEASIBLE_TOL:.0%}."
        )


def print_grid(result, args: argparse.Namespace) -> None:
    """Полная сетка кандидатов ``λ`` с найденными ``L``."""
    header = (
        f'{"λ":>7}  {"L":>9}  {"ARL_IC":>10}  {"откл.":>7}  '
        f'{"ARL_OOC":>10}  {"годится":>8}'
    )
    print("\nСетка кандидатов λ (L подобран под номинал):")
    print(header)
    print("-" * len(header))
    for row in result.table:
        # Допуск подбора L (``--tol``) и допуск «годится» (10 %) — разные
        # вещи: первый управляет бисекцией, второй — грубой оценкой
        # приемлемости на решётке λ.
        error = abs(row["arl_ic"] - result.target_arl) / result.target_arl
        mark = "да" if error <= FEASIBLE_TOL else "нет"
        chosen = " ←" if np.isclose(row["lam"], result.lam) else ""
        print(
            f'{row["lam"]:7.3f}  {row["L"]:9.4f}  {row["arl_ic"]:10.2f}  '
            f'{error:6.1%}  {row["arl_ooc"]:10.2f}  {mark:>8}{chosen}'
        )


def print_choice(result, args: argparse.Namespace) -> None:
    """Выбранная пара и её характеристики."""
    error = abs(result.arl_ic - result.target_arl) / result.target_arl
    print("\nВыбрано:")
    print(
        f"  λ = {result.lam:g}, L = {result.L:.4f}  "
        f"(ARL_IC = {result.arl_ic:.2f}, отклонение {error:.1%})"
    )
    print(f"  ARL_OOC при δ = {result.delta:g}: {result.arl_ooc:.2f}")
    if args.center is not None and args.sigma is not None:
        deltas = ", ".join(f"{value:g}" for value in args.deltas)
        print(
            f"  Реальная шкала μ₀ = {args.center:g}, σ = {args.sigma:g} → "
            f"μ = {args.center:g} + δ·{args.sigma:g}, δ = {deltas}"
        )
    if result.note:
        print(f"  Примечание: {result.note}")


def print_fixed_lambda_L(args: argparse.Namespace, result) -> None:
    """Книжное правило ``L`` при выбранном ``λ`` — отдельно от сетки."""
    values, probabilities = ic_distribution(args.n, args.statistic)
    design = design_ewma_L(
        values, probabilities, result.lam, args.arl,
        sigma=statistic_sigma(args.n, args.statistic),
        sided=args.sided, nu=args.nu, tol=args.tol,
        statistic=args.statistic, n=args.n,
        design_method=args.design_method,
        n_rep=args.n_rep, seed=args.seed,
    )
    print(
        f"\nL при фиксированном λ = {result.lam:g} (книжное правило "
        f"отдельно от подбора λ): L = {design.L:.4f}, "
        f"ARL_IC = {design.arl:.2f}"
    )
    if design.note:
        print(f"  Примечание: {design.note}")

def print_arl_check(args: argparse.Namespace, result) -> None:
    """Сверка ``ARL`` выбранной пары разными движками."""
    values, probabilities = ic_distribution(args.n, args.statistic)
    sigma = statistic_sigma(args.n, args.statistic)
    exact = ewma_arl(
        values, probabilities, result.lam, result.L,
        sigma=sigma, sided=args.sided, nu=args.nu,
    )
    print("\nARL_IC выбранной пары по движкам:")
    print(f"  {'марковская цепь (точная)':<26} {exact:10.2f}")
    if args.design_method == "monte_carlo":
        estimate = estimate_ewma_arl(
            values, probabilities, result.lam, result.L,
            sigma=sigma, sided=args.sided, nu=args.nu,
            engine="simulation", n_rep=args.n_rep, seed=args.seed,
        )
        error = abs(estimate.arl - exact) / exact
        print(
            f"  {'Монте-Карло (подбор)':<26} {estimate.arl:10.2f}  "
            f"± {estimate.standard_error:.2f} (ошибка {error:+.1%})"
        )
    else:
        print(
            "  Приближения Сигмунда и Вальда — формулы CUSUM (порог h), "
            "к EWMA с её стационарными границами L не переносятся."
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
    # ``EwmaDesignLambdaResult`` хранит по одному ``ARL_OOC`` на ``λ``, а не
    # разбивку по δ: для сетки δ печатается среднее (критерий подбора).
    # Целевые δ берутся из аргументов — у результата одно поле ``delta``.
    deltas = tuple(float(value) for value in args.deltas)
    if len(deltas) == 1:
        print(f"  {args.center + deltas[0] * args.sigma:12.4f}  "
              f"{deltas[0]:8.3f}  {result.arl_ooc:12.2f}")
        return
    pairs = ", ".join(
        f"{args.center + delta * args.sigma:g} (δ={delta:g})"
        for delta in deltas
    )
    print(f"  цели: {pairs}")
    print(f"  средний ARL_OOC по сетке δ: {result.arl_ooc:.2f}")

def plot_quickstart(args: argparse.Namespace, result, folder: Path) -> list[Path]:
    """Два графика: ``ARL(λ)`` и OC-кривая выбранной пары."""
    import matplotlib.pyplot as plt

    apply_minimal_latex_style()
    figures: list[Path] = []
    chart_title = STATISTIC_TITLES[args.statistic]
    deltas = ", ".join(f"{value:g}" for value in args.deltas)

    # 1. ARL_OOC(λ) и ARL_IC(λ) — сетка подбора и номинал.
    lams = [row["lam"] for row in result.table]
    ooc = [row["arl_ooc"] for row in result.table]
    ic = [row["arl_ic"] for row in result.table]

    figure, ax = plt.subplots(figsize=(10, 5))
    ax.plot(lams, ooc, color=INK, linewidth=1.2, marker="o", markersize=4,
            label=r'$\mathrm{ARL}_{OOC}$')
    ax.plot(lams, ic, color=PALETTE[0], linewidth=1.0, linestyle="--",
            marker="s", markersize=3.5, label=r'$\mathrm{ARL}_{IC}$')
    ax.axhline(args.arl, color=ALERT, linestyle=":", linewidth=1.0,
               label=r'номинал $' + f'{args.arl:g}' + r'$')
    ax.axvline(result.lam, color=CENTER, linestyle=":", linewidth=1.0,
               label=rf'выбрано $\lambda={result.lam:g}$')
    ax.set_yscale("log")
    ax.set_xlabel(r'$\lambda$ (' + math_text("вес EWMA") + ')')
    ax.set_ylabel(r'$\mathrm{ARL}$')
    ax.set_title(
        chart_title + f', $n={args.n}$, $L={result.L:.3f}$: '
        + math_text("выбор") + r' $\lambda$' + f', $\\delta={deltas}$'
    )
    despine(ax)
    ax.legend(frameon=False, fontsize=8)
    path = folder / "arl_ooc_vs_lambda.png"
    figure.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(figure)
    figures.append(path)

    # 2. OC-кривая выбранной пары.
    span = max(2.0, max(abs(value) for value in args.deltas) + 0.5)
    grid = [round(-span + 0.5 * index, 2)
            for index in range(int(round(2 * span / 0.5)) + 1)]
    curve = ewma_oc_curve(
        args.n, result.lam, result.L, grid,
        statistic=args.statistic, sided=args.sided,
        distribution=args.distribution, nu=args.nu, seed=args.seed,
    )
    ic_curve = float(curve.loc[np.isclose(curve["delta"], 0.0), "arl"].iloc[0])

    figure, ax = plt.subplots(figsize=(10, 5))
    ax.plot(curve["delta"], curve["arl"], color=PALETTE[0], linewidth=1.2,
            marker="o", markersize=4, label=r'$\mathrm{ARL}(\delta)$')
    for delta in args.deltas:
        ax.axvline(delta, color=CENTER, linestyle=":", linewidth=1.0)
    ax.set_yscale("log")
    ax.set_xlabel(r'$\delta$ (' + math_text("сдвиг в единицах") + r' $\sigma$)')
    ax.set_ylabel(r'$\mathrm{ARL}$')
    ax.set_title(
        chart_title + f', $n={args.n}$, $\\lambda={result.lam:g}$, '
        f'$L={result.L:.3f}$; ' + math_text("цель") + f' $\\delta={deltas}$'
    )
    despine(ax)
    ax.legend(frameon=False, fontsize=8)
    path = folder / "oc_curve.png"
    figure.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(figure)
    figures.append(path)

    print(f"\nOC-кривая: ARL в точке δ = 0 = {ic_curve:.2f}")

    # 3. Дополнительный график на реальной шкале: μ = μ₀ + δ·σ.
    if args.center is not None and args.sigma is not None:
        figures.append(plot_oc_real_scale(args, result, curve, folder))
    return figures


def plot_oc_real_scale(args: argparse.Namespace, result, curve,
                       folder: Path) -> Path:
    """OC-кривая на реальной шкале: ``ARL`` против значения процесса ``μ``."""
    import matplotlib.pyplot as plt

    values = args.center + curve["delta"].to_numpy() * args.sigma
    targets = [args.center + delta * args.sigma for delta in args.deltas]

    figure, ax = plt.subplots(figsize=(10, 5))
    ax.plot(values, curve["arl"], color=PALETTE[0], linewidth=1.2,
            marker="o", markersize=4, label=r'$\mathrm{ARL}(\mu)$')
    for value, delta in zip(targets, args.deltas):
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
        + f', $n={args.n}$, $\\lambda={result.lam:g}$, '
        f'$L={result.L:.3f}$; '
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
    """Карта на своих данных с найденными ``(λ, L)``.

    Загрузка — как в ноутбуках проекта: :class:`DataLoader` читает CSV,
    :class:`DataPreprocessor` убирает служебный столбец индекса. Если в
    данных больше ``n`` столбцов, берутся последние ``n``.

    ``μ₀`` берётся из ``--center``, если задан; иначе — медиана данных
    (поведение класса по умолчанию).
    """
    from nonparametric_charts.charts import (
        EwmaSignChart,
        EwmaSignedRankChart,
    )
    from nonparametric_charts.utils import DataLoader, DataPreprocessor

    raw = DataLoader(str(args.csv)).load()
    data, _ = DataPreprocessor(raw).get_data_for_chart()
    data = data.iloc[:, -args.n:]
    chart_class = (
        EwmaSignChart if args.statistic == "SN"
        else EwmaSignedRankChart
    )
    chart = chart_class(
        data, sample_size=args.n, lam=result.lam, L=result.L,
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
        for delta in args.deltas:
            print(
                f"  значение процесса μ = "
                f"{args.center + delta * args.sigma:.4f} при δ = {delta:g}"
            )

    path = folder / "chart_on_data.png"
    # Печать пути — в ``main``: иначе строка дублируется с итогом ``plot()``.
    chart.plot(save_path=str(path))
    return path


def design_pair_ewma(
    n: int,
    target_arl: float,
    delta: float | tuple[float, ...],
    *,
    statistic: str = "SN",
    target_value: float | None = None,
    sigma: float | None = None,
    **kwargs,
):
    """Подобрать ``(λ, L)`` под номинал ``ARL_IC`` и сдвиг ``δ``.

    Тонкая обёртка над :func:`design_ewma_lambda_L` из ``spc_core``: чтобы
    «быстрый старт» можно было повторить из своего скрипта одной функцией.
    Правило подбора — книжное: ``λ`` из сетки, ``L`` под номинал, критерий —
    минимум ``ARL_OOC`` (§ 3.2.3; § 4.2.3.4, стр. 215).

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
        только для отчёта; на подбор ``(λ, L)`` не влияют.
    **kwargs
        Параметры :func:`design_ewma_lambda_L` (``lambdas``, ``nu``,
        ``sided``, ``ic_rule``, ``design_method``, ``seed`` и т. д.).

    Returns
    -------
    EwmaDesignLambdaResult
        Пара ``(λ, L)``, достигнутая ``ARL_IC``, ``ARL_OOC`` и сетка.

    Examples
    --------
    >>> result = design_pair_ewma(1, 500.0, 1.0, statistic='SN')
    >>> result.lam, round(result.L, 2)  # doctest: +SKIP
    (0.05, 2.66)
    """
    return design_ewma_lambda_L(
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
    if not 0.0 < args.tol < 1.0:
        print("Ошибка: --tol должен быть в (0, 1)", file=sys.stderr)
        return 2
    if args.nu < 3 or args.nu % 2 == 0:
        print("Ошибка: --nu должен быть нечётным и ≥ 3", file=sys.stderr)
        return 2
    if args.lambdas is not None and any(
        not 0.0 < value <= 1.0 for value in args.lambdas
    ):
        print("Ошибка: веса λ должны быть в (0, 1]", file=sys.stderr)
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
            "Предупреждение: --sided lower подбирает L по верхней ветви "
            "движка; при положительном δ нижняя ветвь не ждёт сигнала и "
            "ARL_OOC уходит в астрономические числа. Для практики — "
            "--sided two.",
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
        "nu": args.nu,
        "tol": args.tol,
        "ic_rule": args.ic_rule,
        "design_method": args.design_method,
        "seed": args.seed,
        "n_rep": args.n_rep,
    }
    if args.sigma is not None:
        kwargs["target_value"] = args.center
        kwargs["sigma"] = args.sigma
    if args.lambdas is not None:
        kwargs["lambdas"] = tuple(args.lambdas)

    log_path = folder / "console.log"
    with log_path.open("w", encoding="utf-8") as log, \
            redirect_stdout(Tee(sys.stdout, log)):
        print_header(args, deltas, source)
        result = design_ewma_lambda_L(args.n, args.arl, deltas, **kwargs)
        args.deltas = deltas
        print_grid(result, args)
        print_choice(result, args)
        print_fixed_lambda_L(args, result)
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

        import pandas as pd

        pd.DataFrame(result.table).to_csv(
            folder / "grid.csv", index=False, float_format="%.6g",
        )
        with (folder / "summary.txt").open("w", encoding="utf-8") as handle:
            for key, value in result.summary().items():
                handle.write(f"{key}: {value}\n")

    print(f"\nАртефакты: {_display_path(folder)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
