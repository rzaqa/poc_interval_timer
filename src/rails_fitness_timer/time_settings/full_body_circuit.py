from __future__ import annotations

from rails_fitness_timer.time_settings.models import WorkoutTimeSettings


FULL_BODY_CIRCUIT_TIME_SETTINGS = WorkoutTimeSettings(
    warmup_seconds=300,
    work_seconds=40,
    transition_seconds=20,
    rounds=4,
    rest_between_rounds_seconds=90,
    cooldown_seconds=300,
)
