# Правило: воспроизводимость

Каждый новый запуск (эксперимент, проверка гипотезы, серия тестов, проверка
примера) живёт в самодостаточном каталоге `experiments/<topic>/` и оставляет
комплект:

| Артефакт | Путь |
|---|---|
| Описание эксперимента | `experiments/<topic>/README.md` |
| Окружение и версии | `experiments/<topic>/00_ENVIRONMENT.md` |
| Инструкция «как воспроизвести» | `experiments/<topic>/01_<slug>.md` |
| Журнал прогонов | `experiments/<topic>/01_<slug>.log.txt` |
| Единая точка запуска | `experiments/<topic>/run.sh` |
| Параметры и seed | `experiments/<topic>/configs/default.toml` |
| Входные данные | `experiments/<topic>/data/raw/` + `data/README.md` с SHA-256 |
| Код эксперимента | `experiments/<topic>/src/<slug>.py` |
| Результаты прогона | `experiments/<topic>/results/runs/<YYYYMMDD-HHMMSS>/` |
| Манифест прогона | `.../results/runs/<id>/manifest.json` |
| Таблицы | `.../results/runs/<id>/tables/*.csv` |
| Графики | `.../results/runs/<id>/figures/*.pdf|png|svg` |
| Отчёт | `experiments/<topic>/reports/report.md` + `report.tex`/`report.pdf` |

Правила:

- Seed указывается в `configs/*.toml`, скрипте и `manifest.json`. Результат в
  чате артефактом не считается.
- `data/raw/` не редактируется; производные данные — в `data/derived/`
  (в git не идут).
- Версии пакетов и SHA-256 входов/выходов попадают в `manifest.json`.
- `results/latest` — ссылка на последний прогон; отчёты ссылаются на неё.
- Мелкие артефакты (`manifest.json`, `tables/*.csv`, `figures/*`,
  `report.pdf`) хранятся в git; логи `results/runs/*/logs/` — нет.
- Старые прогоны не удаляются без явного разрешения.

## Создание нового эксперимента

```bash
../bin/new-experiment <repo> <topic>
```

Генератор копирует `../experiment-template/`, подставляет `__TOPIC__`,
`__SLUG__`, `__DATE__` и печатает следующие шаги.

## Книжные примеры

Проверка примера из книги — отдельный лист в
`experiments/<book-key>/<номер>_<slug>/` (например
`experiments/chakraborti-2019/4.8_cusum_sn_markov/`). Это частный случай
правила выше: каталог самодостаточен, но раскладка плоская — без
`results/runs/<id>/`, потому что прогон один и сверяется с напечатанными
числами.

| Артефакт | Путь |
|---|---|
| Библиография книги | `experiments/<book-key>/BOOK.md` |
| Реестр примеров | `experiments/<book-key>/INDEX.csv` |
| Сводка выводов | `experiments/<book-key>/FINDINGS.md` (генерируется) |
| Описание примера и якорь | `experiments/<book-key>/<лист>/README.md` |
| Числа из книги | `experiments/<book-key>/<лист>/data/source.csv` |
| Запуск | `.../<лист>/run.sh` → `src/verify.py` |
| Полный вывод | `.../<лист>/results/console.log` |
| Получено vs книга | `.../<лист>/results/values.csv` |
| Графики | `.../<лист>/results/figures/` |
| **Выводы** | `.../<лист>/findings.md` |

Правила:

- Скрипт проверки не переписывается в листе: лист запускает
  `examples/example_*.py` подпроцессом и перенаправляет графики через
  `NPC_EXAMPLES_RESULTS`. `examples/` остаётся регрессией (`npc examples`).
- `data/source.csv` — числа из книги, не правятся под результат;
  расхождение фиксируется в `findings.md`.
- Статус в `findings.md` — один из: `совпадает полностью`,
  `совпадает частично`, `расхождение`, `не реализовано`.
- В `data/source.csv` кладётся только то, что напечатано в книге. Если
  книга даёт формулу, а не число (пример 4.5 Клячкина: «постройте
  самостоятельно»), величина не попадает в `expected` — она проверяется
  в `verify.py` и оговаривается в `findings.md`. Валидатор сверяет
  `expected` с `results/values.csv`: не сверенное «книжное» число —
  ошибка реестра.
- Артефакты прогона книжных листьев хранятся в git (исключения в
  `.gitignore`); служебные `results/` остального репозитория — нет.
- Реестр проверяется `../bin/check-book-experiments <repo>`; он же
  пересобирает `FINDINGS.md`. Создание — `../bin/new-book` и
  `../bin/new-book-experiment`.

## Существующие эксперименты

Опыты, созданные до этого правила, сохраняют текущую раскладку. При
существенной переработке такого опыта его переносят на шаблон.

Для исторических отчётов `docs/reports/<chart>_verification.tex` и макросов
`docs/reports/<chart>_macros.tex` действует прежний порядок: генератор
`experiments/<chart>/NN_gen_figdata.py` пишет макросы в `docs/reports/`.
Новые эксперименты этот путь не используют.
