---
раздел: "4.2.3.1"
страницы: "208–210"
файл: "src/nonparametric_charts/charts/ewma_chart.py"
тип: карта
---

# EWMA по знакам (EwmaSignChart)

> Chakraborti & Graham (2019), §4.2.3.1, стр. 208–210. Case K — параметры известны (§2.1.9, стр. 37).

## Абзацы книги

- ур. 4.13 (стр. 208) — `Z_t = λ·SN_t + (1−λ)·Z_{t−1}`, `Z_0 = 0`;
- ур. 4.14 (стр. 208) — точные границы для индивидуальных измерений;
- ур. 4.15 (стр. 209) — стационарные границы;
- ур. 4.16–4.17 (стр. 209) — подгруппы размера `n`, `σ_SN = sqrt(n)`;
- стр. 209 — сигнал и односторонние ветви;
- примеры 4.11–4.13 (стр. 240–248).

## Формула

```
Z_t = λ·SN_t + (1−λ)·Z_{t−1},  SN_t = 2T_t − n,  Z_0 = 0
UCL_t = L·sqrt(λn/(2−λ)·(1−(1−λ)^{2t})),  LCL_t = −UCL_t
UCL   = L·sqrt(λn/(2−λ)),                 LCL   = −UCL
сигнал: Z_t ≥ UCL_t или Z_t ≤ LCL_t
```

## Файл и функции

`src/nonparametric_charts/charts/ewma_chart.py` — 644 строки.

- `EwmaChart.__init__` — строки 127–171
- `EwmaChart.calculate_limits` — строки 197–295
- `EwmaChart._find_violations` — строки 297–326
- `EwmaChart.plot` — строки 328–411
- `EwmaChart.get_summary` — строки 421–446
- `EwmaChart.run_length` — строки 448–496
- `EwmaChart.design_L` — строки 525–564
- `EwmaSignChart._statistic` — строки 598–599
- `EwmaSignChart._sigma` — строки 601–602
- `EwmaSignChart.sign_details` — строки 604–619

## Связи

- [[06 Точное распределение длины серии (марковская цепь)]]
- [[14 Длина серии EWMA]]
- [[Теория — Case K]]
- [[Итог проверки]]
