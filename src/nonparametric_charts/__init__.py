"""nonparametric-charts — непараметрические контрольные карты Шухарта.

Публичный API пакета: знаковая (:class:`SignChart`) и знаково-ранговая
(:class:`SignedRankChart`) карты Шухарта для одномерных данных процесса,
базовый класс :class:`BaseControlChart`, а также утилиты загрузки,
предобработки данных и оформления графиков.

Пакет ставится и через ``pip``, и через ``poetry``:

    pip install .
    poetry install
"""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("nonparametric-charts")
except PackageNotFoundError:  # запуск из исходников без установки
    __version__ = "0.1.0"

from spc_core.base import BaseControlChart
from nonparametric_charts.charts.shewhart_chart import (
    ShewhartChart,
    SignChart,
    SignedRankChart,
)
from nonparametric_charts.charts.cusum_chart import (
    CusumChart,
    CusumSignChart,
    CusumSignedRankChart,
)
from nonparametric_charts.charts.ewma_chart import (
    EwmaChart,
    EwmaSignChart,
    EwmaSignedRankChart,
)

__all__ = [
    "__version__",
    "BaseControlChart",
    "ShewhartChart",
    "SignChart",
    "SignedRankChart",
    "CusumChart",
    "CusumSignChart",
    "CusumSignedRankChart",
    "EwmaChart",
    "EwmaSignChart",
    "EwmaSignedRankChart",
]
