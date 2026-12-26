# Правило: зона ответственности репозитория nonparametric-charts

Непараметрические карты: знаки, знаковые ранги, CUSUM и EWMA. Пакет — `nonparametric_charts`.

## Владеет

SignChart; SignedRankChart; CusumSignChart; CusumSignedRankChart; EwmaSignChart; EwmaSignedRankChart; перевод книги Чакраборти в book/; примеры книги в examples/; книжные эксперименты Chakraborti в experiments/chakraborti-2019/

## Не владеет

параметрические карты — они в parametric-charts; подготовка данных — она в spc-prep

Правка чужой реализации делается там, где она живёт по графу, а не там, где
удобнее. Репозитории только для чтения: ../parametric-charts, ../spc-prep, ../spc-core, ../spc-graph.

## Зона записи

src/**, tests/**, examples/**, experiments/**, notebooks/**, book/**, docs/reports/**, docs/figures/**, ../spc-graph/graph/repos/nonparam/curated/**

За пределами зоны записи — только чтение. Нужна правка снаружи — это задача
для другого репозитория дерева.

## Первоисточники

docs/ref/chakraborti_s_graham_ma_nonparametric_statistical_process_co.pdf; docs/ref/Klyachkin_Statistich_metody_upravlen_kachestvom_978_5_00184_056_5.pdf

Формула, константа, правило сигнала без якоря в источнике (раздел и печатная
страница) в код не попадают.

## Границы

- Соседи по дереву: spc-graph, spc-core, parametric-charts, spc-prep, spc-attribute.
- Дублирование чужой реализации — дефект: сначала проверь `spc-graph query --repo .`,
  потом пиши.
- Граф репозитория — в хабе (`../spc-graph/graph/repos/<id>/`): сюда пишется
  только `curated/`, остальные файлы пересоздаёт `spc-graph`.
- Публичный API — контракт для соседей: ломающее изменение обсуждается как
  архитектурное решение и отражается в графе.
