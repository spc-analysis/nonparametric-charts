"""Псевдоним :class:`spc_core.base.BaseControlChart`.

Исторический путь импорта. Базовая логика (фазы I/II, сигналы, серии,
стиль) живёт в репозитории ``spc-core``: у параметрических и
непараметрических карт она одна и та же.
"""

from spc_core.base import BaseControlChart

__all__ = ["BaseControlChart"]
