---
раздел: "4.2.1.1"
страницы: "189–196"
файл: "src/nonparametric_charts/charts/sign_chart.py"
тип: карта
---

# Карта знаков Шухарта (SignChart)

> Chakraborti & Graham (2019), §4.2.1.1, стр. 189–196. Case K — параметры известны (§2.1.9, стр. 37).

## Абзацы книги

- ур. 4.1–4.2 (стр. 189–190) — статистика SN_i и функция φ;
- ур. 4.3 (стр. 190) — UCL = a, CL = 0, LCL = −a;
- стр. 191 — a: наименьшее достижимое с P(SN ≥ a) ≤ FAR₀/2;
- стр. 192 — P(SN ≥ a) = (0.5)ⁿ Σ_{i=⌈(n+a)/2⌉}^{n} C(n, i).

## Формула

```
SN_i = Σ_j φ(X_ij − μ₀) = 2T_i − n
UCL = a,  CL = 0,  LCL = −a
сигнал: |SN_i| ≥ a
```

## Файл и функции

`src/nonparametric_charts/charts/sign_chart.py` — 724 строк.

- `normalize_approach` — строки 102–111
- `SignChart.__init__` — строки 152–180
- `SignChart._calculate_median` — строки 186–190
- `SignChart._calculate_signs_for_row` — строки 192–205
- `SignChart._p_sn_ge_a` — строки 212–228
- `SignChart._p_abs_sn_ge_a` — строки 231–235
- `SignChart._calc_a_exact` — строки 238–254
- `SignChart._calc_a_nearest` — строки 257–268
- `SignChart._calc_a_normal` — строки 271–286
- `SignChart._calculate_a_value` — строки 288–299
- `SignChart.compare_approaches` — строки 301–339
- `SignChart.calculate_limits` — строки 345–413
- `SignChart._find_violations` — строки 415–432
- `SignChart.plot` — строки 438–586
- `SignChart.plot_comparison` — строки 588–649
- `SignChart.calculate_sign_test` — строки 655–680
- `SignChart.get_sn_table` — строки 682–686
- `SignChart.get_sign_matrix` — строки 688–701
- `SignChart.get_summary` — строки 703–724

## Связи

- [[Теория — Case K]]
- [[Итог проверки]]
