from __future__ import annotations

from rails_fitness_timer.time_settings.models import WorkoutTimeSettings


TABATA_BLOCK_TIME_SETTINGS = WorkoutTimeSettings(
    warmup_seconds=300,
    work_seconds=20,
    rest_seconds=10,
    rounds=8,
    blocks=1,
    rest_between_blocks_seconds=60,
    cooldown_seconds=180,
)
