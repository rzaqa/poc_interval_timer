from __future__ import annotations

from rails_fitness_timer.time_settings.models import WorkoutTimeSettings


BOXING_ROUNDS_TIME_SETTINGS = WorkoutTimeSettings(
    warmup_seconds=300,
    work_seconds=180,
    rest_seconds=60,
    rounds=6,
    warning_before_end_seconds=10,
    cooldown_seconds=300,
)
