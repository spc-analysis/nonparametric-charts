#!/usr/bin/env python3
"""Стоимость поиска параметров карт: перебор по сетке против бисекции.

Опыт отвечает на вопрос «что даёт оптимизация алгоритма поиска параметров
непараметрических карт», измеряя **время и число оценок** ``ARL``, а не
только найденный параметр.

Сравниваются три ступени одного и того же поиска ``h`` (CUSUM) и ``L``
(EWMA) под номинальную ``ARL_IC``:

``scan_full_rl``
    Исходный алгоритм: равномерный перебор узлов снизу вверх до первого
    ``ARL >= ARL_0``, на каждом узле считается **полное** распределение
    длины серии (``cusum_run_length`` / ``ewma_run_length``: ARL, SDRL,
    PMF, перцентили).
``scan_arl``
    Тот же перебор, но на узле считается только ``ARL``
    (``_cusum_arl`` / ``ewma_arl``) — ровно то, что делает ``cached_arl``.
``bisect``
    Оптимизированный поиск: экспоненциальное расширение верхней границы
    плюс бисекция по монотонности (``design_h`` / ``design_ewma_L``).

Дополнительно:

- **Монте-Карло.** Те же перебор и бисекция, но ``ARL`` оценивается
  симуляцией (``engine='simulation'``). Здесь видно, что бисекция
  экономит *оценки*, а не время: время определяется длиной серий.
- **Кэш.** Пакет из шести задач (3 номинала × 2 типа карты) при общем
  кэше и при сбросе кэша перед каждой задачей.
- **Сложность.** Число оценок ``ARL`` у перебора и у бисекции на одних и
  тех же номиналах (парное измерение).
- **Применение.** Найденные границы наносятся на модельные данные
  ``data/data.csv`` (10 подгрупп × 14 наблюдений): IC-участок и участок
  со сдвигом.

Источник процедуры: Chakraborti & Graham (2019), §3.2.2 (стр. 71),
§4.2.2 (стр. 202–208), §4.2.3 (стр. 208–218).

Запуск из корня репозитория::

    poetry run python experiments/optimization/01_search_cost.py

Выходы: ``results/experiments/optimization/`` — ``summary.csv``,
``complexity.csv``, ``cache_batch.csv``, ``fig_time.png``,
``fig_complexity.png``, ``fig_data.png``.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, "src")

from nonparametric_charts.utils.plot_style import (  # noqa: E402
    ACCENT,
    ALERT,
    INK,
    LIMIT,
    PALETTE,
    ZONE_LINE,
    apply_minimal_latex_style,
    despine,
    hline,
)
from nonparametric_charts.charts.cusum_chart import CusumSignChart  # noqa: E402
from nonparametric_charts.charts.shewhart_chart import SignChart  # noqa: E402
from spc_core.run_length import (  # noqa: E402
    _cusum_arl,
    _ewma_steady_limits,
    cusum_run_length,
    ewma_run_length,
    sign_step_distribution,
    signed_rank_step_distribution,
    simulate_arl_curve_cusum,
    simulate_arl_curve_ewma,
    simulate_cusum_arl,
    simulate_ewma_arl,
)
from spc_core.run_length_design import (  # noqa: E402
    _CURVE_EWMA_MAX,
    _CURVE_NODES,
    _lattice_step,
    clear_run_length_cache,
    design_ewma_L,
    design_h,
    ewma_arl,
    run_length_cache_info,
)

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "data.csv"
RESULTS = ROOT / "results" / "experiments" / "optimization"

N = 14  # размер подгруппы: число столбцов data.csv
TARGET_ARL = 500.0  # номинал ARL_IC
N_REP = 5_000  # серий на точку Монте-Карло
SEED = 20261130
REPEATS = 3  # повторов для дешёвых замеров (медиана)
REPEATS_ONE = 1  # дорогие замеры считаются один раз
REPEATS_MC = 3  # Монте-Карло шумно и чувствительно к загрузке — медиана

EWMA_LAM = 0.1
EWMA_NU = 101
EWMA_SCAN_STEP = 1e-2  # шаг сетки L у исходного перебора (≈200 узлов)

#: Референсные ``k`` для n = 14 (README, §4; δ = 1, двусторонняя карта).
CUSUM_K = {"SN": 7.0, "SR": 54.0}


# --------------------------------------------------------------------------- #
#  Распределения и параметры карт
# --------------------------------------------------------------------------- #


def step_distribution(statistic: str):
    """Распределение статистики подгруппы в IC."""
    if statistic == "SN":
        return sign_step_distribution(N)
    return signed_rank_step_distribution(N)


def ewma_sigma(statistic: str) -> float:
    """СКО статистики подгруппы в IC (ур. 4.15/4.22)."""
    if statistic == "SN":
        return float(np.sqrt(N))
    return float(np.sqrt(N * (N + 1) * (2 * N + 1) / 6.0))


def median_seconds(call, repeats: int) -> tuple[object, float]:
    """Выполнить ``call`` несколько раз, вернуть результат и медиану времени."""
    times = []
    result = None
    for _ in range(repeats):
        start = time.perf_counter()
        result = call()
        times.append(time.perf_counter() - start)
    return result, float(np.median(times))


def cold_seconds(call, repeats: int) -> tuple[object, float]:
    """То же, но каждый прогон начинается с пустого кэша ``ARL``.

    Один поиск параметра — это одна «холодная» задача: пользователь не
    должен получать выигрыш за счёт узлов, посчитанных предыдущим замером.
    """
    times = []
    result = None
    for _ in range(repeats):
        clear_run_length_cache()
        start = time.perf_counter()
        result = call()
        times.append(time.perf_counter() - start)
    return result, float(np.median(times))


# --------------------------------------------------------------------------- #
#  CUSUM: перебор по h
# --------------------------------------------------------------------------- #


def scan_cusum_h(statistic: str, target: float, *, full_rl: bool):
    """Перебор ``h`` вверх до первого ``ARL >= target``.

    ``full_rl=True`` — исходный вариант (полное распределение RL на узле),
    иначе считается только ``ARL``. Возвращает ``(h, ARL, узлов)``.
    """
    values, probabilities = step_distribution(statistic)
    k = CUSUM_K[statistic]
    step = _lattice_step(values, k)

    nodes = 0
    h = step
    while True:
        nodes += 1
        if full_rl:
            arl = cusum_run_length(
                values,
                probabilities,
                k,
                h,
                sided="two",
                max_quantile=0.999,
            ).arl
        else:
            arl = _cusum_arl(values, probabilities, k, h, sided="two")
        # Предохранитель: дальше сигнал недостижим (или ARL уже огромна).
        if np.isfinite(arl) and arl >= target:
            return h, arl, nodes
        if nodes >= 2_000:
            return h, arl, nodes
        h += step


def bisect_cusum_h(statistic: str, target: float):
    """Оптимизированный поиск ``h``: расширение + бисекция."""
    values, probabilities = step_distribution(statistic)
    result = design_h(
        values,
        probabilities,
        target,
        CUSUM_K[statistic],
        sided="two",
        statistic=statistic,
        n=N,
        design_method="markov",
    )
    return result.h, result.arl, result.n_evaluated


def scan_cusum_h_mc(statistic: str, target: float):
    """Перебор ``h`` с оценкой ``ARL`` методом Монте-Карло."""
    values, probabilities = step_distribution(statistic)
    k = CUSUM_K[statistic]
    step = _lattice_step(values, k)

    nodes = 0
    h = step
    while True:
        nodes += 1
        arl, _ = simulate_cusum_arl(
            values,
            probabilities,
            k,
            h,
            sided="two",
            n_rep=N_REP,
            seed=SEED,
        )
        if np.isfinite(arl) and arl >= target:
            return h, arl, nodes
        if nodes >= 2_000:
            return h, arl, nodes
        h += step


def bisect_cusum_h_mc(statistic: str, target: float):
    """Бисекция с оценкой ``ARL`` методом Монте-Карло."""
    values, probabilities = step_distribution(statistic)
    result = design_h(
        values,
        probabilities,
        target,
        CUSUM_K[statistic],
        sided="two",
        statistic=statistic,
        n=N,
        design_method="monte_carlo",
        n_rep=N_REP,
        seed=SEED,
    )
    return result.h, result.arl, result.n_evaluated


# --------------------------------------------------------------------------- #
#  EWMA: перебор по L
# --------------------------------------------------------------------------- #


def scan_ewma_L(statistic: str, target: float, *, full_rl: bool):
    """Перебор ``L`` с шагом ``EWMA_SCAN_STEP`` до первого ``ARL >= target``."""
    values, probabilities = step_distribution(statistic)
    sigma = ewma_sigma(statistic)

    nodes = 0
    L = EWMA_SCAN_STEP
    while True:
        nodes += 1
        if full_rl:
            arl = ewma_run_length(
                values,
                probabilities,
                EWMA_LAM,
                L,
                sigma=sigma,
                sided="two",
                nu=EWMA_NU,
            ).arl
        else:
            arl = ewma_arl(
                values,
                probabilities,
                EWMA_LAM,
                L,
                sigma=sigma,
                sided="two",
                nu=EWMA_NU,
            )
        if np.isfinite(arl) and arl >= target:
            return round(L, 6), arl, nodes
        if nodes >= 4_000:
            return round(L, 6), arl, nodes
        L += EWMA_SCAN_STEP


def bisect_ewma_L(statistic: str, target: float):
    """Оптимизированный поиск ``L``: расширение + бисекция."""
    values, probabilities = step_distribution(statistic)
    result = design_ewma_L(
        values,
        probabilities,
        EWMA_LAM,
        target,
        sigma=ewma_sigma(statistic),
        sided="two",
        statistic=statistic,
        n=N,
        design_method="markov",
    )
    return round(result.L, 4), result.arl, result.n_evaluated


def scan_ewma_L_mc(statistic: str, target: float):
    """Перебор ``L`` с оценкой ``ARL`` методом Монте-Карло (шаг 0.1)."""
    values, probabilities = step_distribution(statistic)
    sigma = ewma_sigma(statistic)

    nodes = 0
    L = 0.1
    while L <= 6.0:
        nodes += 1
        arl, _ = simulate_ewma_arl(
            values,
            probabilities,
            EWMA_LAM,
            L,
            sigma=sigma,
            sided="two",
            n_rep=N_REP,
            seed=SEED,
        )
        if np.isfinite(arl) and arl >= target:
            return round(L, 3), arl, nodes
        L += 0.1
    return round(L, 3), arl, nodes


def bisect_ewma_L_mc(statistic: str, target: float):
    """Бисекция ``L`` с оценкой ``ARL`` методом Монте-Карло."""
    values, probabilities = step_distribution(statistic)
    result = design_ewma_L(
        values,
        probabilities,
        EWMA_LAM,
        target,
        sigma=ewma_sigma(statistic),
        sided="two",
        statistic=statistic,
        n=N,
        design_method="monte_carlo",
        n_rep=N_REP,
        seed=SEED,
    )
    return round(result.L, 4), result.arl, result.n_evaluated


# --------------------------------------------------------------------------- #
#  Таблица замеров
# --------------------------------------------------------------------------- #


def run_ablation() -> pd.DataFrame:
    """Ступени поиска для CUSUM-SN/SR и EWMA-SN/SR (марковский движок)."""
    rows = []

    for statistic in ("SN", "SR"):
        for method, function in (
            ("scan_full_rl", lambda s=statistic: scan_cusum_h(s, TARGET_ARL, full_rl=True)),
            ("scan_arl", lambda s=statistic: scan_cusum_h(s, TARGET_ARL, full_rl=False)),
            ("bisect", lambda s=statistic: bisect_cusum_h(s, TARGET_ARL)),
        ):
            (parameter, arl, evals), seconds = cold_seconds(function, REPEATS)
            rows.append(
                {
                    "chart": f"CUSUM-{statistic}",
                    "engine": "markov",
                    "method": method,
                    "parameter": parameter,
                    "ARL_IC": arl,
                    "evals": evals,
                    "seconds": seconds,
                }
            )

        for method, function in (
            ("scan_full_rl", lambda s=statistic: scan_ewma_L(s, TARGET_ARL, full_rl=True)),
            ("scan_arl", lambda s=statistic: scan_ewma_L(s, TARGET_ARL, full_rl=False)),
            ("bisect", lambda s=statistic: bisect_ewma_L(s, TARGET_ARL)),
        ):
            (parameter, arl, evals), seconds = median_seconds(function, REPEATS)
            rows.append(
                {
                    "chart": f"EWMA-{statistic}",
                    "engine": "markov",
                    "method": method,
                    "parameter": parameter,
                    "ARL_IC": arl,
                    "evals": evals,
                    "seconds": seconds,
                }
            )

    return pd.DataFrame(rows)


def run_monte_carlo() -> pd.DataFrame:
    """Перебор против бисекции при оценке ``ARL`` симуляцией."""
    rows = []
    for statistic in ("SN", "SR"):
        for method, function in (
            ("scan_arl", lambda s=statistic: scan_cusum_h_mc(s, TARGET_ARL)),
            ("bisect", lambda s=statistic: bisect_cusum_h_mc(s, TARGET_ARL)),
        ):
            (parameter, arl, evals), seconds = median_seconds(function, REPEATS_MC)
            rows.append(
                {
                    "chart": f"CUSUM-{statistic}",
                    "engine": "monte_carlo",
                    "method": method,
                    "parameter": parameter,
                    "ARL_IC": arl,
                    "evals": evals,
                    "seconds": seconds,
                }
            )

        for method, function in (
            ("scan_arl", lambda s=statistic: scan_ewma_L_mc(s, TARGET_ARL)),
            ("bisect", lambda s=statistic: bisect_ewma_L_mc(s, TARGET_ARL)),
        ):
            (parameter, arl, evals), seconds = median_seconds(function, REPEATS_MC)
            rows.append(
                {
                    "chart": f"EWMA-{statistic}",
                    "engine": "monte_carlo",
                    "method": method,
                    "parameter": parameter,
                    "ARL_IC": arl,
                    "evals": evals,
                    "seconds": seconds,
                }
            )
    return pd.DataFrame(rows)


def run_cache_batch() -> pd.DataFrame:
    """Пакет из шести задач: общий кэш против сброса перед каждой задачей."""
    rows = []
    for statistic in ("SN", "SR"):
        values, probabilities = step_distribution(statistic)
        k = CUSUM_K[statistic]

        def batch(clear_each: bool) -> None:
            for target in (370.0, 500.0, 1_000.0):
                for sided in ("two", "upper"):
                    if clear_each:
                        clear_run_length_cache()
                    design_h(
                        values,
                        probabilities,
                        target,
                        k,
                        sided=sided,
                        statistic=statistic,
                        n=N,
                        design_method="markov",
                    )

        clear_run_length_cache()
        _, shared = median_seconds(lambda: batch(False), REPEATS_ONE)
        info = run_length_cache_info()
        clear_run_length_cache()
        _, cleared = median_seconds(lambda: batch(True), REPEATS_ONE)
        rows.append(
            {
                "chart": f"CUSUM-{statistic}",
                "tasks": 6,
                "hits": info.hits,
                "misses": info.misses,
                "seconds_shared": shared,
                "seconds_cleared": cleared,
                "speedup": cleared / shared if shared > 0 else np.nan,
            }
        )
    return pd.DataFrame(rows)


def run_complexity() -> pd.DataFrame:
    """Число оценок ``ARL``: перебор против бисекции при том же номинале."""
    rows = []

    # CUSUM-SR: решётка h, номиналы от 100 до 3200.
    for target in (100.0, 200.0, 400.0, 800.0, 1_600.0, 3_200.0):
        (parameter, arl, linear), seconds_linear = cold_seconds(
            lambda t=target: scan_cusum_h("SR", t, full_rl=False),
            REPEATS_ONE,
        )
        (parameter_b, arl_b, bisect), seconds_bisect = cold_seconds(
            lambda t=target: bisect_cusum_h("SR", t),
            REPEATS_ONE,
        )
        rows.append(
            {
                "chart": "CUSUM-SR",
                "target": target,
                "linear_evals": linear,
                "bisect_evals": bisect,
                "seconds_linear": seconds_linear,
                "seconds_bisect": seconds_bisect,
            }
        )

    # EWMA-SN: сетка L с шагом 0.01, номиналы от 150 до 1400.
    for target in (150.0, 250.0, 350.0, 500.0, 700.0, 1_000.0, 1_400.0):
        (parameter, arl, linear), seconds_linear = median_seconds(
            lambda t=target: scan_ewma_L("SN", t, full_rl=False),
            REPEATS_ONE,
        )
        (parameter_b, arl_b, bisect), seconds_bisect = median_seconds(
            lambda t=target: bisect_ewma_L("SN", t),
            REPEATS_ONE,
        )
        rows.append(
            {
                "chart": "EWMA-SN",
                "target": target,
                "linear_evals": linear,
                "bisect_evals": bisect,
                "seconds_linear": seconds_linear,
                "seconds_bisect": seconds_bisect,
            }
        )

    return pd.DataFrame(rows)


def run_curve_engine(monte_carlo: pd.DataFrame) -> pd.DataFrame:
    """Проход по сетке (новый движок) против прямой оценки ``ARL``.

    Проверяются две вещи сразу:

    - **точность**: ``ARL`` из прохода по всей сетке против отдельной
      симуляции на том же узле при том же зерне;
    - **время**: сколько стоит проход по полной сетке против перебора,
      который оценивает ``ARL`` отдельной симуляцией на каждом узле.
    """
    scan = {
        (row.chart, row.method): float(row.seconds)
        for row in monte_carlo.itertuples()
    }
    grid = np.linspace(1.0 / _CURVE_NODES, 1.0, _CURVE_NODES)
    rows: list[dict] = []

    for statistic in ("SN", "SR"):
        values, probabilities = step_distribution(statistic)

        # --- CUSUM: решётка h, прямая оценка на пяти первых узлах ---
        k = CUSUM_K[statistic]
        step = _lattice_step(values, k)
        nodes = step * np.arange(1, 6)
        curve, _ = simulate_arl_curve_cusum(
            values,
            probabilities,
            k,
            nodes,
            sided="two",
            n_rep=N_REP,
            seed=SEED,
            target=None,
        )
        for index, h in enumerate(nodes):
            direct, error = simulate_cusum_arl(
                values,
                probabilities,
                k,
                float(h),
                sided="two",
                n_rep=N_REP,
                seed=SEED,
            )
            if np.isfinite(direct) and np.isfinite(curve[index]):
                rows.append(
                    {
                        "chart": f"CUSUM-{statistic}",
                        "parameter": float(h),
                        "curve": float(curve[index]),
                        "direct": float(direct),
                        "relative": float(curve[index] - direct) / float(direct),
                        "standard_error": float(error),
                    }
                )
        start_time = time.perf_counter()
        simulate_arl_curve_cusum(
            values,
            probabilities,
            k,
            step * (_CURVE_NODES * grid),
            sided="two",
            n_rep=N_REP,
            seed=SEED,
            target=TARGET_ARL,
        )
        rows.append(
            {
                "chart": f"CUSUM-{statistic}",
                "parameter": np.nan,
                "curve": np.nan,
                "direct": np.nan,
                "relative": np.nan,
                "standard_error": np.nan,
                "curve_seconds": time.perf_counter() - start_time,
                "curve_nodes": int(_CURVE_NODES),
                "scan_seconds": scan[(f"CUSUM-{statistic}", "scan_arl")],
            }
        )

        # --- EWMA: сетка L, прямая оценка на пяти уровнях у цели ---
        sigma = float(ewma_sigma(statistic))
        upper = _ewma_steady_limits(EWMA_LAM, 1.0, sigma)
        levels = np.array([1.6, 2.0, 2.4, 2.6, 2.8])
        curve, _ = simulate_arl_curve_ewma(
            values,
            probabilities,
            EWMA_LAM,
            upper * levels,
            sided="two",
            n_rep=N_REP,
            seed=SEED,
            target=None,
        )
        for index, level in enumerate(levels):
            direct, error = simulate_ewma_arl(
                values,
                probabilities,
                EWMA_LAM,
                float(level),
                sigma=sigma,
                sided="two",
                n_rep=N_REP,
                seed=SEED,
            )
            if np.isfinite(direct) and np.isfinite(curve[index]):
                rows.append(
                    {
                        "chart": f"EWMA-{statistic}",
                        "parameter": float(level),
                        "curve": float(curve[index]),
                        "direct": float(direct),
                        "relative": float(curve[index] - direct) / float(direct),
                        "standard_error": float(error),
                    }
                )
        start_time = time.perf_counter()
        simulate_arl_curve_ewma(
            values,
            probabilities,
            EWMA_LAM,
            upper * (_CURVE_EWMA_MAX * grid),
            sided="two",
            n_rep=N_REP,
            seed=SEED,
            target=TARGET_ARL,
        )
        rows.append(
            {
                "chart": f"EWMA-{statistic}",
                "parameter": np.nan,
                "curve": np.nan,
                "direct": np.nan,
                "relative": np.nan,
                "standard_error": np.nan,
                "curve_seconds": time.perf_counter() - start_time,
                "curve_nodes": int(_CURVE_NODES),
                "scan_seconds": scan[(f"EWMA-{statistic}", "scan_arl")],
            }
        )
    return pd.DataFrame(rows)


def run_data_application() -> dict:
    """Найденные границы на модельных данных ``data.csv``."""
    frame = pd.read_csv(DATA)
    values = frame.to_numpy(dtype=float)
    mu0 = float(np.median(values))

    # 20 подгрупп: 10 исходных (IC) и 10 со сдвигом +2σ.
    shifted = np.vstack([values, values + 2.0])
    combined = pd.DataFrame(shifted)

    sign_chart = SignChart(combined, N, target_value=mu0, a_value=12)
    sign_chart.calculate_limits()

    cusum_h, cusum_arl_ic, _ = bisect_cusum_h("SN", 370.0)
    cusum_chart = CusumSignChart(
        combined,
        N,
        target_value=mu0,
        k=CUSUM_K["SN"],
        h=cusum_h,
    )
    cusum_chart.calculate_limits()

    ic_signals = int(sum(1 for v in sign_chart.violations if v["subgroup"] <= 10))
    ooc_signals = len(sign_chart.violations) - ic_signals
    ic_cusum = int(sum(1 for v in cusum_chart.violations if v["subgroup"] <= 10))

    return {
        "mu0": mu0,
        "sign_chart": sign_chart,
        "cusum_chart": cusum_chart,
        "sign_a": 12,
        "cusum_k": CUSUM_K["SN"],
        "cusum_h": cusum_h,
        "cusum_arl_ic": cusum_arl_ic,
        "ic_signals": ic_signals,
        "ooc_signals": ooc_signals,
        "ic_cusum": ic_cusum,
    }


# --------------------------------------------------------------------------- #
#  Вывод и графики
# --------------------------------------------------------------------------- #


def print_table(frame: pd.DataFrame) -> None:
    """Напечатать замеры в виде выровненной таблицы."""
    header = (
        f"{'карта':<13}{'движок':<13}{'поиск':<14}"
        f"{'параметр':>11}{'ARL_IC':>10}{'оценок':>8}{'время, с':>10}"
    )
    print(header)
    print("-" * len(header))
    for row in frame.itertuples():
        print(
            f"{row.chart:<13}{row.engine:<13}{row.method:<14}"
            f"{row.parameter:>11.4g}{row.ARL_IC:>10.1f}"
            f"{row.evals:>8d}{row.seconds:>10.3f}"
        )


def plot_time(ablation: pd.DataFrame, monte_carlo: pd.DataFrame) -> Path:
    """Столбики времени: ступени поиска по картам (логарифмическая шкала)."""
    apply_minimal_latex_style()
    charts = ["CUSUM-SN", "CUSUM-SR", "EWMA-SN", "EWMA-SR"]
    methods = ["scan_full_rl", "scan_arl", "bisect"]
    colors = {methods[0]: PALETTE[6], methods[1]: ACCENT, methods[2]: PALETTE[2]}
    labels = {
        "scan_full_rl": "перебор, полный RL",
        "scan_arl": "перебор, только ARL",
        "bisect": "бисекция",
    }

    figure, axes = plt.subplots(1, 2, figsize=(9.2, 3.4))
    positions = np.arange(len(charts))
    width = 0.26

    for index, method in enumerate(methods):
        values = [
            ablation[(ablation.chart == chart) & (ablation.method == method)].seconds.iloc[0]
            for chart in charts
        ]
        axes[0].bar(
            positions + (index - 1) * width,
            values,
            width,
            label=labels[method],
            color=colors[method],
            edgecolor=INK,
            linewidth=0.5,
        )
    axes[0].set_xticks(positions, charts, fontsize=9)
    axes[0].set_yscale("log")
    axes[0].set_ylabel("время, с")

    mc_charts = ["CUSUM-SN", "CUSUM-SR", "EWMA-SN", "EWMA-SR"]
    mc_methods = [("scan_arl", "перебор"), ("bisect", "бисекция")]
    for index, (method, label) in enumerate(mc_methods):
        values = [
            monte_carlo[(monte_carlo.chart == chart) & (monte_carlo.method == method)].seconds.iloc[
                0
            ]
            for chart in mc_charts
        ]
        axes[1].bar(
            positions + (index - 0.5) * 0.34,
            values,
            0.34,
            label=label,
            color=(ACCENT if index else PALETTE[6]),
            edgecolor=INK,
            linewidth=0.5,
        )
    axes[1].set_xticks(positions, mc_charts, fontsize=9)
    axes[1].set_yscale("log")
    axes[1].set_ylabel("время, с")

    axes[0].legend(frameon=False, fontsize=8, loc="upper left")
    axes[1].legend(frameon=False, fontsize=8, loc="upper left")
    for axis in axes:
        despine(axis)

    RESULTS.mkdir(parents=True, exist_ok=True)
    path = RESULTS / "fig_time.png"
    figure.savefig(path, bbox_inches="tight", dpi=300)
    plt.close(figure)
    return path


def plot_complexity(complexity: pd.DataFrame) -> Path:
    """Оценки ``ARL`` на поиск в зависимости от размера сетки ``N``.

    По горизонтали — узлы сетки, которые просмотрел поиск (``N``); по
    вертикали — сколько оценок ``ARL`` ему понадобилось. Контурные
    маркеры — исходный перебор (лежит на диагонали ``y = N``), залитые —
    бисекция. Точки одного номинала соединены тонкой линией.
    """
    apply_minimal_latex_style()
    figure, axis = plt.subplots(figsize=(6.6, 4.0))

    styles = {
        "CUSUM-SR": (PALETTE[3], "o"),
        "EWMA-SN": (ACCENT, "s"),
    }
    for chart, (color, marker) in styles.items():
        subset = complexity[complexity.chart == chart].sort_values("linear_evals")
        # Пары «один номинал — два способа поиска».
        axis.vlines(
            subset.linear_evals,
            subset.bisect_evals,
            subset.linear_evals,
            color=ZONE_LINE,
            linewidth=0.6,
            linestyle=(0, (1.0, 1.6)),
            alpha=0.8,
            zorder=1,
        )
        # Перебор: контурные маркеры, ровно на диагонали y = N.
        axis.scatter(
            subset.linear_evals,
            subset.linear_evals,
            facecolor="none",
            edgecolor=color,
            marker=marker,
            s=22,
            linewidth=0.85,
            zorder=2,
            label=f"{chart}: перебор",
        )
        # Бисекция: залитые маркеры, ниже диагонали.
        axis.scatter(
            subset.linear_evals,
            subset.bisect_evals,
            color=color,
            marker=marker,
            s=20,
            linewidth=0.0,
            zorder=3,
            label=f"{chart}: бисекция",
        )

    # Направляющие: перебор растёт как N, бисекция — как log N.
    grid = np.geomspace(5, 4_000, 200)
    axis.plot(
        grid,
        grid,
        color=ALERT,
        linewidth=0.9,
        linestyle="--",
        zorder=0,
        label="перебор: $O(N)$",
    )
    axis.plot(
        grid,
        np.log2(grid) + 2.0,
        color=PALETTE[2],
        linewidth=0.9,
        linestyle=":",
        zorder=0,
        label="бисекция: $O(\\log N)$",
    )

    axis.set_xscale("log")
    axis.set_yscale("log")
    axis.set_xlabel(r"$N$")
    axis.set_ylabel(r"$\mathrm{ARL}$")
    axis.set_xlim(5, 4_000)
    axis.set_ylim(2, 4_000)
    handles, labels = axis.get_legend_handles_labels()
    order = [0, 2, 1, 3, 4, 5]  # карты, затем направляющие
    axis.legend(
        [handles[i] for i in order],
        [labels[i] for i in order],
        frameon=True,
        fontsize=8,
        loc="upper left",
        ncol=1,
        handletextpad=0.4,
        borderpad=0.5,
        labelspacing=0.35,
    )
    despine(axis)

    RESULTS.mkdir(parents=True, exist_ok=True)
    path = RESULTS / "fig_complexity.png"
    figure.savefig(path, bbox_inches="tight", dpi=300)
    plt.close(figure)
    return path


def plot_data(application: dict) -> Path:
    """Карты на модельных данных: 10 подгрупп IC, затем сдвиг +2σ."""
    apply_minimal_latex_style()
    figure, axes = plt.subplots(2, 1, figsize=(7.6, 5.4), sharex=True)

    sign_chart = application["sign_chart"]
    subgroups = sign_chart.subgroups
    axes[0].plot(
        subgroups["subgroup"], subgroups["sn"], "-o", color=ACCENT, linewidth=1.2, markersize=4
    )
    hline(axes[0], application["sign_a"], "limit", label=f"$+a = {application['sign_a']}$")
    hline(axes[0], -application["sign_a"], "limit", label=f"$-a = -{application['sign_a']}$")
    hline(axes[0], 0, "center", label="$\\mathrm{CL} = 0$")
    signals = subgroups[subgroups["subgroup"].isin([v["subgroup"] for v in sign_chart.violations])]
    axes[0].scatter(signals["subgroup"], signals["sn"], color=ALERT, s=48, zorder=4, label="сигнал")
    axes[0].set_ylabel("$\\mathrm{SN}_i$")

    cusum_chart = application["cusum_chart"]
    cusum = cusum_chart.subgroups
    axes[1].plot(
        cusum["subgroup"],
        cusum["sn_plus"],
        "-o",
        color=ACCENT,
        linewidth=1.2,
        markersize=4,
        label="$\\mathrm{SN}_t^{+}$",
    )
    axes[1].plot(
        cusum["subgroup"],
        cusum["sn_minus"],
        "-o",
        color=PALETTE[5],
        linewidth=1.2,
        markersize=4,
        label="$\\mathrm{SN}_t^{-}$",
    )
    hline(axes[1], application["cusum_h"], "limit", label=f"$\\pm h = {application['cusum_h']:g}$")
    hline(axes[1], -application["cusum_h"], "limit")
    hline(axes[1], 0, "center")
    axes[1].set_ylabel("кумулятивные суммы")
    axes[1].set_xlabel("номер подгруппы")

    for axis in axes:
        axis.axvline(10.5, color=PALETTE[6], linestyle=":", linewidth=1.0)
        axis.legend(frameon=False, fontsize=8, loc="upper left", ncol=3)
        despine(axis)

    axes[0].text(
        10.8, axes[0].get_ylim()[1] * 0.92, "сдвиг $+2\\sigma$", fontsize=8, color=PALETTE[6]
    )

    RESULTS.mkdir(parents=True, exist_ok=True)
    path = RESULTS / "fig_data.png"
    figure.savefig(path, bbox_inches="tight", dpi=300)
    plt.close(figure)
    return path


# --------------------------------------------------------------------------- #
#  Точка входа
# --------------------------------------------------------------------------- #


def main() -> int:
    """Запустить все замеры и сохранить артефакты."""
    RESULTS.mkdir(parents=True, exist_ok=True)

    print("Стоимость поиска параметров карт")
    print(f"n = {N}, ARL_0 = {TARGET_ARL:g}, k: {CUSUM_K}, lambda = {EWMA_LAM}, n_rep = {N_REP}")
    print()

    clear_run_length_cache()
    ablation = run_ablation()
    print("Абляция (марковская цепь): полный RL -> только ARL -> бисекция")
    print_table(ablation)
    print()

    clear_run_length_cache()
    monte_carlo = run_monte_carlo()
    print("Монте-Карло: перебор против бисекции")
    print_table(monte_carlo)
    print()

    cache = run_cache_batch()
    print("Пакет из шести задач: кэш против сброса")
    for row in cache.itertuples():
        print(
            f"  {row.chart}: общий кэш {row.seconds_shared:.3f} с, "
            f"сброс {row.seconds_cleared:.3f} с, "
            f"ускорение {row.speedup:.2f}x "
            f"(hits={row.hits}, misses={row.misses})"
        )
    print()

    clear_run_length_cache()
    accuracy = run_curve_engine(monte_carlo)
    print("Проход по сетке против прямой оценки ARL")
    for row in accuracy.dropna(subset=["direct"]).itertuples():
        print(
            f"  {row.chart:<9} параметр {row.parameter:<6g}: "
            f"кривая {row.curve:9.1f}, прямая {row.direct:9.1f}, "
            f"расхождение {100 * row.relative:+6.2f}% "
            f"(SE {row.standard_error:.1f})"
        )
    for row in accuracy.dropna(subset=["curve_seconds"]).itertuples():
        print(
            f"  {row.chart:<9} проход по {row.curve_nodes} узлам "
            f"{row.curve_seconds:5.2f} с против перебора "
            f"{row.scan_seconds:5.2f} с (ускорение "
            f"{row.scan_seconds / row.curve_seconds:4.1f}x)"
        )
    print()

    clear_run_length_cache()
    complexity = run_complexity()
    print("Сложность: оценки ARL у перебора и у бисекции")
    for row in complexity.itertuples():
        print(
            f"  {row.chart:<9} ARL_0={row.target:>7.0f}: "
            f"перебор {row.linear_evals:>5} оценок {row.seconds_linear:>7.3f} с, "
            f"бисекция {row.bisect_evals:>4} оценок {row.seconds_bisect:>7.3f} с"
        )
    print()

    application = run_data_application()
    print(f"Применение к data/data.csv (n = 14, mu0 = {application['mu0']:.3f})")
    print(
        f"  карта Шухарта SN, a = {application['sign_a']}: "
        f"сигналов на IC {application['ic_signals']}, "
        f"после сдвига {application['ooc_signals']}"
    )
    print(
        f"  CUSUM-SN, k = {application['cusum_k']:g}, "
        f"h = {application['cusum_h']:g} (ARL_IC = "
        f"{application['cusum_arl_ic']:.1f}): "
        f"сигналов на IC {application['ic_cusum']}"
    )
    print()

    summary = pd.concat([ablation, monte_carlo], ignore_index=True)
    summary.to_csv(RESULTS / "summary.csv", index=False)
    complexity.to_csv(RESULTS / "complexity.csv", index=False)
    cache.to_csv(RESULTS / "cache_batch.csv", index=False)
    accuracy.to_csv(RESULTS / "accuracy.csv", index=False)

    print(f"График времени:    {plot_time(ablation, monte_carlo).relative_to(ROOT)}")
    print(f"График сложности:  {plot_complexity(complexity).relative_to(ROOT)}")
    print(f"График данных:     {plot_data(application).relative_to(ROOT)}")
    print(f"Таблицы:           {(RESULTS / 'summary.csv').relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
