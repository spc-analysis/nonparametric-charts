#!/usr/bin/env python3
"""Привести логотипы к виду, пригодному для слайдов: PNG с прозрачным фоном.

Раскладка файлов в ``assets_logos/``:

* ``conference.png`` — логотип конференции «Актуальные проблемы прикладной
  математики, информатики и механики»;
* ``vsu.png`` — Воронежский государственный университет (организатор конференции);
* ``vguet.png`` — ВГУИТ (аффилиация автора).

Исходные файлы (``*.jpg``/``*.png``) кладите в ``assets_logos/source/``;
скрипт сам заменит тёмный или белый фон на прозрачный и запишет результат
под нужным именем. Запуск:

    .venv/bin/python docs/reports/presentation/prepare_logos.py
"""

from __future__ import annotations

import shutil
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "assets_logos" / "source"
TARGET = HERE / "assets_logos"

# Имя файла в source/  ->  имя файла для слайдов
ALIASES = {
    "conference": "conference",
    "vgu": "vguet",
    "vguet": "vguet",
    "vsu": "vsu",
    "vgu_logo": "vsu",
}

# Насколько агрессивно убирать фон: 0 — ничего не трогать, 1 — убрать всё,
# что дальше 32 уровней от опорного цвета фона.
TOLERANCE = 34


def _corner_color(image: Image.Image) -> tuple[int, int, int]:
    """Медианный цвет четырёх углов — обычно это фон."""
    width, height = image.size
    corners = [
        image.getpixel((0, 0)),
        image.getpixel((width - 1, 0)),
        image.getpixel((0, height - 1)),
        image.getpixel((width - 1, height - 1)),
    ]
    channels = list(zip(*corners))
    return tuple(sorted(channel)[len(channel) // 2] for channel in channels)


def _clear_background(image: Image.Image) -> Image.Image:
    """Сделать прозрачным всё, что равно фону в углах."""
    image = image.convert("RGBA")
    background = _corner_color(image.convert("RGB"))
    pixels = image.load()
    width, height = image.size
    for y in range(height):
        for x in range(width):
            red, green, blue, alpha = pixels[x, y]
            distance = max(
                abs(red - background[0]),
                abs(green - background[1]),
                abs(blue - background[2]),
            )
            if distance <= TOLERANCE:
                pixels[x, y] = (red, green, blue, 0)
    return image


def main() -> int:
    if not SOURCE.exists():
        SOURCE.mkdir(parents=True)
        print(f"Положите исходники в {SOURCE}")
        return 1

    written = []
    for path in sorted(SOURCE.iterdir()):
        if path.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
            continue
        stem = ALIASES.get(path.stem.lower())
        if stem is None:
            print(f"пропуск {path.name}: нет соответствия в ALIASES")
            continue
        with Image.open(path) as image:
            cleaned = _clear_background(image)
        out = TARGET / f"{stem}.png"
        cleaned.save(out)
        written.append(out)

    # Логотип, который уже прислали готовым PNG, просто переносим.
    for path in SOURCE.glob("*.png"):
        stem = ALIASES.get(path.stem.lower())
        if stem and not (TARGET / f"{stem}.png").exists():
            shutil.copy(path, TARGET / f"{stem}.png")
            written.append(TARGET / f"{stem}.png")

    for out in written:
        print(out)
    if not written:
        print("Логотипы не найдены")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
