#!/usr/bin/env python3
"""Графики для PPTX-версии доклада об оптимизации поиска параметров.

Все подписи — Arial-совместимым шрифтом (Nimbus Sans), чтобы не спорить
с текстом слайдов. Числа берутся из данных книги и прогонов, не из воздуха.

Запуск из корня репозитория:

    .venv/bin/python docs/reports/presentation/make_charts.py
"""

from __future__ import annotations

import importlib.util
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter

from spc_core.run_length_design import estimate_cusum_arl, sign_step_distribution_shift
from spc_core.style import ACCENT, ALERT, INK, apply_minimal_latex_style

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent / "assets_pptx"
OUT.mkdir(parents=True, exist_ok=True)

GREEN = "#3C6E47"
GRAY = "#808080"
GRID = "#D9D9D9"
LIGHT_BLUE = "#EAF2F7"
LIGHT_RED = "#FBEDED"
LIGHT_GRAY = "#F4F4F4"

FONT = ["Nimbus Sans"]


def _style() -> None:
    """Минималистичный стиль, но без LaTeX: всё на Arial-совместимом шрифте."""
    apply_minimal_latex_style(usetex=False, font_serif=FONT)
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": FONT,
            "mathtext.fontset": "dejavusans",
            "axes.unicode_minus": False,
            "axes.titlesize": 12,
            "axes.labelsize": 11,
            "xtick.labelsize": 10,
            "ytick.labelsize": 10,
            "legend.fontsize": 9,
            "legend.frameon": False,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.facecolor": "white",
        }
    )


def _save(figure: plt.Figure, name: str) -> Path:
    path = OUT / name
    figure.savefig(path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(figure)
    print(f"  {path.name}")
    return path


def _limits(values: np.ndarray) -> tuple[float, float, float]:
    """CL, LCL, UCL для X̄-карты (A2 = 0.577, n = 5)."""
    centre = float(values.mean())
    sigma = 0.577 * float(values.std(ddof=1))
    return centre, centre - sigma, centre + sigma


# --------------------------------------------------------------------------- #
#  Пример 1: диаметр вала, X̄- и R-карты
# --------------------------------------------------------------------------- #
XRBAR_DATA = np.array(
    [
        [2, 3, 2, 5, 3],
        [3, 2, 2, 1, 4],
        [3, 5, 2, 2, 3],
        [4, 2, 1, 3, 5],
        [2, 5, 3, 6, 2],
        [4, 5, 5, 3, 2],
        [2, 3, 3, 5, 4],
        [5, 4, 2, 2, 1],
        [3, 3, 6, 2, 1],
        [2, 4, 4, 3, 5],
        [4, 2, 5, 3, 3],
    ],
    dtype=float,
)


def chart_xbar() -> Path:
    _style()
    means = XRBAR_DATA.mean(axis=1)
    ranges = XRBAR_DATA.max(axis=1) - XRBAR_DATA.min(axis=1)
    cl = means.mean()
    rbar = ranges.mean()
    ucl = cl + 0.577 * rbar
    lcl = cl - 0.577 * rbar
    t = np.arange(1, len(means) + 1)

    figure, axis = plt.subplots(figsize=(6.2, 3.5))
    axis.plot(t, means, "-o", color=ACCENT, linewidth=1.4, markersize=5)
    axis.axhline(cl, color=GRAY, linewidth=1.0)
    axis.axhline(ucl, color=ALERT, linewidth=1.0, linestyle="--")
    axis.axhline(lcl, color=ALERT, linewidth=1.0, linestyle="--")
    axis.set_xlim(0.5, len(means) + 0.5)
    axis.set_ylim(1.0, 5.4)
    axis.set_xticks(t)
    axis.set_xlabel("номер подгруппы")
    axis.set_ylabel("среднее подгруппы")
    axis.set_title(r"$\bar{X}$-карта, n = 5")
    axis.grid(axis="y", color=GRID, linewidth=0.6, alpha=0.7)
    axis.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:g}".replace(".", ",")))
    return _save(figure, "xbar.png")


def chart_r() -> Path:
    _style()
    ranges = XRBAR_DATA.max(axis=1) - XRBAR_DATA.min(axis=1)
    cl = float(ranges.mean())
    ucl = 2.114 * cl
    lcl = 0.0
    t = np.arange(1, len(ranges) + 1)

    figure, axis = plt.subplots(figsize=(6.2, 3.5))
    axis.plot(t, ranges, "-o", color=ACCENT, linewidth=1.4, markersize=5)
    axis.axhline(cl, color=GRAY, linewidth=1.0)
    axis.axhline(ucl, color=ALERT, linewidth=1.0, linestyle="--")
    axis.axhline(lcl, color=ALERT, linewidth=1.0, linestyle="--")
    axis.set_xlim(0.5, len(ranges) + 0.5)
    axis.set_ylim(-0.2, 7.8)
    axis.set_xticks(t)
    axis.set_xlabel("номер подгруппы")
    axis.set_ylabel("размах подгруппы")
    axis.set_title("R-карта, n = 5")
    axis.grid(axis="y", color=GRID, linewidth=0.6, alpha=0.7)
    axis.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:g}".replace(".", ",")))
    return _save(figure, "r.png")


# --------------------------------------------------------------------------- #
#  Пример 2: доля несоответствующих единиц
# --------------------------------------------------------------------------- #
P_VALUES = np.array([0.04, 0.06, 0.02, 0.00, 0.02, 0.00, 0.06, 0.08, 0.02, 0.06])


def chart_p() -> Path:
    _style()
    n = 50
    pbar = 0.036
    ucl = pbar + 3.0 * math.sqrt(pbar * (1 - pbar) / n)
    lcl = 0.0
    t = np.arange(1, len(P_VALUES) + 1)

    figure, axis = plt.subplots(figsize=(7.2, 3.7))
    axis.plot(t, P_VALUES, "-o", color=ACCENT, linewidth=1.4, markersize=5)
    axis.axhline(pbar, color=GRAY, linewidth=1.0)
    axis.axhline(ucl, color=ALERT, linewidth=1.0, linestyle="--")
    axis.axhline(lcl, color=ALERT, linewidth=1.0, linestyle="--")
    axis.set_xlim(0.5, len(P_VALUES) + 0.5)
    axis.set_ylim(-0.01, 0.135)
    axis.set_xticks(t)
    axis.set_xlabel("номер выборки")
    axis.set_ylabel("доля несоответствий")
    axis.set_title(r"$p$-карта, n = 50")
    axis.grid(axis="y", color=GRID, linewidth=0.6, alpha=0.7)
    axis.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:g}".replace(".", ",")))
    return _save(figure, "p.png")


# --------------------------------------------------------------------------- #
#  Кривая ARL(h) и целевой номинал
# --------------------------------------------------------------------------- #
def chart_arl_h() -> Path:
    _style()
    values, probabilities = sign_step_distribution_shift(10, 0.0)
    h_grid = np.arange(2.0, 46.0, 1.0)
    arl = [
        estimate_cusum_arl(values, probabilities, k=0.5, h=float(h), engine="markov").arl
        for h in h_grid
    ]
    arl = np.asarray(arl)

    target = 500.0
    index = int(np.argmin(np.abs(arl - target)))
    h_star = float(h_grid[index])

    figure, axis = plt.subplots(figsize=(6.4, 4.0))
    axis.semilogy(h_grid, arl, "-", color=ACCENT, linewidth=1.6)
    axis.axhline(target, color=ALERT, linewidth=1.2, linestyle="--", label="номинал 500")
    axis.axvline(
        h_star,
        color=GREEN,
        linewidth=1.2,
        linestyle=":",
        label=f"h* ≈ {h_star:.1f}".replace(".", ","),
    )
    axis.scatter([h_star], [arl[index]], color=GREEN, s=45, zorder=4)
    axis.set_xlabel("порог h")
    axis.set_ylabel("ARL в норме (log)")
    axis.set_title("CUSUM-SN: ARL(h) при k = 0,5")
    axis.set_xlim(0, 46)
    axis.grid(which="major", color=GRID, linewidth=0.6, alpha=0.7)
    axis.legend(loc="lower right")
    return _save(figure, "arl_h.png")


# --------------------------------------------------------------------------- #
#  Схема карты: зоны и сигнал
# --------------------------------------------------------------------------- #
def chart_anatomy() -> Path:
    _style()
    rng = np.random.default_rng(7)
    t = np.arange(1, 25)
    values = np.array(
        [
            -0.4,
            0.6,
            -0.2,
            1.1,
            0.3,
            -0.8,
            0.4,
            0.9,
            -1.2,
            0.1,
            0.7,
            -0.3,
            1.4,
            0.2,
            -0.6,
            0.8,
            3.4,
            0.5,
            -0.9,
            0.3,
            1.0,
            -0.4,
            0.6,
            0.1,
        ]
    )

    figure, axis = plt.subplots(figsize=(7.6, 4.2))
    axis.axhspan(-1, 1, color=LIGHT_GRAY, zorder=0)
    axis.axhspan(1, 2, color=LIGHT_BLUE, zorder=0)
    axis.axhspan(-2, -1, color=LIGHT_BLUE, zorder=0)
    axis.axhspan(2, 3, color=LIGHT_RED, zorder=0)
    axis.axhspan(-3, -2, color=LIGHT_RED, zorder=0)

    axis.plot(t, values, "-o", color=ACCENT, linewidth=1.3, markersize=4, zorder=3)
    axis.scatter([17], [3.4], color=ALERT, s=70, zorder=5)
    axis.axhline(0, color=GRAY, linewidth=1.0)
    axis.axhline(3, color=ALERT, linewidth=1.0, linestyle="--")
    axis.axhline(-3, color=ALERT, linewidth=1.0, linestyle="--")

    axis.set_xlim(0.5, 24.5)
    axis.set_ylim(-3.8, 4.1)
    axis.set_yticks([-3, -2, -1, 0, 1, 2, 3])
    axis.set_xlabel("время / номер подгруппы")
    axis.set_ylabel("статистика карты")
    axis.set_title("Точка за границей — сигнал")
    axis.grid(axis="y", color=GRID, linewidth=0.5, alpha=0.5)

    for y, label in [(0, "CL"), (3, "UCL"), (-3, "LCL")]:
        axis.text(24.7, y, label, va="center", ha="left", fontsize=9, color=INK)
    for y, label in [(0.5, "C"), (1.5, "B"), (2.5, "A")]:
        axis.text(0.8, y, label, va="center", ha="left", fontsize=9, color=GRAY)
    axis.annotate(
        "сигнал",
        xy=(17, 3.4),
        xytext=(18.2, 3.9),
        fontsize=9,
        color=ALERT,
        arrowprops={"arrowstyle": "->", "color": ALERT, "linewidth": 1.0},
    )
    axis.text(
        0.02,
        0.03,
        "зоны A / B / C — 3σ / 2σ / 1σ",
        transform=axis.transAxes,
        fontsize=8,
        color=GRAY,
    )
    return _save(figure, "anatomy.png")


# --------------------------------------------------------------------------- #
#  Хвосты: нормальное против скошенного
# --------------------------------------------------------------------------- #
def chart_tails() -> Path:
    _style()
    from scipy.stats import gamma as gamma_dist
    from scipy.stats import norm

    z = np.linspace(-4.0, 6.0, 1600)
    normal = norm.pdf(z)

    shape = 2.0
    mean = shape
    sd = math.sqrt(shape)
    gamma_pdf = gamma_dist.pdf(mean + sd * z, a=shape, scale=1.0) * sd

    normal_tail = 2 * norm.sf(3.0)
    gamma_tail = gamma_dist.cdf(mean - 3 * sd, a=shape, scale=1.0) + gamma_dist.sf(
        mean + 3 * sd, a=shape, scale=1.0
    )

    figure, axis = plt.subplots(figsize=(6.4, 3.8))
    axis.plot(z, normal, color=ACCENT, linewidth=1.8, label="нормальное")
    axis.plot(z, gamma_pdf, color=ALERT, linewidth=1.8, label="скошенное, Γ(2)")
    axis.fill_between(z, 0, normal, where=np.abs(z) > 3, color=ACCENT, alpha=0.25)
    axis.fill_between(z, 0, gamma_pdf, where=np.abs(z) > 3, color=ALERT, alpha=0.25)
    axis.axvline(-3, color=GRAY, linewidth=0.8, linestyle=":")
    axis.axvline(3, color=GRAY, linewidth=0.8, linestyle=":")
    axis.set_xlim(-4, 6)
    axis.set_ylim(0, 0.62)
    axis.set_yticks([])
    axis.set_xlabel("стандартизованное значение")
    axis.set_title("Границы ±3σ и реальные хвосты")
    axis.legend(loc="upper right")
    axis.text(3.15, 0.17, f"{normal_tail * 100:.2f}%".replace(".", ","), fontsize=9, color=ACCENT)
    axis.text(3.15, 0.11, f"{gamma_tail * 100:.1f}%".replace(".", ","), fontsize=9, color=ALERT)
    return _save(figure, "tails.png")


# --------------------------------------------------------------------------- #
#  Время поиска: марковская цепь и Монте-Карло
# --------------------------------------------------------------------------- #
def chart_time() -> Path:
    _style()
    frame = pd.read_csv(ROOT / "results" / "experiments" / "optimization" / "summary.csv")
    charts = ["CUSUM-SN", "CUSUM-SR", "EWMA-SN", "EWMA-SR"]
    methods = ["scan_full_rl", "scan_arl", "bisect"]
    labels = {
        "scan_full_rl": "перебор, полный RL",
        "scan_arl": "перебор, только ARL",
        "bisect": "бисекция",
    }
    colors = {"scan_full_rl": GRAY, "scan_arl": ACCENT, "bisect": GREEN}

    figure, axes = plt.subplots(1, 2, figsize=(10.0, 3.8))
    positions = np.arange(len(charts))
    width = 0.26
    for offset, method in zip((-width, 0.0, width), methods):
        values = [
            frame[
                (frame.chart == chart) & (frame.engine == "markov") & (frame.method == method)
            ].seconds.iloc[0]
            for chart in charts
        ]
        axes[0].bar(
            positions + offset,
            values,
            width,
            color=colors[method],
            label=labels[method],
            edgecolor="white",
            linewidth=0.4,
        )
    axes[0].set_yscale("log")
    axes[0].set_xticks(positions)
    axes[0].set_xticklabels(charts, fontsize=9)
    axes[0].set_ylabel("время, с")
    axes[0].set_title("Марковская цепь, логарифмическая шкала")
    axes[0].legend(fontsize=7.5, loc="upper left")
    axes[0].grid(axis="y", which="major", color=GRID, linewidth=0.5, alpha=0.6)

    mc_methods = ["scan_arl", "bisect"]
    for offset, method in zip((-0.18, 0.18), mc_methods):
        values = [
            frame[
                (frame.chart == chart) & (frame.engine == "monte_carlo") & (frame.method == method)
            ].seconds.iloc[0]
            for chart in charts
        ]
        axes[1].bar(
            positions + offset,
            values,
            0.34,
            color=colors[method],
            label=labels[method],
            edgecolor="white",
            linewidth=0.4,
        )
    axes[1].set_yscale("linear")
    axes[1].set_ylim(0, 3.3)
    axes[1].set_xticks(positions)
    axes[1].set_xticklabels(charts, fontsize=9)
    axes[1].set_title("Монте-Карло, линейная шкала")
    axes[1].legend(fontsize=7.5, loc="upper left")
    axes[1].grid(axis="y", which="major", color=GRID, linewidth=0.5, alpha=0.6)

    figure.tight_layout()
    return _save(figure, "time.png")


# --------------------------------------------------------------------------- #
#  Проверка на модельных данных: Шухарт-SN и CUSUM-SN
# --------------------------------------------------------------------------- #
def _load_search_cost():
    path = ROOT / "experiments" / "optimization" / "01_search_cost.py"
    spec = importlib.util.spec_from_file_location("search_cost", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def chart_data() -> Path:
    module = _load_search_cost()
    application = module.run_data_application()
    _style()  # BaseControlChart сбрасывает rcParams на LaTeX при создании

    frame = pd.read_csv(module.DATA)
    values = frame.to_numpy(dtype=float)
    data = pd.DataFrame(values)
    mu0 = application["mu0"]

    sign_chart = module.SignChart(data, module.N, target_value=mu0, a_value=application["sign_a"])
    sign_chart.calculate_limits()
    cusum_chart = module.CusumSignChart(
        data,
        module.N,
        target_value=mu0,
        k=application["cusum_k"],
        h=application["cusum_h"],
    )
    cusum_chart.calculate_limits()

    figure, axes = plt.subplots(2, 1, figsize=(7.6, 4.8), sharex=True)

    sign = sign_chart.subgroups
    axes[0].plot(sign["subgroup"], sign["sn"], "-o", color=ACCENT, linewidth=1.2, markersize=4)
    axes[0].axhline(
        application["sign_a"],
        color=ALERT,
        linewidth=1.0,
        linestyle="--",
        label=f"+a = {application['sign_a']}",
    )
    axes[0].axhline(-application["sign_a"], color=ALERT, linewidth=1.0, linestyle="--")
    axes[0].axhline(0, color=GRAY, linewidth=1.0, label="CL = 0")
    axes[0].set_ylabel("SN")
    axes[0].legend(loc="upper left", ncol=2, fontsize=8)

    cusum = cusum_chart.subgroups
    axes[1].plot(
        cusum["subgroup"],
        cusum["sn_plus"],
        "-o",
        color=ACCENT,
        linewidth=1.2,
        markersize=4,
        label=r"$S^{+}$",
    )
    axes[1].plot(
        cusum["subgroup"],
        cusum["sn_minus"],
        "-o",
        color=GRAY,
        linewidth=1.2,
        markersize=4,
        label=r"$S^{-}$",
    )
    axes[1].axhline(
        application["cusum_h"],
        color=ALERT,
        linewidth=1.0,
        linestyle="--",
        label=f"±h = {application['cusum_h']:g}",
    )
    axes[1].axhline(-application["cusum_h"], color=ALERT, linewidth=1.0, linestyle="--")
    axes[1].axhline(0, color=GRAY, linewidth=1.0)
    axes[1].set_ylabel("кумулятивные суммы")
    axes[1].set_xlabel("номер подгруппы")
    axes[1].legend(loc="upper left", ncol=3, fontsize=8)

    count = len(sign)
    for axis in axes:
        axis.set_xlim(0.5, count + 0.5)
        axis.set_xticks(range(1, count + 1))
        axis.grid(axis="y", color=GRID, linewidth=0.5, alpha=0.6)
    figure.tight_layout()
    return _save(figure, "data.png")


def main() -> int:
    print("Графики для PPTX:")
    chart_xbar()
    chart_r()
    chart_p()
    chart_arl_h()
    chart_anatomy()
    chart_tails()
    chart_time()
    chart_data()
    print(f"Готово: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
