"""Базовый класс карт — из общего фундамента :mod:`spc_core`.

Оставлен как псевдоним, чтобы прежние импорты
``from nonparametric_charts.base.base_chart import BaseControlChart``
продолжали работать.
"""

from spc_core.base import BaseControlChart

__all__ = ["BaseControlChart"]
