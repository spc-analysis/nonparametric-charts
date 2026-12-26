---
тип: индекс
---

# Граф Case K — книга и код

Источник: Chakraborti & Graham (2019), *Nonparametric Statistical Process Control*, Wiley.
`docs/ref/chakraborti_s_graham_ma_nonparametric_statistical_process_co.pdf`.

Печатная страница = PDF-страница − 22.

## Теория

- [[Теория — Case K]]

## Реализации

- [[01 Карта знаков Шухарта (SignChart)]] — §4.2.1.1, стр. 189–196; `src/nonparametric_charts/charts/shewhart_chart.py`
- [[02 Карта знаковых рангов Шухарта (SignedRankChart)]] — §4.2.1.2, стр. 196–202; `src/nonparametric_charts/charts/shewhart_chart.py`
- [[03 CUSUM по знакам (CusumSignChart)]] — §4.2.2.1, стр. 202–205; `src/nonparametric_charts/charts/cusum_chart.py`
- [[04 CUSUM по знаковым рангам (CusumSignedRankChart)]] — §4.2.2.4, стр. 205–208; `src/nonparametric_charts/charts/cusum_chart.py`
- [[05 Общие статистики подгруппы]] — §4.2.1.1–4.2.1.2, стр. 189–197; `src/nonparametric_charts/utils/statistics.py`
- [[06 Точное распределение длины серии (марковская цепь)]] — §4.2.2.3 / 4.2.2.4.3, стр. 203–208; `src/nonparametric_charts/utils/run_length.py`
- [[07 Подбор (k, h) и OC-кривые]] — §3.2.2, стр. 67–72; `src/nonparametric_charts/utils/run_length_design.py`
- [[08 Стиль графиков (LaTeX)]] — §—, стр. —; `src/nonparametric_charts/utils/plot_style.py`
- [[09 Помощники RL-графиков]] — §—, стр. —; `src/nonparametric_charts/utils/plotting.py`
- [[10 Точное распределение Уилкоксона T_n⁺]] — §4.2.1.2.3, стр. 199–202; `src/nonparametric_charts/charts/wilcoxon_distribution.py`
- [[11 Базовый класс карт]] — §—, стр. —; `src/nonparametric_charts/base/base_chart.py`
- [[12 EWMA по знакам (EwmaSignChart)]] — §4.2.3.1, стр. 208–210; `src/nonparametric_charts/charts/ewma_chart.py`
- [[13 EWMA по знаковым рангам (EwmaSignedRankChart)]] — §4.2.3.4, стр. 214–216; `src/nonparametric_charts/charts/ewma_chart.py`
- [[14 Длина серии EWMA]] — §4.2.3.3/4.2.3.6, стр. 210–218; `utils/run_length.py`, `utils/run_length_design.py`

## Итог

- [[Итог проверки]]
