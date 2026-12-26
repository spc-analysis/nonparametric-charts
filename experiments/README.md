# Опыты и воспроизведение

Каталог `experiments/` содержит вычислительные проверки, которые **не входят**
в обычный `pytest`: сверка с книгой, Монте-Карло, кросс-валидация с R,
подбор параметров, производительность, генерация данных для отчётов.

Тесты API и инвариантов лежат в `tests/`; примеры книги — в `examples/`.
Здесь — исследовательские запуски и их ожидаемые результаты.

Проверка примера книги как **самодостаточный лист** (данные + прогон +
выводы) — в `experiments/<book-key>/<номер>_<slug>/`, см. раздел
«[Книжные эксперименты](#книжные-эксперименты)».

## Быстрый старт

```bash
cd <корень репозитория>

# Python-окружение
poetry install --with dev

# все опыты CUSUM (нужен R для 05; см. ниже)
poetry run npc experiment cusum

# только Python-опыты CUSUM
poetry run python experiments/cusum/01_oc_curves.py
poetry run python experiments/cusum/02_sr_exact_vs_mc.py
poetry run python experiments/cusum/03_kh_design.py
poetry run python experiments/cusum/04_performance.py
poetry run python experiments/cusum/06_gen_figdata.py > /tmp/cusum_macros.tex

# быстрый старт: подобрать (k, h) под свои n, ARL_IC и δ
poetry run python experiments/cusum/07_quickstart_design.py --n 10 --arl 500 --delta 1
```

Скрипты сами добавляют `src/` в `sys.path`, поэтому установка пакета для
запуска не обязательна, но Poetry-окружение должно содержать зависимости.

## Структура

```text
experiments/
  00_ENVIRONMENT.txt      общее окружение Python/R, установка npSPC
  sn/                     исторические опыты знаковой карты
  sr/                     исторические опыты знаково-ранговой карты
  cusum/                  CUSUM-SN/SR: OC, RL, подбор, R-сверка
  ewma/                   EWMA-SN/SR: OC, сходимость, подбор (λ, L)
  design_methods/         сравнение способов подбора на всех шести картах
  spc_foundations/        глава 2: макросы графиков отчёта
  chakraborti-2019/       книжные примеры: данные, прогон, выводы
```

### `experiments/sn/` и `experiments/sr/`

Это расчётное сопровождение отчётов `docs/reports/sn_verification.tex` и
`sr_verification.tex`. Файлы `01_*.txt` … `06_*.txt` — **runbook'и**: что
запускать, какие пакеты нужны, что должно получиться. Это не логи запусков.

| Шаг | SN | SR | Требуется |
| --- | --- | --- | --- |
| 01 | `sn_analysis.py` | `sr_analysis.py` | Python |
| 02 | `cross_check.py` + `cross_validation.R` | `sr_cross_check.py` + `sr_cross_validation.R` | Python, R + npSPC |
| 03 | `custom_sign_chart.R` | `sr_custom.R` | R |
| 04 | `qcr_check.R` | `sr_qcr_check.R` | R + qcr |
| 05 | `modes_experiment.py` + `mode_comparison.R` | `sr_modes_experiment.py` + `sr_mode_comparison.R` | Python, R + npSPC |
| 06 | `gen_figdata.py` | `sr_gen_figdata.py` | Python |

Команды и ожидаемые числа — в одноимённых `NN_*.txt`. Промежуточные CSV
(`data_*.csv`, `*_out.csv`, `modes_*.csv`) пересоздаются и в git не входят.

### `experiments/cusum/`

Подробное описание алгоритмов, каждого скрипта и ожидаемых результатов —
в `experiments/cusum/README.md`. Кратко:

| Скрипт | Назначение | Выход |
| --- | --- | --- |
| `01_oc_curves.py` | `ARL(δ)` для SN/SR и распределений | `results/experiments/cusum_oc_curves.png` |
| `02_sr_exact_vs_mc.py` | точное распределение SR против Монте-Карло | `cusum_sr_exact_vs_mc.png` |
| `03_kh_design.py` | подбор `(k, h)` для `n = 5…20` | `cusum_kh_design.png`, `.txt` |
| `04_performance.py` | фазы RL, рост по `n`, время подбора | `cusum_performance.png`, `.txt` |
| `05_cross_validation.py` | Python против npSPC (R) | `cusum_cross_validation.txt` |
| `06_gen_figdata.py` | макросы графиков для отчёта | stdout → `docs/reports/cusum_macros.tex` |
| `07_quickstart_design.py` | быстрый старт подбора `(k, h)` по `n`, `ARL_IC`, `δ`; `--center`/`--sigma` — отчёт на реальной шкале `μ = μ₀ + δ·σ` | `results/experiments/cusum/quickstart_*/` |

### `experiments/spc_foundations/`

Генератор графиков отчёта по главе 2 (основы SPC). Подробности —
`experiments/spc_foundations/README.md`.

| Скрипт | Что | Выход |
| --- | --- | --- |
| `01_gen_figdata.py` | GEO(1/370), ARL/MRL(δ), FAP(m), хвосты и OC-кривые, пример 2.2 | `docs/reports/spc_foundations_macros.tex` |

### `experiments/ewma/`

Подробности — в `experiments/ewma/README.md`. Кратко:

| Скрипт | Назначение | Выход |
| --- | --- | --- |
| `01_oc_curves.py` | `ARL(δ)` для EWMA-SN/SR по распределениям | `ewma_oc_curves.png` |
| `02_markov_vs_simulation.py` | сходимость по `ν` (табл. 4.4) и Монте-Карло | `ewma_markov_convergence.png` |
| `03_design_lambda_L.py` | совместный подбор `(λ, L)` | `ewma_lambda_L_design.png` |
| `04_performance.py` | время расчёта RL по `ν` и `n` | `ewma_performance.png` |
| `05_gen_figdata.py` | макросы графиков для отчёта | stdout → `docs/reports/ewma_macros.tex` |
| `07_quickstart_design.py` | быстрый старт подбора `(λ, L)` по `n`: сдвиг `δ` в единицах `σ`, `--center`/`--sigma` — отчёт на реальной шкале `μ = μ₀ + δ·σ` | `results/experiments/ewma/quickstart_<stat>_n<n>_arl<номинал>/` |

### `experiments/design_methods/`

Подробности — в `experiments/design_methods/README.md`. Кратко:

| Скрипт | Назначение | Выход |
| --- | --- | --- |
| `01_compare_methods.py` | подбор `a`, `h`, `L` способами `classic`/`markov`/`monte_carlo` | `design_methods_comparison.png` |

## Книжные эксперименты

Проверка примера из книги — отдельный лист в
`experiments/<book-key>/<номер>_<slug>/`. Там лежат данные из книги, обёртка
над скриптом `examples/`, артефакты прогона и **выводы** (`findings.md`).
Раскладка создаётся генераторами воркспейса:

```bash
../bin/new-book . chakraborti-2019                            # каталог книги
../bin/new-book-experiment . chakraborti-2019 4.8 cusum_sn_markov
../bin/check-book-experiments .                               # реестр + FINDINGS.md
```

| Книга | Примеры | Листьев | Статус |
| --- | --- | --- | --- |
| Chakraborti & Graham (2019) | 2.2–2.4, 4.1–4.15 | 18 | все совпадают полностью |
| Клячкин (2021) | — | — | не заведена |
| Ефимов & Барт (2006) | — | — | не заведена |

Полный список листьев с вердиктами — `chakraborti-2019/INDEX.csv`, сводка —
`chakraborti-2019/FINDINGS.md`.

Реестр книги — `experiments/<book-key>/INDEX.csv`; сводка выводов —
`FINDINGS.md` (пересобирается `check-book-experiments`).

Границы с `examples/`:

- скрипт проверки остаётся в `examples/` и работает как регрессия
  (`npc examples`, `examples/run_all.py`);
- лист не переписывает расчёт, а запускает его подпроцессом через
  `src/verify.py`, перенаправляя графики переменной
  `NPC_EXAMPLES_RESULTS` в свой `results/figures/`;
- числа из книги — в `data/source.csv`, они не правятся под результат;
- вывод (совпало / расхождение / опечатка) — только в `findings.md` листа.

Артефакты прогона книжных листьев (`results/console.log`,
`results/values.csv`, `results/figures/*.png`) хранятся в git: иначе
`findings.md` нечем подтвердить. Исключение сделано в `.gitignore`.

Перенесены все примеры книги: 2.2–2.4 и 4.1–4.15 имеют по листу
(`experiments/chakraborti-2019/`). Скрипты в `examples/` остаются регрессией;
лист запускает их подпроцессом и фиксирует вывод. Опечатки книги
(примеры 4.9 и 4.14) разобраны в `findings.md` соответствующих листьев.

## Окружение R

Нужно только для сверок с `npSPC` и `qcr`. Готовый идемпотентный скрипт:

```bash
bash experiments/cusum/setup_renv.sh
```

По умолчанию окружение создаётся в `/tmp/opencode/renv`, micromamba — в
`/tmp/opencode/mm`. Пути переопределяются переменными `RENV` и `MAMBA_DIR`.

Проверка:

```bash
R_LIBS=$RENV/lib/R/library $RENV/bin/Rscript -e 'library(npSPC)'
```

Ручная установка и список пакетов — в `experiments/00_ENVIRONMENT.txt`.

## Порядок воспроизведения с нуля

1. `poetry install --with dev`.
2. `poetry run npc test --fast` — быстрая проверка кода.
3. `poetry run npc examples` — примеры книги.
4. `poetry run python experiments/cusum/01_oc_curves.py`.
5. `poetry run python experiments/cusum/02_sr_exact_vs_mc.py`.
6. `poetry run python experiments/cusum/03_kh_design.py`.
7. `poetry run python experiments/cusum/04_performance.py`.
8. При необходимости R: `bash experiments/cusum/setup_renv.sh`, затем
   `05_cross_validation.py`.
9. `poetry run python experiments/ewma/01_oc_curves.py` … `04_performance.py`.
10. `make -C docs/reports cusum` и `make -C docs/reports ewma` — отчёты.
11. `cd notebooks && jupyter lab` — ноутбуки.

## Выходы и артефакты

- `results/examples/` — графики примеров книги.
- `results/experiments/` — таблицы и графики опытов.
- `experiments/cusum/xval/` — CSV кросс-валидации (создаются R-стороной).
- `docs/reports/build/` — вспомогательные файлы LaTeX.

Каталог `results/` и промежуточные CSV в git не коммитятся: их всегда можно
пересоздать командами выше.

## Частые проблемы

**`ModuleNotFoundError: nonparametric_charts`** — запускайте из корня
репозитория или установите пакет (`poetry install` / `pip install .`).

**`npc: command not found`** — entry point не установлен; используйте
`poetry run python ...` или `python -m nonparametric_charts.cli`.

**`05_cross_validation.py` падает без R** — это ожидаемо. Либо установите
R-окружение, либо запускайте с `--no-r` при наличии
`experiments/cusum/xval/`.

**Долгий `03_kh_design.py`** — это нормально для SR при больших `n`. Для
быстрой проверки запускайте отдельный пример из
`experiments/cusum/README.md`.

**Другие числа, чем в README** — проверьте `n`, `δ`, `sided`, `ic_rule`,
версию Python и параметры `tol`; время выполнения от машины зависит, а
`k`, `h` и `ARL` при тех же входах — нет.

## Правило сопровождения

Каждый новый опыт должен иметь:

- README или раздел в существующем README;
- описание алгоритма и ссылку на формулу/раздел книги;
- точную команду запуска;
- входы, выходы и ожидаемый результат;
- сведения о внешних зависимостях (R, пакеты, данные).
