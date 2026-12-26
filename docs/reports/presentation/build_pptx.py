#!/usr/bin/env python3
"""Собрать PPTX-версию доклада об оптимизации поиска параметров.

Слайды — 16:9, весь текст на Arial, числа — из прогонов и книги.
Запуск из корня репозитория:

    .venv/bin/python docs/reports/presentation/make_charts.py
    .venv/bin/python docs/reports/presentation/build_pptx.py
"""

from __future__ import annotations

import re
import struct
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets_pptx"
LEGACY = HERE / "assets"
OUT = HERE / "optimization_mc.pptx"
LOGO_DIR = HERE / "assets_logos"

# Атрибуция: заполняется, когда пришлют файлы и точные строки.
EMAIL = "nebolsinvasili@gmail.com"
REPO_URL = "github.com/nebolsinvasili/nonparametric-charts"
SUPERVISOR = ""

# --------------------------------------------------------------------------- #
#  Палитра и типографика
# --------------------------------------------------------------------------- #
ACCENT = RGBColor(0x2E, 0x86, 0xAB)
ALERT = RGBColor(0xB2, 0x22, 0x22)
GREEN = RGBColor(0x3C, 0x6E, 0x47)
GRAY = RGBColor(0x80, 0x80, 0x80)
INK = RGBColor(0x1A, 0x1A, 0x1A)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LINE = RGBColor(0xE2, 0xE2, 0xE2)
LIGHT = RGBColor(0xF2, 0xF6, 0xF8)
LIGHT_RED = RGBColor(0xFB, 0xED, 0xED)
LIGHT_GREEN = RGBColor(0xEE, 0xF4, 0xEF)
STRIPE = RGBColor(0xF7, 0xF9, 0xFA)

FONT = "Arial"
SW, SH = 13.333, 7.5
M = 0.55
CW = SW - 2 * M


# --------------------------------------------------------------------------- #
#  Числа из макросов
# --------------------------------------------------------------------------- #
def load_macros() -> dict[str, float]:
    """Прочитать ``\\def\\Name{...}`` из optimization_mc_macros.tex."""
    text = (HERE / "optimization_mc_macros.tex").read_text(encoding="utf-8")
    values: dict[str, float] = {}
    for match in re.finditer(r"\\def\\([A-Za-z]+)\{([^}]*)\}", text):
        raw = match.group(2).replace("{,}", ",").replace(",", ".")
        try:
            values[match.group(1)] = float(raw)
        except ValueError:
            continue
    return values


MACROS = load_macros()


def num(value: float, digits: int = 1) -> str:
    """Число с русской запятой."""
    return f"{value:.{digits}f}".replace(".", ",")


# --------------------------------------------------------------------------- #
#  Базовые помощники
# --------------------------------------------------------------------------- #
def _set_run(
    run, size: float, bold: bool = False, color: RGBColor = INK, italic: bool = False
) -> None:
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.name = FONT
    run.font.color.rgb = color
    rpr = run._r.get_or_add_rPr()
    for tag in ("a:latin", "a:ea", "a:cs"):
        element = rpr.find(qn(tag))
        if element is None:
            element = OxmlElement(tag)
            rpr.append(element)
        element.set("typeface", FONT)


def add_text(
    slide,
    x,
    y,
    w,
    h,
    text,
    size=14,
    bold=False,
    color=INK,
    align=PP_ALIGN.LEFT,
    anchor=MSO_ANCHOR.TOP,
    italic=False,
    line_spacing=1.0,
    space_after=0,
):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    frame.auto_size = MSO_AUTO_SIZE.NONE
    frame.vertical_anchor = anchor
    frame.margin_left = 0
    frame.margin_right = 0
    frame.margin_top = 0
    frame.margin_bottom = 0
    paragraph = frame.paragraphs[0]
    paragraph.alignment = align
    paragraph.line_spacing = line_spacing
    paragraph.space_after = Pt(space_after)
    run = paragraph.add_run()
    run.text = text
    _set_run(run, size, bold, color, italic)
    return box


def add_formula(slide, x, y, w, h, text, size=12, bold=False, color=INK, line_spacing=1.15):
    """Текст с разметкой ``_{...}`` / ``^{...}`` — настоящие индексы PPTX."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    frame.auto_size = MSO_AUTO_SIZE.NONE
    frame.vertical_anchor = MSO_ANCHOR.TOP
    frame.margin_left = 0
    frame.margin_right = 0
    frame.margin_top = 0
    frame.margin_bottom = 0
    paragraph = frame.paragraphs[0]
    paragraph.alignment = PP_ALIGN.LEFT
    paragraph.line_spacing = line_spacing
    for part in re.split(r"(_\{[^}]*\}|\^\{[^}]*\})", text):
        if not part:
            continue
        run = paragraph.add_run()
        baseline = None
        if part.startswith("_{"):
            run.text = part[2:-1]
            baseline = -25000
        elif part.startswith("^{"):
            run.text = part[2:-1]
            baseline = 30000
        else:
            run.text = part
        _set_run(run, size, bold, color)
        if baseline is not None:
            run._r.get_or_add_rPr().set("baseline", str(baseline))
    return box


def add_paragraphs(
    slide,
    x,
    y,
    w,
    h,
    items,
    size=14,
    color=INK,
    line_spacing=1.08,
    space_after=7,
    bullet=False,
    bullet_color=ACCENT,
    bold_lead=False,
):
    """Абзацы; ``items`` — список строк или пар (текст, выделение)."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    frame.auto_size = MSO_AUTO_SIZE.NONE
    frame.vertical_anchor = MSO_ANCHOR.TOP
    frame.margin_left = 0
    frame.margin_right = 0
    frame.margin_top = 0
    frame.margin_bottom = 0
    first = True
    for item in items:
        text, emphasize = item if isinstance(item, tuple) else (item, False)
        paragraph = frame.paragraphs[0] if first else frame.add_paragraph()
        first = False
        paragraph.alignment = PP_ALIGN.LEFT
        paragraph.line_spacing = line_spacing
        paragraph.space_after = Pt(space_after)
        if bullet:
            marker = paragraph.add_run()
            marker.text = "•  "
            _set_run(marker, size, True, bullet_color)
        run = paragraph.add_run()
        run.text = text
        _set_run(run, size, bold_lead and emphasize, INK if not emphasize else ACCENT)
    return box


def add_title(slide, kicker: str, title: str) -> None:
    add_text(slide, M, 0.30, CW, 0.24, kicker.upper(), 9.5, True, ACCENT)
    add_text(slide, M, 0.56, CW, 0.62, title, 26, True, INK)
    rule = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(M), Inches(1.20), Inches(CW), Inches(0.010)
    )
    rule.fill.solid()
    rule.fill.fore_color.rgb = LINE
    rule.line.fill.background()
    rule.shadow.inherit = False
    accent = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(M), Inches(1.185), Inches(1.15), Inches(0.032)
    )
    accent.fill.solid()
    accent.fill.fore_color.rgb = ACCENT
    accent.line.fill.background()
    accent.shadow.inherit = False


def add_footer(slide, page: int, note: str = "SPC · оптимизация поиска параметров") -> None:
    rule = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(M), Inches(7.08), Inches(CW), Inches(0.008)
    )
    rule.fill.solid()
    rule.fill.fore_color.rgb = LINE
    rule.line.fill.background()
    rule.shadow.inherit = False
    add_text(slide, M, 7.15, 9.5, 0.2, note, 8, False, GRAY)
    add_text(slide, 11.6, 7.15, 1.18, 0.2, str(page), 8, False, GRAY, PP_ALIGN.RIGHT)


def image_size(path: Path) -> tuple[int, int]:
    try:
        from PIL import Image

        with Image.open(path) as image:
            return image.size
    except Exception:
        with path.open("rb") as handle:
            header = handle.read(33)
        return struct.unpack(">II", header[16:24])


def add_picture(slide, path: Path, x, y, w, h, border=False):
    iw, ih = image_size(path)
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    left, top = x + (w - pw) / 2, y + (h - ph) / 2
    picture = slide.shapes.add_picture(str(path), Inches(left), Inches(top), Inches(pw), Inches(ph))
    if border:
        picture.line.color.rgb = LINE
        picture.line.width = Pt(0.75)
    return picture


def add_logo(slide, stem: str, x, y, w, h) -> bool:
    """Вставить логотип ``assets_logos/<stem>.png|jpg``, если он есть."""
    for extension in (".png", ".jpg", ".jpeg"):
        path = LOGO_DIR / f"{stem}{extension}"
        if path.exists():
            add_picture(slide, path, x, y, w, h)
            return True
    return False


def add_table(
    slide,
    x,
    y,
    rows,
    col_widths,
    row_height=0.3,
    font_size=10.5,
    aligns=None,
    highlight_cols=(),
    header=True,
):
    n_rows, n_cols = len(rows), len(rows[0])
    shape = slide.shapes.add_table(
        n_rows,
        n_cols,
        Inches(x),
        Inches(y),
        Inches(sum(col_widths)),
        Inches(row_height * n_rows),
    )
    table = shape.table
    table.first_row = header
    table.horz_banding = False
    for index, width in enumerate(col_widths):
        table.columns[index].width = Inches(width)
    for index in range(n_rows):
        table.rows[index].height = Inches(row_height)
    aligns = aligns or [PP_ALIGN.CENTER] * n_cols
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            cell = table.cell(r, c)
            cell.margin_left = Inches(0.07)
            cell.margin_right = Inches(0.07)
            cell.margin_top = Inches(0.01)
            cell.margin_bottom = Inches(0.01)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            if header and r == 0:
                cell.fill.fore_color.rgb = ACCENT
            elif c in highlight_cols:
                cell.fill.fore_color.rgb = LIGHT
            else:
                cell.fill.fore_color.rgb = WHITE if r % 2 else STRIPE
            frame = cell.text_frame
            frame.word_wrap = True
            paragraph = frame.paragraphs[0]
            paragraph.alignment = aligns[c]
            run = paragraph.add_run()
            run.text = str(value)
            _set_run(run, font_size, header and r == 0, WHITE if header and r == 0 else INK)
    return shape


def add_kpi(slide, x, y, w, h, value, label, color=ACCENT, fill=LIGHT, value_size=28):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    shape.adjustments[0] = 0.08
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.fill.background()
    shape.shadow.inherit = False
    frame = shape.text_frame
    frame.word_wrap = True
    frame.auto_size = MSO_AUTO_SIZE.NONE
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    frame.margin_left = Inches(0.06)
    frame.margin_right = Inches(0.06)
    frame.margin_top = Inches(0.02)
    frame.margin_bottom = Inches(0.02)
    first = frame.paragraphs[0]
    first.alignment = PP_ALIGN.CENTER
    first.line_spacing = 0.95
    run = first.add_run()
    run.text = value
    _set_run(run, value_size, True, color)
    second = frame.add_paragraph()
    second.alignment = PP_ALIGN.CENTER
    second.line_spacing = 0.95
    run = second.add_run()
    run.text = label
    _set_run(run, 9.5, False, GRAY)


def add_band(slide, y, text, color=ACCENT, size=13, bold=True, x=M, w=CW):
    bar = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(0.055), Inches(0.46)
    )
    bar.fill.solid()
    bar.fill.fore_color.rgb = color
    bar.line.fill.background()
    bar.shadow.inherit = False
    add_text(
        slide, x + 0.16, y + 0.01, w - 0.16, 0.44, text, size, bold, INK, anchor=MSO_ANCHOR.MIDDLE
    )


def new_slide(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def strip_theme_style(prs) -> None:
    """Убрать ссылку на тему у фигур — иначе LibreOffice рисует тени."""
    for slide in prs.slides:
        for shape in slide.shapes:
            element = shape._element
            style = element.find(qn("p:style"))
            if style is not None:
                element.remove(style)


# --------------------------------------------------------------------------- #
#  Слайды
# --------------------------------------------------------------------------- #
def slide_title(prs):
    slide = new_slide(prs)
    bar = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(M), Inches(1.15), Inches(0.09), Inches(2.0)
    )
    bar.fill.solid()
    bar.fill.fore_color.rgb = ACCENT
    bar.line.fill.background()
    bar.shadow.inherit = False

    add_text(
        slide,
        M + 0.3,
        0.52,
        8.4,
        0.3,
        "АКТУАЛЬНЫЕ ПРОБЛЕМЫ ПРИКЛАДНОЙ МАТЕМАТИКИ, ИНФОРМАТИКИ И МЕХАНИКИ",
        9,
        True,
        ACCENT,
    )
    add_logo(slide, "conference", 8.6, 0.35, 1.7, 0.8)
    add_logo(slide, "vsu", 10.55, 0.35, 1.3, 0.8)

    add_text(
        slide,
        M + 0.3,
        1.12,
        11.0,
        2.1,
        "Об оптимизации алгоритма\nпоиска параметров\nнепараметрических карт",
        34,
        True,
        INK,
        line_spacing=1.04,
    )
    add_text(
        slide,
        M + 0.3,
        3.38,
        10.5,
        0.4,
        "бисекция, мемоизация и векторизованный проход",
        17,
        False,
        GRAY,
    )
    add_text(
        slide,
        M + 0.3,
        4.08,
        8.8,
        0.35,
        "Небольсин Василий Дмитриевич",
        15,
        True,
        INK,
    )
    add_text(
        slide,
        M + 0.3,
        4.45,
        8.8,
        0.3,
        "аспирант, ассистент кафедры информационной безопасности, ВГУИТ",
        11.5,
        False,
        GRAY,
    )
    if SUPERVISOR:
        add_text(
            slide,
            M + 0.3,
            4.82,
            8.8,
            0.3,
            f"Научный руководитель: {SUPERVISOR}",
            10.5,
            False,
            GRAY,
        )
    add_logo(slide, "vguet", 10.6, 3.95, 2.35, 1.55)
    add_footer(slide, 1)


def slide_data(prs):
    slide = new_slide(prs)
    add_title(slide, "Пример 1 · количественный признак", "Данные: 11 подгрупп по 5 измерений")

    means = [sum(row) / 5 for row in XRBAR]
    ranges = [max(row) - min(row) for row in XRBAR]
    rows = [["t", "x1", "x2", "x3", "x4", "x5", "ср.", "R"]]
    for index, (row, mean, rng) in enumerate(zip(XRBAR, means, ranges), start=1):
        rows.append([str(index)] + [str(v) for v in row] + [num(mean, 1), str(rng)])
    add_table(
        slide,
        M,
        1.52,
        rows,
        [0.48, 0.58, 0.58, 0.58, 0.58, 0.58, 0.72, 0.56],
        row_height=0.285,
        font_size=10,
        highlight_cols=(6, 7),
    )

    add_text(
        slide,
        M,
        5.15,
        5.1,
        0.3,
        "Строка = подгруппа; последние два столбца — статистики карт.",
        9.5,
        False,
        GRAY,
    )

    add_kpi(slide, 6.15, 1.52, 2.05, 1.22, "11 × 5", "подгрупп × измерений")
    add_kpi(slide, 8.42, 1.52, 2.05, 1.22, "3,18", "среднее из средних")
    add_kpi(slide, 10.69, 1.52, 2.05, 1.22, "3,45", "средний размах", GREEN)

    add_paragraphs(
        slide,
        6.15,
        3.15,
        6.6,
        2.4,
        [
            ("Что дальше", True),
            "По столбцу «ср.» строится X̄-карта — контроль уровня процесса.",
            "По столбцу «R» — R-карта — контроль рассеяния.",
            "Обе карты строятся по одному набору данных.",
        ],
        size=13,
        space_after=9,
        bold_lead=True,
    )
    add_text(slide, 6.15, 6.35, 6.6, 0.3, "Клячкин (2021), § 2.7, рис. 2.3", 9, False, GRAY)
    add_footer(slide, 2)


def slide_xbar_r(prs):
    slide = new_slide(prs)
    add_title(slide, "Пример 1 · карты", "X̄-карта и R-карта: процесс стабилен")

    add_picture(slide, ASSETS / "xbar.png", M, 1.38, 5.95, 3.65)
    add_picture(slide, ASSETS / "r.png", 6.83, 1.38, 5.95, 3.65)

    add_text(
        slide,
        M,
        5.12,
        5.95,
        0.55,
        "UCL 5,18 · CL 3,18 · LCL 1,19 — все 11 точек внутри границ.",
        10.5,
        False,
        INK,
    )
    add_text(
        slide,
        6.83,
        5.12,
        5.95,
        0.55,
        "UCL 7,30 · CL 3,45 · LCL 0 — размах не выходит за границы.",
        10.5,
        False,
        INK,
    )
    add_band(
        slide,
        5.95,
        "Сигналов нет: процесс стабилен. Границы — по A2 = 0,577, D3 = 0, D4 = 2,114.",
        GREEN,
        12.5,
    )
    add_footer(slide, 3)


def slide_p(prs):
    slide = new_slide(prs)
    add_title(
        slide,
        "Пример 2 · альтернативный признак",
        "Доля несоответствий: p-карта, 10 выборок по 50 изделий",
    )

    rows = [["t", "d", "p"]]
    for index, (p_value, defects) in enumerate(zip(P_VALUES, P_COUNTS), start=1):
        rows.append([str(index), str(defects), num(p_value, 2)])
    add_table(
        slide, M, 1.55, rows, [0.7, 0.8, 1.1], row_height=0.285, font_size=10.5, highlight_cols=(2,)
    )

    add_kpi(slide, M, 5.05, 1.0, 0.95, "50", "n", ACCENT, value_size=22)
    add_kpi(slide, M + 1.08, 5.05, 1.0, 0.95, "3,6%", "p̄", ACCENT, value_size=22)
    add_kpi(slide, M + 2.16, 5.05, 1.0, 0.95, "0", "несоотв.", GREEN, value_size=22)

    add_picture(slide, ASSETS / "p.png", 3.75, 1.38, 9.0, 4.45)
    add_text(
        slide,
        4.35,
        5.95,
        8.4,
        0.3,
        "p̄ = 0,036 · UCL = 0,115 · LCL = 0. Все 10 точек — в границах.",
        10.5,
        False,
        INK,
    )
    add_text(slide, 4.35, 6.35, 8.4, 0.3, "Клячкин (2021), § 4.3, пример 4.5", 9, False, GRAY)
    add_footer(slide, 4)


def slide_anatomy(prs):
    slide = new_slide(prs)
    add_title(slide, "Основы", "Как читать контрольную карту")

    add_picture(slide, ASSETS / "anatomy.png", M, 1.42, 7.7, 4.55)
    add_paragraphs(
        slide,
        8.55,
        1.55,
        4.2,
        3.7,
        [
            ("CL — центр процесса", True),
            "UCL и LCL — границы, обычно ±3σ.",
            "Точка за границей — сигнал: искать причину, а не вносить "
            "необоснованных корректировок в параметры процесса.",
            "α — ошибка I рода, β — ошибка II рода.",
        ],
        size=13.5,
        space_after=12,
        bullet=True,
        bold_lead=True,
    )
    add_band(
        slide,
        6.12,
        "ARL₀ — среднее число точек до сигнала при стабильном процессе; "
        "для карты Шухарта ARL₀ = 1/α.",
        ACCENT,
        12.5,
    )
    add_footer(slide, 5)


def slide_tails(prs):
    slide = new_slide(prs)
    add_title(slide, "Обоснование подхода", "Параметрические карты предполагают нормальность")

    add_picture(slide, ASSETS / "tails.png", M, 1.48, 6.1, 4.4)
    add_paragraphs(
        slide,
        7.0,
        1.55,
        5.7,
        3.9,
        [
            ("X̄, R, S рассчитаны на нормальное распределение.", True),
            "При скошенности и выбросах реальная α смещается относительно номинальной.",
            "SN и SR не зависят от формы распределения.",
            "Ограничение: распределения статистик задаются таблично или вычисляются численно.",
        ],
        size=13.5,
        space_after=12,
        bullet=True,
        bold_lead=True,
    )
    add_band(slide, 6.05, "Дальше: SN — по знакам, SR — по знаковым рангам.", GREEN, 13)
    add_footer(slide, 6)


def slide_three(prs):
    slide = new_slide(prs)
    add_title(slide, "Инструменты", "Классификация контрольных карт")

    cards = [
        (
            "Шухарт",
            "анализ текущего наблюдения",
            "SN_{t} = Σ_{i=1}^{n} sign(X_{t,i} − μ_{0})",
            "параметр a",
            ACCENT,
            LIGHT,
        ),
        (
            "CUSUM",
            "накопление отклонений",
            (
                "S_{t}^{+} = max(0, S_{t−1}^{+} + T_{t} − k)",
                "S_{t}^{−} = min(0, S_{t−1}^{−} + T_{t} + k)",
            ),
            "параметр h",
            ALERT,
            LIGHT_RED,
        ),
        (
            "EWMA",
            "экспоненциальное сглаживание",
            "Z_{t} = λT_{t} + (1−λ)Z_{t−1}",
            "параметр L",
            GREEN,
            LIGHT_GREEN,
        ),
    ]
    for index, (name, subtitle, formula, parameter, color, fill) in enumerate(cards):
        if isinstance(formula, str):
            formula = (formula,)
        x = M + index * 4.08
        card = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(1.52), Inches(3.9), Inches(4.25)
        )
        card.adjustments[0] = 0.05
        card.fill.solid()
        card.fill.fore_color.rgb = fill
        card.line.fill.background()
        card.shadow.inherit = False
        strip = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE, Inches(x), Inches(1.52), Inches(3.9), Inches(0.07)
        )
        strip.fill.solid()
        strip.fill.fore_color.rgb = color
        strip.line.fill.background()
        strip.shadow.inherit = False
        add_text(slide, x + 0.25, 1.8, 3.4, 0.4, name, 19, True, color)
        add_text(slide, x + 0.25, 2.2, 3.4, 0.6, subtitle, 11.5, False, GRAY)
        for line_index, line in enumerate(formula):
            add_formula(
                slide,
                x + 0.25,
                2.95 + line_index * 0.5,
                3.4,
                0.5,
                line,
                11,
                False,
                INK,
            )
        add_text(slide, x + 0.25, 4.9, 3.4, 0.35, parameter, 11.5, True, color)

    add_formula(
        slide,
        M,
        5.78,
        CW,
        0.22,
        "T_{t} — статистика подгруппы;  Z_{t} — EWMA-статистика;  "
        "S_{t}^{+}, S_{t}^{−} — накопленные суммы CUSUM.",
        9,
        False,
        GRAY,
    )
    add_band(slide, 6.05, "Общее: параметр настраивают на ARL₀ — 370 или 500.", ACCENT, 13)
    add_footer(slide, 7)


def slide_task(prs):
    slide = new_slide(prs)
    add_title(slide, "Задача", "Подобрать параметр под номинальный ARL₀")

    add_picture(slide, LEGACY / "diagram_pipeline_white.png", M, 1.38, 12.2, 1.72)
    add_picture(slide, ASSETS / "arl_h.png", M, 3.3, 6.2, 3.6)

    add_formula(
        slide,
        7.05,
        3.25,
        3.7,
        0.35,
        "ARL(θ; F_{0}, k) = ARL_{0},   θ ∈ {a, h, L}",
        14,
        True,
        ACCENT,
    )
    add_formula(
        slide,
        7.05,
        3.62,
        3.7,
        0.35,
        "θ* = min { θ : ARL(θ) ≥ ARL_{0} }",
        14,
        True,
        ACCENT,
    )
    add_paragraphs(
        slide,
        7.05,
        4.12,
        3.7,
        2.05,
        [
            ("ARL₀ = 500 — средняя длина серии в управляемом состоянии.", True),
            "k, λ, n фиксированы; ARL(θ) монотонна — решение единственно.",
            "Замкнутой формы ARL(θ; F₀) нет: статистики дискретны, вид F₀ неизвестен, обращение функции выполняется численно.",
        ],
        size=11.5,
        space_after=8,
        bullet=True,
        bold_lead=True,
    )
    add_kpi(slide, 10.95, 3.4, 1.75, 1.2, "500", "ARL₀")
    add_kpi(slide, 10.95, 4.8, 1.75, 1.2, "h* ≈ 37", "CUSUM-SN", GREEN)
    add_text(slide, 7.05, 6.35, 5.6, 0.3, "Пример: CUSUM-SN, k = 0,5, n = 10.", 9, False, GRAY)
    add_footer(slide, 8)


def slide_mc(prs):
    slide = new_slide(prs)
    add_title(slide, "Имитационное моделирование", "Монте-Карло: как оценивается ARL")

    add_picture(slide, LEGACY / "flow_mc_white.png", M, 1.42, 4.7, 4.15)
    add_paragraphs(
        slide,
        5.55,
        1.55,
        7.2,
        2.6,
        [
            ("Стохастическое моделирование: m траекторий до сигнала.", True),
            "Оценка — среднее длин траекторий.",
            "Стандартная ошибка убывает как 1/√m.",
            "Каждый узел сетки оценивается отдельно.",
        ],
        size=13.5,
        space_after=10,
        bullet=True,
        bold_lead=True,
    )
    card = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(5.55), Inches(4.35), Inches(7.2), Inches(1.45)
    )
    card.adjustments[0] = 0.06
    card.fill.solid()
    card.fill.fore_color.rgb = LIGHT
    card.line.fill.background()
    card.shadow.inherit = False
    add_text(slide, 5.8, 4.5, 6.7, 0.45, "ARL ≈ (1/m) Σ RL", 16, True, ACCENT)
    add_text(slide, 5.8, 5.05, 6.7, 0.45, "SE = SDRL / √m", 16, True, ACCENT)
    add_text(
        slide,
        5.55,
        6.35,
        7.2,
        0.3,
        "m = 5 000, начальное состояние ГПСЧ (seed) фиксировано — оценки воспроизводимы.",
        9,
        False,
        GRAY,
    )
    add_footer(slide, 9)


def slide_scan(prs):
    slide = new_slide(prs)
    add_title(slide, "Базовый подход", "Перебор по сетке: O(N)")

    add_picture(slide, LEGACY / "flow_scan_white.png", M, 1.55, 6.4, 3.0)
    add_paragraphs(
        slide,
        7.35,
        1.55,
        5.4,
        3.2,
        [
            ("Каждый узел h — отдельная оценка ARL.", True),
            "Перебор до первого узла с ARL ≥ ARL₀.",
            "Плотная сетка требует большего числа оценок.",
        ],
        size=13.5,
        space_after=12,
        bullet=True,
        bold_lead=True,
    )
    add_band(slide, 5.05, "число обращений к оценке ARL: N", ALERT, 18)
    add_text(
        slide,
        7.35,
        5.65,
        5.4,
        0.9,
        "EWMA-SN: N = 281, 0,252 с; CUSUM-SR: N = 40, 0,239 с.\n"
        "Одна оценка ARL: O(m · ARL₀) для Монте-Карло, O(M³) для цепей Маркова.",
        10.5,
        False,
        INK,
        line_spacing=1.2,
    )
    add_footer(slide, 10)


def slide_bisect(prs):
    slide = new_slide(prs)
    add_title(slide, "Оптимизация 1: бисекция", "Бисекция: O(N) → O(log(H/ε))")

    add_picture(slide, LEGACY / "flow_bisect_white.png", M, 1.38, 3.75, 4.55)

    rows = [
        ["EWMA-SN", "перебор", "бисекция"],
        ["оценок", "281", "53"],
        ["время, с", "0,252", "0,054"],
    ]
    add_table(
        slide,
        4.65,
        1.55,
        rows,
        [1.55, 1.45, 1.45],
        row_height=0.42,
        font_size=11,
        highlight_cols=(2,),
    )
    add_paragraphs(
        slide,
        4.65,
        3.3,
        5.4,
        2.4,
        [
            "ARL(h) монотонна — отрезок делится пополам.",
            "Число оценок почти не зависит от плотности сетки.",
            "Точность задаётся допуском ε, а не шагом сетки.",
        ],
        size=12.5,
        space_after=10,
        bullet=True,
    )
    add_kpi(slide, 10.55, 1.55, 2.2, 1.25, "≈ 5×", "меньше оценок", ACCENT)
    add_kpi(slide, 10.55, 2.95, 2.2, 1.25, "0,054 с", "вместо 0,252", GREEN)
    add_text(
        slide,
        4.65,
        5.95,
        5.4,
        0.6,
        "Обращений к оценке ARL — O(log(H/ε)) вместо O(N):\n"
        "ширина интервала неопределённости сокращается вдвое за шаг.\n"
        "Каждое обращение — отдельная оценка ARL стоимостью O(m · ARL₀).",
        11,
        False,
        GRAY,
        line_spacing=1.2,
    )
    add_footer(slide, 11)


def slide_cache(prs):
    slide = new_slide(prs)
    add_title(slide, "Оптимизация 2: мемоизация", "Мемоизация: кэш вычисленных ARL")

    rows = [
        ["карта", "попаданий", "время, с (кэш)", "время, с (сброс)", "ускорение"],
        ["CUSUM-SN", "16 из 30", "0,005", "0,009", "1,8×"],
        ["CUSUM-SR", "36 из 70", "0,215", "0,420", "2,0×"],
    ]
    add_table(
        slide,
        M,
        1.6,
        rows,
        [1.55, 1.35, 1.55, 1.55, 1.3],
        row_height=0.46,
        font_size=11,
        highlight_cols=(4,),
    )

    add_kpi(slide, 9.65, 1.6, 3.1, 1.3, "1,8×", "CUSUM-SN", ACCENT)
    add_kpi(slide, 9.65, 3.05, 3.1, 1.3, "2,0×", "CUSUM-SR", GREEN)

    add_paragraphs(
        slide,
        M,
        3.55,
        8.7,
        2.5,
        [
            ("Ключ — распределение шага и параметры (k, h).", True),
            "Хранится только значение ARL, не распределение.",
            "Эффективен при потоке однотипных задач; неэффективен для одиночных расчётов.",
            "Риск устаревания записей: в ключ включена версия методики.",
        ],
        size=13,
        space_after=10,
        bullet=True,
        bold_lead=True,
    )
    add_text(
        slide,
        M,
        6.3,
        8.7,
        0.3,
        "Пакет из шести однотипных задач подряд; время суммарное, с.",
        9,
        False,
        GRAY,
    )
    add_footer(slide, 12)


def slide_curve(prs):
    slide = new_slide(prs)
    add_title(
        slide,
        "Оптимизация 3: векторизованный проход",
        "Векторизованная оценка ARL(h) за один проход",
    )

    add_picture(slide, LEGACY / "flow_curve_pass_white.png", M, 1.35, 3.35, 4.95)
    add_paragraphs(
        slide,
        4.25,
        1.55,
        8.4,
        2.4,
        [
            ("Оценивается не точка, а вся функция ARL(h).", True),
            "Общие случайные числа (CRN): одни траектории — все пороги.",
            "Время остановки монотонно: τ(h₁) ≤ τ(h₂) при h₁ < h₂.",
            "За один проход по t моменты остановки фиксируются для всех N порогов.",
        ],
        size=13.5,
        space_after=11,
        bullet=True,
        bold_lead=True,
    )
    add_band(slide, 3.75, "τ(h₁) ≤ τ(h₂) при h₁ < h₂", ACCENT, 20, x=4.25, w=8.4)
    add_text(
        slide,
        4.25,
        4.55,
        8.4,
        1.0,
        "512 узлов за 0,33–0,39 с.\nПеребор по тем же картам — в 1,3–7,9 раза медленнее.",
        13,
        False,
        INK,
        line_spacing=1.25,
    )
    add_picture(slide, LEGACY / "flow_crn_monotone_white.png", 4.25, 5.28, 8.4, 1.72)
    add_footer(slide, 13)


def slide_time(prs):
    slide = new_slide(prs)
    add_title(slide, "Результаты", "Время поиска: перебор против бисекции")

    add_picture(slide, ASSETS / "time.png", M, 1.32, 12.2, 4.15)

    values = [("4×", "CUSUM-SR"), ("31×", "EWMA-SN"), ("64×", "EWMA-SR"), ("7,5×", "МК, CUSUM-SR")]
    for index, (value, label) in enumerate(values):
        add_kpi(
            slide, M + index * 3.09, 5.62, 2.85, 1.05, value, label, GREEN if index < 3 else ACCENT
        )
    add_text(
        slide,
        M,
        6.76,
        12.2,
        0.3,
        "Условия: Python 3.14 · m = 5 000 · n = 14 · ARL₀ = 500 · "
        "k = 7 (SN) / 54 (SR) · λ = 0,1 · сетка L: шаг 0,01.\n"
        "Полный перебор против бисекции. Одна оценка ARL: O(m · ARL₀) (Монте-Карло), "
        "O(M³) (цепи Маркова).",
        8.5,
        False,
        GRAY,
        line_spacing=1.15,
    )
    add_footer(slide, 14)


def slide_accuracy(prs):
    slide = new_slide(prs)
    add_title(slide, "Результаты", "Точность не снизилась")

    add_text(slide, M, 1.4, 6.0, 0.3, "Худший узел: расхождение ARL", 11, True, ACCENT)
    rows = [
        ["карта", "узел h*", "расхожд., %", "в SE"],
        ["CUSUM-SN", "3", "2,0%", "1,5"],
        ["CUSUM-SR", "3", "0,2%", "0,1"],
        ["EWMA-SN", "2,4", "3,2%", "2,3"],
        ["EWMA-SR", "2", "1,9%", "1,4"],
    ]
    add_table(
        slide,
        M,
        1.78,
        rows,
        [1.65, 1.0, 1.25, 0.9],
        row_height=0.42,
        font_size=11,
        highlight_cols=(2,),
    )

    add_text(slide, 6.8, 1.4, 5.8, 0.3, "Согласие с цепями Маркова: h*", 11, True, ACCENT)
    rows = [
        ["карта", "h* (цепь)", "h* (МК)", "Δh*"],
        ["CUSUM-SN", "5", "5", "0,00"],
        ["CUSUM-SR", "39", "39", "0,00"],
        ["EWMA-SN", "2,8", "2,81", "0,01"],
        ["EWMA-SR", "2,8", "2,81", "0,01"],
    ]
    add_table(
        slide,
        6.8,
        1.78,
        rows,
        [1.7, 1.05, 1.55, 0.9],
        row_height=0.42,
        font_size=11,
        highlight_cols=(3,),
    )

    add_band(
        slide,
        4.75,
        "Максимум 3,2% — около 2,3 стандартных ошибок; расхождение согласуется "
        "с ошибкой оценивания и не указывает на смещение метода.",
        GREEN,
        12.5,
    )
    add_kpi(slide, 9.8, 5.55, 2.95, 1.15, "≤ 3,2%", "расхождение", GREEN)
    add_text(
        slide,
        M,
        5.55,
        8.8,
        1.2,
        "20 точек: по пять узлов на карту. Для каждой — ARL из прохода\n"
        "и отдельная симуляция на том же узле при том же seed.",
        11.5,
        False,
        INK,
        line_spacing=1.25,
    )
    add_text(
        slide,
        M,
        6.8,
        8.8,
        0.2,
        "Расхождение с методом цепей Маркова на найденном параметре — 0,2–1,6%.",
        8.5,
        False,
        GRAY,
    )
    add_footer(slide, 15)


def slide_data_check(prs):
    slide = new_slide(prs)
    add_title(slide, "Проверка", "Модельные данные: ложных сигналов нет")

    add_picture(slide, ASSETS / "data.png", M, 1.38, 7.4, 5.0)
    add_paragraphs(
        slide,
        8.25,
        1.55,
        4.5,
        3.4,
        [
            ("10 подгрупп модели, n = 14.", True),
            "0 сигналов на знаковой карте.",
            "CUSUM-статистики не выходят за границы — процесс стабилен.",
        ],
        size=13.5,
        space_after=12,
        bullet=True,
        bold_lead=True,
    )
    add_kpi(slide, 8.25, 4.85, 2.05, 1.15, "0", "сигналов SN", GREEN)
    add_kpi(slide, 10.5, 4.85, 2.05, 1.15, "0", "сигналов CUSUM", GREEN)
    add_text(
        slide,
        8.25,
        6.3,
        4.5,
        0.3,
        "Модельные данные, n = 14, μ₀ = 0,323.",
        9,
        False,
        GRAY,
    )
    add_footer(slide, 16)


def slide_conclusions(prs):
    slide = new_slide(prs)
    add_title(slide, "Итог", "Результаты оптимизации")

    items = [
        ("Бисекция", "O(N) → O(log(H/ε)); выигрыш растёт с плотностью сетки."),
        ("Мемоизация", "×1,8–2,0 при потоке однотипных задач."),
        ("Один проход", "Векторная оценка ARL(h): 512 узлов за 0,4 с."),
        ("Точность", "≤ 3,2% — в пределах ошибки оценивания; относительно цепей Маркова ≤ 1,6%."),
    ]
    for index, (lead, text) in enumerate(items):
        y = 1.55 + index * 1.08
        badge = slide.shapes.add_shape(
            MSO_SHAPE.OVAL, Inches(M), Inches(y), Inches(0.46), Inches(0.46)
        )
        badge.fill.solid()
        badge.fill.fore_color.rgb = ACCENT
        badge.line.fill.background()
        badge.shadow.inherit = False
        frame = badge.text_frame
        frame.margin_left = 0
        frame.margin_right = 0
        frame.margin_top = 0
        frame.margin_bottom = 0
        frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        paragraph = frame.paragraphs[0]
        paragraph.alignment = PP_ALIGN.CENTER
        run = paragraph.add_run()
        run.text = str(index + 1)
        _set_run(run, 12, True, WHITE)
        add_text(slide, M + 0.65, y - 0.02, 1.6, 0.3, lead, 13, True, INK)
        add_text(slide, M + 0.65, y + 0.3, 7.6, 0.6, text, 12.5, False, INK, line_spacing=1.1)

    add_kpi(slide, 9.55, 1.55, 3.2, 1.25, "31×", "EWMA-SN", GREEN)
    add_kpi(slide, 9.55, 2.95, 3.2, 1.25, "64×", "EWMA-SR", GREEN)
    add_kpi(slide, 9.55, 4.35, 3.2, 1.25, "≤ 3,2%", "расхождение", ACCENT)

    add_band(
        slide, 6.15, "Дальше: другие карты, кэширование между подборами, допуск по ARL.", ACCENT, 12
    )
    add_footer(slide, 17)


def slide_thanks(prs):
    slide = new_slide(prs)
    add_text(
        slide,
        1.0,
        1.2,
        11.33,
        0.7,
        "Спасибо за внимание",
        34,
        True,
        INK,
        PP_ALIGN.CENTER,
    )
    line = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(5.9), Inches(2.1), Inches(1.5), Inches(0.04)
    )
    line.fill.solid()
    line.fill.fore_color.rgb = ACCENT
    line.line.fill.background()
    line.shadow.inherit = False

    add_text(
        slide,
        1.0,
        2.35,
        11.33,
        0.35,
        "Небольсин Василий Дмитриевич",
        16,
        True,
        INK,
        PP_ALIGN.CENTER,
    )
    add_text(
        slide,
        1.0,
        2.72,
        11.33,
        0.3,
        "аспирант, ассистент кафедры информационной безопасности, ВГУИТ",
        11.5,
        False,
        GRAY,
        PP_ALIGN.CENTER,
    )
    if EMAIL:
        add_text(
            slide,
            1.0,
            3.18,
            11.33,
            0.3,
            f"e-mail: {EMAIL}",
            11.5,
            False,
            INK,
            PP_ALIGN.CENTER,
        )
    if REPO_URL:
        add_text(
            slide,
            1.0,
            3.52,
            11.33,
            0.3,
            REPO_URL,
            11.5,
            False,
            ACCENT,
            PP_ALIGN.CENTER,
        )
        qr_path = ASSETS / "repo_qr.png"
        if qr_path.exists():
            add_picture(slide, qr_path, 10.5, 2.55, 1.45, 1.45)

    add_text(
        slide,
        1.0,
        4.12,
        11.33,
        0.3,
        "Актуальные проблемы прикладной математики, информатики и механики",
        10,
        False,
        GRAY,
        PP_ALIGN.CENTER,
    )
    add_text(
        slide,
        1.0,
        4.45,
        11.33,
        0.3,
        "Список литературы",
        9.5,
        True,
        GRAY,
        PP_ALIGN.CENTER,
    )
    add_text(
        slide,
        1.0,
        4.72,
        11.33,
        0.5,
        "[1] Chakraborti S., Graham M. A. Nonparametric Statistical Process Control. "
        "Hoboken, NJ: Wiley, 2019. 451 p.",
        9,
        False,
        GRAY,
        PP_ALIGN.CENTER,
    )
    add_text(
        slide,
        1.0,
        5.02,
        11.33,
        0.3,
        "[2] Клячкин В. Н. Статистические методы в управлении качеством: компьютерные "
        "технологии. — М.: Финансы и статистика, 2021. 304 с.",
        9,
        False,
        GRAY,
        PP_ALIGN.CENTER,
    )

    add_logo(slide, "vsu", 4.75, 5.55, 1.7, 0.85)
    add_logo(slide, "vguet", 6.85, 5.55, 1.7, 0.85)
    add_footer(slide, 18)


# --------------------------------------------------------------------------- #
#  Данные примеров
# --------------------------------------------------------------------------- #
XRBAR = [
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
]

P_VALUES = [0.04, 0.06, 0.02, 0.00, 0.02, 0.00, 0.06, 0.08, 0.02, 0.06]
P_COUNTS = [2, 3, 1, 0, 1, 0, 3, 4, 1, 3]


def main() -> int:
    prs = Presentation()
    prs.slide_width = Inches(SW)
    prs.slide_height = Inches(SH)

    slide_title(prs)
    slide_data(prs)
    slide_xbar_r(prs)
    slide_p(prs)
    slide_anatomy(prs)
    slide_tails(prs)
    slide_three(prs)
    slide_task(prs)
    slide_mc(prs)
    slide_scan(prs)
    slide_bisect(prs)
    slide_cache(prs)
    slide_curve(prs)
    slide_time(prs)
    slide_accuracy(prs)
    slide_data_check(prs)
    slide_conclusions(prs)
    slide_thanks(prs)

    strip_theme_style(prs)
    prs.save(OUT)
    print(f"Сохранено: {OUT}")
    print(f"Слайдов: {len(prs.slides)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
