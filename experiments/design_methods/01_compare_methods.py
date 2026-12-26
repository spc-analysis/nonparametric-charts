#!/usr/bin/env python3
"""Сравнение способов подбора параметров: classic, markov, monte_carlo.

Для всех карт проекта — Шухарта (``SN``/``SR``), CUSUM (``SN``/``SR``) и
EWMA (``SN``/``SR``) — подбор константы выполняется тремя способами, и
сравниваются найденный параметр, достигнутая ``ARL_IC``/``FAR`` и время.

Способы (см. ``nonparametric_charts.utils.design_methods``):

``classic``
    Книжное правило: граница Шухарта по ``P(статистика ≥ a) ≤ FAR₀/2``,
    CUSUM — «``k`` из целевого сдвига, ``h`` под номинал», EWMA — «``λ`` по
    сетке, ``L`` под номинал».
``markov``
    Точный марковский расчёт RL для каждого кандидата.
``monte_carlo``
    Оценка RL симуляцией серий.

Источник: Chakraborti & Graham (2019), §4.2.1 (стр. 189–202),
§3.2.2 (стр. 67–72), §4.2.2 (стр. 202–206), §3.2.3/§4.2.3
(стр. 208–218).

Запуск из корня репозитория::

    poetry run python experiments/design_methods/01_compare_methods.py

Входы: только параметры в самом скрипте. Выходы: таблицы в stdout и
``results/experiments/design_methods_comparison.png``.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, "src")

from nonparametric_charts.utils.design_methods import (  # noqa: E402
    DESIGN_METHODS,
    design_method_info,
)
from nonparametric_charts.utils.run_length_design import (  # noqa: E402
    design_ewma_L,
    design_sign_h,
    design_signed_rank_h,
)
from nonparametric_charts.utils.run_length import (  # noqa: E402
    sign_step_distribution,
    signed_rank_step_distribution,
)
from nonparametric_charts.utils.plot_style import (  # noqa: E402
    ACCENT,
    INK,
    PALETTE,
    apply_minimal_latex_style,
    despine,
)

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results" / "experiments"

TARGET_ARL = 500.0
N_REP = 5_000
SEED = 20261109


def timed(callable_) -> tuple:
    """Выполнить и вернуть ``(результат, секунды)``."""
    start = time.perf_counter()
    result = callable_()
    return result, time.perf_counter() - start


def design_shewhart(n: int) -> list:
    """Подбор ``a`` карт Шухарта тремя способами."""
    from nonparametric_charts.utils.shewhart_design import (
        design_sign_a,
        design_signed_rank_a,
    )

    rows = []
    for designer, label in (
        (design_sign_a, "Шухарта-SN"),
        (design_signed_rank_a, "Шухарта-SR"),
    ):
        for method in DESIGN_METHODS:
            result, seconds = timed(lambda m=method, d=designer: d(
                n, 0.0027, design_method=m, n_rep=100_000, seed=SEED,
            ))
            rows.append({
                "chart": label,
                "method": method,
                "parameter": f"a = {result.a}",
                "value": result.a,
                "ARL_IC": 1.0 / result.far if result.far > 0 else np.inf,
                "seconds": seconds,
            })
    return rows


def design_cusum(n: int, statistic: str) -> list:
    """Подбор ``h`` CUSUM тремя способами.

    Для ``h`` все три способа используют одну книжную процедуру, поэтому
    отличие — только в движке оценки ``ARL``: ``classic`` и ``markov``
    считают точной марковской цепью, ``monte_carlo`` — симуляцией.
    """
    rows = []
    designer = design_sign_h if statistic == "SN" else design_signed_rank_h
    k = 2 if statistic == "SN" else 10
    for method in DESIGN_METHODS:
        result, seconds = timed(lambda m=method: designer(
            n, TARGET_ARL, k=k,
            sided="two", design_method=m,
            n_rep=N_REP, seed=SEED,
        ))
        rows.append({
            "chart": f"CUSUM-{statistic}",
            "method": method,
            "parameter": f"h = {result.h:g}",
            "value": result.h,
            "ARL_IC": result.arl,
            "seconds": seconds,
        })
    return rows


def design_ewma(n: int, statistic: str) -> list:
    """Подбор ``L`` EWMA тремя способами."""
    if statistic == "SN":
        values, probabilities = sign_step_distribution(n)
        sigma = float(np.sqrt(n))
    else:
        values, probabilities = signed_rank_step_distribution(n)
        sigma = float(np.sqrt(n * (n + 1) * (2 * n + 1) / 6.0))

    rows = []
    for method in DESIGN_METHODS:
        result, seconds = timed(lambda m=method: design_ewma_L(
            values, probabilities, 0.1, TARGET_ARL,
            sigma=sigma, sided="two", statistic=statistic, n=n,
            design_method=m, n_rep=N_REP, seed=SEED,
        ))
        rows.append({
            "chart": f"EWMA-{statistic}",
            "method": method,
            "parameter": f"L = {result.L:.3f}",
            "value": result.L,
            "ARL_IC": result.arl,
            "seconds": seconds,
        })
    return rows


def print_rows(rows: list) -> None:
    """Напечатать таблицу результатов."""
    header = f"{'карта':<14}{'метод':<14}{'параметр':>12}{'ARL_IC':>12}{'время, с':>10}"
    print(header)
    print("-" * len(header))
    for row in rows:
        arl = row["ARL_IC"]
        arl_text = "inf" if not np.isfinite(arl) else f"{arl:.1f}"
        print(
            f"{row['chart']:<14}{row['method']:<14}"
            f"{row['parameter']:>12}{arl_text:>12}{row['seconds']:>10.3f}"
        )


def plot(rows: list) -> Path:
    """Столбики времени подбора по карте и способу."""
    apply_minimal_latex_style()
    charts = list(dict.fromkeys(row["chart"] for row in rows))
    methods = list(DESIGN_METHODS)
    colors = {
        "classic": PALETTE[0],
        "markov": ACCENT,
        "monte_carlo": PALETTE[2],
    }

    figure, ax = plt.subplots(figsize=(7.2, 3.6))
    positions = np.arange(len(charts))
    width = 0.26
    for index, method in enumerate(methods):
        values = []
        for chart in charts:
            match = [r for r in rows if r["chart"] == chart and r["method"] == method]
            values.append(match[0]["seconds"] if match else 0.0)
        ax.bar(
            positions + (index - 1) * width, values, width,
            label=method, color=colors[method], edgecolor=INK, linewidth=0.6,
        )

    ax.set_xticks(positions, charts)
    ax.set_ylabel("время, с")
    ax.set_yscale("log")
    ax.legend(frameon=False)
    despine(ax)
    RESULTS.mkdir(parents=True, exist_ok=True)
    path = RESULTS / "design_methods_comparison.png"
    figure.savefig(path, bbox_inches="tight", dpi=300)
    plt.close(figure)
    return path


def main() -> int:
    """Запустить сравнение способов подбора."""
    print("Способы подбора параметров")
    for chart in ("shewhart", "cusum", "ewma"):
        for method in DESIGN_METHODS:
            info = design_method_info(chart, method)
            print(f"  {chart:<9} {method:<12} {info.title}")

    rows: list = []
    rows += design_shewhart(20)
    rows += design_cusum(20, "SN")
    rows += design_cusum(10, "SR")
    rows += design_ewma(1, "SN")
    rows += design_ewma(10, "SR")

    print()
    print_rows(rows)
    path = plot(rows)
    print(f"\nГрафик: {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
