---
раздел: "3.2.2"
страницы: "67–72"
файл: "src/nonparametric_charts/utils/run_length_design.py"
тип: инфраструктура
---
         
# Подбор (k, h) и OC-кривые

> Chakraborti & Graham (2019), §3.2.2, стр. 67–72. Case K — параметры известны (§2.1.9, стр. 37).

## Формула

```
k = E[Z_δ]/2  (аналог k = δ/2)
минимум ARL_OOC; консервативно h: ARL_IC ≤ номинала
```

## Файл и функции

`src/nonparametric_charts/utils/run_length_design.py` — 1612 строк.

- `_cdf_array` — строки 126–131
- `_pdf_array` — строки 134–141
- `_standardized` — строки 144–171
- `sign_step_distribution_shift` — строки 174–203
- `signed_rank_step_distribution_exact` — строки 209–339
- `signed_rank_step_distribution_shift` — строки 342–427
- `oc_curve` — строки 434–519
- `_moments` — строки 526–535
- `_siegmund_one_side` — строки 538–552
- `siegmund_arl` — строки 555–606
- `wald_arl` — строки 609–654
- `compare_arl_methods` — строки 657–695
- `_cached_arl_core` — строки 703–713
- `cached_arl` — строки 716–763
- `run_length_cache_info` — строки 766–768
- `clear_run_length_cache` — строки 771–773
- `_lattice_step` — строки 838–858
- `_values_step` — строки 861–884
- `design_h` — строки 887–1095
- `arl_at` — строки 966–977
- `linear_search` — строки 979–1003
- `search` — строки 1005–1062
- `design_sign_h` — строки 1098–1114
- `design_signed_rank_h` — строки 1117–1132
- `_shift_step_distribution` — строки 1139–1162
- `reference_k` — строки 1165–1221
- `_ooc_arl` — строки 1297–1313
- `design_kh` — строки 1316–1580
- `design_sign_kh` — строки 1583–1596
- `design_signed_rank_kh` — строки 1599–1612

## Связи

- [[Теория — Case K]]
- [[Итог проверки]]
