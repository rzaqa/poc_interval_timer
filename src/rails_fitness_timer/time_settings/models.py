from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class WorkoutTimeSettings:
    warmup_seconds: int = 0
    preparation_seconds: int = 0
    work_seconds: int = 0
    rest_seconds: int = 0
    transition_seconds: int = 0
    rounds: int = 1
    blocks: int = 1
    rest_between_rounds_seconds: int = 0
    rest_between_blocks_seconds: int = 0
    cooldown_seconds: int = 0
    side_change_seconds: int = 0
    warning_before_end_seconds: int = 0
    total_duration_seconds: int | None = None
    interval_seconds: int | None = None
