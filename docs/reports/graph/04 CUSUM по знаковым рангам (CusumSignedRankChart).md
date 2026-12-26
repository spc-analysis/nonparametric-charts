---
раздел: "4.2.2.4"
страницы: "205–208"
файл: "src/nonparametric_charts/charts/cusum_signed_rank_chart.py"
тип: карта
---

# CUSUM по знаковым рангам (CusumSignedRankChart)

> Chakraborti & Graham (2019), §4.2.2.4, стр. 205–208. Case K — параметры известны (§2.1.9, стр. 37).

## Абзацы книги

- ур. 4.10 (стр. 205) — верхняя ветвь;
- ур. 4.11 (стр. 206) — нижняя ветвь; в книге опечатка «− k», пример 4.9 (стр. 237) требует +k;
- ур. 4.12 (стр. 206) — марковская цепь.

## Формула

```
SR_t⁺ = max(0, SR_{t−1}⁺ + SR_t − k)
SR_t⁻ = min(0, SR_{t−1}⁻ + SR_t + k)
сигнал: SR_t⁺ ≥ h или SR_t⁻ ≤ −h
```

## Файл и функции

`src/nonparametric_charts/charts/cusum_signed_rank_chart.py` — 553 строк.

- `CusumSignedRankChart.__init__` — строки 106–137
- `CusumSignedRankChart._calculate_median` — строки 143–147
- `CusumSignedRankChart.calculate_limits` — строки 153–231
- `CusumSignedRankChart._find_violations` — строки 233–269
- `CusumSignedRankChart.plot` — строки 275–369
- `CusumSignedRankChart.get_summary` — строки 375–396
- `CusumSignedRankChart.run_length` — строки 402–432
- `CusumSignedRankChart.plot_run_length` — строки 434–476
- `CusumSignedRankChart.design_h` — строки 478–511
- `CusumSignedRankChart.design_kh` — строки 513–553

## Связи

- [[Теория — Case K]]
- [[Итог проверки]]
