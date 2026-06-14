from __future__ import annotations

from rails_fitness_timer.time_settings.models import WorkoutTimeSettings


MOBILITY_RESET_TIME_SETTINGS = WorkoutTimeSettings(
    preparation_seconds=30,
    work_seconds=45,
    transition_seconds=15,
    rounds=1,
    side_change_seconds=45,
)
