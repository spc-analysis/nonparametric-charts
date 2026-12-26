#!/usr/bin/env python3
"""Макросы для презентации ``presentation/optimization_mc.tex``.

Читает таблицы опыта ``experiments/optimization/01_search_cost.py`` и
печатает ``\\def``-команды, чтобы числа в слайдах не расходились с прогоном.
Ручной ввод чисел в TeX запрещён: любое изменение методики пересобирает
и презентацию.

Запуск из корня репозитория (подстановка в TeX):

    poetry run python experiments/optimization/02_gen_slides_macros.py > \\
        docs/reports/presentation/optimization_mc_macros.tex

Входы: ``results/experiments/optimization/{summary,cache_batch,accuracy}.csv``.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results" / "experiments" / "optimization"

#: (карта, ступень, префикс макроса) для абляции марковским движком.
ABLATION_ROWS = (
    ("CUSUM-SN", "scan_full_rl", "SnsFull"),
    ("CUSUM-SN", "scan_arl", "SnsArl"),
    ("CUSUM-SN", "bisect", "SnsBis"),
    ("CUSUM-SR", "scan_full_rl", "SrsFull"),
    ("CUSUM-SR", "scan_arl", "SrsArl"),
    ("CUSUM-SR", "bisect", "SrsBis"),
    ("EWMA-SN", "scan_full_rl", "EwsFull"),
    ("EWMA-SN", "scan_arl", "EwsArl"),
    ("EWMA-SN", "bisect", "EwsBis"),
    ("EWMA-SR", "scan_full_rl", "EwrFull"),
    ("EWMA-SR", "scan_arl", "EwrArl"),
    ("EWMA-SR", "bisect", "EwrBis"),
)

#: (карта, ступень, префикс макроса) для симуляционного движка.
MC_ROWS = (
    ("CUSUM-SN", "scan_arl", "SnsMcScan"),
    ("CUSUM-SN", "bisect", "SnsMcBis"),
    ("CUSUM-SR", "scan_arl", "SrsMcScan"),
    ("CUSUM-SR", "bisect", "SrsMcBis"),
    ("EWMA-SN", "scan_arl", "EwsMcScan"),
    ("EWMA-SN", "bisect", "EwsMcBis"),
    ("EWMA-SR", "scan_arl", "EwrMcScan"),
    ("EWMA-SR", "bisect", "EwrMcBis"),
)


def ru_decimal(value: float, digits: int = 3) -> str:
    """Число с запятой как десятичным разделителем (русская типографика).

    Запятая обёрнута в ``{,}``, чтобы значение годилось и в текстовом, и в
    математическом режиме без лишнего пробела после запятой.
    """
    return f"{value:.{digits}f}".replace(".", "{,}")


def parameter_text(value: float, digits: int) -> str:
    """Параметр без хвостовых нулей: ``5``, ``2{,}81``, ``39``."""
    text = f"{value:.{digits}f}"
    if "." not in text:
        return text
    # Срезаем нули только в дробной части — до подстановки запятой.
    text = text.rstrip("0").rstrip(".")
    return text.replace(".", "{,}")


def main() -> int:
    """Напечатать макросы презентации."""
    summary = pd.read_csv(RESULTS / "summary.csv")
    cache = pd.read_csv(RESULTS / "cache_batch.csv")

    print("% Автогенерировано: experiments/optimization/02_gen_slides_macros.py")
    print("% Не править вручную.")
    print()

    markov = summary[summary.engine == "markov"]
    for chart, method, prefix in ABLATION_ROWS:
        row = markov[(markov.chart == chart) & (markov.method == method)].iloc[0]
        digits = 0 if row.parameter >= 10 else 3
        print(f"\\def\\{prefix}Param{{{parameter_text(row.parameter, digits)}}}")
        print(f"\\def\\{prefix}Arl{{{ru_decimal(row.ARL_IC, 1)}}}")
        print(f"\\def\\{prefix}Evals{{{int(row.evals)}}}")
        print(f"\\def\\{prefix}Sec{{{ru_decimal(row.seconds, 3)}}}")
    print()

    monte_carlo = summary[summary.engine == "monte_carlo"]
    for chart, method, prefix in MC_ROWS:
        row = monte_carlo[(monte_carlo.chart == chart) & (monte_carlo.method == method)].iloc[0]
        print(f"\\def\\{prefix}Param{{{parameter_text(row.parameter, 3)}}}")
        print(f"\\def\\{prefix}Arl{{{ru_decimal(row.ARL_IC, 1)}}}")
        print(f"\\def\\{prefix}Evals{{{int(row.evals)}}}")
        print(f"\\def\\{prefix}Sec{{{ru_decimal(row.seconds, 2)}}}")
    print()

    for chart, prefix in (("CUSUM-SN", "SnsCache"), ("CUSUM-SR", "SrsCache")):
        row = cache[cache.chart == chart].iloc[0]
        print(f"\\def\\{prefix}Shared{{{ru_decimal(row.seconds_shared, 3)}}}")
        print(f"\\def\\{prefix}Cleared{{{ru_decimal(row.seconds_cleared, 3)}}}")
        print(f"\\def\\{prefix}Speedup{{{ru_decimal(row.speedup, 1)}}}")
        print(f"\\def\\{prefix}Hits{{{int(row.hits)}}}")
        print(f"\\def\\{prefix}Misses{{{int(row.misses)}}}")
        print(f"\\def\\{prefix}Tasks{{{int(row.tasks)}}}")
    print()

    # Итоговые ускорения «бисекция против перебора с полным RL».
    for chart, prefix in (
        ("CUSUM-SR", "SrsSpeedup"),
        ("EWMA-SN", "EwsSpeedup"),
        ("EWMA-SR", "EwrSpeedup"),
    ):
        full_row = markov[(markov.chart == chart) & (markov.method == "scan_full_rl")].iloc[0]
        bis_row = markov[(markov.chart == chart) & (markov.method == "bisect")].iloc[0]
        print(f"\\def\\{prefix}{{{ru_decimal(full_row.seconds / bis_row.seconds, 0)}}}")
    print()

    # Ускорение бисекции на симуляционном движке (по времени поиска).
    for chart, prefix in (
        ("CUSUM-SN", "SnsMcSpeedup"),
        ("CUSUM-SR", "SrsMcSpeedup"),
        ("EWMA-SN", "EwsMcSpeedup"),
        ("EWMA-SR", "EwrMcSpeedup"),
    ):
        scan_row = monte_carlo[
            (monte_carlo.chart == chart) & (monte_carlo.method == "scan_arl")
        ].iloc[0]
        bis_row = monte_carlo[
            (monte_carlo.chart == chart) & (monte_carlo.method == "bisect")
        ].iloc[0]
        print(f"\\def\\{prefix}{{{ru_decimal(scan_row.seconds / bis_row.seconds, 1)}}}")

    # Кадр «бисекция»: перебор от первого узла против экспоненциального
    # расширения (число оценок ARL).
    for chart, prefix in (
        ("CUSUM-SN", "BisScanSns"),
        ("CUSUM-SR", "BisScanSrs"),
        ("EWMA-SN", "BisScanEws"),
        ("EWMA-SR", "BisScanEwr"),
    ):
        row = markov[
            (markov.chart == chart) & (markov.method == "scan_arl")
        ].iloc[0]
        print(f"\\def\\{prefix}Evals{{{int(row.evals)}}}")
        print(f"\\def\\{prefix}Sec{{{ru_decimal(row.seconds, 3)}}}")

    # Кадр «кэш»: сколько оценок ARL обслужено из кэша, сколько посчитано.
    for chart, prefix in (("CUSUM-SN", "SnsCache"), ("CUSUM-SR", "SrsCache")):
        row = cache[cache.chart == chart].iloc[0]
        total = int(row.hits) + int(row.misses)
        print(f"\\def\\{prefix}Total{{{total}}}")
        print(
            f"\\def\\{prefix}HitShare{{"
            f"{ru_decimal(100.0 * row.hits / max(total, 1), 0)}}}"
        )

    # Кадр «проход по сетке»: сколько оценок ARL экономит бисекция.
    for chart, prefix in (("CUSUM-SN", "Sns"), ("CUSUM-SR", "Srs"),
                          ("EWMA-SN", "Ews"), ("EWMA-SR", "Ewr")):
        row = monte_carlo[
            (monte_carlo.chart == chart) & (monte_carlo.method == "scan_arl")
        ].iloc[0]
        print(f"\\def\\{prefix}McEvals{{{int(row.evals)}}}")

    # Сколько узлов решётки покрывает один проход движка.
    nodes = pd.read_csv(RESULTS / "accuracy.csv").curve_nodes.dropna()
    print(f"\\def\\CurveNodes{{{int(nodes.iloc[0])}}}")

    # Согласие параметров: марковская цепь против Монте-Карло.
    for chart, prefix in (
        ("CUSUM-SN", "AgrSns"),
        ("CUSUM-SR", "AgrSrs"),
        ("EWMA-SN", "AgrEws"),
        ("EWMA-SR", "AgrEwr"),
    ):
        exact = markov[(markov.chart == chart) & (markov.method == "bisect")].iloc[0]
        sim = monte_carlo[(monte_carlo.chart == chart) & (monte_carlo.method == "bisect")].iloc[0]
        digits = 2 if exact.parameter < 100 else 0
        print()
        print(f"\\def\\{prefix}Exact{{{parameter_text(exact.parameter, digits)}}}")
        print(f"\\def\\{prefix}Sim{{{parameter_text(sim.parameter, digits)}}}")
        print(f"\\def\\{prefix}Gap{{{ru_decimal(abs(exact.parameter - sim.parameter), 2)}}}")
        print(f"\\def\\{prefix}ExactArl{{{ru_decimal(exact.ARL_IC, 1)}}}")
        print(f"\\def\\{prefix}SimArl{{{ru_decimal(sim.ARL_IC, 1)}}}")
        print(
            f"\\def\\{prefix}ArlRel{{"
            f"{ru_decimal(100 * abs(sim.ARL_IC - exact.ARL_IC) / exact.ARL_IC, 1)}}}"
        )

    # Размах расхождения ARL по всем картам (для текста кадра точности).
    agreement = []
    for chart in ("CUSUM-SN", "CUSUM-SR", "EWMA-SN", "EWMA-SR"):
        exact = markov[(markov.chart == chart) & (markov.method == "bisect")].iloc[0]
        sim = monte_carlo[(monte_carlo.chart == chart) & (monte_carlo.method == "bisect")].iloc[0]
        agreement.append(100 * abs(sim.ARL_IC - exact.ARL_IC) / exact.ARL_IC)
    print(f"\\def\\AgrArlRelMin{{{ru_decimal(min(agreement), 1)}}}")
    print(f"\\def\\AgrArlRelMax{{{ru_decimal(max(agreement), 1)}}}")

    # Число оценок у бисекции: два характерных номинала из ``complexity.csv``.
    complexity = pd.read_csv(RESULTS / "complexity.csv")
    picks = (
        ("CUSUM-SR", 3200.0, "BisSrsHigh"),
        ("EWMA-SN", 500.0, "BisEwsMid"),
        ("CUSUM-SR", 100.0, "BisSrsLow"),
        ("EWMA-SN", 1400.0, "BisEwsHigh"),
    )
    for chart, target, prefix in picks:
        row = complexity[
            (complexity.chart == chart) & (complexity.target == target)
        ].iloc[0]
        print()
        print(f"\\def\\{prefix}Target{{{target:.0f}}}")
        print(f"\\def\\{prefix}Linear{{{int(row.linear_evals)}}}")
        print(f"\\def\\{prefix}Bisect{{{int(row.bisect_evals)}}}")
        print(f"\\def\\{prefix}LinearSec{{{ru_decimal(row.seconds_linear, 3)}}}")
        print(f"\\def\\{prefix}BisectSec{{{ru_decimal(row.seconds_bisect, 3)}}}")

    accuracy = pd.read_csv(RESULTS / "accuracy.csv")
    paired = accuracy.dropna(subset=["direct"])

    # Точность прохода по сетке: наибольшее расхождение и его стандартная
    # ошибка (в процентах от прямой оценки).
    worst = paired.loc[paired.relative.abs().idxmax()]
    print()
    print(f"\\def\\AccWorstChart{{{worst.chart.replace('-', '-')}}}")
    print(f"\\def\\AccWorstParam{{{parameter_text(worst.parameter, 2)}}}")
    print(f"\\def\\AccWorstRel{{{ru_decimal(100 * abs(worst.relative), 1)}}}")
    worst_ratio = abs(worst.direct - worst.curve) / worst.standard_error
    print(f"\\def\\AccWorstSe{{{ru_decimal(worst_ratio, 1)}}}")
    print(f"\\def\\AccMaxRel{{{ru_decimal(100 * paired.relative.abs().max(), 1)}}}")
    print(f"\\def\\AccPoints{{{len(paired)}}}")

    # По картам: наибольшее расхождение и его отношение к SE.
    for chart, stem in (
        ("CUSUM-SN", "AccSns"),
        ("CUSUM-SR", "AccSrs"),
        ("EWMA-SN", "AccEws"),
        ("EWMA-SR", "AccEwr"),
    ):
        subset = paired[paired.chart == chart]
        row = subset.loc[subset.relative.abs().idxmax()]
        ratio = abs(row.direct - row.curve) / row.standard_error
        print(f"\\def\\{stem}WorstParam{{{parameter_text(row.parameter, 2)}}}")
        print(f"\\def\\{stem}Rel{{{ru_decimal(100 * abs(row.relative), 1)}}}")
        print(f"\\def\\{stem}Se{{{ru_decimal(ratio, 1)}}}")
        print(f"\\def\\{stem}Mean{{{ru_decimal(100 * subset.relative.abs().mean(), 1)}}}")

    # Проход по полной сетке против перебора: время и кратность.
    per_pass = accuracy.dropna(subset=["curve_seconds"])
    for row in per_pass.itertuples():
        stem = row.chart.replace("-", "")
        print(f"\\def\\{stem}CurveSec{{{ru_decimal(row.curve_seconds, 2)}}}")
        print(f"\\def\\{stem}CurveNodes{{{int(row.curve_nodes)}}}")
        print(
            f"\\def\\{stem}CurveSpeedup{{"
            f"{ru_decimal(row.scan_seconds / row.curve_seconds, 1)}}}"
        )
    print(f"\\def\\CurvePassMax{{{ru_decimal(per_pass.curve_seconds.max(), 2)}}}")
    print(
        f"\\def\\CurvePassMin{{{ru_decimal(per_pass.curve_seconds.min(), 2)}}}"
    )
    speedup = per_pass.scan_seconds / per_pass.curve_seconds
    print(f"\\def\\CurveSpeedupMin{{{ru_decimal(speedup.min(), 1)}}}")
    print(f"\\def\\CurveSpeedupMax{{{ru_decimal(speedup.max(), 1)}}}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
