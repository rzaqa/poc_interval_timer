from __future__ import annotations

from rails_fitness_timer.time_settings.models import WorkoutTimeSettings


CLASSICAL_INTERVAL_TIME_SETTINGS = WorkoutTimeSettings(
    warmup_seconds=300,
    work_seconds=40,
    rest_seconds=20,
    rounds=4,
    rest_between_rounds_seconds=60,
    cooldown_seconds=300,
)
