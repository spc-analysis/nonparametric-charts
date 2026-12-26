"""Расчёт длин серий.

Исторический путь импорта; реализация — :mod:`spc_rl_design.run_length`.
Полупубличные помощники реэкспортируются: на них опираются опыты пакета.
"""

from spc_rl_design.run_length import *  # noqa: F403
from spc_rl_design.run_length import (  # noqa: F401
    _MAX_STATES,
    _STATE_DECIMALS,
    __all__,  # noqa: F401
    _arl_curve,
    _cusum_arl,
    _ewma_chain,
    _ewma_steady_limits,
    _matrix_arl,
    _step_table,
)
