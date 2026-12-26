# Граф Case K — проверка реализаций по книге

Vault Obsidian с соответствием «раздел книги → печатные страницы → файл → функции
и номера строк». Источник — Chakraborti & Graham (2019),
`docs/ref/chakraborti_s_graham_ma_nonparametric_statistical_process_co.pdf`.

## Как открыть в Obsidian

1. Obsidian → «Open folder as vault» → выбрать папку `docs/reports/graph`.
2. Правый верхний угол → «Graph view» (Ctrl/Cmd + G). Через поиск или
   `_index.md` можно быстро перейти к нужному узлу.
3. Ссылки `[[...]]` в заметках уже наведены; индексы `_index.md` и
   «Теория — Case K» — точки входа.

Заметки размечены frontmatter-полями `раздел`, `страницы`, `файл`, `тип`;
Obsidian показывает их в свойствах и позволяет фильтровать по ним.

## Что внутри

| Заметка | Раздел | Стр. | Файл |
| --- | --- | --- | --- |
| `01 Карта знаков Шухарта (SignChart)` | §4.2.1.1 | 189–196 | `charts/shewhart_chart.py` |
| `02 Карта знаковых рангов Шухарта (SignedRankChart)` | §4.2.1.2 | 196–202 | `charts/shewhart_chart.py` |
| `03 CUSUM по знакам (CusumSignChart)` | §4.2.2.1 | 202–205 | `charts/cusum_chart.py` |
| `04 CUSUM по знаковым рангам (CusumSignedRankChart)` | §4.2.2.4 | 205–208 | `charts/cusum_chart.py` |
| `05 Общие статистики подгруппы` | §4.2.1.1–4.2.1.2 | 189–197 | `utils/statistics.py` |
| `06 Точное распределение длины серии` | §4.2.2.3 | 203–208 | `utils/run_length.py` |
| `07 Подбор (k, h) и OC-кривые` | §3.2.2 | 67–72 | `utils/run_length_design.py` |
| `08 Стиль графиков (LaTeX)` | — | — | `utils/plot_style.py` |
| `09 Помощники RL-графиков` | — | — | `utils/plotting.py` |
| `10 Точное распределение Уилкоксона` | §4.2.1.2.3 | 199–202 | `charts/wilcoxon_distribution.py` |
| `11 Базовый класс карт` | — | — | `base/base_chart.py` |
| `12 EWMA по знакам (EwmaSignChart)` | §4.2.3.1 | 208–210 | `charts/ewma_chart.py` |
| `13 EWMA по знаковым рангам (EwmaSignedRankChart)` | §4.2.3.4 | 214–216 | `charts/ewma_chart.py` |
| `14 Длина серии EWMA` | §4.2.3.3/6 | 210–218 | `utils/run_length*.py` |
| `Теория — Case K` | §2.1.9 | 37 | — |
| `Итог проверки` | §4.2 | 189–208 | — |

## Как пересобрать

Номера строк в заметках сняты с текущего `master`. После правок кода без
сдвига строк они не меняются; после добавления/удаления кода корректнее
перегенерировать заметки скриптом `build_graph.py` (см. историю чата) или
вручную проверить таблицу функций в заметке.

## MCP graphify

В `.opencode/opencode.json` добавлен сервер `graphify` с командой
`npx -y graphify-mcp`, но пакета в реестре npm нет (HTTP 404), поэтому сервер
остаётся в состоянии `pending`, и граф собран вручную в этой папке.
