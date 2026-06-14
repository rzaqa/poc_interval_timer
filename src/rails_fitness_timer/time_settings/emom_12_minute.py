from __future__ import annotations

from rails_fitness_timer.time_settings.models import WorkoutTimeSettings


EMOM_12_MINUTE_TIME_SETTINGS = WorkoutTimeSettings(
    warmup_seconds=300,
    total_duration_seconds=720,
    interval_seconds=60,
    cooldown_seconds=180,
)
