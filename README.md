# nonparametric-charts

Python-библиотека непараметрических (distribution-free) контрольных карт
Шухарта, CUSUM и EWMA для **одномерных** данных процесса. Карты не требуют
нормальности: знаковая контролирует медиану, знаково-ранговая — медиану
симметричного распределения.

Первоисточник методов — Chakraborti & Graham (2019), *Nonparametric
Statistical Process Control* (Wiley). Ссылки на разделы и печатные страницы
даны в докстрингах, отчётах и ноутбуках.

## Что внутри

| Класс | Метод | Раздел книги |
| --- | --- | --- |
| `SignChart` | знаковая карта Шухарта (Shewhart-SN) | § 4.2.1.1 |
| `SignedRankChart` | знаково-ранговая карта Шухарта (Shewhart-SR) | § 4.2.1.2 |
| `CusumSignChart` | CUSUM по знакам (CUSUM-SN) | § 4.2.2.1 |
| `CusumSignedRankChart` | CUSUM по знаковым рангам (CUSUM-SR) | § 4.2.2.4 |
| `EwmaSignChart` | EWMA по знакам (EWMA-SN) | § 4.2.3.1 |
| `EwmaSignedRankChart` | EWMA по знаковым рангам (EWMA-SR) | § 4.2.3.4 |

Дополнительно доступны:

- точный марковский расчёт распределения длины серии (`cusum_run_length`,
  `ewma_run_length`);
- симуляция и renewal-проверки;
- OC-кривые `ARL(δ)`;
- подбор `h`/`L` и совместный подбор `(k, h)`/`(λ, L)` под номинальный
  `ARL_IC`;
- точные (зависящие от `t`) и стационарные границы EWMA;
- единый минималистичный LaTeX-стиль графиков.

Полный реестр покрытия книги (что реализовано и где описано) и план
недостающих разделов — `docs/reports/coverage_plan.md`.

## Перевод книги

Русский перевод книги лежит в `book/` (LaTeX, `make -C book`). Там же
глоссарий терминов и проверка статуса перевода:

```bash
make -C book          # собрать PDF и проверить статус
make -C book check    # только проверка: TODO, рисунки, объём
make -C book figures  # вырезать рисунки из PDF книги по подписям FIGURE
```

Статус перевода и реализации ведётся в одном месте —
`docs/reports/coverage_plan.md`.

## Требования

- Python >= 3.14;
- для установки через Poetry — Poetry 2.x;
- для отчётов — TeX Live с `pgfplots`, `booktabs`, `listings`, `babel-russian`;
- для кросс-валидации с R — отдельное окружение `npSPC` (см.
  `experiments/00_ENVIRONMENT.txt`).

## Установка

Пакет опирается на соседние репозитории дерева `spc-core` и `spc-prep`.
Локально они ставятся editable-установкой:

```bash
pip install -e ../spc-core -e ../spc-prep
pip install -e .

# проверка импорта
python -c "import nonparametric_charts; print(nonparametric_charts.__version__)"
```

Пакет использует `src`-layout, поэтому импорт всегда абсолютный:

```python
from nonparametric_charts.charts import CusumSignChart, EwmaSignChart
from spc_core.run_length import cusum_run_length, ewma_run_length
```

Старые импорты через `nonparametric_charts.utils` работают: в `utils/` лежат
тонкие псевдонимы на `spc_core`, сами реализации — в `spc-core`.

## Формат данных

`pandas.DataFrame`, где:

- **строка** — подгруппа (момент времени);
- **столбец** — наблюдение внутри подгруппы;
- `sample_size` — число столбцов `n`;
- `target_value` — целевое значение `μ₀` (если не задано, берётся медиана
  всех данных).

Пример: 30 подгрупп по 10 наблюдений.

```python
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
data = pd.DataFrame(rng.normal(size=(30, 10)))
```

## Быстрый старт

```python
from nonparametric_charts import CusumSignChart

chart = CusumSignChart(
    data,
    sample_size=10,
    target_value=0.0,
    k=2.0,
    h=8.0,
)
limits = chart.calculate_limits()
print(limits)

fig, ax = chart.plot()          # график CUSUM-SN
summary = chart.get_summary()   # статистики, сигналы, счётчики
```

Подбор параметров под номинальную `ARL_IC`:

```python
# только h при фиксированном k
h_result = chart.design_h(target_arl=370.0, sided='two')
print(h_result.h, h_result.arl, h_result.note)

# совместный подбор (k, h) под целевой сдвиг δ = 1
design = chart.design_kh(target_arl=370.0, delta=1.0, sided='two')
print(design.k, design.h, design.arl_ic, design.arl_ooc)
print(design.table.head())
```

`design_kh` выбирает `k` первым (аналог правила `k = δ/2` для
параметрической карты), затем `h` под номинал. Критерий оптимальности —
минимум `ARL_OOC`; при сетке `δ` используется минимакс. Подробный алгоритм —
в `experiments/cusum/README.md`.

### Сдвиг: `delta` в единицах σ или `target_value` = μ₁

`μ₀` **всегда** берётся из карты (`chart.target_value`, по умолчанию —
медиана данных) и в методе подбора не задаётся. Сдвиг задаётся **ровно
одним** способом:

- `delta=...` — в единицах σ;
- `target_value=...` — новое положение процесса `μ₁` на реальной шкале,
  тогда `δ = (μ₁ − μ₀)/σ`, а `σ` оценивается по данным карты
  (`sigma_method='pooled'` по умолчанию, есть `'overall'` и `'robust'`).

```python
mu0 = chart.target_value                 # μ₀ из карты

# 1) сдвиг в единицах σ
design = chart.design_kh(target_arl=370.0, delta=1.0)

# 2) тот же сдвиг как μ₁ (σ оценивается по данным карты)
sigma = design.sigma
same = chart.design_kh(target_arl=370.0, target_value=mu0 + sigma)
assert (same.k, same.h) == (design.k, design.h)

# 3) σ известна заранее
design = chart.design_kh(370.0, target_value=12.5, sigma=1.2)

# 4) сетка μ₁
grid = chart.design_kh(370.0, target_value=[11.0, 12.0, 13.0])
print(grid.deltas, grid.ooc_by_target)
```

Правила:

| Вход | Поведение |
| --- | --- |
| только `delta` | обычный подбор по δ |
| только `target_value`, `μ₁ ≠ μ₀` | `δ = (μ₁ − μ₀)/σ` |
| `target_value == μ₀` | `UserWarning`, подбирается только `h`/`L` под `ARL_IC`; `ARL_OOC = NaN` |
| `delta` и `target_value == μ₀` | `UserWarning`, используется `delta` |
| `delta` и другой `target_value` | `ValueError` (два разных сдвига) |
| ничего не задано | `ValueError` |

Если `chart.target_value` задано вне медианы, `p₀ = P(X ≥ μ₀) ≠ 0.5`:
IC-распределение знаковой статистики смещено, и подбор это учитывает
(сетка `k` отсчитывается от дрейфа `E[Z₀]`, EWMA центрируется на `E[S₀]`).
Для SR при `p₀ ≠ 0.5` выдаётся предупреждение: нулевое распределение
знаковых рангов предполагает симметрию относительно `μ₀`. Крайние значения
`p₀` (почти 0 или 1) делают знаковую карту вырожденной — подбор сообщит об
этом ошибкой, а не будет искать `k` бесконечно.

Для односторонних карт направление проверяется: `sided='upper'` требует
`δ > 0`, `sided='lower'` — `δ < 0`. Режим «только IC» (`target_value == μ₀`)
тоже учитывает направление: база сетки `k` берётся по дрейфу в сторону,
которую ловит карта.

`apply=True` записывает найденные параметры в карту и пересчитывает
границы; в режиме «только IC» записывается только `h`/`L` (при текущем
`k`/`λ`).

Если удобнее командная строка, а не код, — скрипт быстрого старта подбора
по размеру подгруппы:

```bash
poetry run python experiments/cusum/07_quickstart_design.py --n 10 --arl 500 --delta 1
poetry run python experiments/cusum/07_quickstart_design.py --statistic sr --n 10 --delta 1 1.5
poetry run python experiments/cusum/07_quickstart_design.py \
    --statistic sr --n 5 --arl 370 --delta 1 --center 0.32 --sigma 0.5
```

Он печатает сетку `k`, выбранную пару и `ARL_IC` по трём методам, строит
`ARL_IC(h)` и OC-кривую, а с `--csv` — карту на своих данных. Сдвиг задаётся
в единицах `σ`; `--center` (`μ₀`) и `--sigma` (`σ`) включают отчёт на
реальной шкале `μ = μ₀ + δ·σ`.

Способ подбора выбирается параметром `design_method` у всех карт:

| `design_method` | Оценка эффективности | Где применять |
| --- | --- | --- |
| `'classic'` (по умолчанию) | книжное правило + точный марковский движок | обычная работа |
| `'markov'` | та же процедура, движок указан явно | воспроизводимые расчёты |
| `'monte_carlo'` | симуляция RL (`n_rep` серий, `seed`) | проверка и большие `n` |

```python
# Монте-Карло вместо марковской цепи
design = chart.design_kh(
    target_arl=370.0, delta=1.0, sided='two',
    design_method='monte_carlo', n_rep=20_000, seed=20261109,
)
print(design.method, design.engine)   # monte_carlo simulation
```

Для карт Шухарта метод выбирается так же:

```python
from nonparametric_charts import SignChart

chart = SignChart(data, sample_size=10)
result = chart.design_a(design_method='monte_carlo', n_rep=200_000, seed=1)
print(result.a, result.far, result.standard_error)
```

Для CUSUM и EWMA у `design_method='monte_carlo'` есть стандартная ошибка
`standard_error`; при недостижимом сигнале на широких границах оценка
считается бесконечной и в подбор не попадает.

EWMA-карта устроена так же, но с одним параметром памяти `λ`:

```python
from nonparametric_charts import EwmaSignChart

chart = EwmaSignChart(
    data,
    sample_size=10,
    target_value=0.0,
    lam=0.10,
    L=2.7,
)
limits = chart.calculate_limits()       # UCL/LCL, точные или стационарные
rl = chart.run_length(nu=201)           # ARL, SDRL, перцентили
design = chart.design_lambda_L(target_arl=500.0, delta=1.0)
print(design.lam, design.L, design.arl_ic, design.arl_ooc)
```

## Команды

Все команды рассчитаны на запуск из корня репозитория.

| Команда | Что делает | Куда пишет результат |
| --- | --- | --- |
| `poetry run npc test` | все тесты `pytest` | stdout |
| `poetry run npc test --fast` | тесты без `@pytest.mark.slow` | stdout |
| `poetry run npc test --slow` | только медленные тесты | stdout |
| `poetry run npc examples` | проверка всех примеров книги | `results/examples/` |
| `poetry run npc examples 4.1 4.4` | только выбранные примеры | `results/examples/` |
| `bash experiments/chakraborti-2019/4.8_cusum_sn_markov/run.sh` | книжный лист примера 4.8: прогон + выводы | `experiments/chakraborti-2019/4.8_cusum_sn_markov/results/` |
| `../bin/check-book-experiments .` | проверка реестра книжных примеров | `experiments/*/FINDINGS.md` |
| `poetry run npc experiment cusum` | все опыты CUSUM `01…06` | `results/experiments/` |
| `poetry run npc experiment ewma` | все опыты EWMA `01…05` | `results/experiments/` |
| `poetry run python experiments/ewma/07_quickstart_design.py --n 10 --arl 500 --delta 1` | быстрый старт подбора `(λ, L)`; сдвиг — `δ` в единицах `σ`, `--center`/`--sigma` — отчёт `μ = μ₀ + δ·σ` | `results/experiments/ewma/quickstart_*/` |
| `poetry run npc experiment --list` | список скриптов опытов | stdout |
| `make -C docs/reports cusum` | сборка PDF отчёта CUSUM | `docs/reports/*.pdf` |
| `make -C docs/reports ewma` | сборка PDF отчёта EWMA | `docs/reports/*.pdf` |
| `make -C docs/reports check` | проверка логов TeX | stdout |

`npc` — entry point пакета (`pyproject.toml`). В таблице используется
`poetry run npc`; если окружение активировано (`poetry shell` или
`.venv/bin` в `PATH`), можно писать просто `npc ...`. Если entry point
недоступен, те же действия выполняются напрямую:

```bash
poetry run pytest -q
poetry run python examples/run_all.py
poetry run python experiments/cusum/03_kh_design.py
poetry run python experiments/cusum/07_quickstart_design.py --n 10 --arl 500 --delta 1
```

### Важно про опыты

- `poetry run npc experiment cusum` запускает и `05_cross_validation.py`, для которого
  нужны R и пакет `npSPC`. Без R запускайте остальные опыты по одному.
- `05_cross_validation.py --no-r` работает только при наличии ранее
  выгруженных CSV в `experiments/cusum/xval/`.
- Результаты опытов (`results/`, `experiments/*/xval/`) не коммитятся:
  они пересоздаются командами.
- Исключение — книжные листья `experiments/<book>/<номер>_<slug>/results/`:
  лог, `values.csv` и графики коммитятся, иначе `findings.md` нечем
  подтвердить (исключения в `.gitignore`).

## Воспроизведение результатов

### 1. Примеры книги

```bash
poetry run npc examples
```

Ожидаемый итог: `Все примеры (18) прошли проверку`. Каждый пример печатает
`OK`/`FAIL` по своим числам и сохраняет график в `results/examples/`.

Отдельный пример можно разобрать как **книжный лист** — с данными из книги,
прогоном и выводами внутри каталога:

```bash
bash experiments/chakraborti-2019/4.8_cusum_sn_markov/run.sh
```

Результат — `results/{console.log,values.csv,figures/}` в листе; вывод
записывается в `findings.md`. Реестр всех разобранных примеров —
`experiments/chakraborti-2019/INDEX.csv`, сводка —
`experiments/chakraborti-2019/FINDINGS.md`. Скрипт в `examples/` при этом
не меняется и остаётся регрессией.

### 2. OC-кривые CUSUM

```bash
poetry run python experiments/cusum/01_oc_curves.py
```

Создаёт `results/experiments/cusum_oc_curves.png`, печатает таблицы
`ARL(δ)` для normal, `t`, Laplace, logistic, uniform (SN также gamma).

### 3. EWMA: OC-кривые, сходимость и подбор `(λ, L)`

```bash
poetry run python experiments/ewma/01_oc_curves.py
poetry run python experiments/ewma/02_markov_vs_simulation.py
poetry run python experiments/ewma/03_design_lambda_L.py
poetry run python experiments/ewma/04_performance.py
```

Контрольные значения: при `ν = 1001` марковская `ARL` для
`(λ=0.05, L=2.472)` равна `369.49`, для `(λ=0.10, L=2.588)` — `373.80`
(табл. 4.4, стр. 214). Остальные числа зависят от сетки и выводятся в
таблицах. Подробности — `experiments/ewma/README.md`.

### 3a. Быстрый старт подбора `(λ, L)` и отчёт на реальной шкале

Если нужен не отчётный прогон, а подбор под свой размер подгруппы, есть
CLI-обёртка. Сдвиг задаётся в единицах `σ`; флаги `--center` (`μ₀` карты) и
`--sigma` (`σ` процесса) пересчитывают отчёт на шкалу данных:
`μ = μ₀ + δ·σ` (§ 2.1.15, стр. 59–60).

```bash
# сдвиг в σ
poetry run python experiments/ewma/07_quickstart_design.py --n 10 --arl 500 --delta 1

# тот же сдвиг δ = 1, но с отчётом на реальной шкале: μ₀ = 0.32, σ = 0.5
poetry run python experiments/ewma/07_quickstart_design.py \
    --statistic sr --n 5 --arl 370 --delta 1 --center 0.32 --sigma 0.5
```

Контроль: EWMA-SN `n=1, ARL=500, δ=1` → `λ=0.1, L=2.6844`
(`ARL_IC=495.14`, `ARL_OOC=17.49`); EWMA-SR `n=5, ARL=370, δ=1`
с `μ₀=0.32, σ=0.5` → `λ=0.3, L=2.7539` (`ARL_IC=370.31`).

### 4. Подбор `(k, h)` для `n = 14`

Пример воспроизводит результаты, использованные при проверке ускорения:

```bash
poetry run python - <<'PY'
from nonparametric_charts.utils.run_length_design import design_kh

for statistic in ('SN', 'SR'):
    for target in (370.0, 500.0):
        result = design_kh(
            n=14, target_arl=target, delta=1.0,
            statistic=statistic, sided='two',
        )
        print(
            statistic, target,
            'k =', result.k, 'h =', result.h,
            'ARL_IC =', round(result.arl_ic, 4),
            'ARL_OOC =', round(result.arl_ooc, 4),
        )
PY
```

Ожидаемые значения (двусторонняя карта, `δ = 1`, основной вариант — ближайший к номиналу узел):

| Карта | `ARL_IC` | `k` | `h` | Факт. `ARL_IC` | `ARL_OOC` |
| --- | ---: | ---: | ---: | ---: | ---: |
| SN | 370 | 5 | 7 | 353.3481 | 1.9887 |
| SN | 500 | 7 | 5 | 522.5206 | 2.3286 |
| SR | 370 | 54 | 37 | 355.4879 | 1.6246 |
| SR | 500 | 54 | 39 | 464.9837 | 1.6965 |

Номинал, как правило, недостижим точно: из двух соседних узлов решётки
берётся ближайший по `|ARL_IC − номинал|`, поэтому достигнутое значение
может быть как ниже, так и выше номинала. Книжное консервативное правило
(`ARL_IC ≤` номинала) доступно как `ic_rule='conservative'`.

Тот же подбор под свои `n`, `ARL_IC` и `δ` — одной командой:

```bash
poetry run python experiments/cusum/07_quickstart_design.py --n 10 --arl 500 --delta 1
```

Скрипт печатает сетку кандидатов `k`, выбранную пару, `ARL_IC` по трём
методам и строит `ARL_IC(h)` и OC-кривую; подробности —
`experiments/cusum/README.md`.

### 5. Производительность

```bash
poetry run python experiments/cusum/04_performance.py
```

Печатает фазы расчёта, рост стоимости по `n`, время `design_kh`; сохраняет
`cusum_performance.png` и `cusum_performance.txt`. Время зависит от машины,
поэтому сравнивайте не абсолютные секунды, а порядок и соотношения.

### 6. Кросс-валидация Python ↔ R

```bash
# один раз: подготовить R + npSPC
bash experiments/cusum/setup_renv.sh

# сверка
R_LIBS=/tmp/opencode/renv/lib/R/library \
RSCRIPT=/tmp/opencode/renv/bin/Rscript \
poetry run python experiments/cusum/05_cross_validation.py
```

Без R (если `experiments/cusum/xval/` уже есть):

```bash
poetry run python experiments/cusum/05_cross_validation.py --no-r
```

Результат: `results/experiments/cusum_cross_validation.txt`.

### 7. Отчёты

```bash
cd docs/reports
make cusum        # CUSUM
make ewma         # EWMA
make foundations  # основы SPC (глава 2)
make              # все отчёты
make check        # ошибки/overfull/underfull
```

Готовые PDF лежат в `docs/reports/`. Макросы графиков генерируются
автоматически (`06_gen_figdata.py`), вручную их не правят. Подробности —
`docs/reports/README.md`.

### 8. Ноутбуки

```bash
cd notebooks
jupyter lab
```

Ноутбуки рассчитаны на запуск **из каталога `notebooks/`**: они добавляют
`../src` в `sys.path`. Подробности — `notebooks/README.md`.

## Алгоритмы (кратко)

### Основы SPC (глава 2 книги)

`utils/spc_foundations.py` собирает язык, на котором описываются все карты:
границы `UCL/CL/LCL = μ_T ± kσ_T` (ур. 2.1, стр. 29) и вероятностные
границы (равные/неравные хвосты, односторонние, § 2.1.16, стр. 60–62);
вероятности ошибок I и II рода; `FAP = 1 − (1 − FAR)^m` (стр. 40);
геометрическое распределение длины серии `P(N ≤ t) = 1 − (1 − p)^t`,
`ARL = 1/p`, `MRL = ln 0.5/ln(1 − p)` (стр. 47) с перцентилями и
`ANSS/ANOS/ATS/I` (стр. 48–50); OC-кривые (стр. 50–51); приёмы работы с
переменными объёмами выборки (пример 2.2, стр. 52–59) и размер сдвига `δ`
(стр. 59). Карты `SignChart`/`SignedRankChart` используют эти функции в
`run_length()`, `false_alarm_probability()` и `oc_curve()`; для CUSUM и EWMA
распределение длины серии не геометрическое, поэтому там работает марковская
цепь.

```python
from nonparametric_charts.utils.spc_foundations import (
    geometric_run_length, k_sigma_limits, probability_limits,
)

geometric_run_length(1 / 370).mrl    # 256.12 — медианная длина серии
probability_limits(0.0, 1.0, far_lower=0.0015, far_upper=0.0005)  # ±2.97/3.29
```

### CUSUM и длина серии

Для статистики подгруппы `Z_t` (SN или SR):

```text
S_t⁺ = max(0, S_{t−1}⁺ + Z_t − k),   S_0⁺ = 0
S_t⁻ = min(0, S_{t−1}⁻ + Z_t + k),   S_0⁻ = 0
```

Сигнал — первое достижение `S_t⁺ ≥ h` или `S_t⁻ ≤ −h`. Длина серии `N` —
номер этого момента. `ARL = E[N]` в IC.

Точный расчёт: марковская цепь по непоглощающим состояниям, матрица `Q`,
`ARL = ξ(I − Q)⁻¹1` (ур. 3.22–3.24, стр. 112; ур. 4.9/4.12, стр. 203–206).
PMF, `SDRL`, `MRL` и перцентили считаются по той же цепи.

### Подбор `(k, h)`

1. `k = frac · E[Z_δ]` — непараметрический аналог `k = δ/2`; кандидаты
   привязываются к решётке статистики.
2. Для каждого `k` подбирается `h`:
   - считается только `ARL`, без PMF (`cached_arl`);
   - граница `h` расширяется экспоненциально до первого `ARL ≥` номинала;
   - затем бисекция по индексам решётки;
   - при нарушении монотонности — линейный скан (fallback);
   - из двух соседних узлов берётся ближайший к номиналу
     (`|ARL_IC − номинал|`); книжное консервативное правило
     `ic_rule='conservative'` — наибольшее `h` с `ARL ≤` номинала —
     сохранено как альтернатива;
   - если номинал недостижим, возвращается ближайшее доступное значение и
     заполняется `note`.
3. Выбирается допустимая пара с минимальным `ARL_OOC` (при сетке `δ` —
   минимакс). Допуск по `ARL_IC` — `tol = 0.10` по умолчанию.

Матрица `Q` строится векторизованно; на сетке с шагом `0.5` состояния не
округляются. Это ускоряет подбор в разы без изменения результатов.

### EWMA и длина серии

```text
Z_t = λ·S_t + (1 − λ)·Z_{t−1},   Z_0 = 0,   0 < λ ≤ 1
UCL_t = L·σ_S·sqrt(λ/(2−λ)·(1 − (1−λ)^{2t}))
UCL   = L·σ_S·sqrt(λ/(2−λ)),      LCL = −UCL
```

Сигнал — первое `Z_t ≥ UCL_t` или `Z_t ≤ LCL_t`. Здесь `σ_SN = sqrt(n)`,
`σ_SR = sqrt(n(n+1)(2n+1)/6)`. Распределение длины серии считается
марковской цепью по `ν = 2s+1` подынтервалам (ур. 4.18–4.19/4.23–4.24,
стр. 210–218) или симуляцией. `design_L` подбирает `L` под номинал,
`design_lambda_L` перебирает `λ` и минимизирует `ARL_OOC` при ограничении
на `ARL_IC`.

## Структура репозитория

```text
src/nonparametric_charts/
  base/base_chart.py    псевдоним spc_core.base.BaseControlChart
  charts/               SignChart, SignedRankChart, CusumSignChart,
                        CusumSignedRankChart, EwmaSignChart,
                        EwmaSignedRankChart
  utils/
    run_length.py       псевдоним spc_core.run_length
    run_length_design.py псевдоним spc_core.run_length_design
    design_methods.py   псевдоним spc_core.design
    shewhart_design.py  псевдоним spc_core.shewhart_design
    spc_foundations.py  псевдоним spc_core.foundations
    plot_style.py       псевдоним spc_core.style
    plotting.py         графики PMF/CDF длины серии
tests/                  тесты API и инвариантов
examples/               проверка примеров книги (18 примеров)
experiments/            опыты SN, SR, CUSUM, EWMA + R-сверка
notebooks/              ноутбуки быстрого старта
docs/reports/           TeX/PDF-отчёты и планы
docs/ref/               книги и статьи-первоисточники
results/                результаты запусков (gitignored)
```

Канонические реализации длин серий, проектирования границ, основ главы 2 и
стиля живут в соседнем репозитории `spc-core`. Пути в `utils/` сохранены как
тонкие псевдонимы: старые импорты работают, но правки идут в `spc_core`.

## Документация

- `experiments/README.md` — опыты, окружение, порядок запуска.
- `experiments/cusum/README.md` — подробные алгоритмы CUSUM и подбора,
  описание каждого скрипта, ожидаемые результаты.
- `experiments/ewma/README.md` — EWMA: OC-кривые, сходимость по `ν`,
  подбор `(λ, L)`, производительность.
- `docs/reports/README.md` — сборка и проверка отчётов.
- `notebooks/README.md` — запуск ноутбуков и kernel.
- `docs/reports/cusum_plan.md` — рабочий план и журнал CUSUM.
- `docs/reports/ewma_plan.md` — рабочий план и журнал EWMA.
- `docs/reports/spc_foundations.pdf` — основы SPC (глава 2 книги),
  `make -C docs/reports foundations`.
- `.opencode/memory/architecture-decisions.md` — ADR, включая ADR-026
  (ускорение подбора) и ADR-027 (документация воспроизводимости).
- `AGENTS.md` — правила проекта и навигация.

## Соглашения

- Формулы, константы и правила сигнала сверяются с книгой Chakraborti &
  Graham; в коде указывается раздел и печатная страница.
- Графики оформляются через `apply_minimal_latex_style()` из `spc_core.style`.
- Новые опыты и модули сопровождаются README: назначение, алгоритм,
  команда запуска, входы/выходы, ожидаемый результат.
- Старые версии кода сохраняются в истории git; ветки и артефакты,
  фиксирующие воспроизводимость, не удаляются без явного разрешения.

## Граф и дерево

Графы всех репозиториев дерева лежат централизованно в хабе
`../spc-graph/graph/repos/<id>/`. Команды запускаются из корня репозитория и
сами находят хаб по `workspace.json`:

```bash
spc-graph index --repo .          # где что лежит (компактно)
spc-graph next --repo . --top 10  # что делать дальше
spc-graph scan --repo . && spc-graph merge --repo .
open ../spc-graph/graph/repos/nonparam/site/index.html   # веб-граф
```
