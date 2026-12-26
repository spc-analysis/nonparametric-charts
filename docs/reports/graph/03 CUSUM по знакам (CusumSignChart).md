---
раздел: "4.2.2.1"
страницы: "202–205"
файл: "src/nonparametric_charts/charts/cusum_sign_chart.py"
тип: карта
---

# CUSUM по знакам (CusumSignChart)

> Chakraborti & Graham (2019), §4.2.2.1, стр. 202–205. Case K — параметры известны (§2.1.9, стр. 37).

## Абзацы книги

- ур. 4.7 (стр. 203) — верхняя ветвь;
- ур. 4.8 (стр. 203) — нижняя ветвь с +k;
- стр. 231 — счётчики N⁺/N⁻, оценка точки сдвига t − N.

## Формула

```
SN_t⁺ = max(0, SN_{t−1}⁺ + SN_t − k)
SN_t⁻ = min(0, SN_{t−1}⁻ + SN_t + k)
сигнал: SN_t⁺ ≥ h или SN_t⁻ ≤ −h
```

## Файл и функции

`src/nonparametric_charts/charts/cusum_sign_chart.py` — 570 строк.

- `CusumSignChart.__init__` — строки 118–144
- `CusumSignChart._calculate_median` — строки 150–154
- `CusumSignChart.calculate_limits` — строки 160–239
- `CusumSignChart._find_violations` — строки 241–277
- `CusumSignChart.plot` — строки 283–378
- `CusumSignChart.get_summary` — строки 384–404
- `CusumSignChart.run_length` — строки 410–443
- `CusumSignChart.plot_run_length` — строки 445–490
- `CusumSignChart.design_h` — строки 492–528
- `CusumSignChart.design_kh` — строки 530–570

## Связи

- [[Теория — Case K]]
- [[Итог проверки]]
