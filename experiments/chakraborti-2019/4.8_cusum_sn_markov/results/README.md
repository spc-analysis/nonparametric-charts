# Прогоны примера `4.8`

```
results/
├── console.log    # полный вывод проверки
├── values.csv     # получено vs книга, по строкам [OK]/[FAIL]
└── figures/       # графики примера
```

- `console.log` и `values.csv` пересоздаются `bash run.sh`.
- Графики пишутся в `figures/` через переменную
  `NPC_EXAMPLES_RESULTS` (см. `examples/_common.py`).
- Артефакты прогона хранятся в git: иначе `findings.md` нечем подтвердить.
- Не редактируйте файлы здесь вручную: меняйте `src/verify.py` и
  запускайте заново.