---
раздел: "4.2.3.3 / 4.2.3.6"
страницы: "210–218"
файл: "src/nonparametric_charts/utils/run_length.py; src/nonparametric_charts/utils/run_length_design.py"
тип: движок
---

# Длина серии EWMA

> Chakraborti & Graham (2019), §4.2.3.3 (стр. 210–214) и §4.2.3.6
> (стр. 216–218). Note 4.3, стр. 213–214 — выбор `ν`.

## Абзацы книги

- ур. 4.18 (стр. 210) — переходные вероятности `p_ij`;
- ур. 4.19 (стр. 211) — EWMA-SN через `T_k ∼ BIN(n, 0.5)`;
- ур. 4.23–4.24 (стр. 217) — EWMA-SR через `T_k⁺`;
- ур. 3.22–3.24 (стр. 112) — `ARL`, `SDRL` через `(I−Q)^{-1}`;
- табл. 4.4 (стр. 214) — сходимость по `ν`.

## Формула

```
w = (UCL−LCL)/ν,  τ = w/2
p_ij = P(S_j−τ < Z_k ≤ S_j+τ | Z_{k−1}=S_i)
ARL = ξᵀ(I−Q)^{-1}1
```

## Файл и функции

`src/nonparametric_charts/utils/run_length.py`:

- `EwmaRunLengthResult` — строка 1169
- `ewma_run_length` — строка 1403
- `ewma_sign_run_length` — строка 1484
- `ewma_signed_rank_run_length` — строка 1506
- `simulate_ewma_run_length` — строка 1583
- `simulate_ewma_sign_run_length` — строка 1678
- `simulate_ewma_signed_rank_run_length` — строка 1701

`src/nonparametric_charts/utils/run_length_design.py`:

- `ewma_arl` — строка 1756
- `design_ewma_L` — строка 1788
- `design_ewma_lambda_L` — строка 1938
- `ewma_oc_curve` — строка 2076

## Связи

- [[06 Точное распределение длины серии (марковская цепь)]]
- [[07 Подбор (k, h) и OC-кривые]]
- [[12 EWMA по знакам (EwmaSignChart)]]
- [[13 EWMA по знаковым рангам (EwmaSignedRankChart)]]
