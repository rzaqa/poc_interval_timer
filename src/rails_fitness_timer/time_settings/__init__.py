from __future__ import annotations

from rails_fitness_timer.time_settings.boxing_rounds import (
    BOXING_ROUNDS_TIME_SETTINGS,
)
from rails_fitness_timer.time_settings.classical_interval import (
    CLASSICAL_INTERVAL_TIME_SETTINGS,
)
from rails_fitness_timer.time_settings.emom_12_minute import (
    EMOM_12_MINUTE_TIME_SETTINGS,
)
from rails_fitness_timer.time_settings.full_body_circuit import (
    FULL_BODY_CIRCUIT_TIME_SETTINGS,
)
from rails_fitness_timer.time_settings.hiit_linear import HIIT_LINEAR_TIME_SETTINGS
from rails_fitness_timer.time_settings.mobility_reset import (
    MOBILITY_RESET_TIME_SETTINGS,
)
from rails_fitness_timer.time_settings.models import WorkoutTimeSettings
from rails_fitness_timer.time_settings.tabata_block import TABATA_BLOCK_TIME_SETTINGS


__all__ = (
    "BOXING_ROUNDS_TIME_SETTINGS",
    "CLASSICAL_INTERVAL_TIME_SETTINGS",
    "EMOM_12_MINUTE_TIME_SETTINGS",
    "FULL_BODY_CIRCUIT_TIME_SETTINGS",
    "HIIT_LINEAR_TIME_SETTINGS",
    "MOBILITY_RESET_TIME_SETTINGS",
    "TABATA_BLOCK_TIME_SETTINGS",
    "WorkoutTimeSettings",
)
