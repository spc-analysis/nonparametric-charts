# Журнал завершённых задач

Краткая история сделанного: дата, задача, что изменилось. Помогает не предлагать
заново уже сделанное/откаченное и быстро искать старые решения.

**Политика:** записи старше 30–60 дней переносить в `archive/tasks-YYYY.md`, чтобы
файл не разрастался и не «шумел» в контексте. Заведя запись, не забывай про
`architecture-decisions.md`, если решение архитектурное.

## Формат записи

```
### YYYY-MM-DD — Краткое название
- Что сделано: ...
- Затронуто: пути/файлы
- Проверка: команда/тест
```

---

### 2026-12-12 — Сдвиг как μ₁ или δ; μ₀ всегда из карты; учёт p₀

- **Что сделано:** методы `design_kh` / `design_lambda_L` карт принимают
  сдвиг **ровно одним** способом: `delta` в единицах σ либо
  `target_value` — новое положение `μ₁` на реальной шкале. `μ₀` не
  передаётся и не пересчитывается: он всегда `chart.target_value`
  (по умолчанию — медиана данных). `δ = (μ₁ − μ₀)/σ`, σ оценивается по
  данным карты (`pooled`/`overall`/`robust`) или задаётся явно.
- **Совпадение `target_value == μ₀`:** `UserWarning` и режим «только IC» —
  подбирается `h` (CUSUM) или `L` (EWMA) под номинал при текущем `k`/`λ`;
  `ARL_OOC = NaN`, в `note` — пояснение. `delta` вместе с
  `target_value == μ₀` — предупреждение и использование `delta`; два
  разных сдвига — `ValueError`.
- **`p₀ = P(X ≥ μ₀)`:** если `μ₀` вне медианы, IC-распределение `SN`
  смещено (`E[SN] = n(2p₀−1)`). Движок принимает `p0`, строит IC по
  `sign_step_distribution(n, p0)` и OOC по `p(δ) = sf(q₀ − δ)`, сетку `k`
  отсчитывает от дрейфа `E[Z₀]`, EWMA центрирует на `E[S₀]` с
  `σ_SN = 2√(n p₀(1−p₀))`. Для SR при `p₀ ≠ 0.5` — предупреждение
  (нулевое распределение требует симметрии относительно `μ₀`).
- **Защиты движка:** `design_cusum_h` отвергает `k ≤ |E[Z₀]|` (иначе
  `ARL_IC` растёт линейно по `h` и номинал недостижим); нижняя ветвь
  (`sided='lower'`) больше не падает на отрицательном δ — приращение
  считается с учётом отражения статистики; карты проверяют направление
  сдвига для односторонних карт. База сетки `k` для односторонних карт —
  `max(0, ±E[Z₀])`, а не `|E[Z₀]|`: дрейф в непрослеживаемую сторону не
  мешает, иначе `sided='upper'` при `p₀ < 0.5` давал `ARL_IC` в разы выше
  номинала. Вырожденная знаковая карта (`p₀` почти 0/1, дрейф у `max|Z|`)
  даёт понятную ошибку вместо «не осталось допустимых k».
- **Пробные карты:** `chart_p0` возвращает `None` для данных без разброса
  (пробная карта из констант в `clustering`), иначе `p₀` по нулям с
  `target_value ≠ 0` выходил `≈ 0` и подбор становился вырожденным.
- **`apply` в режиме «только IC»:** `apply=True` теперь записывает
  найденный `h`/`L` и в этом режиме (раньше молча игнорировался).
- **Затронуто:** `spc-rl-design/src/spc_rl_design/run_length_design.py`
  (`resolve_shift`, `p0` в `design_cusum_kh`/`design_ewma_lambda_l`,
  `sign_step_distribution_shift(p0=...)`, `ooc_by_delta` у EWMA,
  `p0` в результатах), `src/spc_rl_design/__init__.py`;
  `nonparametric-charts/src/nonparametric_charts/utils/scales.py` (новый:
  `estimate_process_sigma`, `estimate_p0`, `shift_to_delta`),
  `charts/_design_shift.py` (новый: `plan_shift`, `chart_p0`,
  `scale_kwargs`, `validate_direction`, режим «только IC»),
  `charts/{cusum_sign,cusum_signed_rank,ewma}_chart.py`, `utils/__init__.py`;
  `clustering/src/indicator_clustering/ewma_target.py` (переход на
  `delta=`); тесты и `README.md`.
- **Проверка:** `spc-rl-design` — 300 passed (`not slow`) + 21 slow;
  `spc-core` — 196 passed; `nonparametric-charts` — 254 passed (`not slow`);
  `clustering` — `test_np_charts`/`test_ewma_target` 24 passed.
  Golden-значения книги не изменились (при `p₀ = 0.5` формулы сводятся к
  прежним).
- **Примечание:** `μ₀` вне медианы — режим с предупреждениями; для SR он
  принципиально приближённый, поэтому в отчётах нужен явный комментарий.
- **Граф:** `spc-graph` в окружении не установлен, рабочая копия без `.git`,
  поэтому `spc-graph scan/merge` и коммит не выполнялись; узел
  `design_kh`/`design_lambda_L` в графе хаба описывает прежний контракт
  (только `delta`).

---

- **Что сделано:** движок подбора больше не принимает `target_median` и не
  трактует `target_value` как медиану после сдвига. Сдвиг задаётся только
  `delta` в единицах `σ` (`δ = (μ₁ − μ₀)/σ`, § 2.1.15, стр. 59–60);
  `target_value` (теперь `μ₀` карты) и `sigma` (σ процесса) задаются только
  вместе и служат исключительно для отчёта на реальной шкале `μ = μ₀ + δ·σ`.
- **Ядро (`spc-core`):** `_resolve_target_shifts` заменён на
  `_normalize_deltas` + `_validate_real_scale`; `design_kh` и
  `design_ewma_lambda_L` потеряли `target_median`, `delta` стал обязательным;
  у `DesignKHResult` появилось свойство `ooc_by_target`, у
  `EwmaDesignLambdaResult` — `ooc_target`; в `summary()` нет
  `target_median`.
- **Скрипты:** в `experiments/{cusum,ewma}/07_quickstart_design.py` удалён
  флаг `--target-median` и ветки пересчёта `μ₁ → δ`; `--center`/`--sigma`
  проверяются парой и прокидываются в движок (`target_value`/`sigma`), чтобы
  `summary.txt` содержал реальную шкалу. Таблица `print_real_scale_table`
  печатает `μ = μ₀ + δ·σ`, третий график переименован в
  `oc_curve_real_scale.png`. Обёртки `design_pair` / `design_pair_ewma`
  принимают `delta` обязательным и `target_value`/`sigma` только для отчёта.
- **Обёртка карты:** `EwmaChart.design_lambda_L` — `target_median` убран,
  `target_value` по умолчанию берётся из `self.target_value`; CUSUM-обёртки
  не менялись (пробрасывают `**kwargs`).
- **Документация:** `README.md`, `experiments/README.md`,
  `experiments/{cusum,ewma}/README.md` — таблицы флагов, примеры и
  контрольные числа переписаны на `--delta` + `--center/--sigma`.
- **Контрольные числа:** не изменились. CUSUM-SR `n=5, ARL=370, δ=1,
  μ₀=0.32, σ=0.5` → `k=6, h=21, ARL_IC=362.26, ARL_OOC=4.08`;
  EWMA-SR те же входы → `λ=0.3, L=2.7539, ARL_IC=370.31, ARL_OOC=4.17`.
- **Затронуто:** `spc-core/src/spc_core/run_length_design.py`,
  `spc-core/tests/unit/test_run_length_design.py`,
  `src/nonparametric_charts/charts/ewma_chart.py`,
  `experiments/{cusum,ewma}/07_quickstart_design.py`,
  `experiments/{cusum,ewma}/README.md`, `experiments/README.md`, `README.md`.
- **Проверка:** `spc-core` — 340 passed (4 golden-теста `design_h` падают и в
  нетронутой копии из-за другого BLAS); `nonparametric-charts` —
  `pytest tests/ -m "not slow"` 415 passed; прогоны CLI с реальной шкалой и
  без, все ветки валидации (код 2), `--help`, графики просмотрены.
- **Примечание:** старые `results/**/summary.txt` не переписывались — в них
  остался ключ `target_median: None`; обновятся при следующем прогоне.

---

### 2026-12-07 — Целевая медиана в быстром старте подбора `(λ, L)` EWMA

- **Что сделано:** новый скрипт `experiments/ewma/07_quickstart_design.py` —
  зеркало `cusum/07_quickstart_design.py` для пары `(λ, L)`. Флаги
  `--center` (`μ₀`), `--sigma` (`σ`), `--target-median` (`μ₁`), сдвиг
  `δ = (μ₁ − μ₀)/σ` (§ 2.1.15, стр. 59–60); при заданных и `--delta`,
  и `--target-median` приоритет у `--delta` (как в движке). Печатает сетку
  `λ → L, ARL_IC, ARL_OOC`, выбранную пару, `L` при фиксированном `λ`,
  сверку `ARL` марковской цепью (и Монте-Карло при
  `--design-method monte_carlo`), таблицу «`μ₁` → δ → `ARL`», графики
  `arl_ooc_vs_lambda.png`, `oc_curve.png`, при заданных `μ₀`/`σ` —
  `oc_curve_median.png`; по `--csv` — карта на своих данных. Обёртка
  `design_pair_ewma(...)` для повторного подбора из кода.
- **Библиотека:** у `EwmaChart.design_lambda_L` параметры
  `target_value`/`target_median`/`sigma` вынесены в явную сигнатуру и описаны
  в докстринге (поведение не менялось; в движке `spc_core` учёт цели был и
  раньше).
- **Контрольные числа (`classic`, `nearest`, двусторонняя, `ν = 101`):**
  EWMA-SN `n=1, ARL=500, δ=1` → `λ=0.1, L=2.6844, ARL_IC=495.14,
  ARL_OOC=17.49`; EWMA-SN `n=10, ARL=500, δ=1` → `λ=0.5, L=2.9636,
  ARL_IC=500.53`; EWMA-SR `n=5, ARL=370, μ₀=0.32, σ=0.5, μ₁=0.82` →
  `λ=0.3, L=2.7539, ARL_IC=370.31, ARL_OOC=4.17`.
- **Найдено и поправлено:** `math_text("выбор λ")` падал при `usetex=True`
  (греческая буква внутри `\text{}`) — λ вынесена в математику; путь
  `chart_on_data.png` печатался дважды.
- **Тесты:** три «золотых» значения в `tests/test_run_length_design.py`
  сравнивались «до последнего бита» и падали на этой машине из-за другого
  BLAS (расхождение ~4e-12) — заменены на `pytest.approx(rel=1e-12)`.
- **Затронуто:** `experiments/ewma/07_quickstart_design.py` (новый),
  `src/nonparametric_charts/charts/ewma_chart.py`,
  `tests/test_run_length_design.py`, `experiments/ewma/README.md`,
  `experiments/README.md`, `README.md`.
- **Проверка:** `pytest tests/ -m "not slow"` — 415 passed; прогоны с
  медианой, без цели, с сеткой `μ₁`, с `--csv`, все ветки валидации
  (код 2), `--help`; графики просмотрены.

---

### 2026-12-07 — Целевая медиана в быстром старте подбора `(k, h)`
- **Что сделано:** в `experiments/cusum/07_quickstart_design.py` подключён
  учёт желаемого целевого значения (медианы): флаги `--center` (`μ₀`),
  `--sigma` (`σ`) и `--target-median` (`μ₁`), сдвиг считается по формуле
  `δ = (μ₁ − μ₀)/σ` (§ 2.1.15, стр. 59–60). Печатается таблица «`μ₁` → δ →
  `ARL`» на реальной шкале, строится третий график `oc_curve_median.png`.
  Обёртка `design_pair` пробрасывает `target_value`/`target_median`/`sigma`
  в `design_kh`.
- **Правила:** `μ₁` требует оба параметра шкалы (`--center`, `--sigma`),
  иначе код 2; `μ₁ = μ₀` и `μ₁ < μ₀` отклоняются (движок принимает `δ > 0`,
  сдвиг вниз ловит нижняя ветвь `--sided two`); если заданы и `--delta`, и
  `--target-median`, приоритет у `--delta`, как в движке; `--center` без
  `--target-median` — ошибка.
- **Попутно:** путь артефактов в отчёте через `_display_path` (не падает при
  `--output` вне репозитория).
- **Контрольные числа:** без цели прежние (SN `n=10, ARL=500, δ=1` →
  `k=3, h=9, ARL_IC=537.09, ARL_OOC=2.91`); с медианой SR `n=5, ARL=370,
  μ₀=0.32, σ=0.5, μ₁=0.82` (δ=1) → `k=6, h=21, ARL_IC=362.26, ARL_OOC=4.08`.
- **Затронуто:** `experiments/cusum/07_quickstart_design.py`,
  `experiments/cusum/README.md`, `experiments/README.md`, `README.md`.
- **Проверка:** прогоны с целью и без, все ветки валидации (коды 0/2),
  `--help`, `py_compile`; график `oc_curve_median.png` просмотрен.

---

### 2026-12-07 — Быстрый старт подбора `(k, h)` CUSUM — скрипт `07_quickstart_design.py`
- **Что сделано:** новый скрипт `experiments/cusum/07_quickstart_design.py`:
  по размеру подгруппы `n`, номиналу `ARL_IC`, целевому сдвигу `δ` и типу
  карты (`--statistic sn|sr`, `--sided two|upper|lower`) находит пару `(k, h)`
  через `design_kh`, печатает полную сетку кандидатов `k`, `h` при
  фиксированном `k`, `ARL_IC` тремя методами (Марков / Сигмунд / Вальд),
  строит `ARL_IC(h)` и OC-кривую; с `--csv` — карту на своих данных.
  Флаги `--design-method`, `--ic-rule`, `--k-fractions/--k-values`, `--tol`,
  `--seed`, `--n-rep`; артефакты в `results/experiments/cusum/quickstart_<stat>_n<n>_arl<номинал>/`
  (`console.log`, `grid.csv`, `summary.txt`, `figures/`). Добавлена
  импортируемая обёртка `design_pair(n, arl, delta, statistic=..., **kwargs)`.
- **Найдено при запуске:** сетку `ARL_IC(h)` нельзя брать с шагом 1.0 —
  при чётном `k` узлы `1, 3, 5, …` лежат между состояниями цепи и `ARL` на
  них занижена (кривая обрывалась ниже номинала, хотя `h = 9` даёт 537).
  Теперь шаг — `spc_core.run_length_design._lattice_step` (для SN/SR = 2).
- **Ограничение движка:** `design_kh` принимает только `δ > 0`;
  отрицательный сдвиг ловится нижней ветвью двусторонней карты.
  `--sided lower` работает, но `ARL_OOC` уходит в астрономические числа
  (движок ищет `h` по верхней ветви) — скрипт печатает предупреждение в stderr.
- **Контрольные числа (classic, nearest, двусторонняя, `δ = 1`):**
  SN `n=10, ARL_IC=500` → `k=3, h=9, ARL_IC=537.09, ARL_OOC=2.91` (сетка
  `k = 2,3,4,5,7`); SR `n=10, ARL_IC=500` → `k=22, h=41, ARL_IC=494.73`
  (≈8 с — квадратура OOC-распределения SR); SR `n=5, ARL_IC=370` с
  `--csv data/data.csv` → `k=6, h=21, ARL_IC=362.26`, 0 сигналов.
- **Затронуто:** `experiments/cusum/07_quickstart_design.py` (новый),
  `experiments/cusum/README.md` (раздел о скрипте, команды, контрольные
  числа, ограничения), `experiments/README.md` (таблица и быстрый запуск),
  `README.md` (быстрый старт и воспроизведение).
- **Проверка:** прогоны `--n 10 --arl 500 --delta 1`, `--statistic sr …`,
  `--statistic sr --n 5 … --csv data/data.csv`, коды возврата 2 на `δ = 0`,
  `δ < 0`, `--sided upper --delta -1`; графики просмотрены. Ветка не
  создавалась (правка захватывает один новый файл и три README).

---

### 2026-11-29 — Аудит книжных листьев: книжные числа против вычисленных
- **Что сделано:** сплошной аудит всех 31 листа на дефект «в `expected`
  записано вычисленное число под видом книжного». Найдено и исправлено:
  - `spc-attribute/.../4.5_p_chart`: в CSV стояло `UCL = 0.11475`, книга
    для p-карты границ не печатает вовсе (пример 4.5 — «постройте
    самостоятельно»). Выдуманное число убрано, UCL теперь сверяется с
    формулой (4.46) и подписан как формульный.
  - `4.3_c_chart`: `c̄` был `104/12 = 8.6667`, книга печатает `8,7`;
    теперь сверяется с книжным 8,7 (допуск округления 0,05).
  - `4.7_u_chart`: `ū` был `524/750`, книга печатает `0,70`.
  - `parametric-charts/.../3.4_cusum_mean`: `UCL = 14.77` выдавался за
    книжное, хотя в книге только `H = 4,77`; проверки переименованы в
    `UCL = μ0 + H`, `LCL = μ0 − H` с пояснением.
  - Имена проверок приведены в соответствие с `data/source.csv`
    (3.4, 3.5, 4.1.6, Ефимов 4.7, 4.8 в непараметрике); `Q[i][j]` и
    перцентили 4.8 разложены по строкам CSV.
- **Схема `source.csv`:** приведена к одной (`category,name,value,unit`)
  во всех 31 листе, шаблоне и эталонном 4.8; CRLF нормализован в LF.
  `values.csv` во всех `verify.py` пишется с `lineterminator="\n"`,
  повторный прогон байт-в-байт идемпотентен.
- **Новая проверка в `bin/check-book-experiments`:** каждый
  `category=expected` из `source.csv` обязан найтись среди проверок в
  `results/values.csv`. Негативный тест подтвердил срабатывание.
- **Проверка:** `check-book-experiments` — OK в трёх репозиториях;
  `examples/run_all.py` 18/18; pytest 415 (непараметрика), 140
  (параметрика), 76 (атрибутные).

### 2026-11-29 — Перенос всех книжных примеров в листья (три репозитория)
- **Что сделано:** перенесены все книжные примеры в структуру «книга → лист»:
  - `experiments/chakraborti-2019/` — 18 листьев (2.2–2.4, 4.1–4.15), все
    «совпадает полностью»; `verify.py` запускает `examples/example_*.py`
    подпроцессом (`NPC_EXAMPLES_RESULTS`).
  - `../parametric-charts/experiments/{klyachkin-2021,chakraborti-2019}/` —
    8 листьев (X̄ 2.7, R 2.7, S 4.1.3, Me 4.1.5, X-MR 4.1.6, EWMA 4.4.2;
    CUSUM 3.4, EWMA 3.5).
  - `../spc-attribute/experiments/{klyachkin-2021,efimov-2006}/` — 5 листьев
    (np 4.6, p 4.5, c 4.3, u 4.7; c Ефимова 4.7 — «совпадает частично»).
- **Особенность:** в параметрике и атрибутных картах нет `examples/`, поэтому
  `src/verify.py` вызывает API пакета напрямую и пишет `console.log`,
  `values.csv`, `figures/` сам.
- **Ефимов:** сумма столбца табл. 4.11 = 188, в тексте 189/7,56; реализация
  считает по таблице (7,52) — «совпадает частично» из-за печатного итога.
- **PDF:** скопированы в `docs/ref/` каждого репозитория.
- **Проверка:** `check-book-experiments` — OK во всех трёх; `run_all.py` —
  18/18; книжные pytest — 90 passed; атрибутные — 39 passed.
- **Не переносилось (решение пользователя):** 3 опыта `spc-prep` остаются
  историческими; `scikit-learn`/`hdbscan` доставлены в `spc-prep/.venv`.
- **Затронуто:** `experiments/**` трёх репозиториев, их `experiments/README.md`,
  корневые `README.md` параметрики и атрибутных карт, `book-map.md`.

### 2026-11-28 — Книжные эксперименты: шаблон, генераторы, эталонный лист 4.8
- **Что сделано:** заведена структура «книга → пример → выводы внутри листа».
  Шаблон воркспейса `../book-experiment-template/` (`BOOK.md`, `FINDINGS.md`,
  `INDEX.csv`, `_leaf-template/`), генераторы `../bin/new-book`,
  `../bin/new-book-experiment`, проверка `../bin/check-book-experiments`
  (валидирует обязательные файлы, статусы, сверяет `INDEX.csv` с
  `findings.md`, пересобирает `FINDINGS.md`).
- **Эталон:** `experiments/chakraborti-2019/4.8_cusum_sn_markov/` — данные из
  книги в `data/source.csv`, обёртка `src/verify.py` над
  `examples/example_4_8_cusum_sn_markov.py`, `findings.md` со статусом
  «совпадает полностью» (13 проверок: `Q`, вероятности сигнала, `ARL 16.62`,
  `SDRL 15.51`, `MRL 12`, перцентили 2/6/12/23/48).
- **Затронуто:** `../book-experiment-template/`, `../bin/{new-book,
  new-book-experiment,check-book-experiments,README.md}`,
  `examples/_common.py` (`RESULTS_DIR` читает `NPC_EXAMPLES_RESULTS`),
  `experiments/README.md`, `.opencode/rules/{reproducibility,repo-scope}.md`,
  `.opencode/memory/book-map.md`, `.gitignore` (артефакты книжных листьев
  в git).
- **Проверка:** `PYTHON=/tmp/opencode/env/bin/python bash
  experiments/chakraborti-2019/4.8_cusum_sn_markov/run.sh` — 13/13 OK;
  `../bin/check-book-experiments .` — «реестр согласован»; генераторы
  прогнаны на временном воркспейсе.

### 2026-11-09 — Глава 2 книги «Основы SPC»
- **Что сделано:** реализован весь теоретический инструментарий главы 2
  (печ. стр. 23–62) в новом модуле `utils/spc_foundations.py`:
  `ControlLimits`, `k_sigma_limits`, `probability_limits` (равные/неравные
  хвосты, односторонние, `distribution='custom'` + `ppf` исходной шкалы `T`),
  `control_limits`, `variable_sample_limits` (`average|exact|standardized`),
  `standardized_limits`, `standardized_statistics`, `effect_size`,
  `false_alarm_rate` (`FAR` и `β`), `signal_probability`,
  `RunLengthDistribution`, `geometric_run_length`, `false_alarm_probability`
  (`FAP`), `oc_curve`, `oc_curve_normal`, `chart_performance`; константы
  `ARL_IC_INDUSTRY = 370`, `FAR_INDUSTRY`, `MRL_IC_INDUSTRY`.
- **Интеграция:** `SignChart` и `SignedRankChart` получили `run_length(l=...)`,
  `false_alarm_probability(subgroups)`, `oc_curve(deltas)`;
  экспорт — `utils/__init__.py`.
- **Примеры книги:** `examples/example_2_2_variable_sample_sizes.py`,
  `example_2_3_unequal_tails.py`, `example_2_4_one_sided_upper.py`;
  `npc examples` — 18/18 (`ИТОГ: все значения совпали с книгой`);
  `examples/README.md` дополнен.
- **Тесты:** `tests/test_spc_foundations.py` (41) + 9 doctest в модуле;
  быстрый прогон `pytest -m "not slow"` — 366 passed.
- **Отчёт:** `docs/reports/spc_foundations.tex/.pdf` (8 стр.),
  `make -C docs/reports foundations`, overfull/underfull = 0, 6 графиков
  (pgfplots): пример 2.2 (карта и Z), GEO(1/370), FAP(m), хвосты + OC,
  ARL/MRL(δ). Макросы — `experiments/spc_foundations/01_gen_figdata.py`
  → `docs/reports/spc_foundations_macros.tex`. Во всех отчётах
  `figure` переведены на `[H]` (пакет `float`), чтобы не было пустых страниц.
- **Ноутбук:** `notebooks/spc_foundations_analysis.ipynb` (12 разделов),
  выполнен `nbconvert --execute` без ошибок; `notebooks/README.md` обновлён
  (семь ноутбуков).
- **Отклонения:** `n̄` не округляется (метод `average`: `2.118/7.882` против
  книжных `2.000/8.000`); `MRL = 256.12` при точной `FAR` (книжное 256.37 —
  при `p = 0.0027`); `false_alarm_rate(shifted=True)` = нижняя верхняя
  вероятность (как `PROB` прил. B); опечатка табл. 2.2 (стр. 54): `7.68` → `7.64`.
- **Затронуто:** `src/nonparametric_charts/utils/{spc_foundations,__init__}.py`,
  `charts/{sign_chart,signed_rank_chart}.py`, `tests/test_spc_foundations.py`,
  `examples/`, `docs/reports/`, `notebooks/`, `README.md`, `coverage_plan.md`,
  `book-map.md`.
- **Проверка:** `npc test --fast` (366), `npc examples` (18/18),
  `make -C docs/reports foundations`, `jupyter nbconvert --execute`.

---

### 2026-11-07 — Гл. 4: перевод завершён (§4.1–4.8 и прил. 4.1–4.3)

- Что сделано: переведена вся глава 4 (печ. 187–324): случай K (Shewhart-SN/SR,
  CUSUM-SN/SR, EWMA-SN/SR, марковская цепь и MC, примеры 4.1–4.15) и случай U
  (Shewhart-Prec/Med, Shewhart-MW, CUSUM-EX, CUSUM-rank, EWMA-EX, EWMA-rank,
  метод CUC, условное/безусловное распределение длины серии, робастность и
  ARL в состоянии OOC, правила серий, примеры 4.16–4.23, результаты 4.1–4.12).
- Затронуто: `book/chapter-4.tex` (новый, ~39,8 тыс. слов, ур. 4.1–4.63),
  `book/fig-4.22.tex` (панели a–c), `book/images/fig-4.1…4.34.png`,
  `book/document.tex` (включение главы, отключение babel в математике),
  `book/Makefile`, `book/extract_figures.py`, `book/README.md`,
  `docs/reports/coverage_plan.md`.
- Найденные проблемы сборки: `\footnote` внутри `\caption` ломает `\caption@ydblarg`
  при наличии списка таблиц (примечание вынесено под заголовок);
  babel в математике ставил лишние пробелы в `\text{если }` — переключение
  отключено через `\AtBeginDocument{\let\bbl@textmath\relax}`.
- Проверка: `make -C book` — 0 ошибок LaTeX, PDF 255 стр.;
  `make -C book check-strict` — без ошибок; 63 уравнения, ссылки все разрешаются.

### 2026-11-07 — Гл. 3: перевод завершён (§3.8–3.14 и прил. 3.1–3.3)

- Что сделано: дописаны §3.8 (случай U, plug-in-карты, оценки σ̂), §3.9
  (примеры 3.9–3.13, карты R, S, S со `S_p`, CUSUM и EWMA в случае U),
  §3.10 (метод CUC: случаи KU и UU, уравнения 3.36–3.40), §3.11 (правила
  серий, формулы `p_L`/`p_U`, плотности U и V), §3.12 (X-карта Фазы I,
  пример 3.14), §3.13 (объём данных Фазы I), §3.14 (робастность) и
  приложения 3.1–3.3 (выводы для EWMA, цепи Маркова, карты по разбросу).
- Затронуто: `book/chapter-3.tex` (+~30 тыс. слов; всего ~51,8 тыс.),
  `book/README.md`, `docs/reports/coverage_plan.md`, `book/images/fig-3.24…3.30.png`
  (вырезаны из PDF), `.opencode/memory/book-map.md`.
- Дефекты книги помечены `% CHECK`: табл. 3.15 (сдвиг `R_i`), пример 3.11
  (0.1316 против 0.1391), табл. 3.21 (9.925), знаки в формуле β(·) для UU,
  `SDRL_U = var_U` (восстановлен корень), табл. 3.24 (25 подгрупп при m = 15).
- Проверка: `make -C book` — 147 стр., ошибок нет; `make -C book check-strict`
  — зелёный; независимая сверка с PDF (сабагент `book-checker`) — расхождений
  по существу не найдено.
- Ветка: `docs/chapter-3-translation`.

### 2026-11-07 — Гл. 3, §3.7: оценивание параметров и эффективность карты

- Что сделано: переведён §3.7 «Задача оценивания параметров и её влияние на
  эффективность контрольной карты» (печ. 131–132): случай U, условное и
  безусловное (маргинальное) распределения длины серии, plug-in-оценки,
  объём данных Фазы I, метод CUC.
- Затронуто: `book/chapter-3.tex` (+729 слов, 21 382), `book/document.pdf`
  (102 стр.), `book/README.md`, `docs/reports/coverage_plan.md`,
  `.opencode/memory/book-map.md`.
- Проверка: `make -C book` и `make -C book check-strict` — без ошибок и
  предупреждений; `EXPECTED_TODO` не менялся (у гл. 3 маркеров нет).

### 2026-11-07 — Автовырезка рисунков книги в перевод

- Что сделано: `book/extract_figures.py` — вырезает рисунки из PDF книги по
  подписям `FIGURE <гл>.<н>`: координаты строк берутся из
  `pdftotext -bbox-layout`, полоса рендерится `pdftoppm` (200 dpi), белые поля
  подрезаются Pillow. Учтены рисунок в начале страницы, несколько рисунков на
  странице (3.9/3.10) и рисунок на две страницы (3.19 склеен из панелей a–b и
  c–d). Есть `--contact` (контактный лист для визуальной проверки),
  `--force`, словарь `OVERRIDES` для ручных границ; цель
  `make -C book figures FIGURES=...`.
- Вырезаны 16 рисунков гл. 3 (`fig-3.8` … `fig-3.23`), PDF пересобран:
  101 стр., 2,5 МБ, ошибок LaTeX нет, `make -C book check-strict` зелёный.
- Затронуто: `book/extract_figures.py`, `book/Makefile`, `book/images/`
  (16 PNG), `book/document.pdf`, `book/README.md`, `docs/reports/coverage_plan.md`
  (P0.1 закрыт), `README.md`.
- Проверка: контактный лист всех 16 рисунков просмотрен; рис. 3.21/3.22
  (диаграммы с формулами) читаются; в PDF страницы 69–70, 78–79 рисунки на
  месте, draft-рамок нет.

### 2026-11-07 — Перевод книги перенесён в репозиторий, единый контроль

- Что сделано: LaTeX-перевод книги перенесён из `../book-tex/` в `book/`
  (`document.tex`, `chapter-1..3.tex`, `images/`, собранный `document.pdf`).
  Добавлены `book/Makefile` (сборка в два прохода), `book/check_translation.py`
  (контроль `\todo`, рисунков, объёма, свежести PDF; `EXPECTED_TODO` —
  механизм синхронизации статуса), `book/README.md` (статус, правила,
  как добавить главу, дефекты), `book/glossary.md` (EN→RU→идентификатор).
  Реестр `docs/reports/coverage_plan.md` стал единым: добавлен §2.1 «Перевод
  книги» и этап 0 (P0.1–P0.7) в план.
- Уточнён фактический статус перевода: гл. 2 готова (16/16 подразделов,
  ~12,8 тыс. слов); гл. 3 — §3.1–3.6.1.4 (печ. 63–130, ~20,7 тыс. слов),
  нет §3.7–3.14, прил. 3.1–3.3 и 16 рисунков `fig-3.8…3.23`; гл. 1 и
  приложения — заготовки; гл. 4–5 не начаты. Итого ~107 из 368 печ. стр.
- Затронуто: `book/` (новый каталог), `docs/reports/coverage_plan.md`,
  `AGENTS.md` (правило 10, навигация), `README.md`, `.opencode/memory/book-map.md`.
- Проверка: `make -C book` — PDF 101 стр. (совпадает по объёму с исходным);
  `make -C book check` — OK с предупреждениями о 16 отсутствующих рисунках.

### 2026-11-07 — Реестр покрытия книги и план недостающих разделов

- Что сделано: сверены с текстом книги (`pdftotext`) номера разделов,
  уравнений и печатных страниц; создан `docs/reports/coverage_plan.md` —
  матрица «раздел → статус → где реализовано → где описано → чем проверено»
  для гл. 4–5, перечень частично реализованного (runs «2 из 2», полное RL
  карт Шухарта, односторонние карты, оценивание `μ₀`) и план P1.1–P4.7
  с критериями готовности. Уточнено: реализованы 4 схемы из 12 (случай K)
  и 10 примеров из 23 (4.1–4.10); EWMA (§4.2.3, стр. 208–218), случай U
  (§4.4–4.5, стр. 253–307), §4.6–4.7 и гл. 5 — не реализованы.
- Затронуто: `docs/reports/coverage_plan.md` (новый), `docs/reports/README.md`,
  `README.md`, `.opencode/memory/book-map.md`, `AGENTS.md`.
- Проверка: `pdftotext -layout` по книге (разделы 4.2–4.8, ур. 4.1–4.25,
  примеры 4.1–4.23); `npc test --fast` — 302 passed, 19 deselected;
  `npc examples` — 10/10 `OK`.

### 2026-10-23 — Подбор `k` из сдвига (`design_k_from_shift`)

- Что сделано: добавлен публичный `design_k_from_shift(n, target_arl,
  delta, statistic=...)` в `utils/run_length_design.py`: `k* = E[Z_δ]/2`
  привязывается к решётке статистики, проверяются три соседних узла
  `k* ± step`, выбирается узел с `ARL_IC ≤` номинала и попаданием в `tol`,
  ближайший к `k*`; причина выбора — в `note`. `DesignResult` дополнен
  `k_star`, `lattice_step`, `candidates`. Оба CUSUM-ноутбука переведены на
  новый хелпер, `DELTA` возвращён к `1.5`, `K_REF` больше не литерал.
- Затронуто: `src/nonparametric_charts/utils/{run_length_design,__init__}.py`,
  `tests/test_run_length_design.py` (+4 теста), оба `notebooks/cusum_*`,
  `experiments/cusum/README.md`.
- Результат: `SN` `k*=6.065 → k=6, h=6, ARL_IC=409.0` (номинал на решётке
  недостижим); `SR` `k*=50.023 → k=49, h=46, ARL_IC=497.7` (округление до 50
  дало бы 410.9 — хуже по бюджету).
- Проверка: `pytest -q` — 314 passed; `flake8` по изменённым файлам чисто;
  ноутбуки исполнены `jupyter nbconvert --execute --inplace` из `notebooks/`.

### 2026-10-23 — Сверка CUSUM-карт с Excel-версией ноутбуков

- Что сделано: сверены `μ₀`, статистики `SN_i`/`SR_i` и накопленные суммы
  с файлом `1.0.3 … Построение контрольных карт CUSUM.xlsx` (листы
  `CUSUM-SN`, `CUSUM-SR`) на `data/data.csv` (`n = 14`, `m = 10`).
- Результат: `μ₀ = 0.323` и статистики подгрупп совпадают полностью; лист
  `CUSUM-SN` считает верно. В `CUSUM-SR` две ошибки формул: верхняя ветвь
  вычитает `$B$15` (H) вместо `$B$14` (k); нижняя опирается на `$AI`
  (верхнюю сумму) вместо `$AJ` и тоже на `$B$15`. Поэтому Excel рисует
  `SR⁺ = 33.5` и ложный сигнал на `t = 9`; правильный максимум `SR⁺ = 5.5`.
  Разные графики также из-за разных `(k, h)`: Excel SN `k=4.25, h=8`,
  SR `k=57.5, h=32.5`; ноутбук SN `k=6, h=6`, SR `k=49, h=46`.
- Затронуто: только `.opencode/memory/tasks-completed.md` (код не менялся).
- Проверка: `pytest tests/test_cusum_*.py tests/test_run_length.py` — 38 passed;
  точный `ARL` SN `(4.25, 8) = 587.2` подтверждён Монте-Карло (`≈588.3`).

### 2026-10-17 — Настройка агента под проект (по статье про Claude Code)

- Что сделано: `AGENTS.md` переписан как слой навигации + жёсткие правила;
  создана структура `.opencode/` — `rules/`, `memory/`, `skills/`, `templates/`,
  `agents/`, команда `wrap-up`; добавлен модуль стиля `src/nonparametric_charts/utils/plot_style.py`;
  `instructions` подключены в `.opencode/opencode.json`.
- Затронуто: `AGENTS.md`, `.opencode/**`, `src/nonparametric_charts/utils/plot_style.py`,
  `src/nonparametric_charts/base/base_chart.py`, `src/nonparametric_charts/utils/plotting.py`.
- Проверка: `poetry run python -c "from nonparametric_charts.utils.plot_style import apply_minimal_latex_style"`.

### 2026-10-17 — Приведение проекта к непараметрическому виду + тесты по примерам книги

- Что сделано:
  - `AGENTS.md`/`pyproject.toml`/`rules/reference.md`: описание проекта —
    непараметрические (distribution-free) одномерные карты, а не «многомерные».
  - Исправлен расчёт `a` в `SignChart` и `SignedRankChart`: наименьшее достижимое
    значение (перебор снизу вверх, чётность `n`/`S`), fallback — максимум (`n`/`S`).
    См. ADR-007.
  - Удалён `src/nonparametric_charts/charts/signed_rank_chartTTT.py` — дубликат старого `SignRankChart`.
    См. ADR-009.
  - Тесты переписаны по примерам книги: `tests/sign/` (4.1–4.3),
    `tests/signed_rank/` (4.4–4.5), `tests/test_control_constant_selection.py`;
    удалены параметрические тесты (`median/r/s/xbar`) и старый знаковый тест;
    фикстура `results_dir` сохраняет карты в `results/tests/`. См. ADR-008.
- Затронуто: `AGENTS.md`, `pyproject.toml`, `.opencode/rules/reference.md`,
  `.opencode/memory/*`, `src/nonparametric_charts/charts/sign_chart.py`,
  `src/nonparametric_charts/charts/signed_rank_chart.py`, `tests/**`.
- Проверка: `pytest` (не выполнен — нет сети для установки pandas/scipy/matplotlib;
  константы `a` сверены чистым Python-скриптом: sign n=1,8,10,14,16 → 1,8,10,12,14;
  SR n=4 → 10).

### 2026-10-17 — Единое имя `nonparametric-charts` (переименование ShCC → nonparametric-charts)

- Что сделано: имя проекта приведено к `nonparametric-charts` во всех местах —
  `pyproject.toml` (`name`), `AGENTS.md`, `.opencode/rules/reference.md`,
  `.opencode/memory/architecture-decisions.md`,
  `.opencode/skills/notebook-build/SKILL.md`, `tests/conftest.py`. Env-переменная
  `SHCC_COEFFICIENTS` → `NONPARAMETRIC_CHARTS_COEFFICIENTS`
  (`src/nonparametric_charts/base/base_chart.py`). Kernel `shcc-py` → `nonparametric-charts-py`.
  В `notebooks/signed_rank_chart_analysis.ipynb` исправлен устаревший сохранённый
  вывод (`~/Projects/nparametric-charts` → `~/repo/nonparametric-charts`).
  Локальный каталог переименован `noparametric-charts` → `nonparametric-charts`,
  `git remote set-url` обновлён. См. ADR-010.
- Затронуто: `pyproject.toml`, `AGENTS.md`, `.opencode/**`, `src/nonparametric_charts/base/base_chart.py`,
  `tests/conftest.py`, `notebooks/signed_rank_chart_analysis.ipynb`.
- Проверка: `grep -rni shcc` → пусто; `py_compile` base_chart.py/conftest.py — OK;
  JSON ноутбуков валиден. Репозиторий на GitHub нужно переименовать вручную.

### 2026-10-17 — Красивый вывод тестов (pytest-sugar)

- Что сделано: добавлен dev-зависимость `pytest-sugar` (`poetry add --group dev`);
  в `pyproject.toml` `[tool.pytest.ini_options]` добавлен
  `addopts = "-ra --durations=10"`. Прогон: 75 passed.
- Затронуто: `pyproject.toml`, `.opencode/rules/reference.md`.
- Проверка: `poetry run pytest` в псевдо-TTY — прогресс-бар, галочки,
  `Results (7.5s): 75 passed`, блок `slowest 10 durations`.

### 2026-10-17 — Подписи зон Вестерн-Электрик в единицах σ

- Что сделано: подписи зон на картах `SignChart`/`SignedRankChart` переведены на
  русский и выражены через σ (σ = a/3, т.к. контрольная граница a = 3σ):
  «Зона C (0…1σ)», «Зона B (1σ…2σ)», «Зона A (2σ…3σ)»; в легенде —
  «Граница зоны B (1σ)», «Граница зоны A (2σ)». Заодно убран наклон верхней
  подписи на инфоблок (инфоблок сжат до 3 строк, «Зона C» смещена с линии CL).
  Те же подписи в неиспользуемых `plotting.add_zones` и `BaseControlChart._add_zones`.
- Затронуто: `src/nonparametric_charts/charts/sign_chart.py`, `src/nonparametric_charts/charts/signed_rank_chart.py`,
  `src/nonparametric_charts/utils/plotting.py`, `src/nonparametric_charts/base/base_chart.py`.
- Проверка: `pytest -q` — 75 passed; графики `results/tests/example_4_{2,4}_*.png`
  перестроены и просмотрены (наложений подписей нет).

> Оговорка: подписи «через σ» — это соглашение `σ = a/3` (разметка), а не оценка
> истинного `SD` статистики (`SD(SN)=√n`, `SD(SR)=√(n(n+1)(2n+1)/6)`); см. ADR-011.

### 2026-10-17 — Ноутбуки пересобраны: без примеров, с проверкой возможностей и теории

- Что сделано: оба ноутбука (`notebooks/sign_chart_analysis.ipynb`,
  `notebooks/signed_rank_chart_analysis.ipynb`) пересобраны по каркасу:
  - убраны разделы с численными примерами книги (4.1–4.5) — теперь они только в
    `tests/sign/`, `tests/signed_rank/`; в шапке ноутбука — ссылка на тесты;
  - вместо локальных ре-реализаций — раздел «Возможности класса» с реальным
    публичным API (`calculate_limits`, `compare_approaches`, `get_sn_table`/
    `get_sr_table`, `get_sign_matrix`/`get_signed_rank_matrix`,
    `calculate_sign_test`/`calculate_signed_rank_test`, `get_violations`,
    `get_summary`, `plot`, `plot_comparison`); данные — через
    `DataLoader`/`DataPreprocessor`;
  - добавлен раздел «Проверка теории»: моменты `SN`/`SR`/`T+` пересчитаны
    независимо и сверены с табл. 4.1 (стр. 193) и табл. 4.3 (стр. 200);
    добавлены capability-check инварианты карты;
  - для SR — раздел проверки симметрии (обязательное условие).
- Найдено при сверке: книга для n=13 печатает `FAR=0.002`, `ARL=500`, что
  получается из округления хвоста `P(T13+ ≥ 86)=0.0012207 → 0.001` (табл. B);
  точные значения — `FAR=0.002441`, `ARL≈410`. Отражено в ноутбуке.
- Затронуто: `notebooks/*.ipynb` (сгенерированы скриптом
  `/tmp/opencode/build_notebooks.py`, затем исполнены `nbconvert --execute`).
- Проверка: оба ноутбука исполнены без ошибок (`jupyter nbconvert --execute`),
  инварианты карт — все `[OK]`.

### 2026-10-17 — TeX-отчёты по границам SN и SR (+ разбор отчёта с таблицей UCL)

- Что сделано: два самодостаточных документа в `docs/`:
  - `sn_bounds_theory.tex` — теория Shewhart-SN, вывод `a`
    (§4.2.1.1, стр. 189–196), формула хвоста, примеры (n=1,5,10,20),
    таблица `n=1..20`, 3 графика (pgfplots), код;
  - `sr_bounds_theory.tex` — теория Shewhart-SR (§4.2.1.2, стр. 196–202),
    чётность `SR ≡ S (mod 2)`, точное распределение перебором `2^n`,
    примеры (n=4,5,13), таблица `n=2..20`, 3 графика, код;
    плюс отдельный раздел «Разбор предоставленного отчёта» с таблицей 2:
    показано, что статистика/распределение совпадают, а расхождение —
    в критерии (`Pr(ψ≥UCL)≈0.05` против `FAR₀/2=0.00135`, ~37×) и в
    трактовке одностороннего хвоста как FAR двусторонней карты (занижение
    вдвое). Разобран `n=14` (книжное `a=91` против `UCL=53`).
  - `docs/Makefile` — сборка `pdflatex` (T2A + babel russian); вспомогательные
    файлы складываются в `docs/reports/build/`, готовые PDF копируются в `docs/`.
    Цель `make clean` удаляет только `build/` и два собственных PDF и
    **не трогает** исходные PDF (`chakraborti_*.pdf`, `Klyachkin_*.pdf`).
    (Первый вариант `clean` с `rm -f *.pdf` случайно удалил эти
    первоисточники; восстановлены `git restore -- docs/`, цель переписана.)
- Решение по графике: пользователь выбрал pgfplots (самодостаточно, без
  внешних картинок) и сборку Makefile; движок — `pdflatex` (XeLaTeX в
  окружении без собранного формата `xelatex.fmt`; кириллица через T2A).
  Графики — минималистичный LaTeX-стиль (без сетки, тонкие линии, один
  акцент), координаты зашиты макросами `\def` (сгенерированы Python).
- Оговорка про код: `listings` под pdflatex не переваривает кириллицу в
  листингах, поэтому код в документах приведён с англоязычными
  комментариями, а пояснения — в тексте.
- Затронуто: `docs/sn_bounds_theory.tex`, `docs/sr_bounds_theory.tex`,
  `docs/Makefile`, `docs/*.pdf`.
- Проверка: `make` собирает оба PDF без ошибок и без `Overfull`.

### 2026-10-17 — Разделы «Режимы выбора константы a» в отчётах SN и SR

- Что сделано: в оба TeX-отчёта добавлен раздел «Режимы выбора константы a»
  (после «Расчёт a», перед примерами/итогами):
  - обзорная таблица трёх режимов (`conservative`/`symmetric`/`nearest`);
  - формулы (уравнения для `a_cons`, `a_sym`, `a_near`, `P(|S|≥a)=2P(S≥a)`);
  - листинг кода трёх `_calc_a_*` + `compare_approaches`;
  - таблица сравнения режимов (`SN: n=1..20`, `SR: n=2..20`) с колонкой
    «чётность» (достижимо ли `a_near`);
  - пример `n=14` с кандидатами по режимам (SN: 12/14/10 и 7/9;
    SR: 91/93/89 и 62/60) + FAR/ARL;
  - два графика: критерий `nearest` (`P(|SN|≥a)`/`P(|SR|≥a)` и линия α)
    и сравнение режимов `a(n)`;
  - подраздел «Замечания по режимам».
- Ключевые выводы, зафиксированные в документах:
  - `symmetric` **тождественно** `conservative` для всех n (фактически
    два режима, а не три);
  - `nearest` для всех n возвращает **недостижимое** значение (чужой
    чётности), т.к. перебирает все целые без учёта чётности:
    SN n=14 → 7 (эквивалент 8), SR n=14 → 62 (эквивалент 63).
- Инструмент: `docs/reports/scripts/gen_coords.py` — детерминированный генератор
  координат/строк таблиц (то, что предлагалось ранее). Координаты
  по-прежнему зашиты макросами `\def` в сами `.tex` (документы
  самодостаточны).
- Добавлено в преамбулы: `\DeclareMathOperator*{\argmin}{arg\,min}`.
- Затронуто: `docs/sn_bounds_theory.tex`, `docs/sr_bounds_theory.tex`,
  `docs/reports/scripts/gen_coords.py` (новый), `docs/*.pdf`.
- Проверка: `make` → SN 9 стр., SR 11 стр., без ошибок и без `Overfull`;
  страницы с новыми таблицами/графиками просмотрены.

### 2026-10-18 — Отчёт о верификации SN-карты и сверка с R (npSPC, qcr)

- Что сделано: создан новый отчёт `docs/reports/sn_verification.tex` (9 стр.) строго по
  девяти пунктам плана пользователя: цель и задачи; математический базис;
  архитектура; обзор R-реализаций; сравнительная оценка; перекрёстный опыт;
  результаты и рекомендации; заключение; приложения. Первый в проекте отчёт со
  списком сокращений; англицизмы в прозе вычищены (код и имена пакетов —
  в исходном написании).
- Среда R установлена **без прав суперпользователя**: `micromamba` (Arch, sudo
  по паролю) → conda-forge `r-base` 4.6.1 в `/tmp/opencode/renv`.
  Пакет `npSPC` (нет в CRAN; репозиторий `CER-UFBA/npSPC`, функция
  `shewhart_sn`) собран из исходников. `qcr` 1.4 — из исходников; его
  обязательная зависимость `fda.usc` в conda-forge отсутствует, но собрана из
  скачанных исходников CRAN (загрузки через `install.packages` срывались,
  помог `curl` + `R CMD INSTALL`; для Фортрана поставлен conda `gfortran`).
- Ключевые результаты сверки:
  - `shewhart_sn` трактует `far` как **односторонний** порог: цель
    `P(T≥q)<far`. Поэтому при `far=0.0027` его границы совпадают с книжными
    всюду, кроме `n=13,16,19` (там они ниже: 11 vs 13, 12 vs 14, 13 vs 15), а
    фактический ЧЛТ доходит до ≈0.0054. При `far=0.00135` правило npSPC даёт
    ровно книжные границы при всех проверенных `n`.
  - Перекрёстная проверка на **одних** данных (`n=16`, `m=3000`, сдвиг с
    2001-й подгруппы): значения `SN` и метки сигналов совпали полностью; до
    сдвига npSPC дал 14 ложных тревог на 2000 подгрупп, наша граница — 1.
  - Опыт Монте-Карло (500 000 подгрупп) подтвердил точную биномиальную
    теорию.
  - Самодельная реализация с нормальной аппроксимацией `ceiling(z√n)`
    занижает границы (при `n=16` даёт 12 вместо 14) и завышает ЧЛТ.
  - В `qcr` классической знаковой карты нет: непараметрические функции
    `npqcs.*` многомерны и основаны на глубине данных; проверочный вызов
    `npqcs.r` прошёл.
- Новые файлы: `docs/reports/sn_verification.tex`/`.pdf`,
  `docs/reports/experiments/{sn_analysis.py, cross_validation.R, cross_check.py,
  custom_sign_chart.R, qcr_check.R, gen_figdata.py}`.
- Правки: `docs/Makefile` (+ цель `snver`, + `sn_verification.pdf`),
  `.gitignore` (+ `docs/reports/experiments/data_cross*.csv`).
- Проверка: `make` → три PDF (SN 9, SR 11, сверка 9), без ошибок и без
  `Overfull`; исходные PDF (`chakraborti_*`, `Klyachkin_*`) целы.
- Замечание: `notebooks/sign_chart_analysis.ipynb` и
  `docs/ref/1-s2.0-...pdf` — не мои изменения этой задачи, не трогал.

### 2026-10-18 — Отчёт SN-верификации: методы `a`, эксперимент по режимам, переименование

- Согласование обозначений: `c_value` → `a_value`, `_calculate_c_value` →
  `_calculate_a_value`, ключ `control_limits['c_value']` → `['a_value']` — в
  `src/nonparametric_charts/charts/sign_chart.py`, `src/nonparametric_charts/charts/signed_rank_chart.py`, трёх тестах,
  обоих ноутбуках и в `docs/reports/sn_verification.tex` («исправь параметры в коде»).
- В `docs/reports/sn_verification.tex`:
  - перенесён и адаптирован раздел «Методы выбора константы `a`» (из удалённого
    `sn_bounds_theory.tex`): формулы `a_cons` (eq:acons), `a_sym=a_cons`
    (eq:asym), `a_near` (eq:anear), точный хвост (eq:sntail); таблица режимов
    `n=1..20`; графики `a(n)`, достигнутый `FAR(n)`, критерий `nearest` при
    `n=14`; листинг трёх `_calc_a_*`;
  - разграничены «точный расчёт» (замкнутая биномиальная формула) и «численный
    эксперимент» (Монте-Карло, `N=500000`, стандартная ошибка ≤0.0007);
  - добавлен подраздел «Сводный эксперимент по методам» (`n=13,16,19`) с
    таблицами и выводом «что лучше»;
  - «Преимущества» и «Направления развития» — сплошным текстом (без списков);
  - «Независимые реализации» → «Реализации средствами базового R» + пояснение;
  - исправлено `ALR_0`→`ARL_0`; нормировка через `ARL_0=1/FAR_0≈370`.
- Сводный эксперимент (одни данные, `m=3000`, сдвиг с 2001-й, +1 SD):
  `conservative`=`symmetric`; `npSPC` при `far=0.00135` совпадает с нашим
  правилом при всех трёх `n`; при `far=0.0027` границы ниже (ложных тревог на
  `n=16`: 6 против 2); `nearest` (`α=0.05`) дал 136 ложных тревог — в СУП
  непригоден. Пакет вызывается через `shewhart_sn`, границы извлекаются
  перехватом внутреннего `plot_chart` (функция возвращает только ARL).
- Новые файлы: `docs/reports/experiments/modes_experiment.py`,
  `docs/reports/experiments/mode_comparison.R`, txt-инструкции
  `docs/reports/experiments/00_ENVIRONMENT.txt` и `01..06_*.txt` (установка R и
  пошаговое воспроизведение каждого опыта).
- Удалён `docs/sn_bounds_theory.tex`/`.pdf` (содержание перенесено). Обновлены
  `docs/Makefile` (`TARGETS`, цели `sr`/`snver`), `docs/reports/scripts/gen_coords.py`,
  `.gitignore` (`data_modes_*.csv`, `modes_*.csv`).
- Проверка: `poetry run pytest -q` → 75 passed; `make` → SR 11, верификация
  15 стр., без ошибок и без `Overfull`; исходные PDF целы.

### 2026-10-18 — Режим `symmetric` = нормальная аппроксимация; отчёт и опыты SR

- **ADR-012.** Переопределён `_calc_a_symmetric` как нормальная аппроксимация
  сразу в обеих картах: `a₀=⌈z_{1−FAR₀/2}·SD⌉` (`SD(SN)=√n`,
  `SD(SR)=√(n(n+1)(2n+1)/6)`), подъём до достижимой чётности, зажим `a≤n`/`a≤S`.
  Идентификатор `approach='symmetric'` и обратная совместимость сохранены;
  подпись — «Симметричный (нормальная аппроксимация)» (`APPROACH_LABELS`).
  Обновлены докстринги модулей/классов/методов обеих карт.
- **SR:** `_sr_distribution` переведён с перебора `2^n` на ДП-свёртку
  (`O(n·S)`, эквивалент перечисления) — распределение доступно при `n≳30`,
  тесты ускорились (119 passed, ~8.8 с).
- **Тесты:** `tests/test_control_constant_selection.py` — разделены
  «консервативный» и «нормальная аппроксимация», добавлены проверки
  `symmetric` для SN (`n=1..30`) и SR (`n=2..20`).
- **Теория:** `docs/sr_bounds_theory.tex` — таблица режимов, пример `n=14`
  (`sym`=97 против `cons`=91), графики (`\srASym`, `\srFARSym`), листинг,
  замечания переписаны под нормальную аппроксимацию; генератор
  `docs/reports/scripts/gen_coords.py` обновлён.
- **Новый отчёт `docs/reports/sr_verification.tex` (15 стр.)** — аналог SN-отчёта:
  мат.основы (статистика, допущение симметрии / Case K, моменты, ДП-свёртка),
  методы выбора `a`, реализация `SignedRankChart`, реализации на R
  (`npSPC`, `qcr`, базовый R), сопоставление, вычислительный эксперимент
  (перекрёстная проверка, FAR, мощность, анализ расхождений, сводка по
  методам), результаты/заключение/приложения. Макросы графиков —
  `docs/reports/sr_macros.tex` (генерируется `sr_gen_figdata.py`).
- **Новые опыты `docs/reports/experiments/sr/`:** `sr_analysis.py` (ДП-распределение,
  правила PR/`npSPC`, мощность свёрткой и Монте-Карло, время),
  `sr_cross_validation.R` + `sr_cross_check.py` (SR совпал с R: `True`;
  `npSPC` exact `a`=108 против нашего 110), `sr_custom.R`, `sr_qcr_check.R`,
  `sr_modes_experiment.py` + `sr_mode_comparison.R`, `sr_gen_figdata.py`,
  инструкции `01..06`. Ключевые факты: `npSPC` exact берёт **квантиль**, а не
  консервативную границу (его FAR может быть `> FAR₀`); `npSPC`
  (`exact=FALSE`) по эффективной границе совпадает с нашим `symmetric`;
  при малых `n` асимптотическая граница `npSPC` превышает `S`.
- **Ноутбуки** SN/SR: текст о `symmetric` поправлен, оба перезапущены
  (метки и числа обновлены).
- **Сборка:** `docs/Makefile` — цель `srver`, `TARGETS` из трёх PDF, правило
  генерации `sr_macros.tex`. Проверка: `poetry run pytest -q` → 119 passed;
  `make` → три PDF без ошибок, без `Overfull` и без `undefined`.

### 2026-10-18 — Переименование режимов: `conservative`→`exact`, `symmetric`→`normal`

- **ADR-013.** Имена режимов приведены к реальному методу: `conservative` →
  `exact` (точное распределение, критерий `FAR₀/2`), `symmetric` → `normal`
  (нормальная аппроксимация); `nearest` без изменений. Приватные методы
  `_calc_a_exact` / `_calc_a_normal`. Подписи — «Точный (консервативный, FAR₀)»
  и «Нормальная аппроксимация». `ApproachType = Literal['exact','nearest','normal']`,
  значение по умолчанию `approach='exact'`.
- **Обратная совместимость:** `APPROACH_ALIASES` и `normalize_approach`
  (`conservative→exact`, `symmetric→normal`) с `DeprecationWarning` в
  `__init__` и `calculate_limits` обеих карт.
- **Обновлено:** код обеих карт, `tests/test_control_constant_selection.py`
  (имена тестов и вызовы), скрипты `docs/reports/experiments/{sn,sr}/*` и
  `docs/reports/scripts/gen_coords.py`, отчёты `docs/{sn_verification,sr_verification,
  sr_bounds_theory}.tex` (идентификаторы, подписи, легенды, листинги,
  исправлен абзац про обратную совместимость), ноутбуки SN/SR (перезапуск).
- **Проверка:** `poetry run pytest -q` → 119 passed; `make` — три PDF чисто;
  ноутбуки перезапущены без ошибок.
- **Дополнение (§2.6 SN):** в `docs/reports/sn_verification.tex`, подраздел «Фазы I и II
  и вычислительная сложность», добавлено описание режима `normal` (граница —
  замкнутая нормальная аппроксимация `O(1)` + одна проверка хвоста `O(n)`,
  суммарно `O(n)` против `O(n²)` у `exact`/`nearest`) и строка замера в
  `tab:time` (`n=2..100`, режим `normal` ≈ 0.03 с; `exact` 0.24, `nearest` 0.74).
  Ручные правки пользователя (вставка «…или «хвост»» в §1.3) сохранены.
- **Правка §5.2 SN (мощность при сдвиге):** убрана наукообразная и размытая
  формулировка «точный расчёт / точный ответ / проверка формулы методом
  Монте-Карло». Введены «аналитический расчёт» (замкнутая биномиальная формула
  `T_i ~ Bin(n,p)`, `p=Φ(δ)`, пороги `u=⌈(n+a)/2⌉`, `l=⌊(n−a)/2⌋`) и «Проверка
  методом Монте-Карло» (независимая имитация). Подпись `tab:montecarlo` →
  «Проверка аналитической вероятности сигнала методом Монте-Карло (n=16,
  N=5·10⁵)»; столбцы `FAR, …` → `P, Монте-Карло` / `P, аналитически` (строки со
  сдвигом — это вероятность обнаружения, а не FAR). Сборка чисто, `Overfull` 0.
- **Правка §5.3 SN (анализ расхождений):** убран размытый вход «Расхождение
  обусловлено интерпретацией `far`». Введена рамка «две независимые причины»
  и заголовки `\paragraph`: «Трактовка параметра `far`» (npSPC задаёт `far` как
  вероятность одного хвоста; правило `eq:rule` нормирует двустороннюю FAR,
  поэтому значению пакета `far` отвечает наша `FAR₀=2·far`; при `far=0.00135`
  границы совпадают для `n=1..20`) и «Дискретность точной границы» (нормальная
  аппроксимация `⌈z√n⌉`, `z=z_{1−FAR₀/2}`, не учитывает чётность/достижимость).
  Таблица `tab:limits` переделана: явные заголовки `a_exact` / `FAR_exact` /
  `a_npSPC` / `FAR_npSPC` / `a_near` / `FAR_near`, добавлены столбцы
  `FAR_exact` и `FAR_near`, подпись
  исправлена (было «`n=1..20`», а строки выборочные). Сборка чисто, `Overfull` 0.

### 2026-10-19 — Установка пяти внешних навыков агента (skills.sh)

- **Что сделано:** установлены сторонние навыки через CLI экосистемы skills.sh
  (`npx skills add`, проектный уровень, `-a opencode`):
  - `obra/superpowers` — все 15 навыков методологии (brainstorming,
    writing-plans, test-driven-development, systematic-debugging и т. д.);
  - `OthmanAdi/planning-with-files` — 6 навыков (базовый + языковые варианты
    `-ar/-de/-es/-zh/-zht`);
  - `blader/humanizer` — удаление признаков ИИ-текста;
  - `Egonex-AI/Understand-Anything` — 9 навыков `understand-*` (граф знаний по
    коду);
  - `poteto/noodle` (`-s adversarial-review`) — адверсариальное кросс-модельное
    ревью. Источник `pedronauck/skills` из каталога skills.sh оказался устаревшим
    (навык из репозитория удалён), поэтому взят первоисточник.
  Итог: `.agents/skills/` (32 навыка) + корневой `skills-lock.json`.
  См. ADR-015.
- **Затронуто:** `.agents/skills/**`, `skills-lock.json`,
  `.opencode/memory/tasks-completed.md`, `.opencode/memory/architecture-decisions.md`.
- **Проверка:** `npx skills ls`; OpenCode зарегистрировал все навыки
  (появились в списке доступных), кастомные `.opencode/skills/` (book-lookup,
  notebook-build, style-check) не тронуты.

### 2026-10-19 — Реорганизация `docs/`: `ref/` (источники) и `reports/` (отчёты)

- **Что сделано:** каталог `docs/` разделён на две части:
  - `docs/ref/` — источники: `chakraborti_*.pdf`, `Klyachkin_*.pdf`,
    `1-s2.0-*.pdf` (статья);
  - `docs/reports/` — отчёты и всё для сборки: `sn_verification.tex/.pdf`,
    `sr_verification.tex/.pdf`, `sr_macros.tex`, `Makefile`, `build/`,
    `scripts/`, `experiments/sn|sr/`.
  Пути внутри отчётов/опытов приведены к виду «от корня репозитория»
  (`docs/reports/experiments/...`); из `Makefile` убран мёртвый таргет
  `sr_bounds_theory.pdf` (файл удалён), `cd ..` → `cd ../..`.
  См. ADR-016.
- **Затронуто:** `docs/**` (перенос), `AGENTS.md`, `.opencode/rules/reference.md`,
  `.opencode/rules/sources.md`, `.opencode/skills/book-lookup/SKILL.md`,
  `.opencode/memory/book-map.md`, `.gitignore`, `.tex`-отчёты, скрипты опытов.
- **Проверка:** `cd docs/reports && make` — оба PDF собраны без ошибок;
  греп по старым путям (`docs/experiments|scripts|sn_verification|…`) пуст.

### 2026-10-19 — Проект стал устанавливаемым пакетом (pip + poetry)

- **Что сделано:** по требованию пользователя `nonparametric-charts` теперь
  ставится и через `poetry`, и через `pip`:
  - код переведён в стандартную **src-layout**: `src/base|charts|utils` →
    `src/nonparametric_charts/{base,charts,utils}` (через `git mv`, история
    сохранена);
  - добавлены `__init__.py`: пакетный (публичный API `SignChart`,
    `SignedRankChart`, `BaseControlChart`, `__version__`) и в `base`/`charts`;
  - `pyproject.toml`: вместо `package-mode = false` —
    `[tool.poetry] packages = [{ include = "nonparametric_charts", from = "src" }]`;
    сборка — `poetry-core` (PEP 517), читается и `pip`.
  См. ADR-017 (заменяет ADR-002).
- **Импорты:** `from src.*` → `from nonparametric_charts.*` в `src/`, `tests/`,
  скриптах `docs/reports/experiments/*` и `docs/reports/scripts/*`; ноутбуки
  добавляют `../src` в `sys.path`, тесты — `src` (в `conftest.py`), чтобы
  работать и без установки.
- **Документация:** обновлены `AGENTS.md` (жёсткое правило №6, дерево, env),
  `.opencode/rules/reference.md` (дерево, env, pip), `plot-style.md`,
  `notebook-style.md`, навыки `notebook-build`/`style-check`/`book-lookup`,
  шаблоны, агенты, отчёт `sr_verification.tex` (пути модулей; экранированы
  подчёркивания в `\texttt`).
- **Проверка:** `poetry run pytest -q` → 119 passed; `poetry build` и
  `poetry run pip wheel --no-deps .` — wheel со всем пакетом и
  `coefficients.json`; импорт пакета проверен из корня и из `notebooks/`;
  `cd docs/reports && make` собирает оба PDF; ноутбуки — валидный JSON.

---

### 2026-10-19 — Разделение: `tests/` — код, `examples/` — примеры, `experiments/` — опыты

- **Что сделано:** проверка примеров книги вынесена из `tests/` в новый корневой
  `examples/` (5 скриптов печатают консольный отчёт, сверяют значения с книгой
  и сохраняют графики в `results/examples/`); `tests/` очищен до тестов кода —
  переписан `conftest.py`, добавлен `tests/test_charts.py`; опыты перенесены из
  `docs/reports/experiments/` в корневой `experiments/` (пути внутри обновлены до
  корня репозитория). См. ADR-018.
- **Затронуто:** `examples/**` (новый), `tests/` (удалены `sign/`, `signed_rank/`),
  `experiments/**` (перенос), `docs/reports/Makefile`, `docs/reports/*.tex`,
  `.gitignore`, `AGENTS.md`, `.opencode/rules/reference.md`.
- **Алиасы запуска:** entry point `npc` (`[project.scripts]`,
  `src/nonparametric_charts/cli.py`) — `npc test`, `npc examples`,
  `npc experiment {sn|sr|all}`; работают и через pip, и через poetry.
- **Проверка:** `poetry run pytest -q` → 111 passed;
  `poetry run python examples/run_all.py` → все 5 примеров совпали с книгой;
  `npc test`, `npc examples`, `npc experiment --list`/`sn` проверены.
- **Примечание:** ноутбуки не трогались (по просьбе), в шапках `notebooks/*.ipynb`
  остались ссылки на старые `tests/sign|signed_rank/` — обновить при следующей
  правке ноутбуков.

---

### 2026-10-19 — Единый строгий стиль вывода экспериментов

- **Что сделано:** консольный вывод и инструкции `experiments/**` приведены к
  строгому единому виду по требованию пользователя:
  - аббревиатуры только английские: `FAR`, `ARL`, `MRL`, `FA(IC)`, `delay`;
  - убраны «наш расчёт», «наше правило», «Pсигн», «ложн.трен.», «ЧЛТ», «СДС»;
  - методы называются нейтрально: `exact`, `normal`, `nearest(α=…)`,
    `normal(approx)`, `npSPC(far=…)`, `npSPC-exact/asym`;
  - условия задаются явно: `IC`, `δ = 1σ` (сдвиг медианы в σ);
  - заголовки секций конкретизируют, что именно проверяется
    (`FAR: теория vs Монте-Карло`), вместо «проверка точных значений»;
  - «книжное правило» в комментариях R → `exact`.
  Затронуты `sn_analysis.py`, `sr_analysis.py`, `cross_check.py`,
  `sr_cross_check.py`, `modes_experiment.py`, `sr_modes_experiment.py`,
  `custom_sign_chart.R`, `sr_custom.R` и инструкции `01/02/03/05_*.txt`.
- **Проверка:** запущены `sn_analysis.py`, `sr_analysis.py`, обе кросс-проверки —
  вывод читается, значения прежние (совпадение SN/SR Python↔R: True).
  Скрипты с R (`03_custom_*`, `05_modes_*`) не запускались: R в окружении нет;
  правки там только в заголовках/формате вывода.
- **Примечание:** прозу отчётов `docs/reports/{sn,sr}_verification.tex`
  («наша реализация», «нормальная аппроксимация», строки таблиц «наша: exact»)
  не трогали — по решению пользователя отчёты оставлены как есть.

### 2026-10-19 — Процедура построения новой карты + старт CUSUM (§4.2.2)

- **Что сделано:** оформлен межсессионный порядок постройки новых карт и заведён
  рабочий документ под CUSUM (см. ADR-019).
  - команда `.opencode/commands/new-chart.md` — этапы 0–12 с микро-этапами, шлюзами
    (`book-checker`, `style-check`, `adversarial-review`, `humanizer`) и сессионным
    протоколом;
  - шаблон `.opencode/templates/chart-plan.md` — рабочий документ карты
    (шапка, Definition of Done, досье, архитектура, план, журнал, риски);
  - починен `.opencode/templates/new-chart.md`: чек-лист `tests/<name>/` → `examples/`
    (+ `README`/`run_all`), добавлены ссылки на `/new-chart` и рабочий документ;
  - `AGENTS.md`: строки навигации на команду и рабочие документы карт.
- **CUSUM (§4.2.2):** создан `docs/reports/cusum_plan.md` с досье §4.2.2 (стр. 202–208)
  и рабочими примерами §4.3.2 (стр. 229–243): формулы ур. 4.7–4.12, подбор `(h,k)`,
  Марков/симуляция, таблица примеров 4.6–4.10. Найдена **опечатка книги** в ур. 4.11
  (нижняя CUSUM-SR напечатана с `− k`; пример 4.9, стр. 237, использует `+ k`).
- **Затронуто:** `.opencode/commands/new-chart.md` (новый),
  `.opencode/templates/{chart-plan,new-chart}.md`, `AGENTS.md`,
  `docs/reports/cusum_plan.md` (новый), `.opencode/memory/*`.
- **Проверка:** текст книги выписан через `book-lookup` (печ. 202–208, 229–243);
  ур. 4.11 сверено с примером 4.9. Код/тесты не трогались.
- **Далее:** этап 0 — согласовать объём (CUSUM-SN и/или CUSUM-SR), проверить внешние
  реализации R для будущей кросс-валидации.

### 2026-10-19 — CUSUM-SN: ядро (фаза 3a)

- **Что сделано:** реализована CUSUM-карта по знакам (см. ADR-020).
  - `src/nonparametric_charts/utils/statistics.py` (`sign_counts`, `sign_statistic`) —
    общая знаковая статистика; `SignChart` делегирует ей расчёт знаков.
  - `src/nonparametric_charts/charts/cusum_sign_chart.py::CusumSignChart`:
    рекурсии `SN_t⁺ = max(0, SN_{t−1}⁺ + SN_t − k)` и
    `SN_t⁻ = min(0, SN_{t−1}⁻ + SN_t + k)` (ур. 4.7–4.8), счётчики `N⁺`/`N⁻`,
    правило первого сигнала (`≥ h` / `≤ −h`), `plot`, `get_summary`.
    `control_limits = {CL: 0, UCL: +h, LCL: −h, k, h, ...}`.
  - экспорты: `charts/__init__.py`, `utils/__init__.py`, `src/nonparametric_charts/__init__.py`.
  - тесты `tests/test_cusum_sign_chart.py` (9 тестов) по примерам 4.6 и 4.7.
- **Расширение:** объём первой итерации — только `CUSUM-SN` (решение пользователя);
  `CUSUM-SR` — следом на той же архитектуре.
- **Проверка:** `poetry run pytest -q` → **120 passed** (было 111; +9).
  Шлюз `book-checker`: расхождений нет; пример 4.6 воспроизводится точно
  (`t = 28`, `N⁺ = 6`), пример 4.7 — без сигнала.
- **Далее:** фаза 3b — распределение длины серии (Марков, пример 4.8) и подбор `h`
  под `ARL_IC` (сверка с рис. 4.5: `n=10, k=6, h=4 → ARL_IC≈500`).

### 2026-10-19 — CUSUM-SN: примеры книги (этап 4)

- **Что сделано:** добавлены скрипты проверки примеров книги:
  - `examples/example_4_6_cusum_sn_individual.py` — данные табл. 4.5, `k=0.5`, `h=3`;
    сверка `SN_t`, `SN_t⁺`, `N⁺` и сигнала (`t = 28`, `SN_t⁺ = 3`, `N⁺ = 6`,
    оценка сдвига `28 − 6 = 22`).
  - `examples/example_4_7_cusum_sn_subgrouped.py` — данные табл. 4.6, `n=10`,
    `k=2`, `h=8`; сверка обеих ветвей и счётчиков; сигнала нет.
  - `examples/README.md` — добавлены строки примеров 4.6 и 4.7.
- **Проверка:** `poetry run python examples/run_all.py` и `npc examples` —
  все **7** примеров совпали с книгой (было 5).
- **Далее:** фаза 3b (RL/подбор `h`) или этап 5 (ноутбук).

### 2026-10-19 — Единый академический стиль всех графиков

- **Что сделано:**
  - `utils/plot_style.py` переписан как единственный источник **семантических
    ролей** цвета: `INK`, `ACCENT`, `ALERT`, `CENTER`, `LIMIT`, `WARNING`,
    `ZONE_LINE`, `ZONE_FILL`, `GRID`, `PALETTE`; добавлены `ROLE_STYLES` и
    помощник `hline(ax, y, role, ...)`. Шрифт/размеры/рамки — в rcParams.
  - `base/base_chart.py` и `utils/plotting.py`: контрольные линии, зоны и
    подписи значений переведены на роли (CL — серый, границы — тёмно-серые,
    зоны — тонкие серые, нарушения — единый `ALERT`).
  - `charts/{sign,signed_rank,cusum_sign}_chart.py`: убраны `crimson`/`red`/
    `green`/`gold`/`darkorange`/`steelblue`/`forestgreen`, хардкод
    `fontsize`/`fontweight`; общий акцент `ACCENT` для всех карт; нижняя ветвь
    CUSUM — из `PALETTE`; `plot_comparison` — из `PALETTE`.
  - Примеры 4.3/4.5: UWL/LWL через `hline(..., "warning")`.
  - Ноутбук `signed_rank_chart_analysis.ipynb`: гистограмма/линии — роли.
  - TeX-отчёты: `\definecolor` приведены к палитре Python.
  - Правило `.opencode/rules/plot-style.md` дополнено таблицей ролей и запретом
    «сырых» цветов.
  - По запросу: границы получили сдержанный кирпичный `LIMIT`; легенда — в
    рамке, компактная (2 колонки, `loc='best'`), блок данных — «как есть» в
    правом верхнем углу (прозрачный патч не даёт легенде его перекрыть);
    включён `usetex=True` с `T2A`/`babel russian`, все подписи,
    включая кириллицу, набираются LaTeX-ом через `math_text()`.
  - CUSUM-SN и CUSUM-SR: подписи значений на **обеих** ветвях
    (положительные — сверху, отрицательные — снизу, нулевые — тоже,
    совпадающие нули одной подписью); добавлен запас сверху,
    чтобы блок данных не закрывал точки и подписи.
- **Проверка:** `poetry run pytest -q` → **120 passed**;
  `poetry run python examples/run_all.py` → все **7** примеров совпали.
- **См.:** ADR-021.

### 2026-10-19 — CUSUM-SR: ядро (этап 3) и пример книги 4.9 (этап 4)

- **Что сделано:** реализована CUSUM-карта по знаковым рангам (см. ADR-022).
  - `utils/statistics.py` — `signed_rank_details` / `signed_rank_statistic`
    (общая знаково-ранговая статистика); `SignedRankChart._calculate_sr_for_row`
    делегирует утилите (как `SignChart` делегирует знаковую).
  - `charts/cusum_signed_rank_chart.py::CusumSignedRankChart` — рекурсии
    `SR_t⁺ = max(0, SR_{t−1}⁺ + SR_t − k)` и
    `SR_t⁻ = min(0, SR_{t−1}⁻ + SR_t + k)` (ур. 4.10–4.11), счётчики `N⁺`/`N⁻`,
    правило первого сигнала, `plot`, `get_summary`; `control_limits` =
    `{CL: 0, UCL: +h, LCL: −h, k, h}`. По умолчанию `k = 3`, `h = 8` (пример 4.9).
    Опечатка книги (ур. 4.11: печатное `− k`) учтена — используем `+ k` по
    примеру 4.9 (стр. 237) и параллели с ур. 4.8.
  - экспорты: `charts/__init__.py`, `utils/__init__.py`,
    `src/nonparametric_charts/__init__.py`.
  - тесты `tests/test_cusum_signed_rank_chart.py` (11 тестов по примеру 4.9);
    пример `examples/example_4_9_cusum_sr.py` + строка в `examples/README.md`.
- **Проверка:** `poetry run pytest -q` → **131 passed** (было 120; +11);
  `poetry run npc examples` → все **8** примеров `OK`; график сверен с рис. 4.16.
- **Далее:** фаза 3b — RL (Марков, примеры 4.8/4.10) и подбор `h` под `ARL_IC`.


### 2026-10-19 — Имена примеров 4.1–4.5: добавлен тип карты

- **Что сделано:** скрипты примеров 4.1–4.5 назывались без типа карты
  (`example_4_1_individual.py`, `example_4_2_subgrouped.py`,
  `example_4_3_runs_2of2.py`, `example_4_4_signed_rank.py`,
  `example_4_5_runs_2of2.py`) — по имени нельзя было понять, какая карта.
  Переименованы по единому шаблону `example_<номер>_<тип>_<вариант>.py`,
  совпадающему с именем сохраняемого PNG:
  - `example_4_1_shewhart_sn_individual.py` — Shewhart-SN, n = 1;
  - `example_4_2_shewhart_sn_subgrouped.py` — Shewhart-SN, n = 10;
  - `example_4_3_shewhart_sn_runs_2of2.py` — Shewhart-SN + «2 из 2»;
  - `example_4_4_shewhart_sr_signed_rank.py` — Shewhart-SR, n = 4;
  - `example_4_5_shewhart_sr_runs_2of2.py` — Shewhart-SR + «2 из 2».
  Обновлены `examples/README.md` (таблица и пример запуска) и докстринг
  `examples/_common.py`. Исторические записи (`tasks-completed.md`,
  ADR-018, `docs/reports/cusum_plan.md`) не переписывались.
- **Проверка:** `poetry run python examples/run_all.py` → все **8** примеров `OK`
  (glob `example_*.py` в `run_all.py` и алиас `npc examples` подхватывают новые
  имена автоматически).

### 2026-10-19 — Карты Шухарта приведены к стилю CUSUM

- **Что сделано:** `SignChart.plot` и `SignedRankChart.plot` по оформлению
  выровнены под `CusumSignChart.plot` / `CusumSignedRankChart.plot`:
  - данные рисуются линией с маркерами `'-o'` (было: точки `scatter` + бледная
    соединительная ломаная); нарушения/сигналы — крупные точки
    `scatter(s=70, color=ALERT)`;
  - подписи значений — над точкой при `y ≥ 0` и под ней иначе, формат `.1f`
    (было: только сверху, целые);
  - запас по `y`: `y_low − 0.05·span` … `y_high + 0.25·span` (было симметрично) —
    блок данных больше не наползает на верхнюю границу;
  - правый отступ `+0.5` вместо `+3.2` (последний остаётся только при
    `show_zones=True`);
  - `show_zones` по умолчанию `False` (зоны A/B/C — опция), как в CUSUM;
    `value_offset` у знако-ранговой карты `(0, 0.6)` → `(0, 0.35)`.
  - Правило `.opencode/rules/plot-style.md` дополнено разделом «Единство карт
    Шухарта и CUSUM».
- **Проверка:** `poetry run pytest -q` → **131 passed**;
  `poetry run python examples/run_all.py` → все **8** примеров `OK`; графики
  `example_4_2_shewhart_sn_subgrouped.png`, `example_4_4_shewhart_sr_signed_rank.png`
  визуально сверены с `example_4_6_cusum_sn_individual.png` / `example_4_9_cusum_sr.png`.
- **Примечание:** ноутбуки `notebooks/*_chart_analysis.ipynb` вызывают `plot()`
  без аргументов — они автоматически получают новый стиль; не перезапускались.

### 2026-10-19 — Подписи данных и размер маркера сигнала

- **Что сделано:** по замечаниям к графикам:
  - `value_offset` во всех четырёх `plot()` переведён из **единиц данных** в
    **типографские пункты** (`textcoords='offset points'`, по умолчанию `(0, 4.0)`).
    Причина: на карте с малым размахом (пример 4.1, `SN = ±1`) смещение `0.35`
    в единицах данных давало огромный зазор, подписи уходили за края осей;
    на 4.4/4.5 (`±10`) тот же `0.35` был незаметен. Теперь зазор одинаков
    независимо от масштаба.
  - размер маркера сигнала/нарушения вынесен в `plot_style`:
    `DATA_MARKER_SIZE = 4.0` (диаметр, pt) и
    `SIGNAL_MARKER_SIZE = 2 * DATA_MARKER_SIZE**2 = 32` (площадь, pt²) —
    вдвое больше базового маркера по площади (было `s = 70`, т. е. в 4.4 раза
    больше по площади). Применено в `SignChart`, `SignedRankChart`,
    `CusumSignChart`, `CusumSignedRankChart`.
- **Проверка:** `poetry run pytest -q` → **131 passed**;
  `poetry run python examples/run_all.py` → все **8** примеров `OK`; визуально
  сверены 4.1 (подписи вплотную к точкам) и 4.4 (красный маркер умеренно крупнее).
- **См.:** `.opencode/rules/plot-style.md` (маркеры, `value_offset` в пунктах).

### 2026-10-19 — Правило веток и раскладка накопленного WIP по 7 веткам

- **Что сделано:**
  - добавлено жёсткое правило №8 «Ветки для крупных изменений» (`AGENTS.md`,
    `.opencode/rules/profile.md`) и журнал `.opencode/memory/branches.md`;
  - накопленный незакоммиченный WIP разложен на 7 тематических веток
    (`chore/external-skills`, `chore/docs-reorg`, `chore/package-src-layout`,
    `chore/repo-split`, `feat/cusum-charts`, `chore/plot-style`,
    `chore/experiments-style`), каждая слита в `master` через `merge --no-ff`
    и удалена;
  - мета-коммит `d673a98` (правила, ADR, журнал задач) — прямо в `master`.
- **Механика:** раскладка **по путям** (без `git add -p`); файлы, несущие
  несколько тем, отнесены к одной ветке (см. примечания в `branches.md`).
- **Проверка:** `poetry run pytest -q` → **135 passed**;
  `poetry run python examples/run_all.py` → все **8** примеров `OK`;
  `git status` пуст. Точка безопасности до раскладки — тег `wip-backup-2026-10-19`.
- **См.:** `.opencode/memory/branches.md`, план `~/.opencode/plan/branch-workflow.md`.

### 2026-10-19 — Общий помощник подписей значений + тесты стиля

- **Что сделано:**
  - `plot_style.annotate_values(ax, x, y, *, mask=None, side='auto',
    offset=(0, 4.0), fmt='{:.1f}', fontsize=9, color=INK)` — единая подпись
    значений у точек: смещение в типографских пунктах, `side` (`'auto'` —
    над/под по знаку, `'above'`/`'below'` — принудительно), `mask` — какие
    точки подписывать.
  - Все четыре `plot()` (`SignChart`, `SignedRankChart`, `CusumSignChart`,
    `CusumSignedRankChart`) переведены на этот помощник вместо локальных
    циклов `ax.annotate` (в CUSUM — `side='above'`/`'below'` + `mask`, чтобы
    совпадающие нули подписывались один раз); из CUSUM-карт убран ставший
    ненужным импорт `INK`.
  - новый `tests/test_plot_style.py` (4 теста): размер маркера сигнала,
    постановка подписей по знаку, **независимость зазора от масштаба оси**
    (регрессия на грабли 4.1), `mask`/`side`.
- **Проверка:** `poetry run pytest -q` → **135 passed** (было 131; +4);
  `poetry run python examples/run_all.py` → все **8** примеров `OK`; графики
  после рефакторинга не изменились.
- **См.:** `.opencode/rules/plot-style.md`.
- **Замечено (не трогал):** `utils/plotting.py` (`add_control_lines`,
  `add_zones`, `add_values_on_points`) нигде не импортируется — мёртвый код;
  в `cusum_sign_chart.py` неиспользуемый импорт `ZONE_LINE` (F401).

### 2026-10-19 — 3b.0–3b.1: марковский расчёт длины серии CUSUM

- Что сделано:
  - зафиксирован чек-лист фазы 3b (3b.0–3b.11) в `docs/reports/cusum_plan.md`;
  - ADR-023: эталон RL — марковская цепь, остальные методы (симуляция,
    интегральное уравнение, приближения) — независимые проверки; подбор
    `(k, h)` — после движков;
  - новый `src/nonparametric_charts/utils/run_length.py`: общий движок для
    дискретного шага (`upper`/`lower`/`two`), состояния по ур. 4.9/4.12,
    `ARL`/`SDRL`/`MRL`/перцентили/PMF/CDF по ур. 3.22–3.24; распределения
    `SN` (биномиальное, `p` включая OOC) и `SR` (точное нулевое распределение
    Уилкоксона); явная ошибка при бесконечной ARL;
  - `RunLengthResult` с `summary()`; методы `run_length()` у
    `CusumSignChart` и `CusumSignedRankChart`; экспорты в `utils/__init__.py`;
  - `tests/test_run_length.py` (12 тестов).
- Проверка: пример 4.8 — `ARL=16.615`, `SDRL=15.509`, перцентили
  `2/6/12/23/48`; пример 4.10 — `6.809`, `6.106`, `1/2/5/9/19`; рис. 4.5
  (двусторонняя) — `ARL=460.3` (в книге `454.2`); `pytest -q` → **147 passed**;
  `npc examples` → 8/8 `OK`.
- Замечено: рис. 4.6 (`n=10, k=41, h=24`) по формулам книги даёт
  `ARL ≈ 79 500`, а не `500.30`; проверять симуляцией и R (3b.2/3b.10).

### 2026-10-19 — 3b.2: симуляция длины серии CUSUM

- Что сделано: `simulate_cusum_run_length` и обёртки для SN/SR в
  `utils/run_length.py` — Монте-Карло по алгоритму книги, `seed`, `n_rep`,
  `SE(ARL)`, эмпирические `ARL/SDRL/MRL`/перцентили/PMF/CDF; явная ошибка при
  недостижимом сигнале (`max_t`); экспорты; 3 теста в `tests/test_run_length.py`.
- Проверка: пример 4.8 → `ARL=16.69` (точно `16.615`, в пределах 3 SE);
  рис. 4.5 → `461.05` (точно `460.28`); `pytest -q` → **150 passed**.
- Далее: 3b.3 — интегральное уравнение/renewal.

### 2026-10-19 — 3b.3: renewal / интегральный метод для RL

- Что сделано: `renewal_cusum_run_length` — независимое распространение
  распределения по состояниям без обращения `Q`; PMF/CDF, моменты через
  выживание; общий `_prepare_step_distribution`; проверка достижимости
  поглощения; 3 теста.
- Проверка: совпадение с марковским движком на примерах 4.8/4.10 до `1e-10`
  (ARL/SDRL, перцентили идентичны); `pytest -q` → **153 passed**.
- Далее: 3b.4/3b.5.

### 2026-10-19 — примеры 4.8 и 4.10 (марковский RL)

- Что сделано: добавлены `examples/example_4_8_cusum_sn_markov.py` и
  `examples/example_4_10_cusum_sr_markov.py` — пространство состояний, матрица
  `Q`, вероятности сигнала, RL-характеристики, PMF/CDF-график; общий
  `plot_run_length` в `examples/_common.py`; `RunLengthResult.transition_matrix`
  (марковский метод); README обновлён.
- Проверка: 4.8 — `ARL=16.615`, `SDRL=15.509`, перцентили `2/6/12/23/48`;
  4.10 — `6.809`, `6.106`, `1/2/5/9/19`; `Q` совпадает с табл. 4.11/4.14;
  `npc examples` → **10/10 OK**; `pytest -q` → 153 passed.

### 2026-10-19 — 3b.4–3b.6: приближения, OC-кривые, подбор `h`

- Что сделано:
  - `utils/run_length_design.py`: распределения `SN`/`SR` при сдвиге
    (`sign_step_distribution_shift`, `signed_rank_step_distribution_shift`),
    `oc_curve`, приближения `siegmund_arl`/`wald_arl`/`compare_arl_methods`,
    `design_h` + `design_sign_h`/`design_signed_rank_h`, `DesignResult`;
    стандартизованные распределения центрируются по медиане, поэтому IC-ARL
    не зависит от `F`;
  - методы `design_h()` у `CusumSignChart`/`CusumSignedRankChart`; экспорты;
  - `tests/test_run_length_design.py` (26 тестов);
  - `experiments/cusum/01_oc_curves.py` — таблицы и график OC-кривых SN/SR
    по распределениям.
- Решение: для точного решётчатого RL `ARL(h)` ступенчатая, поэтому вместо
  бисекции/Брента — перебор критических `h` с выбором ближайшей ARL.
- Проверка: пример 4.8 → `h=4`, `ARL=16.615`; пример 4.10 → `h=6`,
  `ARL=6.809`; рис. 4.5 → `h=4`, `ARL=460.28`; рис. 4.6 (цель 500) →
  `h=14`, `ARL=480.60` (книжные `h=24`/`500.30` не воспроизводятся);
  `pytest -q` → **179 passed**; `npc examples` → **10/10 OK**.
- Далее: 3b.7 — выбор `k` и совместный подбор `(k, h)`.

### 2026-10-19 — процессные улучшения: `npc experiment cusum`, кэш ARL, точный SR

- Что сделано:
  - `npc experiment cusum` — запуск всех `experiments/cusum/NN_*.py`;
    `experiment_scripts()` и тесты `tests/test_cli.py`;
  - `cached_arl`, `run_length_cache_info`, `clear_run_length_cache` —
    `lru_cache` по нормированному распределению и `(k, h, sided)` для сеток
    3b.7; `design_h` использует кэш;
  - `signed_rank_step_distribution_exact` — точное OOC-распределение `SR`
    под сдвигом (квадратура по порядковым статистикам `|X|`, узлы
    Чебышёва—Лобатто); `method='auto'` — точно при `n ≤ 20`;
  - опыт `experiments/cusum/02_sr_exact_vs_mc.py` — ошибка, сходимость,
    время, разброс по seed.
- Проверка: точный метод при `n=20` — ошибка `~10⁻⁸…10⁻⁹` (2001 узел),
  время `~0.2 с`; Монте-Карло `10⁵` подгрупп — `~10⁻³`; `pytest -q` →
  **194 passed**; `npc experiment cusum` — без ошибок; `npc examples` —
  **10/10 OK**.
- Далее: 3b.7 — сетка `(k, h)` с кэшем.

### 2026-10-19 — этап 3b.7: совместный подбор `(k, h)` (ADR-024)

- Что сделано (`utils/run_length_design.py`):
  - `reference_k(n, δ, …, statistic)` — референсное `k = E[Z_δ]/2`: аналог
    книжного правила `k = δ/2` (§3.2.2, стр. 71) в масштабе статистики
    (`E[SN_δ] = n(2p−1)`, табл. 4.1, стр. 193); помечено как аналог;
  - `DesignKHResult`, `design_kh` + обёртки `design_sign_kh`/
    `design_signed_rank_kh`, методы `design_kh()` у карт, экспорты;
    кандидаты `k` — доли `E[Z_δ]`, привязаны к решётке статистики
    (`k_step`), `k ≥ max|Z|` пропускается;
  - критерий книги: `k` первым, `h` под номинал, минимум `ARL_OOC` при
    заданном `δ`; для сетки `δ` — минимакс (обобщение).
  - **шлюз `book-checker` → расхождение устранено:** `design_h` получил
    `ic_rule='conservative'` (по умолчанию) — наибольшее `h` с
    `ARL_IC ≤` номинала (стр. 71); fallback сверху помечается в `note`;
    `ic_rule='nearest'` сохраняет прежнее поведение.
  - дробное `k` дробило пространство состояний (шаг решётки `10⁻⁶`) —
    устранено привязкой к решётке.
- Тесты: `tests/test_run_length_design.py` — `reference_k`, подбор SN/SR,
  минимакс, явная сетка `k`, решётка, `n=1`, консервативное правило и
  fallback, совпадение с движком, методы у карт.
- Опыт `experiments/cusum/03_kh_design.py` — таблицы подбора SN
  (`n=10,15,20`), SR (`n=5,10`) для `ARL_IC ∈ {370,500}`, сверка с
  рис. 4.5, минимаксный вариант, график `ARL_OOC(k)`
  (`results/experiments/cusum_kh_design.png`).
- Проверка: `pytest -q` → **208 passed** (было 194; +14); `npc examples` →
  **10/10 OK**; минимакс SN `n=10, ARL_IC=500` → `k=6, h=4` (совпадает с
  рис. 4.5). Открыто: рис. 4.6 (`k=41, h=24`) не воспроизводится —
  подбор под 500 даёт `k=39, h=16`.
- Далее: 3b.8 — API/интеграция; 3b.9 — тесты/производительность;
  3b.10 — кросс-валидация Python↔R.

### 2026-10-19 — этап 3b.8: API и визуализация RL

- `utils/plotting.py`: библиотечный `plot_run_length` — PMF (`ACCENT`,
  столбики + точки) и CDF (`INK`, ступень) на двойной оси, `max_t`,
  `show_cdf`, `show_stats`, `usetex`, `save_path`, возврат `(fig, ax)`.
- Методы `plot_run_length()` у `CusumSignChart` (с `p`) и
  `CusumSignedRankChart`; экспорт из `nonparametric_charts.utils`.
- `examples/_common.py::plot_run_length` — тонкая обёртка над библиотечной
  функцией (прежняя подпись сохранена), дублирование кода убрано.
- Тесты: `tests/test_plotting.py` (+9).
- Проверка: `pytest -q` → **217 passed** (было 208); `npc examples` →
  **10/10 OK**.
- Далее: 3b.9 — тесты/производительность; 3b.10 — кросс-валидация
  Python↔R.

### 2026-10-19 — процессное правило: помощники графиков — в `utils/plotting.py`

- Принято пользователем: общие помощники визуализации добавляются сразу в
  `src/nonparametric_charts/utils/plotting.py`; `examples/`, `experiments/`,
  `notebooks/` — только тонкие обёртки, без дублирования кода графиков.
- Зафиксировано в `.opencode/rules/reference.md` (раздел «Организация
  репозитория»).

### 2026-10-20 — CUSUM RL: тесты и производительность (этап 3b.9)

- **Что сделано:**
  - `tests/test_run_length_invariants.py` (70 тестов) — инварианты движка RL:
    моменты/чётность/симметрия распределений `SN`/`SR`, согласованность
    PMF/CDF с `ARL`/`SDRL`/`MRL`, `upper = lower` в IC, отражение нижней
    ветви, двусторонняя не медленнее односторонней, монотонность `ARL` по
    `h` и `k`, падение `ARL` при сдвиге, renewal ↔ Марков, симуляция `SR`
    в пределах 3 SE, «золотые» значения (7 конфигураций), валидация
    аргументов.
  - `tests/test_run_length_performance.py` — guard-бюджеты: фиксированные
    размеры `Q` для `n = 10, 20`, щедрый бюджет времени, дробное `k` не
    размножает состояния, большой `ARL` рис. 4.6 не зацикливает PMF.
  - `experiments/cusum/04_performance.py` — разбивка времени по фазам
    (состояния / `Q` / solve+PMF), реперные варианты `n = 10, 20` и рост
    стоимости по `n`; график `results/experiments/cusum_performance.png`.
  - профиль запуска: guard-тесты помечены `@pytest.mark.slow`; `npc test
    --fast` пропускает их, `npc test --slow` — только они (перевод флагов в
    `cli.py::_translate_test_args`, маркер в `pyproject.toml`, тесты в
    `tests/test_cli.py`).
- **Вывод:** основное время — развёртка PMF (пропорциональна `ARL`), а не
  решение системы; `Q` мала (SN 2–3 состояния, SR до 47 при `n = 20`); для
  `SR` число состояний растёт линейно по `n`.
- **Затронуто:** `tests/test_run_length_invariants.py`,
  `tests/test_run_length_performance.py`, `tests/test_cli.py`,
  `src/nonparametric_charts/cli.py`, `pyproject.toml`,
  `experiments/cusum/04_performance.py`, `docs/reports/cusum_plan.md`,
  `AGENTS.md`, `.opencode/rules/reference.md`.
- **Проверка:** `poetry run pytest -q` → **291 passed** (было 217; +74);
  `npc test --fast` → 272 passed, 19 deselected; `npc test --slow` →
  19 passed; `npc examples` → **10/10 OK**; `npc experiment cusum` —
  4 опыта без ошибок.
- **Далее:** 3b.10 — кросс-валидация Python↔R; 3b.11 — документирование.

### 2026-10-20 — CUSUM RL: кросс-валидация Python↔R (этап 3b.10)

- **Что сделано:**
  - Найдены реализации CUSUM: R — `npSPC` (CER-UFBA/npSPC, `cusum_sn`/`cusum_sr`,
    данные книги `data1`/`data2`); параметрические `qcr`, `qcc`, `spc`, `pyspc`,
    `shewhart`, `spcchart`, `cusum` — для непараметрической сверки не годятся.
    Готовой непараметрической CUSUM на Python нет.
  - `experiments/cusum/05_cross_validation.R` — общие наборы данных (данные книги,
    нормальные IC/OOC, связки, нули), статистики `Sn`/`Sr`, кумулятивные суммы
    (перехват `plot_chart`), сигналы по сетке `(k,h)`, имитационный ARL по общим
    данным; `05_cross_validation.py` — сверка со своей библиотекой и отчёт.
  - **Найден и исправлен баг:** в двусторонней марковской цепи стартовое
    состояние `(0,0)` не стояло первым после сортировки, а код брал `start[0]`;
    `ARL` занижалась (`SN n=10,k=1,h=4`: `3.18` вместо `4.57`). Исправлено
    порядком состояний (ADR-025), «золотые» значения и тесты подбора обновлены
    по независимой имитации.
  - Зафиксированы дефекты `npSPC`: фиктивный нуль в позиции 1 (теряется первая
    подгруппа; 18/918 конфигураций) и центрирование `SR` по полному `n` при
    нулевых отклонениях (наборы с нулями).
- **Результаты:** статистики — 0 расхождений (11 набор/статистика); сигналы —
  918/918 против исправленной рекурсии (сырой `npSPC` — 900/918); ARL по общим
  данным — все прогоны совпали (150/150, 100/100), средние `Δ=0.00`; точный
  марковский ARL в пределах ошибки имитации. Рис. 4.6: точная двусторонняя
  `ARL≈80 600` при `h=24` (было `≈79 500` из-за бага), книжное `500.30`
  по-прежнему не воспроизводится — открытое расхождение.
- **Затронуто:** `experiments/cusum/05_cross_validation.{py,R}`,
  `src/nonparametric_charts/utils/run_length.py`,
  `tests/test_run_length_invariants.py`, `tests/test_run_length_design.py`,
  `tests/test_run_length_performance.py`, `experiments/cusum/04_performance.py`,
  `.gitignore`, `docs/reports/cusum_plan.md`, `architecture-decisions.md` (ADR-025),
  `book-map.md`, `branches.md`.
- **Проверка:** `poetry run pytest -q` → **292 passed**; опыт 05 целиком
  (R + Python) без ошибок; R 4.5.3 + `npSPC` 1.0.0 в `/tmp/opencode/renv`
  (micromamba).
- **Далее:** 3b.11 — документирование и материалы отчёта.

### 2026-10-20 — процесс: восстановление R-окружения для сверок

- **Что сделано:** `experiments/cusum/setup_renv.sh` — идемпотентный скрипт
  (micromamba → R → dplyr/purrr → `npSPC` из GitHub) с проверкой версий и
  готовыми `RENV`/`R_LIBS`/`RSCRIPT`; в `experiments/00_ENVIRONMENT.txt` —
  запуск скрипта и проверка «одной строкой» (`Rscript -e 'library(npSPC)'`),
  различающая «нет R» и «нет пакета». В `rules/reference.md` зафиксировано
  правило сверок: хранить «сырой» и «исправленный» эталоны, чтобы отделять
  баги своей библиотеки от дефектов чужого кода.
- **Зачем:** `/tmp` очищается между сессиями; ручная установка стоила
  ~10 минут и токенов на диагностику.
- **Проверка:** скрипт с нуля — R 4.5.3, `npSPC` 1.0.0, `data1` 4×20,
  `data2` 15×10; повторный запуск — без переустановки; опыт 3b.10 после
  пересоздания окружения даёт те же результаты.
- **Затронуто:** `experiments/cusum/setup_renv.sh`,
  `experiments/00_ENVIRONMENT.txt`, `.opencode/rules/reference.md`,
  `docs/reports/cusum_plan.md`, `experiments/cusum/05_cross_validation.{py,R}`.


### 2026-10-20 — CUSUM: документирование и отчёт (этап 3b.11)

- **Что сделано:**
  - Новый отчёт `docs/reports/cusum_verification.tex/.pdf` (13 стр.):
    математические основы §4.2.2 (ур. 4.7–4.12, опечатка 4.11), марковская
    цепь и уравнение восстановления, приближения Сигмунда/Вальда, реализация
    (`Cusum*Chart`, `utils/run_length*`, подбор, производительность),
    R-реализация `npSPC` с дефектами, сопоставление, примеры 4.6–4.10,
    согласованность методов `ARL`, точная квадратура `SR`, OC-кривые,
    таблицы подбора `(k,h)`, открытое расхождение рис. 4.6, кросс-валидация
    Python↔R, выводы и рекомендации.
  - `experiments/cusum/06_gen_figdata.py` — генератор `docs/reports/cusum_macros.tex`
    (OC-кривые SN/SR по распределениям, `ARL_IC(h)` для SN/SR); координаты
    в отчёте не редактируются вручную.
  - `docs/reports/Makefile`: цель `make cusum`, отчёт добавлен в `TARGETS`.
- **Результаты/акценты отчёта:** рис. 4.5 — `h=4`, `ARL=464.98` (книга
  `454.24`, ошибка 2.4%); рис. 4.6 — подбор даёт `h=14`, `ARL=486.87`, а при
  книжном `h=24` точная двусторонняя `ARL≈80 600` (односторонняя `≈161 200`),
  а не `500.30`; статистики с `npSPC` — 0 расхождений, сигналы 918/918 против
  исправленной рекурсии; производительность: SN `(10,6,4)` ≈2 мс,
  SR `(10,41,24)` ≈227 мс (из них ≈219 мс — развёртка PMF).
- **Затронуто:** `docs/reports/cusum_verification.tex/.pdf`,
  `docs/reports/cusum_macros.tex`, `docs/reports/Makefile`,
  `experiments/cusum/06_gen_figdata.py`, `docs/reports/cusum_plan.md`,
  `.opencode/rules/reference.md`, `.opencode/memory/{book-map,tasks-completed,branches}.md`.
- **Проверка:** `make cusum` — без ошибок, 13 стр.; `docs/reports/cusum_macros.tex`
  пересобирается скриптом; `poetry run pytest -q` — зелёный (см. ниже).
- **Далее:** ноутбук `notebooks/cusum_analysis.ipynb` (единственный
  невыполненный пункт DoD), затем слияние ветки `feat/cusum-run-length`.

### 2026-10-20 — процесс: шаблон отчёта, сохранение таблиц, точные страницы, make check

- **Что сделано:**
  - `.opencode/templates/report-structure.md` — каркас отчёта о верификации
    карты: преамбула, обязательные разделы, правила графиков/макросов,
    воспроизводимость чисел, чек-лист сдачи; добавлен в навигацию `AGENTS.md`.
  - `experiments/cusum/03_kh_design.py` и `04_performance.py` теперь дублируют
    вывод в `results/experiments/cusum_kh_design.txt` и
    `cusum_performance.txt` (класс `Tee` + `redirect_stdout`), консольный
    вывод не изменился.
  - `book-map.md` и `cusum_plan.md`: точные печатные страницы рис. 4.5
    (стр. 204) и 4.6 (стр. 207), с уточнением, что это SAS-выводы
    распределения RL, а не OC-кривые; та же правка — в докстринге
    `01_oc_curves.py` и в отчёте.
  - `docs/reports/Makefile`: цель `make check` — по всем логам печатает
    overfull/underfull и число ошибок/undefined, при ошибках возвращает
    ненулевой код; описана в `rules/reference.md` и шаблоне отчёта.
- **Проверка:** `make cusum` без ошибок; `make check` →
  `cusum overfull=5 errors=0`, `sn 0/0`, `sr 4/0`; скрипты 03/04
  компилируются и пишут txt того же объёма, что и консольный вывод.
- **Затронуто:** `.opencode/templates/report-structure.md`, `AGENTS.md`,
  `.opencode/rules/reference.md`, `.opencode/memory/book-map.md`,
  `docs/reports/Makefile`, `docs/reports/cusum_verification.{tex,pdf}`,
  `docs/reports/cusum_plan.md`, `experiments/cusum/{01_oc_curves,03_kh_design,
  04_performance}.py`.

### 2026-10-20 — CUSUM: ноутбук анализа (этап 5)

- **Что сделано:** `notebooks/cusum_analysis.ipynb` по каркасу проекта:
  источник (§4.2.2, стр. 202–208; примеры §4.3.2), теория CUSUM-SN/SR,
  формулы LaTeX + код (`sign_statistic`, `signed_rank_statistic`), карта на
  `data/data.csv` (n=14, `h=31` под ARL 500), разбор логики, графики карты,
  PMF/CDF длины серии, OC-кривая и ступенчатая `ARL_IC(h)`.
- **Проверки по книге:** 4.7 — сигнала нет; 4.9 — `t=10` (низ, `SR=−10`,
  `N=2`) и `t=12` (верх, `SR=+10`, `N=2`); 4.8/4.10 — `ARL=16.615`/`6.809`
  (книга `16.62`/`6.81`); рис. 4.5 — `h=4`, `ARL=464.98`; рис. 4.6 —
  `h=14`, `ARL=486.87`, при `h=24` точная `ARL=80 613` (книга `500.30`).
- **Проверка:** `jupyter nbconvert --to notebook --execute --inplace` из
  `notebooks/` — без ошибок; `style-check` пройден (LaTeX-стиль, `despine`,
  русские подписи, формулы mathtext).
- **Затронуто:** `notebooks/cusum_analysis.ipynb`,
  `docs/reports/cusum_plan.md` (DoD, журнал), `branches.md`.
- **Далее:** ветка `feat/cusum-run-length` готова к слиянию в `master`.

### 2026-10-22 — замена англицизма «design» → «подбор/выбор», навык `humanizer-ru`

- **Что сделано:** англицизм «design» убран из русской прозы (116 замен в
  19 файлах): отчёт, план CUSUM, память, шаблон отчёта, ноутбук, докстринги
  `run_length_design.py` и CUSUM-карт, тесты, скрипты опытов. Где речь о
  конкретных параметрах — «подбор», где о наборе — «вариант», где о тексте
  книги — «подбор параметров».
- **Не тронуто:** идентификаторы `design_h`, `design_kh`,
  `run_length_design.py`, `DesignResult`, `DesignKHResult`, имена файлов и
  история коммитов.
- **Новый навык:** `.opencode/skills/humanizer-ru/SKILL.md` — русский чек-лист
  канцелярита, штампов и англицизмов; применён к правкам.
- **Проверка:** кириллических вхождений не осталось; `make cusum` (13 стр.,
  0 ошибок), `make check` — `overfull=5`, `errors=0`; ноутбук выполнен заново
  без ошибок; `pytest -q` — 292 passed; таблицы опытов 03/04 перегенерированы.

### 2026-10-23 — ускорение подбора `(k,h)` CUSUM (этап 3b.12)

- **Что сделано:** `cached_arl` считает только `ARL` (`_cusum_arl`), без PMF
  и `SDRL`; `design_h` ищет `h` экспоненциальным расширением и бисекцией по
  монотонности, с линейным fallback; матрица `Q` строится векторизованно,
  на сетке 0.5 без округления состояний.
- **Совпадение:** `h`, `ARL_IC`, `ARL_OOC`, предупреждения — те же, что до
  правок (сверка с `master` на сетке `k, n, δ, ARL_IC`, сторон и правил).
- **Время `design_kh`** (двусторонняя, `δ=1`): SN `n=10` `0.14 → 0.02` с;
  SN `n=20` `0.25 → 0.07` с; SR `n=10` `8.53 → 1.19` с.
- **Проверка:** `pytest -q` — 299 passed; `make cusum` — 13 стр.,
  `make check` — `overfull=5`, `errors=0`; опыт `04_performance.py`
  дополнен таблицей времени подбора.
- **Затронуто:** `run_length.py`, `run_length_design.py`,
  `tests/test_run_length_design.py`, `04_performance.py`, отчёт, ADR-026.

### 2026-10-23 — подробные README и воспроизводимость (ADR-027)

- **Что сделано:** добавлены корневой `README.md` (установка, формат данных,
  быстрый старт, команды, воспроизведение, краткие алгоритмы), а также
  `experiments/README.md`, `experiments/cusum/README.md`,
  `docs/reports/README.md`, `notebooks/README.md`.
- **Алгоритмы:** в CUSUM README описаны статистики, марковская цепь, `Q`,
  `ARL`, ARL-only расчёт, `design_h` (экспоненциальное расширение +
  бисекция + fallback) и `design_kh` (сетка `k`, консервативный `h`,
  минимакс `ARL_OOC`).
- **Контрольные числа:** зафиксирован пример `n=14` для SN/SR и
  `ARL_IC=370/500`; команда воспроизведения и ожидаемая таблица.
- **Правила:** в `AGENTS.md` добавлен п. 9 (README и сохранение старых
  версий), создан `.opencode/memory/preferences.md`, обновлена навигация.
- **Синхронизация:** докстринг `design_h` приведён к текущему алгоритму;
  исторические записи `cusum_plan.md` помечены как исторические.
- **Проверка:** `poetry run npc examples 4.1` — OK; пример `n=14`
  воспроизведён; быстрый старт из README выполнен.

### 2026-10-23 — единый каркас ноутбуков и проверка данных

- **Что сделано:** четыре ноутбука (`sign_chart_analysis`,
  `signed_rank_chart_analysis`, `cusum_sign_analysis`,
  `cusum_signed_rank_analysis`) приведены к одной структуре: теория (минимум)
  → загрузка `data.csv` → проверка данных и графики → подбор параметров
  разными методами → карта → повтор на очищенных данных → сравнение.
- **CUSUM:** `cusum_analysis.ipynb` разделён на SN- и SR-ноутбуки; примеры
  книги 4.7–4.10 убраны в `tests/`, в ноутбуках остались ссылки.
- **Данные:** добавлен `src/nonparametric_charts/utils/data_quality.py`
  (`iqr_fences`, `find_iqr_outliers`,
  `replace_outliers_with_subgroup_median`, `summarize_dataset`); выбросы
  ищутся по IQR 1.5 и заменяются медианой своей подгруппы, `n` сохраняется.
- **Побочная правка:** подписи `FAR₀`/`α` в `plot_comparison` переведены на
  mathtext — иначе `usetex=True` падал на Unicode-индексах.
- **Проверка:** `pytest -q` — 306 passed; все четыре ноутбука выполнены
  `nbconvert --execute`, ошибок нет; структура разделов совпадает
  (15 заголовков в каждом).
- **Ветка:** `docs/unified-notebooks`, merge `f722809`.

### 2026-10-23 — очистка выбросов винзоризацией

- **Что сделано:** вместо замены выбросов медианой подгруппы ноутбуки
  используют **винзоризацию**: значения вне `[Q1−1.5·IQR; Q3+1.5·IQR]`
  заменяются ближайшим забором.
- **Зачем:** винзоризация не берёт значение из чужой ячейки, сохраняет
  порядок внутренних наблюдений и не меняет знак отклонения, если заборы не
  пересекают `μ₀`. Замена медианой могла перенести наблюдение через `μ₀` и
  создать искусственный сигнал (так было в SR-карте: `-1.892 → +0.688`,
  сигнал в подгруппе 4).
- **Код:** `winsorize_outliers` в `utils/data_quality.py`, экспорт из
  `utils`, 4 теста в `tests/test_data_quality.py` (всего 11 тестов модуля).
- **Результат на `data/data.csv`:** 6 значений поджаты; скос `10.37 → 0.40`,
  размах `[-1.89; 22.44] → [-0.63; 1.48]`; знаковая карта не изменилась
  (`SN` те же, 0 сигналов), SR- и CUSUM-SR — без сигналов (раньше был
  искусственный сигнал в подгруппе 4).
- **Проверка:** `pytest -q` — 310 passed; 4 ноутбука выполнены, ошибок нет.
- **Ветка:** `docs/winsorize-outliers`, merge `94b17e7`.

### 2026-11-07 — перевод главы 4 книги Чакраборти

- **Что сделано:** `book/chapter-4.tex` — полный перевод гл. 4
  (печ. стр. 187–324): §4.1–4.8, приложения 4.1–4.3, примеры 4.1–4.23,
  уравнения 4.1–4.63, 33 рисунка, 32 таблицы; ~39,8 тыс. слов, `\todo` нет.
- **Рисунки:** `book/extract_figures.py` доработан (панели `4.22a/b/c`,
  `TABLE_RE`, `OVERRIDES`); 4.1–4.34 вырезаны в `book/images/`; панели
  рис. 4.22 — `book/fig-4.22.tex`.
- **Преамбула:** `\AtBeginDocument{\let\bbl@textmath\relax}` (иначе
  `\text{...}` в `cases` ломает сборку), `\captionsetup{figureposition=bottom,
  tableposition=top}`.
- **Новый инструмент:** `book/lint_tables.py` — проверка числа колонок
  `tabular` (с `\multicolumn`, `*{n}{}`, `@{}`), `\footnote` в `\caption`,
  наличия `images/`. Подключён в `make -C book` и `check-strict`.
- **Найдено линтером:** табл. 4.12 — 5 колонок вместо 6; табл. 4.25/4.26 —
  11 вместо 12; широкая формула ARL карты KL вылезала за поля (перенесена
  `aligned`). Все исправлено, линтер по 6 файлам OK.
- **Проверка:** `make -C book` — 0 ошибок, неразрешённых ссылок нет,
  PDF 255 страниц; `make -C book check-strict` — OK.
- **Расхождения с книгой:** опечатка ур. 4.11 воспроизведена (см.
  `docs/reports/coverage_plan.md` §6); рис. 4.6 (стр. 207) — ARL ≈ 500
  против точного ≈ 80 600.

### 2026-11-09 — сверка Case K с книгой и граф соответствия

- **Что сделано:** сверены все реализации Case K в `src/` с книгой:
  `SignChart` (§4.2.1.1, стр. 189–196), `SignedRankChart` (§4.2.1.2,
  стр. 196–202), `CusumSignChart` (§4.2.2.1, стр. 202–205),
  `CusumSignedRankChart` (§4.2.2.4, стр. 205–208), статистики
  (`utils/statistics.py`), RL-движок и подбор `(k, h)`.
- **Результат:** расхождений с книгой нет. Книжные числа совпали: SN n = 5 →
  a = 5 (FAR 0.0625), n = 20 → a = 14 (FAR 0.002577, ARL 388); SR n = 5 →
  a = 15, n = 13 → a = 81, n = 4 → a = S = 10 (пример 4.4).
- **Проверленное сомнение:** «наименьшее целое» в стр. 198 не равно
  «наименьшему достижимому». Для SR и SN вероятность
  `P(SR ≥ k) = P(SR ≥ k+1)` (и так же для SN), поэтому «целое» на 1 меньше
  даёт тот же FAR; код берёт достижимое a — это совпадает с примерами
  книги и остаётся консервативным. Правки не потребовались.
- **Опечатка книги:** ур. 4.11 (стр. 206), нижняя ветвь CUSUM-SR, `− k`;
  пример 4.9 (стр. 237) требует `+ k`. Код следует примеру.
- **Граф Obsidian:** `docs/reports/graph/` — 11 заметок реализации + теория
  Case K + итог + `_index.md` + `README.md`; каждая заметка: раздел,
  печатные страницы, абзац/уравнение книги, файл, класс, функции и строки.
- **MCP graphify:** `opencode mcp add graphify -- npx -y graphify-mcp`
  записан в `.opencode/opencode.json`, но пакет `graphify-mcp` в npm нет
  (404) — сервер в состоянии `pending`, граф собран вручную.
- **Проверка:** `pytest -q` — 311 passed; `examples/run_all.py` — 10/10 OK.
- **Ветка:** `fix/sr-achievable-a` создана, затем закрыта без изменений кода
  (правок не потребовалось); удалять по правилу №8 не стал.

### 2026-11-09 — EWMA-SN/SR: код, RL, примеры, отчёт, ноутбуки

- **Что сделано:** §4.2.3 книги (стр. 208–218) и примеры 4.11–4.15
  (стр. 240–252): классы `EwmaSignChart` и `EwmaSignedRankChart` на общей
  базе `EwmaChart`; точные и стационарные границы, односторонние ветви;
  марковская цепь RL с сеткой `ν = 2s+1` и симуляция; подбор `L` и
  совместный подбор `(λ,L)`; OC-кривые; график RL.
- **Код:** `charts/ewma_chart.py`; `utils/run_length.py`
  (`EwmaRunLengthResult`, `ewma_run_length`, `ewma_sign_run_length`,
  `ewma_signed_rank_run_length`, `simulate_ewma_*`);
  `utils/run_length_design.py` (`ewma_arl`, `design_ewma_L`,
  `design_ewma_lambda_L`, `ewma_oc_curve`); экспорты в `charts/`, `utils/`,
  корне `nonparametric_charts`; `plot_run_length` понимает `metadata['chart']`.
- **Примеры:** `examples/example_4_11…4_15`; Z-таблицы совпадают с книгой,
  пример 4.13 даёт ARL 25, SDRL 20, перцентили 5/11/19/33/65; пример 4.15 —
  матрица `(1/64)·Q` поэлементно; `npc examples` — 15/15.
- **Опечатка книги:** пример 4.14 (стр. 249–250), `σ_SR` напечатана с
  множителем `/24` и `2n+1 = 11` при `n=4`; по ур. 4.22 правильные границы
  `±3.51`, а не `±1.94`. Код следует ур. 4.22; книжная арифметика
  воспроизводится в примере отдельно.
- **Тесты:** `tests/test_ewma_charts.py` (18), `tests/test_ewma_run_length.py`
  (16, один `@pytest.mark.slow` на табл. 4.4); быстрый прогон `pytest -q -m
  "not slow"` — 324 passed; медленный тест табл. 4.4 — 1 passed.
- **Опыты:** `experiments/ewma/01…05` (OC-кривые, сходимость Марков↔MC,
  подбор `(λ,L)`, производительность, макросы отчёта), алиас
  `npc experiment ewma`. Табл. 4.4 при `ν=101/501/1001` совпала:
  `396.12/377.47/369.49` и `357.42/377.33/373.80`.
- **Отчёт:** `docs/reports/ewma_verification.tex/.pdf` (11 стр.),
  `ewma_macros.tex` генерируется `05_gen_figdata.py`; `make -C docs/reports
  ewma`; `errors=0`, overfull 3 (≤8).
- **Ноутбуки:** `notebooks/ewma_sign_analysis.ipynb`,
  `notebooks/ewma_signed_rank_analysis.ipynb` — 11 разделов по каркасу,
  выполнены `nbconvert --execute` без ошибок; `notebooks/README.md`
  обновлён (шесть ноутбуков).
- **Документация:** `docs/reports/ewma_plan.md`, `coverage_plan.md`
  (P2.1–P2.6 закрыты), `book-map.md`, корневой `README.md`,
  `examples/README.md`, `experiments/README.md`, ADR-029.
- **Ветка:** `feat/ewma-charts` (от `master`); merge `7bec9ed` (`--no-ff`),
  ветка сохранена как `merged, kept`.

## 2026-11-09. Разбор предложения «быстрый Монте-Карло поиск SN/SR» (консультация)

- Сверено с книгой (без правок кода). Чисто MC-поиск параметров — **не метод
  книги**: в §4.2.1.1 (стр. 191) и Note 4.1–4.2 (стр. 191–199) `a` для
  Shewhart-SN/SR берётся **точно** (бином / Уилкоксон, Table A–B, Appendix A),
  а CUSUM/EWMA считаются марковской цепью (§4.2.2–4.2.3, стр. 205–218);
  Monte Carlo в книге лишь **проверяет** эти результаты (Appendix B, Programs
  1–6, стр. 381–412; ARL≈500 на 100 000 траекторий).
- Верные пункты предложения: simulate-алгоритм (стр. 195, 212), консервативный
  критерий `ARL ≤ номинала` (стр. 191), `ν = 501…1001` для EWMA (Note 4.3,
  стр. 211), winsorization из Programs 9–10, CRN и векторизация.
- Ошибки: `k = δ/2` не переносится на SN/SR (референс в единицах статистики,
  §4.3.2, стр. 234); бисекция по `a`/`h` требует монотонности, которой нет у
  ступенчатых функций (у нас уже экспон. расширение + бисекция по индексам
  решётки, `design_h`); 20 000 траекторий дают SE(ARL) ≈ ARL/√sim ≈ 3.5 —
  подбор «мимо» ±4, консервативный критерий при шуме выбирает заведомо
  завышенное `a/h`; неверно, что дискретизация ν нужна только при MC (она —
  свойство марковской цепи); упоминание Gamma в симметричном случае — как в книге.
- Вывод пользователю: C++/pybind11 не нужен (векторизованный NumPy-MC для
  Shewhart-SN через `rng.binomial` — микросекунды); точный путь в проекте уже
  есть и быстрее; переиспользовать стоит только `run_length_design.
  sign_step_distribution_shift` / `signed_rank_step_distribution_shift`.

## 2026-11-09. Выбор способа подбора параметров: classic / markov / monte_carlo

- **Задача:** для всех шести карт (Шухарта-SN/SR, CUSUM-SN/SR, EWMA-SN/SR)
  выбрать способ подбора параметров: книжный, марковская цепь, Монте-Карло.
- **Новое:** `utils/design_methods.py` (реестр и каталог «карта × способ»),
  `utils/shewhart_design.py` (`design_sign_a`, `design_signed_rank_a`),
  `simulate_cusum_arl`/`simulate_ewma_arl` (MC без PMF с усечением и
  `abort_after`), `estimate_cusum_arl`/`estimate_ewma_arl` + `ArlEstimate`,
  параметр `design_method` у всех функций подбора и методов карт;
  у Шухарта появились `design_a`.
- **Разведены оси имён:** `design_method` (как *искать* параметр) и
  `ooc_method` (как получать OOC-распределение SR — прежний `method`).
  Ломающая замена `method=` → `ooc_method=` в `design_kh`,
  `design_ewma_lambda_L`, `ewma_oc_curve`; поправлен
  `experiments/ewma/03_design_lambda_L.py`.
- **Числа:** MC и марковский движок совпадают в пределах SE:
  CUSUM-SN `n=20, k=6, h=8` — 229.2 ± 3.3 против 232.4;
  `design_h(20, 500, 6)` — `h=8` всеми способами; EWMA-SN `λ=0.1` —
  `L=2.68` (classic) против `L=2.675` (MC). MC в 10–100 раз медленнее.
- **Хитрости:** наивная бисекция по шумной ARL ломается — каждому узлу свой
  seed; при недостижимом номинале победитель зависит от seed (задокументировано).
  Широкие границы → `ARL=inf`; для MC это трактуется как «недостижимо».
- **Проверки:** `npc test --fast` — 403 passed (было 366); `npc test --slow` —
  20 passed; `npc examples` — 18 примеров совпали с книгой.
- **Ветка:** `feature/design-methods` от `master`; merge `fa92297` (`--no-ff`).

### 2026-11-10 — правило выбора узла: ближайший к номиналу

- **Решение пользователя (запомнить):** при подборе `h`/`L` всегда берётся
  **ближайший к номиналу** узел решётки (`min |ARL − номинал|`), а не
  консервативный «снизу». Реализовано: `ic_rule='nearest'` — умолчание во
  всех функциях `run_length_design` (5 сигнатур, 3 докстринга);
  `conservative` остался как альтернатива.
- **Последствия:** `design_sign_kh(10, 500, 1)` теперь `(k=3, h=9)` вместо
  `(k=7, h=2)`; CUSUM-SN `h=26` (было 24), CUSUM-SR `h=97` (было 96);
  достигнутый `ARL_IC` может быть **выше** номинала (539.2 при 500).
- **Тесты:** обновлены `test_design_kh_golden_pairs`,
  `test_design_h_*` (добавлен `test_design_h_default_is_nearest`).
  `pytest tests/` — 424 passed.
- **Статья** `docs/reports/mc_parameter_search.tex` (13 стр., errors=0,
  overfull=0): §4.5 переписан под ближайший узел, рис. `fig:crossing`
  исправлен (в легенде был неверный «ближайший»), рис. `fig:complexity` —
  две панели (линейные оси + полулог), рис. 1–4 без перекрытия легенд,
  таблица 2 пересчитана из `experiments/design_methods/01_compare_methods.py`.
- **README** обновлён: эталонная таблица `n=14` и описание правила.

### 2026-11-30 — Монте-Карло: один проход по сетке вместо перебора

- **Ядро `spc_core/run_length.py`:** добавлены `_step_table` (таблица
  2^16 квантилей вместо `searchsorted` на шаге), `_arl_curve` и две
  обёртки `simulate_arl_curve_cusum` / `simulate_arl_curve_ewma`. Одна
  матрица равномерных чисел, максимум накопленной статистики не убывает
  по времени, поэтому один проход даёт `ARL(h)` сразу для всех порогов.
  Суммы длин копятся разностным массивом (`delta`), серии выше точки
  остановки отпускаются — время зависит от длины серий, не от числа
  порогов.
- **`run_length_design`:** `design_h` и `design_ewma_L` при
  `engine == 'simulation'` считают кривую целиком, затем ищут номинал по
  готовой таблице (`search_curve` / ближайший узел). `n_evaluated`
  теперь число прогонов симуляции (1), а не число просмотренных узлов.
- **Замеры (`experiments/optimization/01_search_cost.py`):**
  CUSUM-SN 5 / 0,52 против 1 / 0,38 (×1,4); CUSUM-SR 40 / 2,83 против
  1 / 0,36 (×7,8); EWMA-SN 29 / 1,13 против 1 / 0,32 (×3,5);
  EWMA-SR 29 / 1,50 против 1 / 0,30 (×5,0).
- **Тесты:** `pytest tests/` — 435 (nonparametric-charts) и 359
  (spc-core), все зелёные. `test_design_h_monte_carlo_close_to_exact`
  снова проходит, `standard_error > 0`.
- **Презентация:** кадр 6 — блок «осторожно с МК» переписан (шум и запас
  по точности), кадр 7 — таблицы пересчитаны из `summary.csv`, кадр 8 —
  вывод «бисекция выигрывает и на МК». PDF 9 стр., Overfull 0.
  PNG-ассеты пересобраны `build_assets.sh` из обновлённых макросов.
- **Текст слайдов не раскрывает механизм ускорения** — по просьбе
  пользователя там только результаты.

### 2026-12-01 — Презентация: три приёма отдельными кадрами и кадр точности

- **Кадры 6–9 вместо одного.** Бисекция (`Приём 1`), кэш (`Приём 2`) и
  один проход по сетке (`Приём 3`) теперь объясняются каждый на своём
  кадре; механизм прохода раскрыт по явному разрешению пользователя.
- **Кадр 9 «Точность прохода и расхождения»:** таблица «худший узел по
  карте» (расхождение в % и в единицах SE) и таблица согласия параметров
  «марковская цепь против Монте-Карло» на найденном параметре.
- **Опыт `01_search_cost.py`:** добавлен `run_curve_engine()` — сверка
  `ARL` из прохода по сетке с прямой симуляцией на тех же узлах и при
  том же зерне; результат в `results/experiments/optimization/accuracy.csv`
  (+ столбцы `curve_seconds`, `curve_nodes`, `scan_seconds`).
- **Генератор `02_gen_slides_macros.py`:** добавлены блоки `BisScan*`,
  `*CacheTotal/HitShare`, `*McEvals`, `CurveNodes`, `CurveSpeedupMin/Max`,
  `Agr*` (параметр, `ARL`, расхождение), `Acc*` (худший узел, SE).
  Все числа кадров 6–9 берутся из CSV, в TeX ничего не вводится вручную.
- **Замеры стабилизированы:** `REPEATS_MC = 3`, марковские EWMA — три
  повтора (машина была загружена, разброс достигал 2×).
- **Ассеты:** перерисована `flow_bisect` (компактная вертикальная
  схема, прежняя не влезала в кадр), добавлены `flow_curve_pass`,
  `table_accuracy`, в `table_cache` — столбец попаданий.
- **Итог:** PDF 12 стр., Overfull 0.

### 2026-12-01 — PPTX-версия доклада (Arial, 16:9)

- **Файл:** `docs/reports/presentation/optimization_mc.pptx`, 18 слайдов,
  16:9, весь текст Arial; сборка — `build_pptx.py`, графики —
  `make_charts.py` → `assets_pptx/`.
- **Структура:** титул → данные X̄/R (таблица) → X̄/R-карты → p-карта →
  устройство карты → хвосты → три карты → задача ARL → Монте-Карло →
  перебор → бисекция → кэш → один проход → время → точность → проверка
  на `data.csv` → выводы → спасибо.
- **Числа:** из `optimization_mc_macros.tex` и `summary.csv`, данные
  примеров — из опытов Клячкина 2.7 и 4.5. Ничего не вводилось вручную.
- **Графики:** X̄, R, p, ARL(h), схема карты, хвосты, время, проверка на
  данных; шрифт Nimbus Sans (Arial-совместимый), кириллица через
  mathtext, `axes.unicode_minus=False`.
- **Проверка:** PPTX → PDF через LibreOffice → PNG; просмотрены все
  слайды, выходов фигур за границы нет, шрифт только Arial.
- **Особенности:** у фигур удалён `p:style`, иначе LibreOffice рисует
  тени; README — `docs/reports/presentation/README.md`.

### 2026-12-21 — рефакторинг: общие базы карт и сворачивание обёрток

- **Общие помощники:** `charts/_common.py` — `normalize_approach`,
  `APPROACH_ALIASES`, `calculate_median`; убраны дубли из `SignChart`,
  `SignedRankChart`, `CusumSignChart`, `CusumSignedRankChart`, `EwmaChart`.
- **База карт Шухарта:** `charts/_shewhart_base.py` — общий каркас
  `_calc_a_exact/_nearest/_normal`, `compare_approaches`,
  `calculate_limits`, `_find_violations`, `plot`, `plot_comparison`,
  `get_summary`, `run_length`, `false_alarm_probability`, `design_a`.
  `SignChart`/`SignedRankChart` оставляют статистику, распределения и
  подписи (ужатие ~832/839 → 241/324 строки).
- **База CUSUM:** `charts/_cusum_base.py` — накопление сумм,
  `_find_violations`, `plot`, `get_summary`, `plot_run_length`, `design_h`,
  `design_kh`. `CusumSignChart`/`CusumSignedRankChart` — только
  статистика, подписи и вызовы движков (~619/618 → 148/181 строк).
- **Обёртки `utils/`:** `statistics.py` и `plotting.py` заменены тонкими
  реэкспортами `spc_core.statistics` / `spc_core.plotting`; внутренние
  импорты карт, `utils/__init__.py` и `__init__.py` переведены на
  канонические модули `spc_core`. Публичные исторические пути сохранены.
- **Совместимость движков:** `_call_run_length` передаёт только
  поддерживаемые аргументы (версии `spc_rl_design` различаются `p`).
- **Проверка:** 139 тестов карт/стиля/реэкспортов проходят; падения
  интеграционных тестов связаны с установленной версией `spc_rl_design`
  (несовпадение сигнатур движков) и отсутствующим `spc_prep` в окружении.

### 2026-12-22 — объединение файлов карт CUSUM и Шухарта (как EWMA)

- **Карты Шухарта:** `charts/shewhart_chart.py` — `ShewhartChart` (общая
  база), `SignChart`, `SignedRankChart`; `_shewhart_base.py`,
  `sign_chart.py`, `signed_rank_chart.py` удалены.
- **CUSUM:** `charts/cusum_chart.py` — `CusumChart` (общая база),
  `CusumSignChart`, `CusumSignedRankChart`; `_cusum_base.py`,
  `cusum_sign_chart.py`, `cusum_signed_rank_chart.py` удалены.
- **Импорты:** `charts/__init__.py`, `__init__.py`, тесты, примеры,
  эксперименты и `docs/reports/scripts/gen_coords.py` переведены на
  `shewhart_chart`/`cusum_chart`; публичные имена классов сохранены.
- **Проверка:** компиляция и базовые сценарии классов проходят; полный
  `pytest` упирается в отсутствие `spc_prep` и несовпадение сигнатур
  установленного `spc_rl_design` (не связано с объединением).
