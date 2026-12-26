# Презентация: оптимизация поиска параметров

PPTX-версия доклада об ускорении подбора параметров непараметрических
контрольных карт (бисекция, кэш, один проход по сетке).

## Что внутри

| Файл | Назначение |
| --- | --- |
| `optimization_mc.pptx` | готовая презентация, 16:9, 18 слайдов, шрифт Arial |
| `build_pptx.py` | сборка PPTX из готовых PNG и макросов |
| `make_charts.py` | генерация графиков в `assets_pptx/` |
| `optimization_mc.tex/.pdf` | исходный beamer-доклад (не пересобирается) |
| `optimization_mc_macros.tex` | числа для таблиц и KPI |
| `assets/` | блок-схемы и формулы из beamer |
| `assets_pptx/` | графики, пересобранные под размер слайда |

## Сборка

Из корня `nonparametric-charts`:

```bash
.venv/bin/python docs/reports/presentation/make_charts.py
.venv/bin/python docs/reports/presentation/build_pptx.py
```

`make_charts.py` пересобирает восемь графиков: X̄, R, p, ARL(h), схему
карты, хвосты распределений, время поиска и проверку на данных.
`build_pptx.py` собирает `optimization_mc.pptx`.

Шрифт слайдов — **Arial**. Если Arial в системе не установлен, PPTX всё
равно хранит имя Arial; для растровых графиков используется совместимый
Nimbus Sans (единственный доступный в окружении).

## Проверка

```bash
soffice --headless --convert-to pdf --outdir /tmp/pptx \
  docs/reports/presentation/optimization_mc.pptx
pdftoppm -r 110 -png /tmp/pptx/optimization_mc.pdf /tmp/pptx/slide
```

Команда даёт PNG по слайдам — удобно проверить переносы, границы фигур и
читаемость подписей. PDF-экспорт в репозиторий не коммитится.

## Числа

Все значения в таблицах и KPI взяты из `optimization_mc_macros.tex` и
`results/experiments/optimization/summary.csv`; данные примеров — из
`parametric-charts/experiments/klyachkin-2021/2.7_xbar_shewhart` и
`spc-attribute/experiments/klyachkin-2021/4.5_p_chart`.
