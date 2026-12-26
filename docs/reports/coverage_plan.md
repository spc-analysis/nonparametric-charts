# Покрытие книги Чакраборти: реестр и план

Единый реестр по книге Chakraborti & Graham (2019)
*Nonparametric Statistical Process Control*: **перевод** (что переведено) и
**реализация** (что реализовано, где и чем проверено). Что не сделано —
с планом работ.

- **Источник:** `docs/ref/chakraborti_s_graham_ma_nonparametric_statistical_process_co.pdf`
  (424 печ. стр.; печатная страница = PDF-страница − 22).
- **Перевод:** `book/` (LaTeX, `make -C book`), статус — `book/README.md`.
- **Ревизия:** 2026-11-09.
- **Нумерация страниц ниже — печатная** (как в книге и в докстрингах).
- **Правило обновления:** при переводе или реализации раздела — обновить
  статус в §2, дополнить §3 (или §4), убрать пункт из §5, обновить
  `book/README.md`, `.opencode/memory/book-map.md` и `tasks-completed.md`.

## 1. Как проверялось

1. Текст книги извлечён `pdftotext -layout`; сверены номера разделов,
   уравнений, примеров и печатных страниц (не по памяти и не по оглавлению
   из памяти проекта).
2. Код прочитан и сопоставлен с формулами: `src/nonparametric_charts/charts/*`,
   `src/nonparametric_charts/utils/*`.
3. Запущены проверки:

   | Команда | Результат |
   | --- | --- |
   | `.venv/bin/npc test --fast` | **366 passed**, 20 deselected (`@pytest.mark.slow`) |
   | `.venv/bin/npc examples` | **18 из 18** примеров — `ИТОГ: все значения совпали с книгой` |
   | `make -C book` | PDF перевода собран (101 стр.), `check-strict` без ошибок |
   | `make -C docs/reports` | 5 отчётов (`sn_`, `sr_`, `cusum_`, `ewma_`, `spc_foundations`), ошибок нет |

4. Расхождения с книгой не «замолчаны»: они выписаны в §6 с обоснованием.

## 2. Сводка

| Показатель | Значение |
| --- | --- |
| Реализовано схем (случай K) | 4 из 6: Shewhart-SN, Shewhart-SR, CUSUM-SN, CUSUM-SR |
| Реализовано схем (случай U) | 0 из 6 |
| Реализовано примеров книги | 18 из 26 (2.2–2.4, 4.1–4.15) |
| Реализован инструментарий гл. 2 | ✓ |
| Переведено книги | ≈ 180 из 368 печ. стр. (~49 %): гл. 2 полностью, гл. 3 полностью (с приложениями 3.1–3.3) |
| Полностью не начатые разделы | гл. 5 |
| Отчёты с описанием | 5 (`sn_`, `sr_`, `cusum_`, `ewma_`, `spc_foundations`) |
| Ноутбуки | 7 (по одной на каждую карту + глава 2) |
| Код карт | 4 класса в `src/nonparametric_charts/charts/` |

Статусы: **✓** — реализовано и проверено; **◐** — частично; **—** — нет.

### 2.1. Перевод книги

Исходники — `book/`, сборка — `make -C book`, подробности и правила —
`book/README.md`, термины — `book/glossary.md`. Проверка `make -C book check`
сверяет число маркеров `\todo` с ожидаемым, наличие рисунков и объём текста.

| Часть | Печ. стр. | Перевод | Объём / дефекты |
| --- | --- | --- | --- |
| Гл. 1. Обзор статистических концепций | 1–22 | — | 5 заголовков, 5 `\todo` |
| Гл. 2. Основы SPC | 23–62 | ✓ | 16/16 подразделов, ~12,8 тыс. слов |
| Гл. 3. Параметрические карты | 63–186 | ✓ | §3.1–3.14 и прил. 3.1–3.3, ~51,8 тыс. слов, 30 рис., 24 табл. |
| Гл. 4. Непараметрические карты | 187–324 | ✓ | §4.1–4.8 и прил. 4.1–4.3, ~39,8 тыс. слов, 33 рис., 32 табл. |
| Гл. 5. Прочие непараметрические карты | 325–368 | — | — |
| Прил. A. Таблицы | 369–380 | — | `\todo` |
| Прил. B. Программы | 381–412 | — | `\todo` |

Итого ~91,5 тыс. слов; PDF — 255 страниц. Следующий приоритет — гл. 5 и
приложения A/B.

### Матрица реализации по главам 2, 4–5

| Раздел | Стр. | Статус | Где реализовано |
| --- | --- | --- | --- |
| 2.1.1–2.1.8 Обзор SPC, изменчивость, карта | 23–36 | ✓ | теория в переводе `book/chapter-2.tex`; код не нужен |
| 2.1.9 Case K / Case U | 37 | ✓ | `utils/run_length.py` (Case U — план §5) |
| 2.1.10–2.1.11 Карта и проверка гипотез | 37–39 | ✓ | `false_alarm_rate`, `power` через `signal_probability` |
| 2.1.12 FAP, FAR, ARL, SDRL, MRL, ANSS, ANOS, ATS, I | 39–50 | ✓ | `utils/spc_foundations.py`: `RunLengthDistribution`, `chart_performance`, `false_alarm_probability`, `geometric_run_length` |
| 2.1.13 OC-кривые | 50–51 | ✓ | `oc_curve`, `oc_curve_normal`; у карт — `oc_curve()` |
| 2.1.14 Переменные объёмы выборки (пример 2.2) | 51–59 | ✓ | `variable_sample_limits`, `standardized_limits`, `standardized_statistics`, `examples/example_2_2_*` |
| 2.1.15 Размер сдвига δ | 59–60 | ✓ | `effect_size`; `resolve_shift`, `shift_to_delta` — сдвиг как `delta` или `mu1`/`target_value` = μ₁, `μ₀` из карты (§ 3.7б) |
| 2.1.16 Вероятностные границы (примеры 2.3–2.4) | 60–62 | ✓ | `probability_limits`, `k_sigma_limits`, `control_limits`, `examples/example_2_3_*`, `example_2_4_*` |
| 4.2.1.1 Shewhart по знакам | 189–196 | ✓ | `SignChart` |
| 4.2.1.1.2 Shewhart-SN + runs | 192 | ◐ | только пример 4.3 |
| 4.2.1.1.3 RL карты Шухарта (точный) | 192–196 | ✓ | `SignChart.run_length()` → `geometric_run_length` |
| 4.2.1.2 Shewhart по знаковым рангам | 196–202 | ✓ | `SignedRankChart` |
| 4.2.1.2.2 Shewhart-SR + runs | 199 | ◐ | только пример 4.5 |
| 4.2.1.2.3 RL карты Шухарта (точный) | 199–202 | ✓ | `SignedRankChart.run_length()` → `geometric_run_length` |
| Граф «раздел → файл → строки» (Case K) | 189–208 | ✓ | `docs/reports/graph/` (Obsidian vault) |
| 4.2.2.1 CUSUM-SN | 202–203 | ✓ | `CusumSignChart` |
| 4.2.2.2 CUSUM-SN + runs | 203 | — | в книге не исследовано |
| 4.2.2.3 RL: марковская цепь, симуляция | 203–205 | ✓ | `utils/run_length.py` |
| 4.2.2.4 CUSUM-SR | 205–206 | ✓ | `CusumSignedRankChart` |
| 4.2.2.4.2 CUSUM-SR + runs | 206 | — | в книге не исследовано |
| 4.2.2.4.3 RL: цепь, симуляция | 206–208 | ✓ | `utils/run_length.py` |
| 4.2.3.1 EWMA-SN | 208–210 | ✓ | `EwmaSignChart`, `docs/reports/ewma_verification.pdf` |
| 4.2.3.2 EWMA-SN + runs | 210 | — | в книге не исследовано |
| 4.2.3.3 RL EWMA-SN (цепь, симуляция) | 210–214 | ✓ | `utils/run_length.py` (`ewma_*`, `simulate_ewma_*`) |
| 4.2.3.4 EWMA-SR | 214–216 | ✓ | `EwmaSignedRankChart` |
| 4.2.3.5 EWMA-SR + runs | 216 | — | в книге не исследовано |
| 4.2.3.6 RL EWMA-SR (цепь, симуляция) | 216–218 | ✓ | `utils/run_length.py` |
| 4.3.1 Примеры 4.1–4.5 (Shewhart) | 219–229 | ✓ | `examples/` |
| 4.3.2 Примеры 4.6–4.10 (CUSUM) | 229–240 | ✓ | `examples/` |
| 4.3.3 Примеры 4.11–4.15 (EWMA) | 243–252 | ✓ | `examples/example_4_11…4_15`, отчёт `ewma_verification.pdf`, ноутбуки `ewma_*` |
| 4.4.1.1 Shewhart-Prec / Med | 254–275 | — | — |
| 4.4.1.2 Shewhart-MW | 275–281 | — | — |
| 4.4.2.1 CUSUM-EX | 281–285 | — | — |
| 4.4.2.2 CUSUM-rank | 285–287 | — | — |
| 4.4.3.1 EWMA-EX | 287–290 | — | — |
| 4.4.3.2 EWMA-rank | 290–293 | — | — |
| 4.5 Примеры 4.16–4.23 (случай U) | 293–307 | ✓ | `chapter-4.tex` (перевод), в код не переносились |
| 4.6–4.7 Оценивание, объём Phase I | 307 | ◐ | оговорка в отчётах |
| 4.8.1 Правила чувствительности | 308–311 | ◐ | примеры + WE-правила в базовом классе |
| Прил. 4.1–4.3 Выводы формул | 311–324 | ✓ | `chapter-4.tex` (результаты 4.1–4.12); в код не переносились |
| 5.2.1 Phase I: mean-rank / median / scale-rank | 331–343 | — | — |
| 5.2.2 Min / CUMIN | 343–348 | — | — |
| 5.2.3 Bootstrap | 348–353 | — | — |
| 5.2.4 Change-point | 353–357 | — | — |
| 5.2.5 Адаптивные (VSS/VSI и др.) | 357–368 | — | — |
| Прил. A Таблицы | 369–380 | — | не нужны: распределения считаются точно |
| Прил. B SAS-программы | 381–412 | — | не переносятся (реализация на Python) |

## 3. Реализовано

Для каждой строки: раздел книги и уравнения → код → где описано → чем
проверено. «Описано» — только файлы, где действительно есть теория и разбор
реализации, а не упоминание в списке.

### 3.0. Основы SPC — инструментарий главы 2 (§2.1.10–2.1.16, стр. 37–62)

- **Теория:** k-сигма границы `UCL/CL/LCL = μ_T ± kσ_T` (ур. 2.1, стр. 29);
  ошибки I/II рода и табл. 2.1 (стр. 38–39); `FAP = 1 − (1 − FAR)^m`
  (стр. 40); `N ~ GEO(p)`, `P(N ≤ t) = 1 − (1 − p)^t`,
  `ARL = 1/p`, `SDRL = √(1 − p)/p`, `MRL = ln 0.5/ln(1 − p)` (стр. 47);
  перцентили как наименьшее `t` с `P(N ≤ t) ≥ q` (стр. 42);
  `ANSS = ARL`, `ANOS = n·ANSS`, `ATS = ARL·l`, `I = ARL·n` (стр. 48–50);
  OC-кривые `β(δ)` и `1 − β` (стр. 50–51); средний/точный/стандартизованный
  подходы к переменным объёмам (стр. 52–55); `δ = |μ₁ − μ₀|/σ₀` (стр. 59);
  вероятностные границы — равные/неравные хвосты и односторонние
  (стр. 60–62, примеры 2.3–2.4).
- **Где реализовано:** `src/nonparametric_charts/utils/spc_foundations.py`
  (`ControlLimits`, `RunLengthDistribution`, `k_sigma_limits`,
  `probability_limits`, `control_limits`, `variable_sample_limits`,
  `standardized_limits`, `standardized_statistics`, `effect_size`,
  `false_alarm_rate`, `signal_probability`, `geometric_run_length`,
  `false_alarm_probability`, `oc_curve`, `oc_curve_normal`,
  `chart_performance`, константы `ARL_IC_INDUSTRY`, `FAR_INDUSTRY`,
  `MRL_IC_INDUSTRY`). Экспорт — `utils/__init__.py`. Методы
  `run_length()`, `false_alarm_probability()`, `oc_curve()` у
  `SignChart` и `SignedRankChart`.
- **Где описано:** `docs/reports/spc_foundations.tex/.pdf` (`make -C
  docs/reports foundations`, 6 графиков: пример 2.2, GEO(1/370), FAP(m),
  хвосты и OC-кривые, ARL/MRL(δ)); макросы —
  `experiments/spc_foundations/01_gen_figdata.py`;
  `notebooks/spc_foundations_analysis.ipynb` (12 разделов по каркасу,
  исполнен); `examples/README.md`.
- **Чем проверено:** `tests/test_spc_foundations.py` (41 тест),
  9 doctest в модуле (`pytest --doctest-modules`), `examples/example_2_2_*`,
  `example_2_3_*`, `example_2_4_*`: `z_{0.0015} = 2.968`, `z_{0.0005} = 3.291`,
  `z_{0.0025} = 2.807`, `MRL = 256.37` (p = 0.0027), `346.2` (p = 0.002),
  `FAP(m = 25) = 0.0654`, табл. 2.3 и 2.4 совпали.
- **Отклонения:** (1) метод среднего объёма берёт точное `n̄ = 4.333`
  (`2.118/7.882`), книга округляет до 4 (`2.000/8.000`); (2)
  `MRL = 256.12` при точной нормальной `FAR = 0.0026998`, книжное `256.37` —
  при округлённой `p = 0.0027`; (3) `false_alarm_rate(shifted=True)` даёт
  нижнюю верхнюю вероятность (как `PROB` прил. B), а не полную внутреннюю;
  (4) опечатка книги в табл. 2.2 (стр. 54): `7.68` вместо `7.64`.

### 3.1. Shewhart-SN — карта знаков (§4.2.1.1, стр. 189–196)

- **Теория:** `SN_i = Σ φ(X_ij − μ₀) = 2T_i − n` (ур. 4.1–4.2, стр. 189–190);
  пределы `UCL = a, CL = 0, LCL = −a` (ур. 4.3, стр. 190); сигнал `|SN_i| ≥ a`
  (стр. 190); `a` — наименьшее целое с `P(SN ≥ a) ≤ FAR₀/2` (стр. 191, Note 4.1);
  RL ~ GEO(FAR), `ARL = 1/FAR` (стр. 192–193).
- **Где реализовано:** `src/nonparametric_charts/charts/shewhart_chart.py`
  (`SignChart`: `_calc_a_exact`, `_calc_a_normal`, `_calc_a_nearest`,
  `calculate_limits`, `_find_violations`, `compare_approaches`, `plot`,
  `get_summary`); статистика — `src/nonparametric_charts/utils/statistics.py`
  (`sign_counts`, `sign_statistic`).
- **Где описано:** `README.md` (таблица карт); `docs/reports/sn_verification.tex`
  (разделы «Математические основы реализации», «Методы выбора константы $a$»,
  «Программная реализация», «Фазы I и II»); `notebooks/sign_chart_analysis.ipynb`;
  ADR-007 (выбор `a`), ADR-012/013 (режимы `normal`/`exact`), ADR-011 (подписи зон).
- **Чем проверено:** `tests/test_charts.py` (6 тестов SN),
  `tests/test_control_constant_selection.py::test_sign_exact_book_values`,
  `test_sign_normal_approximation`, `examples/example_4_1…4_3`;
  кросс-валидация с R — `experiments/sn/` (`npSPC`, `qcr`), отчёт §«Реализации
  на языке R».
- **Отклонения от книги:** три режима `a` (в книге — только точный
  консервативный; `normal` — асимптотика как в `npSPC::Limits_asymptotical`,
  `nearest` — учебный, может давать `FAR > α`); нулевые отклонения
  отбрасываются из `SN`; поддерживается только двусторонняя карта.

### 3.2. Shewhart-SR — карта знаковых рангов (§4.2.1.2, стр. 196–202)

- **Теория:** `T_n⁺ = Σ Ψ(x_ij − μ₀)R_ij` (ур. 4.4), `SR_i = Σ φ(x_ij − μ₀)R_ij`
  (ур. 4.5), связь `SR_i = 2T_n⁺ − n(n+1)/2` (стр. 197); пределы `±a`
  (ур. 4.6, стр. 198); сигнал `|SR_i| ≥ a`; `a` — наименьшее целое с
  `P(SR ≥ a) ≤ FAR₀/2` (стр. 198, Note 4.2).
- **Где реализовано:** `src/nonparametric_charts/charts/shewhart_chart.py`
  (`SignedRankChart`: `_sr_distribution`, `_calc_a_exact/_normal/_nearest`,
  `calculate_limits`, `compare_approaches`, `calculate_signed_rank_test`,
  `get_sr_table`, `get_signed_rank_matrix`); статистика —
  `utils/statistics.py` (`signed_rank_details`, `signed_rank_statistic`).
- **Где описано:** `README.md`; `docs/reports/sr_verification.tex` (те же
  разделы, что у SN); `notebooks/signed_rank_chart_analysis.ipynb`;
  ADR-012/013 (нормальная аппроксимация с `SD(SR) = √(n(n+1)(2n+1)/6)`).
- **Чем проверено:** `tests/test_charts.py` (5 тестов SR),
  `tests/test_control_constant_selection.py::test_signed_rank_exact_book_example_4_4`,
  `test_signed_rank_normal_approximation`, `examples/example_4_4…4_5`;
  R-сверка — `experiments/sr/`, отчёт §«Реализации на языке R».
- **Отклонения:** связки ранжируются методом `average` (книга предполагает
  непрерывное распределение без связок); нулевые отклонения исключаются;
  требуется `n ≥ 2`; только двусторонняя карта.

### 3.3. CUSUM-SN (§4.2.2.1, стр. 202–203)

- **Теория:** `SN_t⁺ = max(0, SN_{t−1}⁺ + SN_t − k)` (ур. 4.7);
  `SN_t⁻ = min(0, SN_{t−1}⁻ + SN_t + k)` (ур. 4.8); сигнал при `SN_t⁺ ≥ h`
  или `SN_t⁻ ≤ −h`; `k > 0`, `h > 0`.
- **Где реализовано:** `src/nonparametric_charts/charts/cusum_chart.py`
  (`CusumSignChart`: `calculate_limits`, `_find_violations`, `run_length`,
  `plot_run_length`, `design_h`, `design_kh`).
- **Где описано:** `README.md`; `docs/reports/cusum_verification.tex`
  («Идея CUSUM и непараметрические статистики», «Статистика знаков: CUSUM-SN»,
  «Классы карт и API»); `notebooks/cusum_sign_analysis.ipynb`;
  `docs/reports/cusum_plan.md` (досье §4.2.2.1); ADR-020 (архитектура).
- **Чем проверено:** `tests/test_cusum_sign_chart.py` (9 тестов, включая пути
  и сигнал примера 4.6); `examples/example_4_6…4_8` (4.8 — марковская цепь,
  `ARL = 16.62`); `experiments/cusum/` (OC, подбор, производительность).
- **Примечание:** `n = 1` трактуется как индивидуальные наблюдения
  (`SN_t = ±1`) — так же, как в книге (стр. 190, 202).

### 3.4. CUSUM-SR (§4.2.2.4, стр. 205–206)

- **Теория:** `SR_t⁺ = max(0, SR_{t−1}⁺ + SR_t − k)` (ур. 4.10);
  нижняя ветвь (ур. 4.11); сигнал `SR_t⁺ ≥ h`, `SR_t⁻ ≤ −h`; счётчики `N⁺/N⁻`
  и оценка точки сдвига `t − N` (стр. 237).
- **Где реализовано:** `src/nonparametric_charts/charts/cusum_chart.py`
  (`CusumSignedRankChart`).
- **Где описано:** `docs/reports/cusum_verification.tex` («Статистика знаковых
  рангов: CUSUM-SR»); `notebooks/cusum_signed_rank_analysis.ipynb`;
  `cusum_plan.md` (досье §4.2.2.4); ADR-022.
- **Чем проверено:** `tests/test_cusum_signed_rank_chart.py` (11 тестов,
  в т.ч. `test_cusum_sr_lower_branch_uses_plus_k`), `examples/example_4_9…4_10`.
- **Отклонение (осознанное):** в ур. 4.11 (стр. 206) напечатано `− k` в нижней
  ветви; пример 4.9 (стр. 237) и симметрия с ур. 4.8 требуют `+ k`. Реализация
  следует примеру, опечатка зафиксирована в докстринге и в §6.

### 3.5. Распределение длины серии CUSUM (марковская цепь)

- **Теория:** `S_t⁺ = min{h, max{0, S_{t−1}⁺ + SN_t − k}}` (ур. 4.9, стр. 203);
  `S_t⁺ = min{h, max{0, S_{t−1}⁺ + SR_t − k}}` (ур. 4.12, стр. 206);
  характеристики RL по `Q` — §3.6.1.2, ур. 3.21–3.24 (стр. 112).
- **Где реализовано:** `src/nonparametric_charts/utils/run_length.py`
  (`cusum_run_length`, `cusum_sign_run_length`, `cusum_signed_rank_run_length`,
  `RunLengthResult`: ARL, SDRL, MRL, перцентили, PMF/CDF, `Q`).
- **Где описано:** `docs/reports/cusum_verification.tex` («Длина серии:
  марковская цепь», «Точный расчёт длины серии»); ADR-023 (движок),
  ADR-025 (стартовое состояние двусторонней цепи).
- **Чем проверено:** `tests/test_run_length.py` (18), `test_run_length_invariants.py`
  (22: монотонность по `h`, `k`, связь с симуляцией),
  `test_run_length_performance.py` (5, `slow`);
  `examples/example_4_8` (`ARL = 16.62`), `example_4_10` (`ARL = 6.81`);
  кросс-валидация Python↔R: `experiments/cusum/05_cross_validation.{py,R}`
  (по журналу задач 2026-10-20: статистики совпадают, сигналы 918/918, ARL
  на общих данных совпадает; запуск требует отдельного R-окружения `npSPC`).

### 3.6. Симуляция RL (§4.2.2.3.2, стр. 204–205; §4.2.2.4.3, стр. 206–208)

- **Теория:** пошаговый алгоритм (шаги 1–7) с `100 000` повторов; для
  CUSUM-SR — по симметричному непрерывному распределению.
- **Где реализовано:** функции `simulate_cusum_run_length`,
  `simulate_cusum_sign_run_length`, `simulate_cusum_signed_rank_run_length`
  в `utils/run_length.py`; у карт — методы `run_length()` / `plot_run_length()`.
- **Где описано:** `cusum_verification.tex` («Независимые методы расчёта $ARL$»);
  `experiments/cusum/README.md`.
- **Чем проверено:** `tests/test_run_length.py::test_simulation_matches_markov_for_figure_4_5`,
  `experiments/cusum/02_sr_exact_vs_mc.py`, `tests/test_run_length_performance.py`.

### 3.7. Выбор `(k, h)` и OC-кривые (§3.2.2, стр. 67–72; §4.2.2, стр. 202–203)

- **Теория:** `k` как аналог `δ/2` (`k = E[Z_δ]/2` для непараметрических
  статистик), `h` подбирается под номинальный `ARL_IC`, цель — минимум
  `ARL_OOC` при ограничении `ARL_IC`; OC-кривые `ARL(δ)` — §2.1.13 (стр. 50).
- **Где реализовано:** `spc_rl_design.run_length_design`
  (`design_cusum_h`, `design_cusum_sign_h`, `design_cusum_signed_rank_h`,
  `design_cusum_kh`, `design_cusum_sign_kh`, `design_cusum_signed_rank_kh`,
  `reference_k`, `oc_curve`, `DesignResult`, кэш `cached_arl`); прежние имена
  `design_h`/`design_kh`/… — рабочие алиасы. Реэкспорт —
  `src/nonparametric_charts/utils/run_length_design.py`.
- **Где описано:** `cusum_verification.tex` («Выбор $(k,h)$ и номиналы»,
  «Дизайн $(k,h)$», «OC-кривые», «Дизайн $(k,h)$ и открытое расхождение»);
  ADR-024 (правило выбора), ADR-026 (ускорение); `experiments/cusum/README.md`.
- **Чем проверено:** `tests/test_run_length_design.py` (52),
  `test_run_length_design_parallel.py` (6) — в т.ч.
  `test_design_kh_golden_pairs`; `experiments/cusum/01_oc_curves.py`,
  `03_kh_design.py`, `07_grid_resolution.py`.
- **Сверх книги:** методы независимой проверки ARL — renewal
  (`renewal_cusum_run_length`), приближения Зигмунда (`siegmund_arl`)
  и Вальда (`wald_arl`), их сравнение (`compare_arl_methods`); в книге этих
  формул нет, они служат кросс-проверкой марковского расчёта.

### 3.7б. Сдвиг как `delta` или `target_value` = μ₁; учёт `p₀` (§2.1.15, стр. 59–60)

- **Что:** у методов карт `design_kh`/`design_lambda_L` сдвиг задаётся
  **ровно одним** способом: `delta` в единицах σ либо `target_value` —
  новое положение `μ₁`, тогда `δ = (μ₁ − μ₀)/σ`, σ оценивается по данным
  карты (`pooled`/`overall`/`robust`) или задаётся явно. `μ₀` не
  передаётся: он всегда `chart.target_value` (по умолчанию — медиана).
- **Режимы:** `target_value == μ₀` — `UserWarning` и подбор только `h`/`L`
  под `ARL_IC` (`ARL_OOC = NaN`); `delta` + другой `target_value` —
  `ValueError`; для `sided='upper'`/`'lower'` проверяется знак δ.
- **`p₀ = P(X ≥ μ₀) ≠ 0.5`:** IC-распределение `SN` смещено
  (`E[SN] = n(2p₀−1)`); движок строит IC по `sign_step_distribution(n, p0)`,
  OOC — по `p(δ) = sf(q₀ − δ)`, `q₀ = ppf(1−p₀)`, сетку `k` — от дрейфа
  `E[Z₀]`, EWMA центрируется на `E[S₀]` с `σ_SN = 2√(n p₀(1−p₀))`.
  Для SR при `p₀ ≠ 0.5` — предупреждение (нужна симметрия относительно μ₀).
- **Где реализовано:** `spc_rl_design.run_length_design` (`resolve_shift`,
  `p0` у `design_cusum_kh`/`design_ewma_lambda_l`,
  `sign_step_distribution_shift(p0=...)`, `ooc_by_delta`, `p0` в
  результатах); `src/nonparametric_charts/charts/_design_shift.py`
  (`plan_shift`, `chart_p0`, `scale_kwargs`, `validate_direction`, режим
  «только IC»); `src/nonparametric_charts/utils/scales.py`
  (`estimate_process_sigma`, `estimate_p0`, `shift_to_delta`).
- **Где описано:** README (раздел «Сдвиг»), ADR-032.
- **Чем проверено:** `spc-rl-design/tests/test_run_length_design.py`
  (`resolve_shift`, `p0`, `mu1`, нижняя ветвь, дрейф `k`);
  `nonparametric-charts/tests/test_rl_design_integration.py`.
- **Сверх книги:** учёт `p₀ ≠ 0.5` для CUSUM/EWMA-SN; в книге знаковая
  карта предполагает μ₀ = медиана (`p₀ = 0.5`). При `p₀ = 0.5` формулы
  сводятся к книжным, golden-числа не меняются.

### 3.7в. Сдвинутое целевое значение `μ₀ = медиана + shift·s` (Шухарт-SN, EWMA-SN)

- **Что:** для знаковых карт Шухарта и EWMA целевое значение можно
  сдвинуть: `μ₀ = медиана + shift·s`, `p = P(X > μ₀)` по эмпирической ФР
  данных. Сдвиг `shift` передаётся явно (в единицах `s`); при
  `shift ≠ 0` без `sigma` (`s > 0`) — `ValueError`. Для SR-карт сдвиг
  запрещён (нужна симметрия относительно μ₀).
- **Формулы:** `SN = 2T − n`, `T ~ Bin(n, p)`; `CL = n(2p − 1)`,
  `σ_SN = 2√(np(1 − p))`. Шухарт-SN: границы — квантили `Bin(n, p)` в
  шкале `SN` (`LCL = 2q_{α/2} − n`, `UCL = 2q_{1−α/2} − n`). EWMA-SN:
  стартовое `Z₀ = CL`, `UCL/LCL = CL ± L·σ_SN·√(λ/(2−λ))` (стационарные)
  или `CL ± L·σ_SN·√(λ/(2−λ)·(1 − (1−λ)^{2t}))` (точные); односторонние
  карты центрируются и сбрасываются относительно `CL`.
- **Подписи:** в заголовке графика — `сдвиг = +1.5 s` (только при
  `shift ≠ 0`); в info-строке — эффективный порог `μ₀ + shift·s` и `p`.
- **Подбор:** `design_L`, `design_lambda_L`, `oc_curve`, `design_a`,
  `run_length` используют `p`, `σ_SN` и `CL` карты; OOC-распределение
  движка `SN` — `p(δ) = sf(q₀ − δ)`, `q₀ = ppf(1 − p₀)`.
- **Где реализовано:** `spc-core/src/spc_core/empirical.py`
  (`empirical_cdf_at`, `empirical_exceedance_probability`, `empirical_p0`
  со `shift`); `spc-rl-design/src/spc_rl_design/run_length.py`
  (`sign_step_distribution(n, p)`, `_ewma_chain(center)`, `ewma_sign_run_length`);
  `run_length_design.py` (`_ewma_sigma`, `_ewma_center`,
  `sign_step_distribution_shift(p0=...)`, `design_ewma_l`, `design_ewma_lambda_l`,
  `ewma_oc_curve`); `shewhart_design.py` (`design_shewhart_sign_a(p0=...)`);
  `nonparametric-charts/src/nonparametric_charts/charts/shewhart_chart.py`
  (`ShewhartChart(shift, sigma)`, `_sign_threshold`, `_sign_shift_bounds`),
  `ewma_chart.py` (`EwmaChart(shift, sigma)`, `_p_for_shift`,
  `_center_for_shift`); `utils/scales.py` (`estimate_p0(..., shift=...)`).
- **Чем проверено:** `spc-core/tests`, `spc-rl-design/tests`,
  `nonparametric-charts/tests` (`test_charts.py`, `test_ewma_charts.py`,
  `test_rl_design_integration.py`).

### 3.7а. Способы подбора параметров: classic, markov, monte_carlo

- **Что:** единый выбор движка подбора для всех шести карт — Шухарта
  (SN/SR), CUSUM (SN/SR), EWMA (SN/SR). `classic` — книжное правило,
  `markov` — точная марковская цепь, `monte_carlo` — оценка RL симуляцией
  (§4.2.2.3.2, стр. 205; §4.2.3.3.2, стр. 212).
- **Где реализовано:** `spc_rl_design` — `DESIGN_METHODS`,
  `design_method_info`, `normalize_design_method`, `design_shewhart_sign_a`,
  `design_shewhart_signed_rank_a`, `simulate_cusum_arl`, `simulate_ewma_arl`,
  `estimate_cusum_arl`, `estimate_ewma_arl`, `ArlEstimate`, параметр
  `design_method` у `design_cusum_h`/`design_cusum_kh`/`design_ewma_l`/
  `design_ewma_lambda_l`. У карт: `design_a`, `design_h`, `design_L`,
  `design_lambda_L`. Устаревшие имена (`design_h`, `design_kh`,
  `design_ewma_L`, `design_sign_a`, …) сохранены алиасами.
- **Точность:** общие `arl_tol = 0.014` и `max_refine = 1` — при промахе
  `ARL` больше допуска поиск повторяется с половинным шагом (`ν` цепи, узлы
  `L` и `n_rep` Монте-Карло, шаг сетки `k`); шаг `h` CUSUM не дробится
  (ступенчатая `ARL(h)`).
- **Где описано:** README (раздел «Подбор параметров»),
  `experiments/design_methods/README.md`, ADR-030.
- **Чем проверено:** `tests/test_design_methods.py` (37);
  `experiments/design_methods/01_compare_methods.py`.

### 3.8. Примеры книги 4.1–4.10 (§4.3.1–4.3.2, стр. 219–240)

| Пример | Стр. | Что | Скрипт |
| --- | --- | --- | --- |
| 4.1 | 219–221 | Shewhart-SN, `n = 1` | `examples/example_4_1_shewhart_sn_individual.py` |
| 4.2 | 222–224 | Shewhart-SN, `n = 10` | `examples/example_4_2_shewhart_sn_subgrouped.py` |
| 4.3 | 224–225 | Shewhart-SN + «2 из 2», `UWL/LWL = ±6` | `examples/example_4_3_shewhart_sn_runs_2of2.py` |
| 4.4 | 225–228 | Shewhart-SR, `n = 4` | `examples/example_4_4_shewhart_sr_signed_rank.py` |
| 4.5 | 228–229 | Shewhart-SR + «2 из 2» | `examples/example_4_5_shewhart_sr_runs_2of2.py` |
| 4.6 | 229–231 | CUSUM-SN, `n = 1`, сигнал `t = 28` | `examples/example_4_6_cusum_sn_individual.py` |
| 4.7 | 232–233 | CUSUM-SN, `n = 10`, сигнала нет | `examples/example_4_7_cusum_sn_subgrouped.py` |
| 4.8 | 233–236 | CUSUM-SN, цепь, `ARL = 16.62` | `examples/example_4_8_cusum_sn_markov.py`; лист `experiments/chakraborti-2019/4.8_cusum_sn_markov/` |
| 4.9 | 236–238 | CUSUM-SR, сигналы `t = 10, 12` | `examples/example_4_9_cusum_sr.py` |
| 4.10 | 238–240 | CUSUM-SR, цепь, `ARL = 6.81` | `examples/example_4_10_cusum_sr_markov.py` |

Описано: `examples/README.md` (таблица с проверяемыми величинами и страницами),
`.opencode/memory/book-map.md`. Запуск — `npc examples`. Текущий прогон:
10/10 `OK`.

Выводы по отдельным примерам собираются в
`experiments/chakraborti-2019/<номер>_<slug>/findings.md`; реестр —
`experiments/chakraborti-2019/INDEX.csv`, сводка —
`experiments/chakraborti-2019/FINDINGS.md`. Пока заведён один лист —
4.8 (`совпадает полностью`, 13 проверок).

## 4. Реализовано частично

1. **Правила серий «2 из 2» для карт Шухарта** (§4.2.1.1.2, стр. 192;
   §4.2.1.2.2, стр. 199; §4.8.1, стр. 308–311).
   Сейчас: логика живёт в учебных скриптах
   `examples/example_4_3_*`, `example_4_5_*` (функция `_two_of_two`),
   в API карт её нет; `BaseControlChart.check_western_electric_rules`
   реализует общие правила 1–4 (2 из 3 в зоне A, 4 из 5 в зоне B, 8 подряд
   с одной стороны), но они не привязаны к непараметрическим UWL/LWL
   и не входят в расчёт RL.
2. **Распределение длины серии при правилах серий.** Полное GEO-распределение
   (PMF/CDF/SDRL/перцентили) для правила 1-of-1 теперь есть —
   `utils/spc_foundations.py::geometric_run_length` и
   `SignChart.run_length()`/`SignedRankChart.run_length()`. Не реализован
   RL только для схем, где сигнал даёт комбинация правил (2 из 2 и др.).
3. **Односторонние карты** (стр. 190–191, 198, 209–210, 215–216).
   Сейчас: у CUSUM расчёт RL умеет `sided='upper'/'lower'`; модуль гл. 2
   строит односторонние вероятностные границы (пример 2.4), но сами классы
   карт SN/SR/CUSUM/EWMA односторонними не бывают.
4. **Оценивание `μ₀` по данным** (§4.6–4.7, стр. 307).
   Сейчас: при `target_value=None` берётся медиана всех данных, но номинальные
   `FAR/ARL` при этом не гарантируются — это оговорено в отчётах
   (`sn_verification.tex` §«Фазы I и II», `Направления развития»), но не
   оформлено ни предупреждением в API, ни поправкой.

## 5. Не реализовано — план

Порядок — по возрастанию стоимости и по зависимостим (EWMA опирается на
готовую инфраструктуру CUSUM; случай U требует новых абстракций и потому идёт
после). Каждый пункт выполняется по процедуре ADR-019
(`.opencode/commands/new-chart.md`): досье первоисточника → ядро → примеры →
тесты → опыты → ноутбук → отчёт → README → память.

### Этап 0. Перевод книги (`book/`)

| ID | Задача | Источник | Результат |
| --- | --- | --- | --- |
| P0.2 ✓ | Гл. 3: §3.8–3.13, §3.14, прил. 3.1–3.3 | 133–186 | закрыто 2026-11-07: дописаны в `chapter-3.tex`, гл. 3 переведена целиком |
| P0.3 | Гл. 1: §1.1–1.5 | 1–22 | `chapter-1.tex`; `EXPECTED_TODO['chapter-1.tex'] = 0` |
| P0.4 ✓ | Гл. 4: §4.1–4.8, прил. 4.1–4.3 | 187–324 | закрыто 2026-11-07: `chapter-4.tex`, гл. 4 переведена целиком |
| P0.5 | **Гл. 5** (текущий приоритет) | 325–368 | `chapter-5.tex` |
| P0.6 | Прил. A (таблицы) и B (SAS-программы) | 369–412 | заменить `\todo` в `document.tex` |
| P0.7 | Терминологическая сверка перевода с кодом и ноутбуками | — | `book/glossary.md`, единые термины в докстрингах |

P0.1 (16 рисунков гл. 3, печ. 92–125) закрыт 2026-11-07: вырезаны из PDF
книги автоматически (`book/extract_figures.py`, см. §7).

После каждой порции: обновить `book/README.md`, `EXPECTED_TODO`, эту матрицу;
`make -C book check-strict` должен быть зелёным.

### Этап 1. Закрыть пробелы в уже реализованном (S/M)

| ID | Задача | Источник | Результат |
| --- | --- | --- | --- |
| P1.1 ✓ | Полное RL-распределение карт Шухарта: GEO(`FAR`), PMF/CDF, SDRL, перцентили; единый интерфейс с `RunLengthResult` | §4.2.1.1.3, стр. 192–196; §4.2.1.2.3, стр. 199–202 | закрыто 2026-11-09: `geometric_run_length` в `utils/spc_foundations.py`; методы `run_length()` у `SignChart`/`SignedRankChart` |
| P1.1a ✓ | Инструментарий главы 2: границы, `FAR/β`, `FAP`, `ARL/SDRL/MRL`, `ANSS/ANOS/ATS/I`, OC-кривые, переменные объёмы, `δ` | §2.1.10–2.1.16, стр. 37–62 | закрыто 2026-11-09: `utils/spc_foundations.py`, примеры 2.2–2.4, отчёт, ноутбук (см. §3.0) |
| P1.2 | Односторонние карты SN/SR (UCL-only, LCL-only) | стр. 190–191, 198 | параметр `sided` у обеих карт, тесты на односторонние пределы |
| P1.3 | Runs-правило «2 из 2» в API: UWL/LWL, правило серий, RL/ARL для схемы | §4.2.1.1.2, стр. 192; §4.2.1.2.2, стр. 199; §4.8.1, стр. 308–311 | общий модуль правил, перенос `_two_of_two` из примеров, сверка с 4.3/4.5 |
| P1.4 | Оговорка Case U: предупреждение при оценке `μ₀` по данным + документация поправок | §4.6–4.7, стр. 307 | `warnings.warn`, раздел в отчётах, тест |
| P1.5 | Реестр «раздел книги → код → тест» в виде таблицы в этом файле, поддержка при каждом релизе | §2 | обновление `coverage_plan.md` |

### Этап 2. EWMA (§4.2.3, стр. 208–218; примеры 4.11–4.15, стр. 240–252)

| ID | Задача | Источник | Результат |
| --- | --- | --- | --- |
| P2.1 ✓ | `EwmaSignChart`: `Z_t = λSN_t + (1−λ)Z_{t−1}`, точные и стационарные границы | ур. 4.13–4.17, стр. 208–210 | закрыто 2026-11-09: `charts/ewma_chart.py`, `tests/test_ewma_charts.py` |
| P2.2 ✓ | RL EWMA-SN: марковская цепь по подынтервалам `ν = 2s+1` | §4.2.3.3.1, ур. 4.18–4.19, стр. 210–214 | закрыто 2026-11-09: `ewma_run_length`; табл. 4.4 при `ν=101/501/1001` совпала |
| P2.3 ✓ | RL EWMA-SN: симуляция | §4.2.3.3.2, стр. 212–214 | закрыто: `simulate_ewma_*`, тест «MC ≈ цепь», опыт `02_markov_vs_simulation.py` |
| P2.4 ✓ | `EwmaSignedRankChart` с `σ_SR = √(n(n+1)(2n+1)/6)` | ур. 4.20–4.22, стр. 214–216 | закрыто: класс + тесты; опечатка примера 4.14 зафиксирована |
| P2.5 ✓ | RL EWMA-SR: цепь и симуляция | §4.2.3.6, стр. 216–218 | закрыто: `simulate_ewma_signed_rank_*`, `run_length()`/`plot_run_length()` |
| P2.6 ✓ | Примеры 4.11–4.15 | стр. 240–252 | закрыто: `examples/example_4_11…4_15`, `npc examples` — 15/15 |
| P2.7 | (исследовательское) runs-правила для EWMA-SN/SR | §4.2.3.2, стр. 210; §4.2.3.5, стр. 216 | в книге не исследовано — только при явном запросе |

### Этап 3. Случай U (§4.4–4.5, стр. 253–307)

| ID | Задача | Источник | Результат |
| --- | --- | --- | --- |
| P3.1 | `ShewhartPrecChart` / `MedChart`: пределы — порядковые статистики `X_(a:m)`, `X_(b:m)`; статистика — порядковая статистика тестовой выборки | §4.4.1.1, ур. 4.25, стр. 254–275 | новый класс + условное/безусловное RL |
| P3.2 | RL Shewhart-Prec: условное и безусловное распределение (метод CUC), симуляция | §4.4.1.1.2–4.4.1.1.5, стр. 260–267 | `utils/run_length_case_u.py` |
| P3.3 | `ShewhartMWChart` по статистике Манна–Уитни | §4.4.1.2, стр. 275–281 | новый класс, примеры 4.16–4.17 |
| P3.4 | `CusumExChart` (exceedance) | §4.4.2.1, стр. 281–285 | новый класс, пример 4.20 |
| P3.5 | `CusumRankChart` (Wilcoxon rank-sum) | §4.4.2.2, стр. 285–287 | новый класс, пример 4.21 |
| P3.6 | `EwmaExChart` | §4.4.3.1, стр. 287–290 | новый класс, пример 4.22 |
| P3.7 | `EwmaRankChart` | §4.4.3.2, стр. 290–293 | новый класс, пример 4.23 |
| P3.8 | Примеры 4.16–4.23 | §4.5, стр. 293–307 | `examples/example_4_16…4_23` |
| P3.9 | Влияние оценивания и объём Phase I: поправки к номиналам | §4.6–4.7, стр. 307 | раздел в отчёте, режим `estimated_parameters` |

Замечание: случай U требует эталонной выборки Phase I (`m` наблюдений),
поэтому начинать надо с общей абстракции «reference sample + Phase II test
sample», иначе каждая карта будет дублировать код.

### Этап 4. Глава 5 (§5.2, стр. 326–368)

| ID | Задача | Источник | Приоритет |
| --- | --- | --- | --- |
| P4.1 | Phase I: mean-rank chart | §5.2.1.2.1, стр. 331–336 | средний |
| P4.2 | Phase I: median chart | §5.2.1.2.2, стр. 336–339 | средний |
| P4.3 | Phase I: scale-rank chart | §5.2.1.2.3, стр. 340–343 | низкий |
| P4.4 | Min chart, CUMIN | §5.2.2, стр. 343–348 | низкий |
| P4.5 | Bootstrap-карты | §5.2.3, стр. 348–353 | низкий |
| P4.6 | Change-point модели | §5.2.4, стр. 353–357 | низкий |
| P4.7 | Адаптивные схемы (VSS/VSI, прочие) | §5.2.5, стр. 357–368 | низкий |

### Вне области работ

- **Глава 3** (параметрические карты, стр. 63–186) — соседний репозиторий
  `../parametric-charts`; здесь не реализуется (ADR-009).
- **Приложение A** (таблицы, стр. 369–380) — не нужно: биномиальные
  и знаково-ранговые распределения считаются точно.
- **Приложение B** (SAS-программы, стр. 381–412) — не переносится.

### Критерии готовности пункта плана

1. Формулы и правило сигнала сверены с книгой, в докстринге — раздел
   и печатная страница.
2. Числа примеров книги совпадают (`npc examples` → `OK`), тесты API зелёные.
3. Есть независимая проверка: марковская цепь ↔ симуляция ↔ (если возможно)
   R-пакет или приближение.
4. Обновлены: `examples/README.md`, отчёт в `docs/reports/`, ноутбук,
   `README.md`, `book-map.md`, `tasks-completed.md`, ADR при архитектурном
   решении.

## 6. Расхождения и открытые вопросы

1. **Рис. 4.6, стр. 207** (`CUSUM-SR`, `n = 10, k = 41, h = 24`, заявлено
   `ARL_IC ≈ 500`): точный марковский расчёт даёт `≈ 80 600`; подбор под 500
   при `k = 41` даёт `h = 14` (см. `cusum_verification.tex` §«Дизайн $(k,h)$
   и открытое расхождение»). Причина не установлена — возможно, иные `k/h`
   в SAS-программе. Не блокирует: сами формулы и примеры 4.9/4.10 сходятся.
2. **Ур. 4.11, стр. 206**: `− k` в нижней ветви — опечатка (см. §3.4).
3. **Рис. 4.5 и 4.6** — это выводы распределения RL, а не OC-кривые; в отчёте
   OC-кривые считаются собственной реализацией.
4. **Связки и нули.** Книга предполагает непрерывные данные; в реализации
   нули отбрасываются, связки ранжируются `average`. Поведение
   задокументировано, но влияние на FAR не исследовано (пункт для отчёта).
5. **Режим `nearest`** не из книги и может давать `FAR > α`; в отчёте помечен
   как учебный/сравнительный (см. §«Направления развития» в
   `sn_verification.tex`).

## 7. Журнал ревизий

| Дата | Что проверено | Итог |
| --- | --- | --- |
| 2026-11-07 | Гл. 4 целиком, §4.1–4.8 и прил. 4.1–4.3 (печ. 187–324): карты в случаях K и U, Shewhart-Prec/Med, Shewhart-MW, CUSUM-EX, CUSUM-rank, EWMA-EX, EWMA-rank, робастность, правила серий | `chapter-4.tex` 39,8 тыс. слов, 33 рис., 32 табл., ур. 4.1–4.63; PDF 255 стр.; `make -C book check-strict` — без ошибок |
| 2026-11-07 | Перевод перенесён в `book/`, собрана проверка `check_translation.py`; сверка разделов/уравнений/страниц; `npc test --fast`; `npc examples` | PDF 101 стр.; 302 passed; 10/10 примеров `OK`; реестр создан |
| 2026-11-07 | Гл. 3, §3.8–3.14 и прил. 3.1–3.3 (печ. 133–186): карты CUSUM/EWMA в случае U, метод CUC, правила серий, карты Фазы I, робастность | `chapter-3.tex` 51,8 тыс. слов, 30 рис., 24 табл.; PDF 147 стр.; `make -C book check-strict` — без ошибок |
| 2026-11-07 | Гл. 3, §3.7 «Задача оценивания параметров и её влияние на эффективность контрольной карты» (печ. 131–132) | `chapter-3.tex` +729 слов; PDF 102 стр.; `make -C book check-strict` — без ошибок |
| 2026-11-07 | Рисунки гл. 3 (3.8–3.23) вырезаны из PDF книги скриптом `book/extract_figures.py`; 3.19 склеен из двух страниц | 16 PNG; `make -C book check-strict` — без ошибок; PDF 101 стр., 2,5 МБ |
| 2026-11-09 | Сверка Case K (§4.2.1.1–4.2.2.4, стр. 189–208) с книгой; граф «раздел → страницы → файл → строки» в `docs/reports/graph/` | расхождений нет; 311 тестов, 10 примеров; op: ошибка ур. 4.11 (стр. 206) подтверждена |
| 2026-11-09 | Глава 2 «Основы SPC» (§2.1.10–2.1.16, стр. 37–62): модуль `spc_foundations`, примеры 2.2–2.4, tests 41, отчёт, ноутбук | `npc examples` 18/18; 366 быстрых тестов; отчёт `spc_foundations.pdf` (6 стр.) без ошибок |
| 2026-11-09 | EWMA §4.2.3 (стр. 208–218), примеры 4.11–4.15: классы `EwmaSignChart`/`EwmaSignedRankChart`, марковская цепь и симуляция, подбор `L` и `(λ,L)`, OC-кривые, тесты, примеры, отчёт, два ноутбука, опыты | 33 теста EWMA + 324 быстрых; примеры 15/15; табл. 4.4 совпала; опечатка 4.14 (`±1.94` → `±3.51`) |
