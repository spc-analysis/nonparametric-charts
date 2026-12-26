---
раздел: "4.2.1.2"
страницы: "196–202"
файл: "src/nonparametric_charts/charts/signed_rank_chart.py"
тип: карта
---

# Карта знаковых рангов Шухарта (SignedRankChart)

> Chakraborti & Graham (2019), §4.2.1.2, стр. 196–202. Case K — параметры известны (§2.1.9, стр. 37).

## Абзацы книги

- ур. 4.4–4.5 (стр. 197) — T_n⁺ и SR_i;
- ур. 4.6 (стр. 198) — границы ±a, 0 < a ≤ n(n+1)/2;
- стр. 198 — a: наименьшее достижимое с P(SR ≥ a) ≤ FAR₀/2;
- табл. 4.3 (стр. 200) — E(SR) = 0, SD(SR) = √(n(n+1)(2n+1)/6).

## Формула

```
SR_i = Σ_j φ(X_ij − μ₀)·R_ij = 2T_n⁺ − n(n+1)/2
UCL = a,  CL = 0,  LCL = −a
сигнал: |SR_i| ≥ a
```

## Файл и функции

`src/nonparametric_charts/charts/signed_rank_chart.py` — 723 строк.

- `normalize_approach` — строки 94–103
- `SignedRankChart.__init__` — строки 145–182
- `SignedRankChart._calculate_median` — строки 188–192
- `SignedRankChart._calculate_sr_for_row` — строки 194–202
- `SignedRankChart._sr_distribution` — строки 208–236
- `SignedRankChart._p_sr_ge_a` — строки 238–241
- `SignedRankChart._p_sr_le_a` — строки 243–245
- `SignedRankChart._p_abs_sr_ge_a` — строки 247–251
- `SignedRankChart._calc_a_exact` — строки 258–275
- `SignedRankChart._calc_a_nearest` — строки 278–288
- `SignedRankChart._calc_a_normal` — строки 291–309
- `SignedRankChart._calculate_a_value` — строки 311–322
- `SignedRankChart.compare_approaches` — строки 324–358
- `SignedRankChart.calculate_limits` — строки 364–410
- `SignedRankChart._find_violations` — строки 412–428
- `SignedRankChart.plot` — строки 434–560
- `SignedRankChart.plot_comparison` — строки 562–614
- `SignedRankChart.calculate_signed_rank_test` — строки 620–667
- `SignedRankChart.get_sr_table` — строки 669–673
- `SignedRankChart.get_signed_rank_matrix` — строки 675–700
- `SignedRankChart.get_summary` — строки 702–723

## Связи

- [[Теория — Case K]]
- [[Итог проверки]]
