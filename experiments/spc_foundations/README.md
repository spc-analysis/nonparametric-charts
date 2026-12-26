# Опыты по главе 2 (основы SPC)

Каталог собирает генераторы данных для отчёта
`docs/reports/spc_foundations.pdf` — инструментария главы 2 книги
Chakraborti & Graham (2019), § 2.1.10–2.1.16, печ. стр. 37–62.

| Скрипт | Что делает | Выход |
| --- | --- | --- |
| `01_gen_figdata.py` | считает координаты графиков функциями `utils/spc_foundations.py` и печатает макросы `pgfplots` | `docs/reports/spc_foundations_macros.tex` |

## Запуск

Из корня репозитория:

```bash
# через Makefile (рекомендуется: обновит макросы и пересоберёт PDF)
make -C docs/reports foundations

# вручную
.venv/bin/python experiments/spc_foundations/01_gen_figdata.py \
    > docs/reports/spc_foundations_macros.tex
```

Макросы **не редактируются вручную**: при сборке отчёта `make` вызовет
`poetry run python experiments/spc_foundations/01_gen_figdata.py`.

## Кривые

| Макрос | Источник в книге |
| --- | --- |
| `rlIcCdf`, `rlIcPmfScaled`, `rlIcar`, `rlIcmrl`, `rlIcsdrl`, `rlIcP*` | геометрическое распределение длины серии, стр. 42, 47 |
| `arlNormal`, `mrlNormal` | `ARL(δ)`, `MRL(δ)` для 3-сигма границ, стр. 41–47 |
| `fapCurve`, `fapMfive`, `fapMtwentyfive` | `FAP = 1 − (1 − FAR)^m`, стр. 40–41 |
| `tailDensity`, `tailLower`, `tailUpper`, `eqZlower`, `eqZupper` | пример 2.3, стр. 61 |
| `oneZupper`, `ocUnequal`, `ocOneSided`, `ocThreeSigma` | примеры 2.3–2.4, OC-кривые, стр. 50–51, 61–62 |
| `exMeans`, `exUcl`, `exLcl`, `exZ` | пример 2.2, табл. 2.2–2.4, стр. 52–59 |

Ожидаемый результат: файл макросов (~30 `\def`, каждая кривая — до 200
точек); `make -C docs/reports foundations` собирает PDF на 8 страницах,
`make -C docs/reports check` даёт `overfull=0 errors=0` для
`spc_foundations`.

## Чтение графиков

1. **GEO(1/370).** pmf нормирована к своему максимуму (при `t = 1`), чтобы
   уместиться на общей оси с cdf; масштаб — `P(N=t)/P(N=1)`. Правый хвост
   длинный: 95-й перцентиль — 1107 подгрупп при `ARL = 370`.
2. **ARL(δ) и MRL(δ).** Для 3-сигма границ `P(сигнал|δ)` считается по
   двум хвостам, `ARL = 1/P`, `MRL` — медиана геометрического распределения.
3. **FAP(m).** Уровень 5 % достигается при `m = 19` подгруппах.
4. **Хвосты примера 2.3.** Площади равны 0.0015 и 0.0005; расстояния до
   центра 2.968 и 3.291.
5. **OC-кривые.** Односторонняя карта примера 2.4 (`UCL = 2.807`) мощнее
   3-сигма по восходящему сдвигу при `δ ≳ 2`, но с `FAR = 0.0025`.
6. **Пример 2.2.** Точные границы «ступенькой» по `nᵢ`; стандартизованные
   `Zᵢ` не выходят за `±3` (максимум `Z₁₃ = 2.54`).
